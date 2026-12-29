"""Đánh giá ngoại tuyến PhishVN v3.1.1. Không mở bất kỳ địa chỉ nào trong bảng."""
import csv
import hashlib
import json
from collections import Counter
from io import BytesIO, TextIOWrapper
from pathlib import Path
from zipfile import ZipFile

from app.api.urls import URLAnalysis, URLInput, inspect_url

ARCHIVE = Path(__file__).resolve().parents[1] / "data/external/PhishVN_v3.1.1_open.zip"
SHA256 = "4c610431fd275d8348695653eeacdece861dc7dc65ab09a2068d519247988968"
LABELS = ("benign", "phishing")


def summarize(counts):
    tn, fn = counts["low"]
    fp, tp = map(sum, zip(counts["medium"], counts["high"]))
    return {
        "risk_counts": counts,
        "matrix": [[tn, fp], [fn, tp]],
        "precision": tp / (tp + fp) if tp + fp else None,
        "recall": tp / (tp + fn) if tp + fn else None,
        "false_positive_rate": fp / (fp + tn) if fp + tn else None,
    }


def evaluate(rows):
    tiers = {tier: {level: [0, 0] for level in ("low", "medium", "high", "rejected")}
             for tier in ("gold", "silver")}
    excluded = Counter()
    total = 0
    for row in rows:
        total += 1
        if row["tier"] == "bronze":
            excluded["bronze"] += 1
            continue
        if row["channel"] != "url":
            excluded["other_channel"] += 1
            continue
        if row["is_llm"] != "0" or row["tier"] not in tiers or row["label"] not in LABELS:
            raise ValueError("Sai lược đồ hoặc nhãn nguồn.")
        # Dùng địa chỉ như đã thu thập, không tự thêm giao thức hay lấy nội dung trang.
        try:
            level = inspect_url(URLInput(url=row["url"]).url).risk
        except ValueError:
            level = "rejected"
        tiers[row["tier"]][level][LABELS.index(row["label"])] += 1

    combined = {
        level: list(map(sum, zip(tiers["gold"][level], tiers["silver"][level])))
        for level in tiers["gold"]
    }
    return {
        "version": URLAnalysis.model_fields["version"].default,
        "rows": total, "excluded": dict(excluded), "columns": LABELS,
        "warning_levels": ["medium", "high"],
        "by_tier": {name: summarize(values) for name, values in tiers.items()},
        "combined": summarize(combined),
    }


def run(path=ARCHIVE):
    payload = path.read_bytes()
    if hashlib.sha256(payload).hexdigest() != SHA256:
        raise ValueError("Sai SHA-256 của PhishVN.")
    with ZipFile(BytesIO(payload)) as archive, archive.open("data/dataset_url.csv") as member:
        with TextIOWrapper(member, encoding="utf-8-sig", newline="") as stream:
            result = evaluate(csv.DictReader(stream, strict=True))
    return {"source": "10.17632/b97hxbxtpd.5", "sha256": SHA256, **result}


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, allow_nan=False))
