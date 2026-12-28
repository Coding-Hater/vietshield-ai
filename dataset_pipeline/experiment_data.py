"""Fixed-split validation and common metrics for the text experiments."""
import csv
import hashlib
import io
import json
import math
from collections import Counter, defaultdict
from collections.abc import Callable, Iterable
from pathlib import Path

LABELS = ("legitimate", "scam")
SPLITS = ("train", "validation", "test")
OUTPUT_FIELDS = ("text", "label", "group_id", "split")


def read_experiment_release(
    release: Path, *, hosted: bool = False, key_for_text: Callable[[str], str] = str.strip
) -> tuple[dict, dict[str, list[dict[str, str]]]]:
    manifest = json.loads((release / "manifest.json").read_text(encoding="utf-8"))
    if manifest.get("manifest_version") != 1:
        raise ValueError("Phiên bản manifest chưa được hỗ trợ.")
    if hosted and manifest.get("colab_allowed") is not True:
        raise ValueError("Bản dữ liệu này chưa được phép chạy trên Colab.")
    payload = (release / "dataset.csv").read_bytes()
    if hashlib.sha256(payload).hexdigest() != manifest.get("dataset_sha256"):
        raise ValueError("SHA-256 của dataset.csv không khớp manifest.")

    reader = csv.DictReader(io.StringIO(payload.decode("utf-8"), newline=""), strict=True)
    if reader.fieldnames != list(OUTPUT_FIELDS):
        raise ValueError("Header của bản phát hành không khớp.")
    partitions: dict[str, list[dict[str, str]]] = {split: [] for split in SPLITS}
    groups: dict[str, str] = {}
    keys: set[str] = set()
    for row in reader:
        if None in row or any(value is None for value in row.values()):
            raise ValueError("CSV có dòng không đúng số cột.")
        split, group, label = row["split"], row["group_id"], row["label"]
        if split not in SPLITS or label not in LABELS or not group:
            raise ValueError("Bản phát hành có nhóm, tập hoặc nhãn không hợp lệ.")
        if groups.setdefault(group, split) != split:
            raise ValueError("Có nhóm xuất hiện ở nhiều tập.")
        key = key_for_text(row["text"])
        if not key or key in keys:
            raise ValueError("Bản phát hành chứa văn bản trống hoặc trùng.")
        keys.add(key)
        partitions[split].append(row)

    if len(keys) != manifest["row_count"]:
        raise ValueError("Số dòng của CSV không khớp manifest.")
    for split, rows in partitions.items():
        label_counts = Counter(row["label"] for row in rows)
        if set(label_counts) != set(LABELS) or dict(label_counts) != manifest["split_label_counts"][split]:
            raise ValueError(f"Phân bố nhãn của {split} không khớp manifest.")
        if len({row["group_id"] for row in rows}) != manifest["split_group_counts"][split]:
            raise ValueError(f"Số nhóm của {split} không khớp manifest.")
    return manifest, partitions


def evaluation(labels: list[str], predictions: Iterable[str]) -> dict:
    from sklearn.metrics import accuracy_score, classification_report, confusion_matrix

    predictions = list(predictions)
    return {
        "accuracy": accuracy_score(labels, predictions),
        "classification_report": classification_report(
            labels, predictions, labels=LABELS, zero_division=0, output_dict=True,
        ),
        "confusion_matrix_labels": list(LABELS),
        "confusion_matrix": confusion_matrix(labels, predictions, labels=LABELS).tolist(),
    }


def metric_summary(scores: dict) -> dict[str, float]:
    report = scores["classification_report"]
    summary = {
        "accuracy": scores["accuracy"],
        "macro_f1": report["macro avg"]["f1-score"],
        "positive_precision": report["scam"]["precision"],
        "positive_recall": report["scam"]["recall"],
        "positive_f1": report["scam"]["f1-score"],
    }
    if any(not math.isfinite(value) or not 0 <= value <= 1 for value in summary.values()):
        raise ValueError("Báo cáo chứa chỉ số ngoài [0, 1].")
    return summary


def check_baseline(manifest: dict, baseline: dict) -> dict[str, float]:
    for field in ("dataset_reference", "dataset_sha256", "label_semantics", "split_label_counts", "split_method"):
        if baseline.get(field) != manifest.get(field):
            raise ValueError(f"Baseline không cùng bản dữ liệu hoặc bản chia ({field}).")
    test = baseline["test"]
    if test["confusion_matrix_labels"] != list(LABELS):
        raise ValueError("Thứ tự nhãn trong ma trận nhầm lẫn của baseline sai.")
    matrix = test["confusion_matrix"]
    if len(matrix) != len(LABELS) or any(
        len(row) != len(LABELS) or sum(row) != manifest["split_label_counts"]["test"][label]
        for row, label in zip(matrix, LABELS, strict=True)
    ):
        raise ValueError("Số mẫu test của baseline không khớp manifest.")
    return metric_summary(test)


def group_errors(rows: list[dict[str, str]], predictions: Iterable[str]) -> dict:
    counts: dict[str, list[bool]] = defaultdict(list)
    for row, prediction in zip(rows, predictions, strict=True):
        counts[row["group_id"]].append(prediction != row["label"])
    result = {}
    for label, groups in (
        ("single_message", [values for values in counts.values() if len(values) == 1]),
        ("multiple_messages", [values for values in counts.values() if len(values) > 1]),
    ):
        result[label] = {
            "groups": len(groups),
            "groups_with_error": sum(any(errors) for errors in groups),
            "messages": sum(map(len, groups)),
            "errors": sum(sum(errors) for errors in groups),
        }
    return result
