"""Thích nghi đa nguồn. Tách bước phát triển và bước xác nhận thành hai lệnh."""
import argparse
import hashlib
import json
import os
import platform
import random
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

import joblib
import numpy as np
import sklearn
from sklearn.exceptions import ConvergenceWarning

from .adapt_data import DEVELOPMENT, digest, encode, load_parts
from .baseline import make_baseline
from .experiment_data import LABELS, evaluation, metric_summary
from .external_audit import profile
from .external_sms import SEED
from .phobert import MAX_LENGTH, make_segmenter, segment_message
from .recheck import BASELINE_V2, PHOBERT_V2, ROOT, RELEASES, bootstrap, load_message_model
from app.phobert_worker import verify

ART = ROOT / "artifacts"
PHO = ART / PHOBERT_V2 / "checkpoint"
MAX_DROP = 0.02
EPOCHS = 2
BATCH = 8
LR = 1e-5
REPEATS = 10_000
V3_MANIFEST = "1ab0ee97c8a41c15a2d99002d3f952b837745efc277296866422964ac487f2b0"
V2_WEIGHTS = {
    17: "d95f3de91f46988990f613af5a757c27278efe07581db722166289143ac9ea7f",
    SEED: RELEASES[PHOBERT_V2]["files"][f"{PHOBERT_V2}/checkpoint/model.safetensors"],
    73: "99a99aa6f5af60b4226f61f5911c650d5745755268fe4ba90439c84c085e71a3",
}


def v2_checkpoint(seed):
    if seed == SEED:
        return PHO  # Encoder đã kiểm tra cùng VnCoreNLP.
    root = ART / f"v2-phobert-{seed}"
    prefix = f"{PHOBERT_V2}/checkpoint/"
    files = {name.removeprefix(prefix): sha for name, sha in RELEASES[PHOBERT_V2]["files"].items()
             if name.startswith(prefix)}
    files["model.safetensors"] = V2_WEIGHTS[seed]
    verify(root / "checkpoint", files)
    return root / "checkpoint"


def metrics(rows, predictions):
    result = evaluation([r["label"] for r in rows], predictions)
    return {"matrix": result["confusion_matrix"], **metric_summary(result)}


def assess(parts, predict):
    scores = {name: metrics(parts[name], predict(name)) for name in ("old_dev", "dev")}
    scores["mean_macro_f1"] = (scores["old_dev"]["macro_f1"] + scores["dev"]["macro_f1"]) / 2
    return scores


def select(results):
    floor = results["v2"]["old_dev"]["macro_f1"] - MAX_DROP
    eligible = [key for key, value in results.items() if value["old_dev"]["macro_f1"] >= floor]
    return max(eligible, key=lambda key: results[key]["mean_macro_f1"])


def linear_batch(model, rows):
    vectorizer, classifier = model
    features = vectorizer.transform([r["text"] for r in rows])
    return classifier.predict(features).tolist(), features.getnnz(axis=1) > 0


def linear(model, rows):
    labels, supported = linear_batch(model, rows)
    if not supported.all():
        raise ValueError("Có bản ghi không có đặc trưng. Dừng thay vì bỏ qua.")
    return labels


def reference_linear():
    model = load_message_model(BASELINE_V2)
    if model is None:
        raise RuntimeError("Thiếu baseline v2 đúng mã băm.")
    return model.vectorizer, model.classifier


def fit_linear(train, variant, seed=SEED):
    import warnings

    if variant not in ("uniform", "balanced"):
        raise ValueError("Cấu hình ngoài giao thức.")
    pipeline = make_baseline(10., seed)
    if variant == "balanced":
        pipeline.set_params(classifier__class_weight="balanced")
    with warnings.catch_warnings():
        warnings.simplefilter("error", ConvergenceWarning)
        pipeline.fit([r["text"] for r in train], [r["label"] for r in train])
    return pipeline


def fingerprint(model):
    vectorizer, classifier = model
    h = hashlib.sha256(encode([str(x) for x in vectorizer.get_feature_names_out()]))
    h.update(encode(classifier.classes_.tolist()))
    for array in (vectorizer.idf_, classifier.coef_, classifier.intercept_):
        h.update(array.tobytes())
    return h.hexdigest()


