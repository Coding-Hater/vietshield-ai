import csv
import hashlib
import json
import re
from collections import Counter
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory

from .grouping import LABELS, SEED, SPLIT_METHOD, SPLITS, GroupKeys, connected_groups, split_groups
from .privacy import duplicate_key, has_text_signal, redact

SOURCE_FIELDS = ("source_id", "reference", "permission_reference", "research", "colab")
INTAKE_FIELDS = ("message_id", "source_id", "collected_on", "text", "campaign_id", "template_id")
REVIEW_FIELDS = (
    "message_id", "text", "campaign_id", "template_id",
    "privacy_review", "review_note", "intake_fingerprint",
)
LABEL_FIELDS = ("message_id", "label")
DECISION_FIELDS = ("message_id", "label", "reason")
OUTPUT_FIELDS = ("text", "label", "group_id", "split")
ID_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}")
ANNOTATIONS = {*LABELS, "uncertain"}
DECISIONS = {*LABELS, "exclude"}


def load_rows(path: Path, fields: tuple[str, ...]) -> dict[str, dict[str, str]]:
    id_field = fields[0]
    rows: dict[str, dict[str, str]] = {}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        if reader.fieldnames is None or sorted(reader.fieldnames) != sorted(fields):
            raise ValueError(f"{path.name} cần đúng các cột {', '.join(fields)}.")
        for row in reader:
            line = reader.line_num
            if None in row or any(value is None for value in row.values()):
                raise ValueError(f"{path.name}, dòng {line}: số cột không khớp.")
            row = {field: value.strip() for field, value in row.items()}
            identifier = row[id_field]
            if not ID_PATTERN.fullmatch(identifier) or identifier in rows:
                raise ValueError(f"{path.name}, dòng {line}: mã định danh thiếu, sai hoặc trùng.")
            rows[identifier] = row
    return rows


def write_rows(path: Path, fields: tuple[str, ...], rows) -> None:
    with path.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def validate_group_ids(row: dict[str, str]) -> None:
    for field in ("campaign_id", "template_id"):
        if row[field] and not ID_PATTERN.fullmatch(row[field]):
            raise ValueError(f"Mã {field} sai định dạng.")


def load_intake(workspace: Path) -> tuple[dict, dict]:
    sources = load_rows(workspace / "source_register.csv", SOURCE_FIELDS)
    intake = load_rows(workspace / "intake.csv", INTAKE_FIELDS)
    if not intake:
        raise ValueError("intake.csv chưa có dữ liệu tin nhắn thật.")
    if not sources:
        raise ValueError("source_register.csv chưa ghi nhận nguồn.")
    for source in sources.values():
        if not source["reference"] or not source["permission_reference"]:
            raise ValueError("Mỗi nguồn cần hồ sơ nguồn và quyền sử dụng.")
        if any(source[field] not in {"yes", "no"} for field in ("research", "colab")):
            raise ValueError("Cột research và colab phải nhận yes hoặc no.")
    for record in intake.values():
        source = sources.get(record["source_id"])
        if source is None or source["research"] != "yes":
            raise ValueError("Có tin nhắn chưa có nguồn được phép dùng cho nghiên cứu.")
        try:
            collected_on = date.fromisoformat(record["collected_on"])
        except ValueError:
            raise ValueError("collected_on phải theo YYYY-MM-DD.") from None
        if collected_on.isoformat() != record["collected_on"]:
            raise ValueError("collected_on phải theo YYYY-MM-DD.")
        if not record["text"]:
            raise ValueError("Có tin nhắn gốc rỗng.")
        validate_group_ids(record)
    return intake, sources


def sanitize(workspace: Path) -> int:
    intake, sources = load_intake(workspace)
    fingerprint = intake_fingerprint(intake, sources)
    rows = (
        {
            "message_id": row["message_id"],
            "text": redact(row["text"]),
            "campaign_id": row["campaign_id"],
            "template_id": row["template_id"],
            "privacy_review": "",
            "review_note": "",
            "intake_fingerprint": fingerprint,
        }
        for row in intake.values()
    )
    write_rows(workspace / "review_queue.csv", REVIEW_FIELDS, rows)
    return len(intake)


