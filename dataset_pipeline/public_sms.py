"""Prepare the pinned Vietnamese SMS source without changing its label semantics."""
import argparse
import csv
import hashlib
import io
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import sklearn
from sklearn.feature_extraction.text import CountVectorizer

from .grouping import SEED, SPLIT_METHOD, SPLITS, GroupKeys, connected_groups, split_groups
from .privacy import RESIDUAL, duplicate_key, mask_public_text, significant_text
from .workflow import write_release

SOURCE_URL = "https://huggingface.co/datasets/trannguyenthaituan/vietnamese_sms_dataset"
SOURCE_REVISION = "a90e2bd"
SOURCE_SHA256 = "8a29d50a6335c8938b8beef0a3daf57d276e880244394da453bc656f5a4c7847"
SOURCE_LABELS = {"0": "legitimate", "1": "scam"}
LABEL_SEMANTICS = {"legitimate": "Hợp lệ", "scam": "Rác hoặc lừa đảo (nhãn gộp)"}
SIMILARITY_THRESHOLD = 0.85

# These are audit signals. An occurrence cannot determine the true class.
AD_SIGNAL = re.compile(
    r"\b(?:khuyến mãi|khuyến mại|quảng cáo|ưu đãi|khuyen mai|quang cao|"
    r"uu dai|tặng data|tang data)\b",
    re.IGNORECASE,
)
RISK_SIGNAL = re.compile(
    r"\b(?:otp|mật khẩu|mat khau|chuyển tiền|chuyen tien|chuyển khoản|chuyen khoan|"
    r"tài khoản bị khóa|tai khoan bi khoa|phạt nguội|phat nguoi|"
    r"đóng phí|dong phi|nạp tiền|nap tien)\b",
    re.IGNORECASE,
)


def template_key(text: str) -> str:
    return " ".join(re.findall(r"[^\W\d_]+", text.casefold()))


def similar_pairs(templates: list[str]) -> list[tuple[int, int]]:
    """Sparse Jaccard over distinct character trigrams, with an exact upper triangle."""
    active = [(index, f" {text} ") for index, text in enumerate(templates) if len(text) >= 24]
    if not active:
        return []
    indices, texts = zip(*active, strict=True)
    matrix = CountVectorizer(analyzer="char", ngram_range=(3, 3), binary=True).fit_transform(texts)
    lengths = matrix.getnnz(axis=1)
    pairs = []
    for start in range(0, len(texts), 256):
        intersection = (matrix[start:start + 256] @ matrix.T).tocoo()
        for row, column, common in zip(intersection.row, intersection.col, intersection.data, strict=True):
            left = start + row
            if left >= column:
                continue
            union_size = lengths[left] + lengths[column] - common
            if common / union_size >= SIMILARITY_THRESHOLD:
                pairs.append((indices[left], indices[column]))
    return pairs


def load_source(source: Path) -> list[dict[str, str]]:
    content = source.read_bytes()
    if hashlib.sha256(content).hexdigest() != SOURCE_SHA256:
        raise ValueError("SHA-256 không khớp full_dataset.csv ở phiên bản đã xác minh.")
    reader = csv.DictReader(io.StringIO(content.decode("utf-8-sig"), newline=""), strict=True)
    if reader.fieldnames != ["message_id", "date", "message", "label"]:
        raise ValueError("Header CSV nguồn không khớp.")
    rows = list(reader)
    ids = {row["message_id"] for row in rows}
    if len(ids) != len(rows) or "" in ids:
        raise ValueError("Nguồn có mã dòng bị thiếu hoặc trùng.")
    if any(not row["message"].strip() or row["label"] not in SOURCE_LABELS for row in rows):
        raise ValueError("Nguồn có nội dung trống hoặc nhãn ngoài phạm vi công bố.")
    return sorted(rows, key=lambda row: row["message_id"])


