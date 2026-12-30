"""Kiểm tra chuyển nguồn trên đợt SMS thứ hai, không tra cứu liên kết hay chọn lại mô hình."""
import argparse
import os
from collections import Counter, defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit

from . import multiseed as ms
from . import reported_sms as sms
from .adapt_data import digest, encode
from .experiment_data import LABELS
from .multiseed import DOCS, public_json
from .privacy import mask_public_text

CATALOG = DOCS / "SMS_EXTENSION_SOURCES.json"
SPLIT = DOCS / "SMS_EXTENSION_SPLIT.json"
LOCK = DOCS / "SMS_EXTENSION_LOCK.json"
PROTOCOL = DOCS / "SMS_EXTENSION_PROTOCOL.md"
RELEASE = sms.RELEASE.with_name("reported-sms-v2")
TRANSCRIPTS = sms.TRANSCRIPTS.parent.with_name(RELEASE.name) / "transcripts.json"
OUTPUT = ms.OUTPUT.with_name(RELEASE.name + ".json")
PILOT_LOCK = "134915d007173b31689a43dfb802ebb9c0cc7a43baa8a0f251ea4004d3700f4e"
PILOT_RESULT = "40c0ed40aa3373bfeaf2f0b790b3e58fd6f31412f5f420f50a1ac7405c4d7798"
SECTORS = {"finance", "public", "commerce", "telecom", "social"}
REVIEW = DOCS / "SMS_EXTENSION_REVIEW.json"


def paths(reviewed):
    if reviewed:
        return (RELEASE.with_name(RELEASE.name + "-r1"), DOCS / "SMS_EXTENSION_R1_SPLIT.json",
                DOCS / "SMS_EXTENSION_R1_LOCK.json", OUTPUT.with_name(OUTPUT.stem + "-r1.json"))
    return RELEASE, SPLIT, LOCK, OUTPUT


def load_catalog(reviewed):
    catalog = public_json(CATALOG)
    if reviewed:
        review = public_json(REVIEW)
        initial = public_json(DOCS / "SMS_EXTENSION_RESULTS.json")
        if (digest(encode(initial)) != review["initial_result_sha256"]
                or digest(encode(catalog)) != public_json(SPLIT)["catalog_sha256"]):
            raise ValueError("Đợt gốc không khớp bản hiệu đính.")
        changes = review["changes"]
        if not set(changes) <= {r["id"] for r in catalog}:
            raise ValueError("Mã hiệu đính không tồn tại.")
        for row in catalog:
            patch = changes.get(row["id"], {})
            if not set(patch) <= {"topic", "group", "evidence"}:
                raise ValueError("Chỉ hiệu đính nhóm và diễn giải.")
            row.update(patch)
    return catalog


def article(url):
    parsed = urlsplit(url)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username is not None:
        raise ValueError("Cần nguồn bài công khai.")
    # Không tra DNS. Bỏ neo trang, tham số theo dõi và tiền tố di động.
    return parsed.hostname.removeprefix("www.").removeprefix("amp."), parsed.path.rstrip("/")


def validate_catalog(catalog, old):
    blocked = {article(row["source"]) for row in old}
    seen = {row["id"] for row in old}
    campaigns = {}
    for row in catalog:
        source = article(row["source"])
        if source in blocked or row["id"] in seen:
            raise ValueError("Trùng nguồn cũ hoặc mã tin.")
        seen.add(row["id"])
        year = row["year"]
        if (row["label"] not in LABELS or row["grade"] not in ("A", "B")
                or row["sector"] not in SECTORS or row["channel"] not in ("sms", "mobile")
                or not all(row[key].strip() for key in ("id", "topic", "evidence", "group"))
                or (year is not None and (type(year) is not int or not 1990 <= year <= 2026))):
            raise ValueError("Thiếu căn cứ hoặc sai thuộc tính nhãn.")
        if campaigns.setdefault(source, row["group"]) != row["group"]:
            raise ValueError("Không tách nhóm từ cùng bài.")


