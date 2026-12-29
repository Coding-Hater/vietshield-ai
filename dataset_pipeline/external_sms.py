"""Đo chuyển nguồn với hai mô hình v2 đóng băng. Chỉ ghi số liệu tổng hợp."""
import csv
import hashlib
import io
import json
import sys
from collections import Counter, defaultdict
from zipfile import ZipFile

from .experiment_data import evaluation, metric_summary
from .grouping import GroupKeys, connected_groups
from .privacy import duplicate_key, mask_public_text
from .public_sms import SOURCE_SHA256, load_source, similar_pairs, template_key
from .recheck import BASELINE_V2, PHOBERT_V2, ROOT, PhoBERT, load_message_model
from app.message_model import UnusableMessage, checked_text, risk_for_score
from app.registry import RELEASES, risk_settings

EXTERNAL = ROOT / "data/external"
ORIGINAL = EXTERNAL / "vietnamese-sms-a90e2bd/full_dataset.csv"
PACKS = {
    "thormia": ("vi-fraud-bench-vi", "ext_thormia.jsonl",
                "2404a1e1bbecfb3537ae3adb2e9acfa86c96c69eeebd02d0b7468efc7f7ea282"),
    "spam": ("vietnamese-sms-spam-detection-dataset", "vi_dataset.csv",
             "e2f672e32d0791bb4062f4cb761713ab4eb79f01a87ea1b20d659a8b4bebaa45"),
}
LIMIT = 500
SEED = 42


def read_pack(name):
    folder, member, expected = PACKS[name]
    with ZipFile(EXTERNAL / folder / "source.zip") as archive:
        with archive.open(member) as stream:
            payload = stream.read(500_000)
    if hashlib.sha256(payload).hexdigest() != expected:
        raise ValueError("Sai mã băm của tệp đánh giá.")
    if name == "thormia":
        for line in payload.splitlines():
            row = json.loads(line)
            if row["source"] != "thormia_scam_sms" or row["y"] not in (0, 1):
                raise ValueError("Sai nguồn hoặc nhãn.")
            yield row["text"], row["y"], str(row["group"])
    else:
        for row in csv.DictReader(io.StringIO(payload.decode("utf-8-sig"), newline="")):
            # Nhãn 1 chỉ được mô tả là giống spam. Không suy diễn thành nhãn đã xác minh.
            yield row["texts_vi"], {"ham": 0, "spam": 1, "1": None}[row["labels"]], ""


def order(text):
    return hashlib.sha256(f"{SEED}|{text}".encode()).digest()


def select_groups(originals, candidates, limit=LIMIT):
    """Loại cả thành phần liên thông giao nguồn cũ trước khi lấy đại diện."""
    excluded = Counter()
    references = [mask_public_text(text) for text in originals]
    keys = [GroupKeys("", template_key(t), duplicate_key(t)) for t in references]
    valid = []
    for text, label, lineage in candidates:
        if label is None:
            excluded["uncertain"] += 1
            continue
        if not text.strip() or len(text) > 2000:
            excluded["empty_or_too_long"] += 1
            continue
        try:
            masked = checked_text(text)
        except UnusableMessage:
            excluded["preprocessing_rejected"] += 1
            continue
        keys.append(GroupKeys(lineage, template_key(masked), duplicate_key(masked)))
        valid.append((text, label, masked))

    links = similar_pairs([k.template for k in keys])
    groups = connected_groups(keys, links)
    known = set(groups[:len(references)])
    pools = defaultdict(list)
    for group, row in zip(groups[len(references):], valid, strict=True):
        if group in known:
            excluded["linked_to_original"] += 1
        else:
            pools[group].append(row)

    picked = []
    for pool in pools.values():
        if len({row[1] for row in pool}) > 1:
            excluded["label_conflict"] += len(pool)
            continue
        excluded["same_group"] += len(pool) - 1
        picked.append(min(pool, key=lambda row: order(row[2])))
    picked.sort(key=lambda row: order(row[2]))
    excluded["above_cap"] = max(0, len(picked) - limit)
    return picked[:limit], dict(excluded)


def summarize(truth, labels, scores, version):
    if set(truth) != {"legitimate", "scam"}:
        raise ValueError("Cần đủ hai nhãn để đánh giá.")
    report = evaluation(truth, labels)
    policy, thresholds = risk_settings(version)
    counts = {level: [0, 0] for level in ("low", "medium", "high")}
    for y, score in zip(truth, scores, strict=True):
        counts[risk_for_score(score, *thresholds)][int(y == "scam")] += 1
    return {"matrix": report["confusion_matrix"], **metric_summary(report),
            "policy": policy, "thresholds": thresholds, "risk_counts": counts}


def run():
    originals = [r["message"] for r in load_source(ORIGINAL)]
    baseline = load_message_model(BASELINE_V2)
    if baseline is None:
        raise RuntimeError("Cần baseline v2 đã xác minh.")
    worker = PhoBERT(PHOBERT_V2)
    reference = json.loads((ROOT / "docs/RECHECK_V2.json").read_text("utf8"))
    for name in (BASELINE_V2, PHOBERT_V2):
        val = reference[name]["validation"]
        if (risk_settings(name)[1] != (val["low"], val["high"])
                or RELEASES[name]["seed"] != SEED
                or RELEASES[name]["dataset_sha256"] != reference["dataset_sha256"]):
            raise ValueError("Sai cấu hình tham chiếu v2.")
    result = {"source_sha256": SOURCE_SHA256, "dataset_sha256": reference["dataset_sha256"],
              "seed": SEED, "max_groups_per_source": LIMIT,
              "matrix_order": ["negative", "positive"], "sources": {}}
    try:
        for name, (_, member, digest) in PACKS.items():
            rows = list(read_pack(name))
            picked, excluded = select_groups(originals, rows)
            truth, base_predictions, pho_predictions = [], [], []
            print(name, "selected", len(picked), file=sys.stderr, flush=True)
            for text, y, _ in picked:
                try:
                    prediction = baseline.predict(text)
                except UnusableMessage:
                    excluded["baseline_no_features"] = excluded.get("baseline_no_features", 0) + 1
                    continue
                base_predictions.append(prediction)
                pho_predictions.append(worker.predict(text))
                truth.append("scam" if y else "legitimate")
            sample = {"file": member, "sha256": digest, "rows": len(rows),
                      "excluded": excluded, "evaluated": len(truth), "positives": truth.count("scam")}
            for version, predictions in ((BASELINE_V2, base_predictions), (PHOBERT_V2, pho_predictions)):
                sample[version] = summarize(truth, [p[0] for p in predictions],
                                            [p[1] for p in predictions], version)
            result["sources"][name] = sample
            print(name, "done", len(truth), file=sys.stderr, flush=True)
    finally:
        worker.stop()
    return result


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, allow_nan=False))