def develop_linear(parts, destination, seed=SEED):
    ref = reference_linear()
    results = {"v2": assess(parts, lambda name: linear(ref, parts[name]))}
    for variant in ("uniform", "balanced"):
        model = fit_linear(parts["old_train"] + parts["train"], variant, seed)
        results[variant] = assess(parts, lambda name: linear(model, parts[name]))
        if select(results) == variant:
            joblib.dump(model, destination / "candidate.joblib")
            selected_sha = fingerprint(model)
    best = select(results)
    print("TF-IDF", best, flush=True)
    return {"selected": best, "scores": results, "C": 10,
            "model_digest": fingerprint(ref) if best == "v2" else selected_sha}


class Encoder:
    """Dùng cùng tokenizer, tách từ và thứ tự lớp cho v2 và mọi epoch."""

    def __init__(self):
        import torch
        from transformers import AutoTokenizer, DataCollatorWithPadding

        verify(ART, RELEASES[PHOBERT_V2]["files"])
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.bf16 = self.device.type == "cuda" and torch.cuda.is_bf16_supported()
        self.tokenizer = AutoTokenizer.from_pretrained(PHO, use_fast=False, local_files_only=True)
        self.segmenter = make_segmenter(ART / "vncorenlp")
        self.collator = DataCollatorWithPadding(self.tokenizer, pad_to_multiple_of=8)

    def load(self, directory):
        from transformers import AutoModelForSequenceClassification

        model, info = AutoModelForSequenceClassification.from_pretrained(
            directory, local_files_only=True, use_safetensors=True, output_loading_info=True)
        if (info["missing_keys"] or info["mismatched_keys"] or info["unexpected_keys"]
                or model.config.id2label != dict(enumerate(LABELS))):
            raise ValueError("Sai checkpoint hoặc thứ tự nhãn.")
        return model.to(self.device)

    def loader(self, rows, train=False, seed=SEED):
        import torch
        from torch.utils.data import DataLoader

        segmented = [segment_message(self.segmenter, r["text"]) for r in rows]
        tokens = self.tokenizer(segmented, max_length=MAX_LENGTH, truncation=True)
        items = [{key: values[i] for key, values in tokens.items()} for i in range(len(rows))]
        if train:
            for item, row in zip(items, rows, strict=True):
                item["label"] = LABELS.index(row["label"])
        return DataLoader(items, batch_size=BATCH, shuffle=train, collate_fn=self.collator,
                          generator=torch.Generator().manual_seed(seed))

    def predict(self, model, loader):
        import torch

        model.eval()
        out = []
        with torch.inference_mode():
            for inputs in loader:
                logits = model(**inputs.to(self.device)).logits
                if not torch.isfinite(logits).all():
                    raise ValueError("Logits không hữu hạn.")
                out.extend(LABELS[i] for i in logits.argmax(dim=1).tolist())
        return out


def develop_pho(parts, destination, seed=SEED):
    import torch
    from transformers import get_linear_schedule_with_warmup

    encoder = Encoder()
    model = encoder.load(v2_checkpoint(seed))
    evaluation_loaders = {k: encoder.loader(parts[k]) for k in ("old_dev", "dev")}
    train = encoder.loader(parts["old_train"] + parts["train"], train=True, seed=seed)
    steps = EPOCHS * len(train)
    warmup = int(steps * .1)
    optimizer = torch.optim.AdamW(model.parameters(), lr=LR, weight_decay=.01)
    scheduler = get_linear_schedule_with_warmup(optimizer, warmup, steps)

    def score():
        return assess(parts, lambda name: encoder.predict(model, evaluation_loaders[name]))

    results = {"v2": score()}
    print("PhoBERT v2 validation", results["v2"]["mean_macro_f1"], flush=True)
    checkpoint = destination / "candidate"
    for epoch in range(1, EPOCHS + 1):
        model.train()
        total = 0.
        for batch in train:
            optimizer.zero_grad(set_to_none=True)
            with torch.autocast(encoder.device.type, dtype=torch.bfloat16, enabled=encoder.bf16):
                loss = model(**batch.to(encoder.device)).loss
            if not torch.isfinite(loss):
                raise ValueError("Loss không hữu hạn.")
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1., error_if_nonfinite=True)
            optimizer.step()
            scheduler.step()
            total += loss.item() * len(batch["labels"])
        key = f"epoch_{epoch}"
        results[key] = dict(score(), train_loss=total / len(train.dataset))
        print(key, results[key]["mean_macro_f1"], flush=True)
        if select(results) == key:
            model.save_pretrained(checkpoint, safe_serialization=True)
            encoder.tokenizer.save_pretrained(checkpoint)
    files = {p.name: file_digest(p) for p in sorted(checkpoint.glob("*")) if p.is_file()}
    return {"selected": select(results), "scores": results, "files": files,
            "batch_size": BATCH, "epochs": EPOCHS, "learning_rate": LR, "warmup_steps": warmup,
            "max_tokens": MAX_LENGTH, "weight_decay": .01,
            "training_precision": "bf16" if encoder.bf16 else "fp32",
            "device": torch.cuda.get_device_name() if encoder.device.type == "cuda" else "cpu"}


