"""Khóa tập SMS trích từ tin tức. Không tải bài viết hay truy cập liên kết trong SMS."""
import json
from collections import Counter, defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory

from .adapt_data import digest, encode, plain_template
from .experiment_data import LABELS
from .external_sms import ORIGINAL, PACKS, order, read_pack
from .grouping import GroupKeys, connected_groups
from .privacy import duplicate_key, mask_public_text, significant_text
from .public_sms import SIMILARITY_THRESHOLD, SOURCE_SHA256, load_source, similar_pairs, template_key
from .recheck import ROOT
from app.message_model import checked_text

CATALOG = ROOT / "docs/REPORTED_SMS_SOURCES.json"
TRANSCRIPTS = ROOT / "data/external/reported-sms-v1/transcripts.json"
RELEASE = ROOT / "data/releases/reported-sms-v1"


def trigrams(key):
    if len(key) < 24:
        return set()
    padded = f" {key} "
    return {padded[i:i+3] for i in range(len(padded) - 2)}


def touches_prior(keys, prior, threshold=SIMILARITY_THRESHOLD):
    """Không cần so từng cặp tin cũ với nhau vì tất cả đều bị chặn."""
    known = set(prior)
    hits = {i for i, key in enumerate(keys) if key in known}
    remaining = {i: trigrams(key) for i, key in enumerate(keys) if i not in hits and len(key) >= 24}
    for old in known:
        grams = trigrams(old)
        if not grams:
            continue
        for i, current in remaining.items():
            if min(len(current), len(grams)) < threshold * max(len(current), len(grams)):
                continue
            common = len(current & grams)
            if common / (len(current) + len(grams) - common) >= threshold:
                hits.add(i)
    return hits


def screen(catalog, transcripts, prior, *, extension=False):
    ids = [item["id"] for item in catalog]
    if not ids or len(set(ids)) != len(ids) or set(ids) != set(transcripts):
        raise ValueError("Sai danh sách bản chép.")
    if any(item["label"] not in LABELS or not item["group"] for item in catalog):
        raise ValueError("Thiếu nhóm hoặc sai nhãn.")
    texts = [checked_text(transcripts[i]) for i in ids]
    templates, plain = [[fn(t) for t in texts] for fn in (template_key, plain_template)]
    keys = [GroupKeys(item["group"], templates[i], duplicate_key(texts[i]), plain[i])
            for i, item in enumerate(catalog)]
    links = similar_pairs(templates) + similar_pairs(plain)
    old_text = {duplicate_key(t) for t in prior}
    hits = {i for i, t in enumerate(texts) if duplicate_key(t) in old_text}
    for new, fn in ((templates, template_key), (plain, plain_template)):
        hits.update(touches_prior(new, (fn(t) for t in prior)))
    if extension:
        # Đợt hai chặn thêm biến thể khác loại và số lượng mã che.
        lexical = [plain_template(significant_text(t)) for t in texts]
        previous = (plain_template(significant_text(t)) for t in prior)
        hits.update(touches_prior(lexical, previous, .65))
        for i, key in enumerate(lexical):
            links.extend((j, i) for j in sorted(touches_prior(lexical[:i], [key], .65)))
    groups = connected_groups(keys, links)
    blocked = {groups[i] for i in hits}
    components = defaultdict(list)
    for i, group in enumerate(groups):
        components[group].append(i)
    decisions, rows = {}, []
    for group, indices in components.items():
        if group in blocked:
            reason = "linked_to_prior"
        elif len({catalog[i]["label"] for i in indices}) > 1:
            reason = "conflict"
        else:
            reason = "redundant"
        for i in indices:
            decisions[ids[i]] = reason
        if reason == "redundant":
            i = min(indices, key=lambda j: (catalog[j]["grade"] if extension else "", order(texts[j])))
            decisions[ids[i]] = "selected"
            rows.append({"group_id": group, "text": texts[i], "label": catalog[i]["label"]})
            if extension:
                rows[-1]["id"] = ids[i]
    return rows, decisions


def reference_messages():
    sources = {"original": [r["message"] for r in load_source(ORIGINAL)]}
    for name in PACKS:
        sources[name] = [t for t, _, _ in read_pack(name)]
    return [mask_public_text(t) for values in sources.values() for t in values], {
        name: len(values) for name, values in sources.items()
    }


def prepare():
    if RELEASE.exists():
        raise ValueError("Đã có bản phát hành. Không ghi đè.")
    catalog = json.loads(CATALOG.read_text("utf8"))
    transcripts = json.loads(TRANSCRIPTS.read_text("utf8"))
    prior, prior_counts = reference_messages()
    rows, decisions = screen(catalog, transcripts, prior)
    if not rows:
        raise ValueError("Không còn SMS độc lập.")
    report = {
        "version": RELEASE.name, "catalog_sha256": digest(encode(catalog)),
        "transcripts_sha256": digest(encode(transcripts)), "rows_sha256": digest(encode(rows)),
        "prior_rows": prior_counts,
        "prior_sha256": {"original": SOURCE_SHA256, **{k: v[2] for k, v in PACKS.items()}},
        "counts": dict(Counter(decisions.values())), "decisions": decisions,
        "labels": dict(Counter(r["label"] for r in rows)), "groups": len(rows),
    }
    RELEASE.parent.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=RELEASE.parent) as tmp:
        folder = Path(tmp) / "release"
        folder.mkdir()
        (folder / "rows.json").write_bytes(encode(rows))
        (folder / "manifest.json").write_bytes(encode(report))
        folder.rename(RELEASE)
    print("manifest_sha256", digest(encode(report)), report["counts"], report["labels"])


def read_holdout(expected, folder=RELEASE):
    manifest = (folder / "manifest.json").read_bytes()
    if digest(manifest) != expected:
        raise ValueError("Sai mã băm manifest độc lập.")
    report = json.loads(manifest)
    payload = (folder / "rows.json").read_bytes()
    if digest(payload) != report["rows_sha256"]:
        raise ValueError("Tập SMS đã thay đổi.")
    rows = json.loads(payload)
    if (len(rows) != report["groups"] or len({r["group_id"] for r in rows}) != len(rows)
            or Counter(r["label"] for r in rows) != report["labels"]):
        raise ValueError("Sai số lượng nhóm hoặc nhãn.")
    return rows


if __name__ == "__main__":
    prepare()
