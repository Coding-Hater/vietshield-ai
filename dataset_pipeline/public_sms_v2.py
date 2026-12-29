"""Thay đúng bước che dữ liệu trên cùng mẫu và bản chia đã chốt của v1."""
import argparse
import csv
import json
from collections import Counter
from pathlib import Path

from .experiment_data import read_experiment_release
from .privacy import RESIDUAL, duplicate_key, mask_public_text, significant_text
from .public_sms import SOURCE_LABELS, SOURCE_SHA256, load_source, similar_pairs, template_key
from .workflow import write_release

V1_SHA = "385792fe9a344a597e8c19412586d495df99d4c01448b18cd50657f3f47a3f31"


def check_groups(rows):
    keys = [duplicate_key(row["text"]) for row in rows]
    if len(keys) != len(set(keys)):
        raise ValueError("Trùng văn bản sau khi che v2.")
    templates = [template_key(row["text"]) for row in rows]
    groups = {}
    for template, row in zip(templates, rows, strict=True):
        if groups.setdefault(template, row["group_id"]) != row["group_id"]:
            raise ValueError("Mẫu câu trùng ở nhiều nhóm.")
    near = similar_pairs(templates)
    if any(rows[i]["split"] != rows[j]["split"] for i, j in near):
        raise ValueError("Có cặp gần trùng giữa các tập v2.")
    return len(near)


def prepare(source: Path, parent: Path, destination: Path):
    manifest, _ = read_experiment_release(parent, key_for_text=duplicate_key)
    if manifest["dataset_sha256"] != V1_SHA or manifest["source_sha256"] != SOURCE_SHA256:
        raise ValueError("Sai bản cha.")
    if destination.name != "vs-public-sms-v2":
        raise ValueError("Thư mục đầu ra phải mang tên vs-public-sms-v2.")
    # V1 giữ dòng đầu tiên theo message_id cho mỗi khóa che trùng nhau.
    first = {}
    for row in load_source(source):
        old = mask_public_text(row["message"], legacy=True)
        if mask_public_text(old, legacy=True) == old and not RESIDUAL.search(old):
            first.setdefault(duplicate_key(old), (old, row))

    changes = Counter()
    with (parent / "dataset.csv").open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    for item in rows:
        old, original = first[duplicate_key(item["text"])]
        if old != item["text"] or SOURCE_LABELS[original["label"]] != item["label"]:
            raise ValueError("Không xác minh được dòng gốc của v1.")
        new = mask_public_text(original["message"])
        if (mask_public_text(new) != new or RESIDUAL.search(new)
                or len(significant_text(new).split()) < 2):
            raise ValueError("Văn bản v2 chưa đạt điều kiện phát hành.")
        if new != old:
            changes[item["split"]] += 1
        item["text"] = new

    near_count = check_groups(rows)
    summary = {key: manifest[key] for key in (
        "manifest_version", "source_url", "source_revision", "source_sha256", "source_license",
        "source_attribution", "label_semantics", "seed", "split_method", "split_label_counts",
        "split_group_counts", "row_count", "similarity_threshold", "colab_gate_reason",
    )}
    summary.update(
        dataset_reference=destination.name, parent_sha256=V1_SHA, preprocessing="sms-v2",
        colab_allowed=False, cross_split_near_duplicate_pairs=0, near_duplicate_links=near_count,
        changed_vs_v1={key: changes[key] for key in manifest["split_label_counts"]},
    )
    write_release(destination, rows, summary)
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("parent", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    print(json.dumps(prepare(args.source, args.parent, args.destination), indent=2))
