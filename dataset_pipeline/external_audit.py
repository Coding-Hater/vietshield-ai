"""Đối chiếu dự đoán theo lô và mô tả khác biệt đầu vào, không điều chỉnh mô hình."""
import json
from statistics import median

from .experiment_data import evaluation, read_experiment_release
from .external_sms import ORIGINAL, PACKS, load_source, read_pack, select_groups
from .recheck import BASELINE_V2, ROOT, load_message_model


def profile(model, texts, labels, expected_matrix):
    features = model.vectorizer.transform(texts)
    if any(features.getnnz(axis=1) == 0):
        raise ValueError("Có tin không có đặc trưng, cần đối chiếu lại mẫu.")
    predictions = model.classifier.predict(features)
    matrix = evaluation(labels, predictions)["confusion_matrix"]
    if matrix != expected_matrix:
        raise ValueError("Dự đoán theo lô khác báo cáo.")
    analyzer = model.vectorizer.build_analyzer()
    coverage = []
    for text in texts:
        grams = set(analyzer(text))
        coverage.append(len(grams.intersection(model.vectorizer.vocabulary_)) / len(grams))
    groups = {}
    for y, category in [("legitimate", "negative"), ("scam", "positive")]:
        indices = [i for i, label in enumerate(labels) if y == label]
        groups[category] = {
            "count": len(indices),
            "median_length": median(len(texts[i]) for i in indices),
            "with_url_mask": sum("[URL]" in texts[i] for i in indices),
            "median_known_ngram_fraction": median(coverage[i] for i in indices),
            "predicted_positive": sum(int(predictions[i] == "scam") for i in indices),
        }
    return {"matrix": matrix, **groups}


def run():
    baseline = load_message_model(BASELINE_V2)
    if baseline is None:
        raise RuntimeError("Cần trọng số baseline v2.")
    audit = json.loads((ROOT / "docs/RECHECK_V2.json").read_text("utf8"))
    external = json.loads((ROOT / "docs/EXTERNAL_SMS.json").read_text("utf8"))
    manifest, splits = read_experiment_release(ROOT / "data/releases/vs-public-sms-v2")
    if manifest["dataset_sha256"] != audit["dataset_sha256"] or (
            external["dataset_sha256"] != manifest["dataset_sha256"]):
        raise ValueError("Sai bản phát hành.")
    rows = splits["test"]
    report = {
        "version": BASELINE_V2,
        "intercept": float(baseline.classifier.intercept_[0]),
        "test": profile(baseline, [r["text"] for r in rows], [r["label"] for r in rows],
                        audit[BASELINE_V2]["confusion_matrix"]),
    }
    originals = [r["message"] for r in load_source(ORIGINAL)]
    for name in PACKS:
        picked, _ = select_groups(originals, read_pack(name))
        report[name] = profile(baseline, [r[2] for r in picked],
                               ["scam" if r[1] else "legitimate" for r in picked],
                               external["sources"][name][BASELINE_V2]["matrix"])
    return report


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, allow_nan=False))
