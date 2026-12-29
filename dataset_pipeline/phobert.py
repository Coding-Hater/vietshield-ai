"""Train and evaluate PhoBERT locally or in an approved Colab runtime."""
import argparse
import csv
import gc
import hashlib
import json
import os
import platform
import random
import shutil
import subprocess
import sys
import time
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen

from .experiment_data import LABELS, check_baseline, evaluation, group_errors, metric_summary, read_experiment_release

MODEL_ID = "vinai/phobert-base"
MODEL_REVISION = "ce23bbd954438fd5299906435183a8f9c93d009a"
SEGMENTER_REVISION = "62bbc58fe5d113c898eae112656be97dcf50b3a0"
BASELINE_SHA256 = "96759b002e71a3f70a0586b3315209a40d0ee99528d87a93e01e5b9f705507c9"
MAX_LENGTH = 128


@lru_cache(maxsize=1)
def make_segmenter(cache: Path):
    if not os.getenv("JAVA_HOME"):
        settings = subprocess.run(
            ["java", "-XshowSettings:properties", "-version"],
            capture_output=True, text=True, check=True,
        )
        for line in settings.stderr.splitlines():
            name, _, value = line.partition("=")
            if name.strip() == "java.home":
                os.environ["JAVA_HOME"] = value.strip()
                break
    import py_vncorenlp

    cache = cache.resolve()
    cache.mkdir(parents=True, exist_ok=True)
    for filename in (
        "VnCoreNLP-1.2.jar", "models/wordsegmenter/vi-vocab",
        "models/wordsegmenter/wordsegmenter.rdr",
    ):
        target = cache / filename
        if target.is_file():
            continue
        url = f"https://raw.githubusercontent.com/vncorenlp/VnCoreNLP/{SEGMENTER_REVISION}/{filename}"
        target.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=cache) as staging:
            staged = Path(staging) / target.name
            with urlopen(url, timeout=60) as response, staged.open("wb") as file:
                shutil.copyfileobj(response, file)
            staged.replace(target)
    working_directory = Path.cwd()
    try:
        return py_vncorenlp.VnCoreNLP(annotators=["wseg"], save_dir=str(cache))
    finally:
        os.chdir(working_directory)


def segment_message(segmenter, text: str) -> str:
    return " ".join(segmenter.word_segment(text))


def measured_latency(predict, texts: list[str]) -> dict:
    import numpy as np

    for text in texts[:3]:
        predict(text)
    samples = []
    for text in texts:
        start = time.perf_counter()
        predict(text)
        samples.append((time.perf_counter() - start) * 1000)
    return {
        "messages": len(samples), "batch_size": 1,
        "median_ms": float(np.median(samples)), "p95_ms": float(np.percentile(samples, 95)),
    }


def measure_baseline(model_path: Path, test: list[dict], validation: list[str], expected: dict) -> dict:
    import io

    import joblib

    payload = model_path.read_bytes()
    if hashlib.sha256(payload).hexdigest() != BASELINE_SHA256:
        raise ValueError("Chỉ nạp được Joblib của baseline VietShield đã xác minh.")
    model = joblib.load(io.BytesIO(payload))
    predictions = model.predict([row["text"] for row in test])
    reevaluated = evaluation([row["label"] for row in test], predictions)
    if reevaluated != expected:
        raise ValueError("Artifact baseline không tái lập báo cáo test đã ghi.")
    return {
        "group_errors": group_errors(test, predictions),
        "cpu_latency": measured_latency(lambda text: model.predict([text]), validation[:32]),
    }


