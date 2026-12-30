"""Phát triển trên validation Việt và Anh, không chấm test."""
import warnings
from collections import Counter
from zipfile import ZipFile

import joblib
import sklearn
from sklearn.exceptions import ConvergenceWarning
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.svm import LinearSVC

from . import adapt
from .adapt_data import digest, encode, load_parts, plain_template
from .external_sms import EXTERNAL, SEED, order
from .field_eval import references
from .grouping import GroupKeys, connected_groups, split_groups
from .privacy import duplicate_key, significant_text
from .public_sms import similar_pairs
from app.message_model import UnusableMessage, checked_text

ZIP_SHA = "1587ea43e58e82b14ff1f5425c88e17f8496bfcdb67a583dbff9eefaf9963ce3"
OUTPUT = adapt.ART / "bilingual-v4"
VARIANTS = ("joint", "word_lr", "word_svm")


def source():
    archive = EXTERNAL / "uci228.zip"
    if digest(archive.read_bytes()) != ZIP_SHA:
        raise ValueError("Sai gói UCI 228.")
    with ZipFile(archive) as package:
        for line in package.read("SMSSpamCollection").decode().split("\n"):
            if line:
                tag, body = line.split("\t", 1)
                yield body, {"ham": "legitimate", "spam": "scam"}[tag]


def isolate(records, old):
    rows, removed = [], Counter()
    for raw, label in records:
        try:
            text = checked_text(raw)
        except UnusableMessage:
            removed["unusable"] += 1
            continue
        rows.append({"text": text, "label": label})
    n = len(rows)
    texts = [r["text"] for r in rows] + old
    keys = [plain_template(significant_text(t)) for t in texts]
    groups = connected_groups(
        [GroupKeys("", key, duplicate_key(t)) for key, t in zip(keys, texts, strict=True)],
        similar_pairs(keys, threshold=.65, query_count=n))
    blocked = set(groups[n:])
    components = {}
    for row, group in zip(rows, groups[:n], strict=True):
        components.setdefault(group, []).append(row)
    result = []
    for group, members in components.items():
        if group in blocked:
            removed["prior"] += len(members)
        elif len({r["label"] for r in members}) > 1:
            removed["conflict"] += len(members)
        else:
            removed["duplicates"] += len(members) - 1
            result.append(dict(min(members, key=lambda r: order(r["text"])), group_id=group))
    return result, dict(removed)


def partition(rows):
    splits = split_groups([r["label"] for r in rows], [r["group_id"] for r in rows])
    manifest = {}
    for name in ("train", "validation", "test"):
        part = [r for r, split in zip(rows, splits, strict=True) if split == name]
        manifest[name] = {"groups": len(part), "sha256": digest(encode(part))}
    return ([r for r, s in zip(rows, splits, strict=True) if s == "train"],
            [r for r, s in zip(rows, splits, strict=True) if s == "validation"], manifest)


def fit(rows, variant):
    if variant == "joint":
        return adapt.fit_linear(rows, "balanced")
    baseline = adapt.make_baseline(10., SEED)
    features = FeatureUnion([
        ("char", baseline[0]),
        ("word", TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)),
    ])
    classifier = {"word_lr": baseline[1].set_params(class_weight="balanced"),
                  "word_svm": LinearSVC(C=1., class_weight="balanced", random_state=SEED,
                                       max_iter=5000)}[variant]
    model = Pipeline([("features", features), ("classifier", classifier)])
    with warnings.catch_warnings():
        warnings.simplefilter("error", ConvergenceWarning)
        return model.fit([r["text"] for r in rows], [r["label"] for r in rows])


def evaluate(model, rows):
    predictions, valid = adapt.linear_batch(model, rows)
    result = adapt.metrics(rows, predictions)
    lengths = {}
    for row, pred in zip(rows, predictions, strict=True):
        band = "short" if len(row["text"]) <= 60 else "long"
        counts = lengths.setdefault(band, {"n": 0, "fp": 0, "fn": 0})
        counts["n"] += 1
        if pred != row["label"]:
            counts["fp" if pred == "scam" else "fn"] += 1
    return dict(result, length=lengths, zero_vectors=int((~valid).sum()))


def select(scores):
    valid = [v for v in VARIANTS if all(
        scores[v][part]["macro_f1"] >= scores["v3"][part]["macro_f1"] - .02
        for part in ("old_dev", "dev"))]
    return max(valid, key=lambda v: sum(scores[v][p]["macro_f1"]
               for p in ("old_dev", "dev", "en_dev")), default=None)


def main():
    if OUTPUT.exists():
        raise FileExistsError("Đã có kết quả.")
    parts = load_parts(("old_train", "train", "old_dev", "dev"), adapt.V3_MANIFEST)
    old, meta = references()
    rows, removed = isolate(source(), old)
    train, en_dev, manifest = partition(rows)
    vi = parts["old_train"] + parts["train"]
    dev = {"old_dev": parts["old_dev"], "dev": parts["dev"], "en_dev": en_dev}
    models = {"v3": adapt.fit_linear(vi, "balanced")}
    for variant in VARIANTS:
        models[variant] = fit(vi + train, variant)
    scores = {v: {name: evaluate(model, data) for name, data in dev.items()}
              for v, model in models.items()}
    winner = select(scores)
    report = {"seed": SEED, "sklearn": sklearn.__version__, "archive": ZIP_SHA,
              "v3_manifest": adapt.V3_MANIFEST, "references": meta, "removed": removed,
              "english_split": manifest, "validation": scores, "selected": winner,
              "v3_fingerprint": adapt.fingerprint(models["v3"])}
    OUTPUT.mkdir()
    if winner:
        joblib.dump(models[winner], OUTPUT / "model.joblib", compress=3)
        report["model_sha256"] = digest((OUTPUT / "model.joblib").read_bytes())
    (OUTPUT / "validation.json").write_bytes(encode(report))
    print(manifest, removed, winner)


if __name__ == "__main__":
    main()