def coverage(selected):
    counts = {}
    for field in ("sector", "grade", "channel", "year"):
        table = defaultdict(Counter)
        for row in selected:
            key = str(row[field] or "unknown")
            table[key][row["label"]] += 1
        counts[field] = dict(table)
    return counts


def prepare(reviewed=False):
    release, split_path, lock_path, _ = paths(reviewed)
    if release.exists():
        raise ValueError("Đã có bản phát hành. Không ghi đè.")
    selections = ms.check_selections()
    ms.verify_lock(PILOT_LOCK, selections)
    old_split = public_json(DOCS / "REPORTED_SMS_SPLIT.json")
    old = public_json(sms.CATALOG)
    old_text = public_json(sms.TRANSCRIPTS)
    if (digest(encode(old_text)) != old_split["transcripts_sha256"]
            or set(old_text) != {r["id"] for r in old}):
        raise ValueError("Sai bản chép đợt đầu.")
    catalog = load_catalog(reviewed)
    validate_catalog(catalog, old)
    transcripts = public_json(TRANSCRIPTS)
    prior, counts = sms.reference_messages()
    if counts != old_split["prior_rows"]:
        raise ValueError("Thiếu nguồn tham chiếu.")
    prior.extend(mask_public_text(t) for t in old_text.values())
    rows, decisions = sms.screen(catalog, transcripts, prior, extension=True)
    selected = [r for r in catalog if decisions[r["id"]] == "selected"]
    labels = Counter(r["label"] for r in rows)
    if set(labels) != set(LABELS):
        raise ValueError("Thiếu lớp để so sánh Macro-F1.")
    report = {
        "version": release.name, "catalog_sha256": digest(encode(catalog)),
        "transcripts_sha256": digest(encode(transcripts)), "rows_sha256": digest(encode(rows)),
        "prior_rows": {**counts, sms.RELEASE.name: len(old_text)},
        "prior_sha256": {**old_split["prior_sha256"], sms.RELEASE.name: old_split["transcripts_sha256"]},
        "counts": Counter(decisions.values()), "decisions": decisions,
        "labels": labels, "groups": len(rows), "coverage": coverage(selected),
    }
    payload = encode(report)
    lock = build_lock(report, reviewed)
    for path, expected in ((split_path, report), (lock_path, lock)):
        if path.exists() and public_json(path) != expected:
            raise ValueError("Bản dựng khác khóa đã công bố.")
    with TemporaryDirectory(dir=release.parent) as tmp:
        folder = Path(tmp) / "release"
        folder.mkdir()
        (folder / "rows.json").write_bytes(encode(rows))
        (folder / "manifest.json").write_bytes(payload)
        folder.rename(release)
    for path, data in ((split_path, payload), (lock_path, encode(lock))):
        if not path.exists():
            with path.open("xb") as stream:
                stream.write(data)
    print("lock_sha256", digest(encode(lock)), report["counts"], labels)


def build_lock(report, reviewed=False):
    if report["catalog_sha256"] != digest(encode(load_catalog(reviewed))):
        raise ValueError("Danh mục đã thay đổi.")
    if reviewed and report["transcripts_sha256"] != public_json(SPLIT)["transcripts_sha256"]:
        raise ValueError("Không được sửa bản chép khi hiệu đính nhóm.")
    return {
        **({"review_sha256": digest(encode(public_json(REVIEW)))} if reviewed else {}),
        "protocol_sha256": digest(PROTOCOL.read_text("utf8").encode()),
        "evaluation_manifest_sha256": digest(encode(report)),
        "pilot_lock_sha256": PILOT_LOCK, "pilot_result_sha256": PILOT_RESULT,
        "slices": {"grade": "A", "channel": "sms"},
    }