def file_digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def develop(manifest_sha, run, seed=SEED):
    import torch
    import transformers

    if seed not in V2_WEIGHTS or manifest_sha != V3_MANIFEST:
        raise ValueError("Sai seed hoặc bản chia v3.")
    if run.exists():
        raise ValueError("Chọn thư mục lần chạy mới.")
    parts = load_parts(DEVELOPMENT, manifest_sha)
    result = {"manifest_sha256": manifest_sha, "seed": seed, "cutoff": .5,
              "max_old_drop": MAX_DROP, "python": platform.python_version(),
              "sklearn": sklearn.__version__, "torch": torch.__version__,
              "transformers": transformers.__version__}
    with TemporaryDirectory(dir=run.parent) as staging:
        bundle = Path(staging) / "bundle"
        bundle.mkdir()
        result["linear"] = develop_linear(parts, bundle, seed)
        result["phobert"] = develop_pho(parts, bundle, seed)
        lock = encode(result)
        (bundle / "selection.json").write_bytes(lock)
        bundle.rename(run)
    print("selection_sha256", digest(lock), flush=True)


def compare(rows, v2, selected):
    before, after = metrics(rows, v2), metrics(rows, selected)
    return {"v2": before, "selected": after, "macro_f1_delta": after["macro_f1"] - before["macro_f1"],
            "delta_ci95": bootstrap(rows, v2, selected, repeats=REPEATS)}


def compare_linear(rows, ref, candidate):
    # Hồi quy logistic vẫn tính được trên vector 0. API sẽ từ chối tin đó.
    before, old_ok = linear_batch(ref, rows)
    after, new_ok = linear_batch(candidate, rows) if ref is not candidate else (before, old_ok)
    shared = np.flatnonzero(old_ok & new_ok)
    common = [rows[i] for i in shared]
    if {r["label"] for r in common} != set(LABELS):
        raise ValueError("Phần cùng có đặc trưng thiếu lớp.")
    return {
        **compare(rows, before, after),
        "zero_vectors": {"v2": int((~old_ok).sum()), "selected": int((~new_ok).sum())},
        "common_support": {
            "rows": len(common), "positives": sum(r["label"] == LABELS[1] for r in common),
            **compare(common, [before[i] for i in shared], [after[i] for i in shared]),
        },
    }


def read_selection(path, expected_sha256, seed=SEED):
    payload = path.read_bytes()
    if digest(payload) != expected_sha256:
        raise ValueError("Sai mã băm của lựa chọn đã khóa.")
    lock = json.loads(payload)
    if (lock["seed"], lock["cutoff"], lock["max_old_drop"]) != (seed, .5, MAX_DROP):
        raise ValueError("Sai giao thức v3.")
    # JSON lưu theo alphabet. Phải khôi phục thứ tự ưu tiên khi hòa.
    for family, variants in (("linear", ("v2", "uniform", "balanced")),
                             ("phobert", ("v2", "epoch_1", "epoch_2"))):
        scores = lock[family]["scores"]
        if set(scores) != set(variants):
            raise ValueError("Sai danh sách ứng viên.")
        for score in scores.values():
            mean = (score["old_dev"]["macro_f1"] + score["dev"]["macro_f1"]) / 2
            if mean != score["mean_macro_f1"]:
                raise ValueError("Điểm trung bình validation không khớp.")
        if select({v: scores[v] for v in variants}) != lock[family]["selected"]:
            raise ValueError("Lựa chọn sai quy tắc validation.")
    return lock


