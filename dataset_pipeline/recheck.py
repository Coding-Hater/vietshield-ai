"""Đối chiếu hai artifact, chọn ngưỡng trên validation và bootstrap theo nhóm."""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

from .experiment_data import evaluation, metric_summary, read_experiment_release

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from app.message_model import BASELINE_V2, MODEL_VERSION, load_message_model
from app.registry import PHOBERT, PHOBERT_V2, RELEASES, PhoBERT


def choose_thresholds(scores, labels):
    scores = np.asarray(scores)
    positive = np.asarray(labels) == "scam"
    if not positive.any() or not np.isfinite(scores).all():
        raise ValueError("Không đủ dữ liệu validation.")
    low = max(i / 100 for i in range(51) if (scores[positive] >= i / 100).mean() >= .95)
    # Chỉ tinh chỉnh trong khoảng đầu nếu lưới 0,01 làm mất hẳn mức thấp.
    if low == 0:
        low = max(i / 10000 for i in range(100) if (scores[positive] >= i / 10000).mean() >= .95)
    for i in range(50, 101):
        high = i / 100
        selected = scores >= high
        if selected.sum() >= 20 and positive[selected].mean() >= .95:
            break
    else:
        raise ValueError("Không tìm được ngưỡng cao đạt yêu cầu.")
    result = {"low": low, "high": high}
    for name, mask in [("below", scores < low), ("middle", (scores >= low) & ~selected),
                       ("above", selected)]:
        result[name] = [int(mask.sum()), int(positive[mask].sum())]
    return result


def bootstrap(rows, a, b, repeats=10000):
    # Mỗi lần rút cùng các nhóm cho cả hai mô hình. Giữ nguyên mọi SMS trong nhóm.
    groups, index = np.unique([row["group_id"] for row in rows], return_inverse=True)
    truth = np.array([row["label"] == "scam" for row in rows], dtype=int)
    counts = np.zeros((len(groups), 2, 4), dtype=int)
    for model, pred in enumerate((a, b)):
        np.add.at(counts[:, model], (index, 2 * truth + (np.asarray(pred) == "scam")), 1)
    rng = np.random.default_rng(42)
    delta = []
    for start in range(0, repeats, 250):
        sampled = rng.integers(len(groups), size=(min(250, repeats - start), len(groups)))
        tn, fp, fn, tp = counts[sampled].sum(axis=1).transpose(2, 0, 1)
        macro = tn / (2 * tn + fp + fn) + tp / (2 * tp + fp + fn)
        delta.extend(macro[:, 1] - macro[:, 0])
    return np.quantile(delta, [.025, .975]).tolist()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--version", choices=("v1", "v2"), default="v1")
    version = parser.parse_args().version
    names = (MODEL_VERSION, PHOBERT) if version == "v1" else (BASELINE_V2, PHOBERT_V2)
    manifest, split = read_experiment_release(ROOT / f"data/releases/vs-public-sms-{version}")
    if any(RELEASES[key]["dataset_sha256"] != manifest["dataset_sha256"] or
           RELEASES[key]["dataset"] != manifest["dataset_reference"] for key in names):
        raise ValueError("Sai bản dữ liệu.")
    base, pho = load_message_model(names[0]), PhoBERT(names[1])
    if base is None:
        raise RuntimeError("Thiếu baseline đã xác minh.")
    results = {"dataset_sha256": manifest["dataset_sha256"], "seed": 42, "bootstrap_repeats": 10000}
    predictions = []
    try:
        for name in names:
            def scores(rows):
                texts = [row["text"] for row in rows]
                if name == names[1]:
                    return [pho.run(text) for text in texts]
                return base.classifier.predict_proba(base.vectorizer.transform(texts))[:, 1]

            validation = np.asarray(scores(split["validation"]))
            labels = [row["label"] for row in split["validation"]]
            thresholds = choose_thresholds(validation, labels)
            middle = (validation >= thresholds["low"]) & (validation < thresholds["high"])
            negative = middle & (validation <= .5)
            thresholds["middle_predicted_legitimate"] = [
                int(negative.sum()), int((negative & (np.asarray(labels) == "scam")).sum())
            ]
            print(name, thresholds, file=sys.stderr, flush=True)
            pred = ["scam" if score > .5 else "legitimate" for score in scores(split["test"])]
            predictions.append(pred)
            test = evaluation([row["label"] for row in split["test"]], pred)
            previous = ROOT / "artifacts" / name / (name.split("-")[-1] + "_metrics.json")
            original = json.loads(previous.read_text("utf8"))
            if original["dataset_sha256"] != manifest["dataset_sha256"] or (
                test["confusion_matrix"] != original["test"]["confusion_matrix"]
            ):
                raise ValueError("Kết quả không khớp báo cáo.")
            results[name] = {"validation": thresholds, "test": metric_summary(test),
                             "confusion_matrix": test["confusion_matrix"]}
    finally:
        pho.stop()
    results["macro_f1_delta_ci95"] = bootstrap(split["test"], *predictions)
    results["paired_correctness"] = np.bincount([
        2 * (a == row["label"]) + (b == row["label"])
        for row, a, b in zip(split["test"], *predictions, strict=True)
    ], minlength=4).tolist()
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