def verify_lock(expected, reviewed=False):
    _, split_path, lock_path, _ = paths(reviewed)
    lock = build_lock(public_json(split_path), reviewed)
    pilot = public_json(DOCS / "MULTISEED_RESULTS.json")
    if (digest(encode(lock)) != expected or lock != public_json(lock_path)
            or digest(encode(pilot)) != PILOT_RESULT or pilot["lock_sha256"] != PILOT_LOCK):
        raise ValueError("Sai khóa hoặc kết quả đợt đầu.")
    return lock, pilot


def combined_score(first, second):
    """Gộp số đếm TN, FP, FN, TP của cùng một cặp phiên bản và seed."""
    matrix = [[a + b for a, b in zip(x, y, strict=True)] for x, y in zip(first, second, strict=True)]
    (tn, fp), (fn, tp) = matrix
    if min(tn + fp, fn + tp) <= 0:
        raise ValueError("Cần hai lớp.")
    positive_f1 = 2 * tp / (2 * tp + fp + fn)
    return {
        "matrix": matrix, "accuracy": (tn + tp) / (tn + fp + fn + tp),
        "positive_recall": tp / (tp + fn), "positive_precision": tp / (tp + fp) if tp + fp else 0,
        "positive_f1": positive_f1, "macro_f1": positive_f1 / 2 + tn / (2 * tn + fp + fn),
    }


def combine(earlier, new):
    pairs = {
        str(seed): {
            v: combined_score(earlier[str(seed)][v]["matrix"], new[str(seed)][v]["matrix"])
            for v in ("v2", "v3")
        } for seed in ms.SEEDS
    }
    return {"pairs": pairs, "summary": ms.summarize(pairs)}


def slice_counts(rows, predictions, ids):
    indices = [i for i, row in enumerate(rows) if row["id"] in ids]
    subset = [rows[i] for i in indices]
    if not subset or len(subset) != len(ids):
        raise ValueError("Sai nhóm con.")
    return {
        str(seed): {
            v: ms.adapt.metrics(subset, [labels[i] for i in indices])["matrix"]
            for v, labels in zip(("v2", "v3"), predictions[seed], strict=True)
        } for seed in ms.SEEDS
    }


def evaluate(expected, reviewed=False):
    release, _, _, output = paths(reviewed)
    if output.exists():
        raise ValueError("Đã có báo cáo, không chấm lại.")
    lock, pilot = verify_lock(expected, reviewed)
    selections = ms.check_selections()
    ms.verify_lock(PILOT_LOCK, selections)
    rows, linear, pho, zeros = ms.predict_pairs(selections, lock["evaluation_manifest_sha256"], release)
    catalog = load_catalog(reviewed)
    ids = {r["id"] for r in rows}
    slices = {key: {r["id"] for r in catalog if r[key] == val and r["id"] in ids}
              for key, val in lock["slices"].items()}
    new = {"groups": len(rows), "positive": sum(r["label"] == LABELS[1] for r in rows)}
    pooled = {key: pilot[key] + new[key] for key in ("groups", "positive")}
    for family, predictions in (("linear", linear), ("phobert", pho)):
        new[family] = ms.compare(rows, predictions)
        new[family]["slices"] = {k: slice_counts(rows, predictions, sub) for k, sub in slices.items()}
        pooled[family] = combine(pilot[family]["pairs"], new[family]["pairs"])
    new["linear"]["zero_vectors"] = zeros
    payload = encode({"lock_sha256": expected, "new": new, "combined": pooled})
    with output.open("xb") as stream:
        stream.write(payload)
    print("result_sha256", digest(payload))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("phase", choices=("prepare", "evaluate"))
    parser.add_argument("sha256", nargs="?")
    parser.add_argument("--reviewed", action="store_true", help="Áp dụng bản hiệu đính nhóm R1")
    args = parser.parse_args()
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    if args.phase == "prepare":
        prepare(args.reviewed)
    elif args.sha256:
        evaluate(args.sha256, args.reviewed)
    else:
        parser.error("Cần mã băm của khóa.")


if __name__ == "__main__":
    main()