def run(
    release: Path,
    baseline_report: Path,
    destination: Path,
    segmenter_cache: Path,
    *,
    hosted: bool = False,
    checkpoint_dir: Path | None = None,
    baseline_model: Path | None = None,
    epochs: int = 3,
    training_seed: int | None = None,
    batch_size: int = 8,
    token: str | None = None,
) -> dict:
    if destination.exists():
        raise ValueError("Thư mục đầu ra đã tồn tại. Chọn tên lần chạy mới.")
    if epochs < 1 or batch_size < 1:
        raise ValueError("epochs và batch-size phải là số nguyên dương.")
    manifest, split = read_experiment_release(release, hosted=hosted)
    baseline = json.loads(baseline_report.read_text(encoding="utf-8"))
    baseline_scores = check_baseline(manifest, baseline)

    import numpy as np
    import torch
    import transformers
    from torch.utils.data import DataLoader
    from transformers import (
        AutoModelForSequenceClassification, AutoTokenizer, DataCollatorWithPadding,
        get_linear_schedule_with_warmup,
    )

    seed = manifest["seed"] if training_seed is None else training_seed
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    cpu_threads = min(4, os.cpu_count() or 1)
    torch.set_num_threads(cpu_threads)
    cuda = torch.cuda.is_available()
    device = torch.device("cuda" if cuda else "cpu")
    device_name = torch.cuda.get_device_name(0) if cuda else (platform.processor() or "CPU")
    checkpoint = str(checkpoint_dir.resolve()) if checkpoint_dir else MODEL_ID
    access = (
        {"local_files_only": True} if checkpoint_dir else
        {"revision": MODEL_REVISION, "token": token, "cache_dir": segmenter_cache.parent / "hf-cache"}
    )
    tokenizer = AutoTokenizer.from_pretrained(checkpoint, use_fast=False, trust_remote_code=False, **access)
    weights_format = {} if checkpoint_dir else {"use_safetensors": False}
    model, loading = AutoModelForSequenceClassification.from_pretrained(
        checkpoint, num_labels=len(LABELS),
        id2label=dict(enumerate(LABELS)), label2id={label: i for i, label in enumerate(LABELS)},
        trust_remote_code=False, weights_only=True, output_loading_info=True, **access, **weights_format,
    )
    head = {"classifier.dense.weight", "classifier.dense.bias",
            "classifier.out_proj.weight", "classifier.out_proj.bias"}
    if (
        set(loading["missing_keys"]) != head or loading["mismatched_keys"]
        or model.config.model_type != "roberta" or model.config.hidden_size != 768
        or model.config.num_hidden_layers != 12
    ):
        raise ValueError("Cần checkpoint PhoBERT-base tiền huấn luyện với encoder đầy đủ và đầu phân loại mới.")
    model.to(device)
    segmenter = make_segmenter(segmenter_cache)

    def make_loader(partition: str, shuffle: bool = False):
        rows = split[partition]
        inputs = [segment_message(segmenter, row["text"]) for row in rows]
        tokens = tokenizer(inputs, max_length=MAX_LENGTH, truncation=True)
        examples = [
            {**{key: values[index] for key, values in tokens.items()}, "label": LABELS.index(row["label"])}
            for index, row in enumerate(rows)
        ]
        return DataLoader(
            examples, batch_size=batch_size, shuffle=shuffle,
            collate_fn=DataCollatorWithPadding(tokenizer, pad_to_multiple_of=8 if cuda else None),
            generator=torch.Generator().manual_seed(seed),
        )

    def predict(loader):
        model.eval()
        outputs = []
        with torch.inference_mode():
            for batch in loader:
                inputs = {key: value.to(device) for key, value in batch.items() if key != "labels"}
                logits = model(**inputs).logits
                if not torch.isfinite(logits).all().item():
                    raise ValueError("Logits không hữu hạn. Lần chạy đã dừng trước khi ghi chỉ số.")
                classes = logits.argmax(dim=1).tolist()
                outputs.extend(LABELS[index] for index in classes)
        return outputs

    train = make_loader("train", shuffle=True)
    validation = make_loader("validation")
    validation_labels = [row["label"] for row in split["validation"]]
    learning_rate = 2e-5
    steps = len(train) * epochs
    warmup = int(0.1 * steps)
    optimizer = torch.optim.AdamW(model.parameters(), lr=learning_rate, weight_decay=0.01)
    scheduler = get_linear_schedule_with_warmup(optimizer, warmup, steps)
    use_bf16 = cuda and torch.cuda.is_bf16_supported()
    autocast_dtype = torch.bfloat16 if use_bf16 else torch.float16 if cuda else torch.float32
    scaler = torch.amp.GradScaler("cuda", enabled=cuda and not use_bf16)
    history = []
    best_epoch = 0
    best_score = -1.0

    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination.parent) as staging:
        bundle = Path(staging) / "run"
        best_dir = bundle / "checkpoint"
        print(f"Thiết bị: {device_name}. Bắt đầu {epochs} epoch trên {len(split['train'])} mẫu.", flush=True)
        for epoch in range(1, epochs + 1):
            model.train()
            loss_total = 0.0
            for batch in train:
                optimizer.zero_grad(set_to_none=True)
                inputs = {key: value.to(device) for key, value in batch.items()}
                with torch.autocast(device_type=device.type, dtype=autocast_dtype, enabled=cuda):
                    loss = model(**inputs).loss
                batch_loss = float(loss.detach().cpu())
                if not np.isfinite(batch_loss):
                    raise ValueError("Loss không hữu hạn. Lần chạy đã dừng trước khi ghi chỉ số.")
                scaler.scale(loss).backward()
                scaler.unscale_(optimizer)
                torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
                scale_before = scaler.get_scale()
                scaler.step(optimizer)
                scaler.update()
                if scaler.get_scale() >= scale_before:
                    scheduler.step()
                loss_total += batch_loss * len(batch["labels"])

            metrics = metric_summary(evaluation(validation_labels, predict(validation)))
            history.append({
                "epoch": epoch, "train_loss": loss_total / len(split["train"]),
                "validation_macro_f1": metrics["macro_f1"],
            })
            print(json.dumps(history[-1]), flush=True)
            if metrics["macro_f1"] > best_score:
                best_epoch = epoch
                best_score = metrics["macro_f1"]
                model.save_pretrained(best_dir, safe_serialization=True)
                tokenizer.save_pretrained(best_dir)

        del optimizer, scheduler, scaler, model
        if cuda:
            torch.cuda.empty_cache()
        model = AutoModelForSequenceClassification.from_pretrained(
            best_dir, local_files_only=True, use_safetensors=True
        ).to(device)
        test_loader = make_loader("test")
        test_rows = split["test"]
        predictions = predict(test_loader)
        test = evaluation([row["label"] for row in test_rows], predictions)
        candidate_scores = metric_summary(test)

        model.to("cpu").eval()
        validation_texts = [row["text"] for row in split["validation"]]

        def predict_one(text: str):
            tokens = tokenizer(
                segment_message(segmenter, text), return_tensors="pt",
                max_length=MAX_LENGTH, truncation=True,
            )
            with torch.inference_mode():
                return int(model(**tokens).logits.argmax(dim=1).item())

        cpu_latency = measured_latency(predict_one, validation_texts[:32])
        baseline_extra = measure_baseline(
            baseline_model, test_rows, validation_texts, baseline["test"]
        ) if baseline_model else {}

        local_weights = None
        if checkpoint_dir:
            weight_files = [
                path for path in sorted(checkpoint_dir.iterdir())
                if path.is_file() and path.suffix in (".safetensors", ".bin")
            ]
            local_weights = {}
            for path in weight_files:
                with path.open("rb") as stream:
                    local_weights[path.name] = hashlib.file_digest(stream, "sha256").hexdigest()

        report = {
            "dataset_reference": manifest["dataset_reference"],
            "dataset_sha256": manifest["dataset_sha256"],
            "split_label_counts": manifest["split_label_counts"],
            "split_group_counts": manifest["split_group_counts"],
            "label_semantics": manifest.get("label_semantics"),
            "model": MODEL_ID,
            "hub_revision": None if checkpoint_dir else MODEL_REVISION,
            "local_checkpoint_digests": local_weights,
            "training": {
                "seed": seed, "epochs": epochs, "batch_size": batch_size, "max_tokens": MAX_LENGTH,
                "learning_rate": learning_rate, "weight_decay": 0.01, "warmup_steps": warmup,
                "device": device_name, "device_type": device.type, "precision": str(autocast_dtype),
                "word_segmenter": "VnCoreNLP RDRSegmenter (py-vncorenlp 0.1.4)",
                "word_segmenter_revision": SEGMENTER_REVISION,
                "torch": torch.__version__, "transformers": transformers.__version__,
                "python": platform.python_version(), "cpu_threads": cpu_threads,
            },
            "best_epoch": best_epoch,
            "validation_history": history,
            "test": test,
            "group_errors": group_errors(test_rows, predictions),
            "cpu_latency": cpu_latency,
            "baseline": {
                "test": baseline["test"],
                **baseline_extra,
            },
            "comparison": {
                name: {"baseline": baseline_scores[name], "phobert": value, "delta": value - baseline_scores[name]}
                for name, value in candidate_scores.items()
            },
        }
        (bundle / "phobert_metrics.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        # Release any memory map of the saved checkpoint before renaming it on Windows.
        del model
        gc.collect()
        bundle.rename(destination)
    return report


def main() -> int:
    parser = argparse.ArgumentParser(prog="python -m dataset_pipeline.phobert")
    parser.add_argument("release", type=Path)
    parser.add_argument("baseline_report", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--segmenter-cache", type=Path, default=Path("artifacts/vncorenlp"))
    parser.add_argument("--checkpoint-dir", type=Path)
    parser.add_argument("--baseline-model", type=Path)
    parser.add_argument("--epochs", type=int, default=3)
    parser.add_argument("--training-seed", type=int, help="Chỉ đổi seed huấn luyện, giữ bản chia.")
    parser.add_argument("--batch-size", type=int, default=8)
    args = parser.parse_args()
    try:
        report = run(
            args.release, args.baseline_report, args.destination, args.segmenter_cache,
            checkpoint_dir=args.checkpoint_dir, baseline_model=args.baseline_model,
            epochs=args.epochs, batch_size=args.batch_size, training_seed=args.training_seed,
        )
    except (ImportError, OSError, ValueError, KeyError, csv.Error, subprocess.CalledProcessError) as error:
        print(f"Lỗi: {error}", file=sys.stderr)
        return 1
    print(json.dumps(report["comparison"], ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
