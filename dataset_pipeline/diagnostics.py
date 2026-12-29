"""Chẩn đoán cố định sau huấn luyện. Chỉ xuất thống kê và mã lỗi ẩn danh."""
import json
import os
import re
import unicodedata
from collections import defaultdict
from pathlib import Path
from statistics import mean

from .experiment_data import read_experiment_release, evaluation, metric_summary
from .public_sms import AD_SIGNAL, RISK_SIGNAL
from .privacy import mask_public_text

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / "artifacts"
DATA = "vs-public-sms-v2"
WORDS = re.compile(r"\[[A-Z_]+\]|[^\W\d_]+")
TEEN = {"không": "ko", "được": "dc", "bạn": "bn", "anh": "a", "em": "e",
        "với": "vs", "biết": "bít", "gì": "j", "mình": "mk", "rồi": "r"}


def transform(text, mode):
    def replace(match):
        token = match[0]
        if token.startswith("["):
            return token
        if mode == "teencode":
            return TEEN.get(token.casefold(), token)
        if mode == "insert":
            return token[:2] + "*" + token[2:] if len(token) >= 5 else token
        if mode == "plain":
            value = token.replace("đ", "d").replace("Đ", "D")
            return "".join(c for c in unicodedata.normalize("NFD", value)
                           if unicodedata.category(c) != "Mn")
        raise ValueError(mode)
    return mask_public_text(WORDS.sub(replace, text))


def reliability(scores, labels):
    if len(scores) != len(labels) or not len(labels):
        raise ValueError("Thiếu cặp điểm và nhãn.")
    bins = [[] for _ in range(10)]
    for p, y in zip(scores, labels, strict=True):
        if not 0 <= p <= 1:
            raise ValueError("Điểm không hợp lệ.")
        bins[min(9, int(p * 10))].append((p, y))
    points = []
    for index, values in enumerate(bins):
        if values:
            p, y = zip(*values)
            points.append(dict(bin=index, n=len(p), score=mean(p), rate=mean(y)))
    ece = sum(x["n"] * abs(x["score"] - x["rate"]) for x in points) / len(scores)
    return dict(bins=points, ece=ece, brier=mean((p-y)**2 for p, y in zip(scores, labels)))


def signal(text):
    if AD_SIGNAL.search(text):
        return "promotion"
    if RISK_SIGNAL.search(text):
        return "sensitive"
    if "[URL]" in text:
        return "link"
    if len(text.split()) <= 6:
        return "short"
    if "[" in text:
        return "masked"
    return "other"


def analyse(rows, predict, expected):
    texts = [row["text"] for row in rows]
    truth = [row["label"] for row in rows]
    scores = predict(texts)
    actual = [int(y == "scam") for y in truth]
    calibration = reliability(scores, actual)
    errors = defaultdict(list)
    predictions = ["scam" if p > .5 else "legitimate" for p in scores]
    if evaluation(truth, predictions)["confusion_matrix"] != expected:
        raise ValueError("Không tái lập ma trận gốc.")
    for text, a, b in zip(texts, truth, predictions, strict=True):
        if a != b:
            errors[signal(text)].append("FP" if b == "scam" else "FN")
    stress = {}
    for mode in ("plain", "teencode", "insert"):
        items = [(i, v) for i, t in enumerate(texts) if (v := transform(t, mode)) != t]
        indices, values = zip(*items)
        before = [predictions[i] for i in indices]
        after = ["scam" if p > .5 else "legitimate" for p in predict(values)]
        labels = [truth[i] for i in indices]
        stress[mode] = dict(n=len(items), flips=sum(a != b for a, b in zip(before, after)),
                            original=metric_summary(evaluation(labels, before)),
                            synthetic=metric_summary(evaluation(labels, after)))
    return dict(calibration=calibration, errors=errors, stress=stress)


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    device = parser.parse_args().device
    os.environ["HF_HUB_OFFLINE"] = "1"
    import torch
    from .recheck import RELEASES, BASELINE_V2, PHOBERT_V2, load_message_model
    from app.phobert_worker import verify
    from .phobert import make_segmenter, segment_message
    from transformers import AutoModelForSequenceClassification, AutoTokenizer

    manifest, splits = read_experiment_release(ROOT / "data/releases" / DATA)
    rows = splits["test"]
    result = {"dataset_sha256": manifest["dataset_sha256"], "seed": 42, "phobert_device": device}
    for key in (BASELINE_V2, PHOBERT_V2):
        if result["dataset_sha256"] != RELEASES[key]["dataset_sha256"]:
            raise ValueError("Sai dữ liệu")
        verify(ART, RELEASES[key]["files"])
    reference = json.loads((ROOT / "docs/RECHECK_V2.json").read_text("utf8"))
    base = load_message_model(BASELINE_V2)

    def baseline(texts):
        return base.classifier.predict_proba(base.vectorizer.transform(texts))[:, 1].tolist()

    result["baseline"] = analyse(rows, baseline, reference[BASELINE_V2]["confusion_matrix"])
    checkpoint = ART / PHOBERT_V2 / "checkpoint"
    torch.set_num_threads(3)
    tokenizer = AutoTokenizer.from_pretrained(checkpoint, use_fast=False, local_files_only=True)
    model = AutoModelForSequenceClassification.from_pretrained(
        checkpoint, local_files_only=True, use_safetensors=True).to(device).eval()
    segmenter = make_segmenter(ART / "vncorenlp")

    @torch.inference_mode()
    def pho(texts):
        scores = []
        for start in range(0, len(texts), 16):
            batch = [segment_message(segmenter, s) for s in texts[start:start+16]]
            inputs = tokenizer(batch, padding=True, truncation=True, max_length=128, return_tensors="pt")
            scores.extend(model(**inputs.to(device)).logits.softmax(-1)[:, 1].tolist())
        print("Đã đo", len(scores), flush=True)
        return scores

    result["phobert"] = analyse(rows, pho, reference[PHOBERT_V2]["confusion_matrix"])
    path = "diagnostics-v2.json" if device == "cpu" else "diagnostics-v2-cuda.json"
    (ART / path).write_text(json.dumps(result, indent=2, allow_nan=False), "utf8")


if __name__ == "__main__":
    main()