def intake_fingerprint(intake: dict, sources: dict) -> str:
    snapshot = json.dumps([intake, sources], ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(snapshot.encode("utf-8")).hexdigest()


def load_review(workspace: Path, intake: dict, sources: dict) -> dict:
    reviewed = load_rows(workspace / "reviewed.csv", REVIEW_FIELDS)
    if reviewed.keys() != intake.keys():
        raise ValueError("reviewed.csv phải có đúng danh sách message_id trong intake.csv.")
    fingerprint = intake_fingerprint(intake, sources)
    for key, record in reviewed.items():
        if record["intake_fingerprint"] != fingerprint:
            raise ValueError("Đầu vào đã đổi kể từ lúc tạo danh sách rà soát. Cần tạo lại và rà soát.")
        validate_group_ids(record)
        for field in ("campaign_id", "template_id"):
            original_id = intake[key][field].casefold()
            if original_id and record[field].casefold() != original_id:
                raise ValueError(f"Không được xóa hoặc thay mã {field} đã khai trong intake.csv.")
        if record["privacy_review"] == "exclude":
            if not record["review_note"]:
                raise ValueError("Cần ghi lý do cho mẫu bị loại ở bước riêng tư.")
        elif record["privacy_review"] == "approved":
            if not has_text_signal(record["text"]) or redact(record["text"]) != record["text"]:
                raise ValueError("Văn bản đã duyệt còn dấu hiệu định danh hoặc thiếu nội dung phân tích.")
        else:
            raise ValueError("Mỗi mẫu cần được đánh dấu approved hoặc exclude sau khi kiểm tra riêng tư.")
    return reviewed


def resolve_labels(workspace: Path, approved: set[str]) -> tuple[dict[str, str], dict]:
    annotations = [
        load_rows(workspace / name, LABEL_FIELDS)
        for name in ("labels_a.csv", "labels_b.csv")
    ]
    if any(rows.keys() != approved for rows in annotations):
        raise ValueError("Hai tệp gán nhãn phải bao phủ đúng các mẫu đã duyệt riêng tư.")
    if any(row["label"] not in ANNOTATIONS for rows in annotations for row in rows.values()):
        raise ValueError("Nhãn độc lập phải là legitimate, scam hoặc uncertain.")
    first, second = annotations
    pending = {
        key for key in approved
        if first[key]["label"] != second[key]["label"] or first[key]["label"] == "uncertain"
    }
    decision_path = workspace / "adjudication.csv"
    decisions = load_rows(decision_path, DECISION_FIELDS) if decision_path.exists() else {}
    if decisions.keys() != pending:
        raise ValueError("adjudication.csv phải bao phủ đúng mẫu bất đồng hoặc uncertain.")
    if any(row["label"] not in DECISIONS or not row["reason"] for row in decisions.values()):
        raise ValueError("Quyết định cần lý do và nhãn legitimate, scam hoặc exclude.")
    resolved = {
        key: decisions[key]["label"] if key in pending else first[key]["label"]
        for key in sorted(approved)
    }
    agreements = sum(first[key]["label"] == second[key]["label"] for key in approved)
    return resolved, {
        "independent_pairs": len(approved),
        "exact_agreements_before_adjudication": agreements,
        "adjudicated": len(pending),
        "excluded_after_adjudication": sum(label == "exclude" for label in resolved.values()),
    }


def freeze_dataset(workspace: Path, release_root: Path, reference: str) -> Path:
    import sklearn

    if not ID_PATTERN.fullmatch(reference):
        raise ValueError("Mã phiên bản dữ liệu sai định dạng.")
    destination = release_root / reference
    if destination.exists():
        raise ValueError("Phiên bản dữ liệu đã tồn tại. Chọn mã phiên bản mới.")

    intake, sources = load_intake(workspace)
    reviewed = load_review(workspace, intake, sources)
    approved = {key for key, row in reviewed.items() if row["privacy_review"] == "approved"}
    if not approved:
        raise ValueError("Chưa có tin nhắn đủ điều kiện sau rà soát riêng tư.")
    labels, agreement = resolve_labels(workspace, approved)

    keys = sorted(intake)
    memberships = connected_groups([
        GroupKeys(
            campaign=reviewed[key]["campaign_id"].casefold(),
            template=reviewed[key]["template_id"].casefold(),
            duplicate=duplicate_key(reviewed[key]["text"]) if key in approved else "",
            raw_duplicate=duplicate_key(intake[key]["text"]),
        )
        for key in keys
    ])
    kept: dict[str, dict[str, str]] = {}
    used_sources: set[str] = set()
    duplicates = 0
    for key, group_id in zip(keys, memberships, strict=True):
        if key not in approved or labels[key] == "exclude":
            continue
        text = reviewed[key]["text"]
        label = labels[key]
        used_sources.add(intake[key]["source_id"])
        canonical = duplicate_key(text)
        if canonical in kept:
            if kept[canonical]["label"] != label:
                raise ValueError("Có văn bản trùng sau ẩn danh nhưng khác nhãn. Rà soát trước khi chốt.")
            duplicates += 1
            continue
        kept[canonical] = {"text": text, "label": label, "group_id": group_id}

    rows = list(kept.values())
    splits = split_groups([row["label"] for row in rows], [row["group_id"] for row in rows])
    for row, split in zip(rows, splits, strict=True):
        row["split"] = split

    counts = Counter((row["split"], row["label"]) for row in rows)
    groups = {split: {row["group_id"] for row in rows if row["split"] == split} for split in SPLITS}
    summary = {
        "manifest_version": 1,
        "dataset_reference": reference,
        "split_method": SPLIT_METHOD,
        "seed": SEED,
        "scikit_learn": sklearn.__version__,
        "colab_allowed": all(sources[key]["colab"] == "yes" for key in used_sources),
        "source_count": len(used_sources),
        "intake_count": len(intake),
        "privacy_excluded": len(intake) - len(approved),
        "annotations": agreement,
        "duplicates_removed": duplicates,
        "row_count": len(rows),
        "split_label_counts": {split: {label: counts[split, label] for label in LABELS} for split in SPLITS},
        "split_group_counts": {split: len(groups[split]) for split in SPLITS},
    }
    return write_release(destination, rows, summary)


def write_release(destination: Path, rows: list[dict[str, str]], summary: dict) -> Path:
    if destination.exists():
        raise ValueError("Phiên bản dữ liệu đã tồn tại. Chọn mã phiên bản mới.")
    release_root = destination.parent
    release_root.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=release_root) as staging:
        bundle = Path(staging) / "bundle"
        bundle.mkdir()
        dataset = bundle / "dataset.csv"
        write_rows(dataset, OUTPUT_FIELDS, rows)
        summary["dataset_sha256"] = hashlib.sha256(dataset.read_bytes()).hexdigest()
        (bundle / "manifest.json").write_text(
            json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        bundle.rename(destination)
    return destination
