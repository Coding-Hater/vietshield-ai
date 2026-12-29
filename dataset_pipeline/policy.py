"""Đo mốc cảnh báo đã khóa trên test v2, không tìm ngưỡng mới."""
import json

from .experiment_data import read_experiment_release
from .recheck import BASELINE_V2, PHOBERT_V2, ROOT, PhoBERT, load_message_model
from app.registry import RELEASES, risk_settings
from app.message_model import risk_for_score


def measure(scores, labels, thresholds):
    levels = {name: [0, 0] for name in ("low", "medium", "high")}
    for score, label in zip(scores, labels, strict=True):
        if not 0 <= score <= 1 or label not in ("legitimate", "scam"):
            raise ValueError("Điểm hoặc nhãn không hợp lệ")
        levels[risk_for_score(score, *thresholds)][int(label == "scam")] += 1
    return levels


def run():
    manifest, splits = read_experiment_release(ROOT / "data/releases/vs-public-sms-v2")
    report = {"dataset_sha256": manifest["dataset_sha256"], "split": "test",
              "columns": ["legitimate", "scam"]}
    audit = json.loads((ROOT / "docs/RECHECK_V2.json").read_text("utf8"))
    texts = [item["text"] for item in splits["test"]]
    labels = [item["label"] for item in splits["test"]]
    for name in (BASELINE_V2, PHOBERT_V2):
        policy, bounds = risk_settings(name)
        val = audit[name]["validation"]
        if (bounds != (val["low"], val["high"]) or
                report["dataset_sha256"] != RELEASES[name]["dataset_sha256"]):
            raise ValueError("Ngưỡng hoặc dữ liệu khác bản công bố")
        if name == BASELINE_V2:
            model = load_message_model(name)
            if model is None:
                raise RuntimeError("Thiếu baseline v2 đã xác minh")
            scores = model.classifier.predict_proba(model.vectorizer.transform(texts))[:, 1]
        else:
            worker = PhoBERT(name)
            try:
                scores = [worker.run(text) for text in texts]
            finally:
                worker.stop()
        matrix = [[0, 0], [0, 0]]
        for score, label in zip(scores, labels, strict=True):
            matrix[int(label == "scam")][int(score > .5)] += 1
        if matrix != audit[name]["confusion_matrix"]:
            raise ValueError("Không tái lập ma trận đối chứng")
        report[name] = {"policy": policy, "thresholds": bounds, "counts": measure(scores, labels, bounds)}
    return report


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