def restore_linear(lock):
    ref = reference_linear()
    variant = lock["linear"]["selected"]
    # Tái dựng trên đúng train và đối chiếu từng hệ số, tránh nạp pickle tùy ý.
    candidate = ref
    if variant != "v2":
        train = load_parts(("old_train", "train"), lock["manifest_sha256"])
        candidate = fit_linear(train["old_train"] + train["train"], variant, lock["seed"])
    if fingerprint(candidate) != lock["linear"]["model_digest"]:
        raise ValueError("Sai mô hình tuyến tính đã khóa.")
    return ref, candidate


def audit(lock_sha, run):
    """Mô tả độ phủ từ vựng trên validation mới, không chọn lại ứng viên."""
    lock = read_selection(run / "selection.json", lock_sha)
    models = restore_linear(lock)
    rows = load_parts(("dev",), lock["manifest_sha256"])["dev"]
    texts, labels = [r["text"] for r in rows], [r["label"] for r in rows]
    report = {"selection_sha256": lock_sha, "split": "dev"}
    for key, model in zip(("v2", lock["linear"]["selected"]), models, strict=True):
        vectorizer, classifier = model
        expected = lock["linear"]["scores"][key]["dev"]["matrix"]
        pipeline = SimpleNamespace(vectorizer=vectorizer, classifier=classifier)
        report[key] = profile(pipeline, texts, labels, expected)
        report[key]["intercept"] = float(classifier.intercept_[0])
    (run / "validation_audit.json").write_bytes(encode(report))


def selected_checkpoint(run, selection, original):
    if selection["selected"] == "v2":
        return original
    folder = run / "candidate"
    files = selection["files"]
    if (not {"config.json", "model.safetensors"} <= files.keys()
            or set(files) != {p.name for p in folder.iterdir()}):
        raise ValueError("Danh sách tệp không khớp.")
    verify(folder, files)
    return folder


def confirm(lock_sha, run):
    output = run / "confirmation.json"
    if output.exists():
        raise ValueError("Lần chạy này đã xác nhận.")
    lock = read_selection(run / "selection.json", lock_sha)
    manifest_sha = lock["manifest_sha256"]
    ref, candidate = restore_linear(lock)
    variant = lock["linear"]["selected"]

    encoder = Encoder()
    original = encoder.load(PHO)
    chosen = lock["phobert"]["selected"]
    folder = selected_checkpoint(run, lock["phobert"], PHO)
    adapted = original if folder == PHO else encoder.load(folder)

    rows = load_parts(("confirmation",), manifest_sha)["confirmation"]
    loader = encoder.loader(rows)
    pho_labels = encoder.predict(original, loader)
    result = {
        "selection_sha256": lock_sha, "manifest_sha256": manifest_sha,
        "seed": SEED, "cutoff": lock["cutoff"], "bootstrap_repeats": REPEATS,
        "rows": len(rows), "positives": sum(r["label"] == LABELS[1] for r in rows),
        "linear": {"choice": variant, **compare_linear(rows, ref, candidate)},
        "phobert": {"choice": chosen, **compare(
            rows, pho_labels, pho_labels if adapted is original else encoder.predict(adapted, loader))},
    }
    payload = encode(result)
    with output.open("xb") as stream:
        stream.write(payload)
    print("confirmation_sha256", digest(payload))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("phase", choices=["develop", "audit", "confirm"])
    parser.add_argument("sha256", help="SHA-256 của manifest khi develop, của selection khi confirm")
    parser.add_argument("--seed", type=int, choices=tuple(V2_WEIGHTS), default=SEED)
    parser.add_argument("--run", type=Path)
    args = parser.parse_args()
    if args.phase != "develop" and args.seed != SEED:
        parser.error("Các seed bổ sung chỉ dùng develop và phép đo nhiều seed riêng.")
    suffix = "" if args.seed == SEED else f"-{args.seed}"
    args.run = args.run or ART / f"sms-adapt-v3{suffix}"
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    import torch

    random.seed(args.seed)
    np.random.seed(args.seed)
    torch.manual_seed(args.seed)
    torch.set_num_threads(4)
    if args.phase == "develop":
        develop(args.sha256, args.run.resolve(), args.seed)
    elif args.phase == "audit":
        audit(args.sha256, args.run.resolve())
    else:
        confirm(args.sha256, args.run.resolve())


if __name__ == "__main__":
    main()