def prepare(source: Path, destination: Path) -> dict:
    # Bảo toàn cách tạo bản v1. Tạo v2 bằng dataset_pipeline.public_sms_v2.
    source_rows = load_source(source)
    source_counts = Counter(SOURCE_LABELS[row["label"]] for row in source_rows)
    masked = [mask_public_text(row["message"], legacy=True) for row in source_rows]
    labels = [SOURCE_LABELS[row["label"]] for row in source_rows]
    keys = [duplicate_key(text) for text in masked]
    templates = [template_key(text) for text in masked]
    keys_and_labels = defaultdict(set)
    raw_keys_and_labels = defaultdict(set)
    raw_keys = [duplicate_key(row["message"]) for row in source_rows]
    for key, raw, label in zip(keys, raw_keys, labels, strict=True):
        keys_and_labels[key].add(label)
        raw_keys_and_labels[raw].add(label)

    near = similar_pairs(templates)
    groups = connected_groups([
        GroupKeys("", template, key, raw)
        for template, key, raw in zip(templates, keys, raw_keys, strict=True)
    ], near)
    reasons = {}
    kept = set()
    released = {}
    for index, text in enumerate(masked):
        if len(significant_text(text).split()) < 2:
            reasons[index] = "insufficient_text"
        elif RESIDUAL.search(text) or mask_public_text(text, legacy=True) != text:
            reasons[index] = "residual_identifier_signal"
        elif len(keys_and_labels[keys[index]]) > 1 or len(raw_keys_and_labels[raw_keys[index]]) > 1:
            reasons[index] = "conflicting_exact_label"
        elif keys[index] in kept:
            reasons[index] = "repeated_exact_text"
        else:
            kept.add(keys[index])
            released[index] = {"text": text, "label": labels[index], "group_id": groups[index]}

    rows = list(released.values())
    splits = split_groups([row["label"] for row in rows], [row["group_id"] for row in rows])
    for row, split in zip(rows, splits, strict=True):
        row["split"] = split
    cross_split_near = sum(
        released[left]["split"] != released[right]["split"]
        for left, right in near if left in released and right in released
    )
    if cross_split_near or len({duplicate_key(row["text"]) for row in rows}) != len(rows):
        raise ValueError("Phát hiện trùng hoặc gần trùng giữa các tập hoặc trong bản phát hành.")

    audit_flags = {
        label: {
            "promotion_signal": sum(bool(AD_SIGNAL.search(text)) for text, value in zip(masked, labels) if value == label),
            "payment_or_credential_signal": sum(
                bool(RISK_SIGNAL.search(text)) for text, value in zip(masked, labels) if value == label
            ),
        }
        for label in LABEL_SEMANTICS
    }
    counts = Counter((row["split"], row["label"]) for row in rows)
    excluded = Counter((reason, labels[index]) for index, reason in reasons.items())
    group_labels = defaultdict(set)
    for row in rows:
        group_labels[row["group_id"]].add(row["label"])
    manifest = {
        "manifest_version": 1,
        "dataset_reference": destination.name,
        "source_url": SOURCE_URL,
        "source_revision": SOURCE_REVISION,
        "source_sha256": SOURCE_SHA256,
        "source_license": "CC BY 4.0",
        "source_attribution": "Tran Nguyen Thai Tuan, Le Hoang Khang, Nguyen Minh Tai, Nguyen Van Thang, Mai Hoang Dinh",
        "label_semantics": LABEL_SEMANTICS,
        "scikit_learn": sklearn.__version__,
        "seed": SEED,
        "split_method": SPLIT_METHOD,
        "colab_allowed": False,
        "colab_gate_reason": "Chưa rà soát thủ công thông tin nhận dạng còn sót trên toàn bộ bản phát hành.",
        "source_label_counts": dict(source_counts),
        "source_keyword_audit": audit_flags,
        "changed_by_redaction": sum(row["message"] != text for row, text in zip(source_rows, masked, strict=True)),
        "raw_conflicting_exact_keys": sum(len(values) > 1 for values in raw_keys_and_labels.values()),
        "masked_conflicting_exact_keys": sum(len(values) > 1 for values in keys_and_labels.values()),
        "mixed_label_groups": sum(len(values) > 1 for values in group_labels.values()),
        "exclusions": {
            reason: {label: excluded[reason, label] for label in LABEL_SEMANTICS}
            for reason in sorted(set(reasons.values()))
        },
        "similarity_threshold": SIMILARITY_THRESHOLD,
        "near_duplicate_links_before_filtering": len(near),
        "cross_split_near_duplicate_pairs": cross_split_near,
        "row_count": len(rows),
        "split_label_counts": {
            split: {label: counts[split, label] for label in LABEL_SEMANTICS} for split in SPLITS
        },
        "split_group_counts": {
            split: len({row["group_id"] for row in rows if row["split"] == split}) for split in SPLITS
        },
    }
    write_release(destination, rows, manifest)
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(prog="python -m dataset_pipeline.public_sms")
    parser.add_argument("source", type=Path, help="CSV nguồn ở phiên bản đã xác minh.")
    parser.add_argument("destination", type=Path, help="Thư mục bản phát hành mới.")
    args = parser.parse_args()
    try:
        summary = prepare(args.source, args.destination)
    except (OSError, ValueError, csv.Error) as error:
        print(f"Lỗi: {error}", file=sys.stderr)
        return 1
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
