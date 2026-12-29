"""Tách riêng dữ liệu phát triển v3 và khóa tập xác nhận trước khi fit."""
import csv
import hashlib
import io
import json
import unicodedata
from collections import Counter, defaultdict
from tempfile import TemporaryDirectory

import sklearn

from .experiment_data import LABELS
from .external_sms import LIMIT, ORIGINAL, PACKS, SEED, read_pack, select_groups
from .grouping import GroupKeys, connected_groups, split_groups
from .privacy import duplicate_key, mask_public_text
from .public_sms import SOURCE_SHA256, load_source, similar_pairs, template_key
from .recheck import BASELINE_V2, ROOT, RELEASES

RELEASE = ROOT / "data/releases/vs-sms-adapt-v3"
V2 = ROOT / "data/releases/vs-public-sms-v2/dataset.csv"
DEVELOPMENT = ("old_train", "old_dev", "train", "dev")
PARTITIONS = (*DEVELOPMENT, "confirmation")


def digest(data: bytes):
    return hashlib.sha256(data).hexdigest()


def encode(value):
    return (json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()


def plain_template(text):
    value = template_key(text).replace("đ", "d")
    return "".join(c for c in unicodedata.normalize("NFD", value)
                   if unicodedata.category(c) != "Mn")


def isolate(references, candidates):
    """Dữ liệu đã che. Loại cả nhóm nếu có đường nối đến mẫu cũ."""
    texts = list(references) + [text for text, _ in candidates]
    plain = [plain_template(t) for t in texts]
    templates = [template_key(t) for t in texts]
    keys = [GroupKeys(p, t, duplicate_key(text))
            for p, t, text in zip(plain, templates, texts, strict=True)]
    links = similar_pairs(templates) + similar_pairs(plain)
    groups = connected_groups(keys, links)
    blocked = set(groups[:len(references)])
    pools = defaultdict(list)
    for group, item in zip(groups[len(references):], candidates, strict=True):
        pools[group].append(item)
    audit = Counter()
    kept = []
    for group, items in pools.items():
        if group in blocked:
            audit["connected_to_prior"] += len(items)
        elif len({label for _, label in items}) != 1:
            audit["conflicts"] += len(items)
        else:
            audit["redundant"] += len(items) - 1
            text, label = items[0]  # Thứ tự SHA-256 của giao thức đánh giá ngoài.
            kept.append(dict(text=text, label=label, group_id=group))
    return kept, dict(audit)


def partition(rows):
    folds = split_groups([r["label"] for r in rows], [r["group_id"] for r in rows], SEED)
    mapping = {"train": "train", "validation": "dev", "test": "confirmation"}
    parts = {name: [] for name in mapping.values()}
    for fold, row in zip(folds, rows, strict=True):
        parts[mapping[fold]].append(row)
    return parts


def original_development():
    payload = V2.read_bytes()
    if digest(payload) != RELEASES[BASELINE_V2]["dataset_sha256"]:
        raise ValueError("Sai SHA-256 v2.")
    parts = {"old_train": [], "old_dev": []}
    for row in csv.DictReader(io.StringIO(payload.decode(), newline="")):
        split = row.pop("split")
        if split in ("train", "validation"):
            row["group_id"] = "v2-" + row["group_id"]
            parts["old_" + ("train" if split == "train" else "dev")].append(row)
    return parts


def check_parts(parts):
    seen = {}
    for name, rows in parts.items():
        if {r["label"] for r in rows} != set(LABELS):
            raise ValueError("Sai tập nhãn.")
        if name in ("train", "dev", "confirmation") and len({r["group_id"] for r in rows}) != len(rows):
            raise ValueError("Cần đúng một đại diện mỗi nhóm mới.")
        for r in rows:
            for key in (("group", r["group_id"]), ("text", duplicate_key(r["text"]))):
                if not key[1] or seen.setdefault(key, name) != name:
                    raise ValueError("Trùng nhóm hoặc trùng nội dung giữa các tập.")


def prepare():
    if RELEASE.exists():
        raise ValueError("Đã có bản phát hành v3. Không ghi đè.")
    originals = [r["message"] for r in load_source(ORIGINAL)]
    pool, _ = select_groups(originals, read_pack("spam"), limit=10_000)
    if LIMIT != 500 or len(pool) != 4060:
        raise ValueError("Không tái lập được danh sách đánh giá bên ngoài.")
    reserved = [r[2] for r in pool[:LIMIT]]
    references = [mask_public_text(t) for t in originals]
    references.extend(mask_public_text(t) for t, _, _ in read_pack("thormia"))
    references.extend(reserved)
    candidates = [(masked, LABELS[y]) for _, y, masked in pool[LIMIT:]]
    kept, excluded = isolate(references, candidates)
    parts = {**original_development(), **partition(kept)}
    check_parts(parts)
    manifest = {
        "version": RELEASE.name, "seed": SEED, "sklearn": sklearn.__version__,
        "original_sha256": SOURCE_SHA256, "v2_sha256": RELEASES[BASELINE_V2]["dataset_sha256"],
        "pack_sha256": {k: v[2] for k, v in PACKS.items()},
        "prior_groups_reserved": LIMIT, "candidate_groups": len(candidates),
        "excluded": excluded, "partitions": {},
    }
    with TemporaryDirectory(dir=RELEASE.parent) as tmp:
        folder = Path(tmp) / "release"
        folder.mkdir()
        for name, rows in parts.items():
            data = encode(rows)
            (folder / (name + ".json")).write_bytes(data)
            manifest["partitions"][name] = {
                "sha256": digest(data), "rows": len(rows),
                "labels": dict(Counter(r["label"] for r in rows)),
                "groups": len({r["group_id"] for r in rows}),
            }
        (folder / "manifest.json").write_bytes(encode(manifest))
        folder.rename(RELEASE)
    return manifest


def load_parts(names, expected_sha256, folder=RELEASE):
    payload = (folder / "manifest.json").read_bytes()
    if digest(payload) != expected_sha256:
        raise ValueError("Sai mã băm của bản chia.")
    manifest = json.loads(payload)
    parts = {}
    for name in names:
        if name not in PARTITIONS:
            raise ValueError("Tập ngoài giao thức.")
        data = (folder / (name + ".json")).read_bytes()
        if digest(data) != manifest["partitions"][name]["sha256"]:
            raise ValueError("Nội dung tập đã thay đổi.")
        parts[name] = json.loads(data)
    check_parts(parts)
    return parts


if __name__ == "__main__":
    manifest = prepare()
    print(json.dumps(manifest, indent=2))
    print("manifest_sha256", digest(encode(manifest)))
