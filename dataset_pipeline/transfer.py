"""Thử khả năng chuyển nguồn trên validation, không chấm test."""
import argparse
import csv
import io
import re
import warnings
from collections import Counter
from zipfile import ZipFile

import joblib
from sklearn.exceptions import ConvergenceWarning
from sklearn.feature_extraction.text import strip_accents_unicode

from . import bilingual as bi
from .adapt_data import DEVELOPMENT, digest, encode
from .privacy import mask_public_text
from .v4_followup import frozen

OUT = bi.adapt.ART / "transfer-v4"
HASHES = {
    "vi-lex-stopwords-vi.txt": "5ccac2cedf1fe2448c1d1068be7fff1b801c6d75268e6fd7f1d1cb7cf9f0eb16",
    "vi-lex-LICENSE": "27403c9741017239dc227eab9d6118c7c0569b199b42a853bd4ffbca898b1007",
    "sample_300.csv": "145f70c4b0fa86bc78176083f24afd0a765a9f183325de687b26633b32a62f80",
    "vi-email-v1.zip": "36929cb58bc557145f0532ae6d29ed20ed8c0c7992f06d2abdf49935a14e407f",
}
VARIANTS = ("v4", "stop", "fold", "fold_stop", "fold_wb", "fold_wb_stop")
FOLLOWUP = ("wb", "wb_stop", "char2", "char2_stop", "stop_c3", "stop_c30",
            "stop_char2x", "stop_word2x", "char2x", "word2x")
CROSS = ("without_original", "without_spam")
REGULARIZATION = tuple(f"stop_c{c}" for c in (1, 2, 4, 5, 7))
ROUNDS = {1: VARIANTS, 2: ("v4", *FOLLOWUP), 3: ("v4", *REGULARIZATION)}
JOINT = ("old_dev", "dev", "en_dev")


def checked(name):
    raw = (bi.EXTERNAL / name).read_bytes()
    if digest(raw) != HASHES[name]:
        raise ValueError("Sai dữ liệu bổ sung")
    return raw


def audit(prior):
    checked("vi-lex-LICENSE")
    words = checked("vi-lex-stopwords-vi.txt").decode().splitlines()
    single = sorted({w for w in words if re.fullmatch(r"\w{2,}", w)})
    sample = list(csv.DictReader(io.StringIO(checked("sample_300.csv").decode("utf-8-sig"))))
    keys = {bi.duplicate_key(t) for t in prior}
    matches = sum(bi.duplicate_key(mask_public_text(r["text"])) in keys for r in sample)
    with ZipFile(io.BytesIO(checked("vi-email-v1.zip"))) as z:
        email = list(csv.DictReader(io.StringIO(z.read("vietnamese_large_dataset.csv").decode("utf-8-sig"))))
    return single, {"hashes": HASHES, "single_words": len(single),
                    "unlabelled": len(sample), "matched_prior": matches,
                    "email": len(email), "unique_email": len({r["text"] for r in email}),
                    "digit_normalized": len({re.sub(r"\d+", "#", r["text"]) for r in email})}


def fit(train, variant, words):
    if variant not in VARIANTS + FOLLOWUP + REGULARIZATION:
        raise ValueError("Cấu hình ngoài thí nghiệm")
    if variant == "v4":
        return bi.fit(train, "word_lr")
    fold = variant.startswith("fold")
    accents = "unicode" if fold else None
    stop = None
    if "stop" in variant:
        stop = sorted({strip_accents_unicode(w) if fold else w for w in words})
    char_min = 2 if variant in ("char2", "char2_stop") else 3
    features = bi.FeatureUnion([
        ("char", bi.TfidfVectorizer(analyzer="char_wb" if "wb" in variant else "char",
                                    strip_accents=accents, ngram_range=(char_min, 5), sublinear_tf=True)),
        ("word", bi.TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True,
                                    strip_accents=accents, stop_words=stop)),
    ])
    if variant.endswith("2x"):
        features.set_params(transformer_weights={"char" if "char" in variant else "word": 2.})
    c = float(variant[6:]) if re.fullmatch(r"stop_c\d+", variant) else 10.
    lr = bi.adapt.make_baseline(c, bi.SEED)[1].set_params(class_weight="balanced")
    with warnings.catch_warnings():
        warnings.simplefilter("error", ConvergenceWarning)
        return bi.Pipeline([("features", features), ("classifier", lr)]).fit(
            [r["text"] for r in train], [r["label"] for r in train])


def diagnostic(model, rows):
    pred, valid = bi.adapt.linear_batch(model, rows)
    result = bi.adapt.metrics(rows, pred)
    counts = {}
    for row, label in zip(rows, pred, strict=True):
        text = row["text"]
        kind = "marked" if strip_accents_unicode(text) != text else "unmarked"
        band = kind + ("_short" if len(text) <= 60 else "_long")
        bucket = counts.setdefault(band, Counter())
        bucket["positive" if row["label"] == "scam" else "negative"] += 1
        if label != row["label"]:
            bucket["fp" if label == "scam" else "fn"] += 1
    return dict(result, errors=counts, zero_vectors=int((~valid).sum()))


def choose(results):
    ref = results["v4"]

    def mean(scores):
        return sum(scores[k]["macro_f1"] for k in CROSS) / len(CROSS)

    eligible = [v for v, scores in results.items() if mean(scores) > mean(ref)
                and all(scores[k]["macro_f1"] >= ref[k]["macro_f1"] - .01 for k in JOINT + CROSS)
                and all(scores[k]["positive_recall"] >= ref[k]["positive_recall"] for k in CROSS)
                and not any(m["zero_vectors"] for m in scores.values())]
    return max(sorted(eligible), key=lambda v: mean(results[v]), default=None)


def training(parts, en, target):
    if target == "without_original":
        return parts["train"] + en
    if target == "without_spam":
        return parts["old_train"] + en
    if target == "joint":
        return parts["old_train"] + parts["train"] + en
    raise ValueError("Sai phép đo")


def main(stage):
    folder = OUT if stage == 1 else OUT.with_name(f"transfer-v4-r{stage}")
    if folder.exists():
        raise FileExistsError("Đã có lượt đo")
    lock, report, baseline = frozen()
    parts = bi.load_parts(DEVELOPMENT, report["v3_manifest"])
    prior, meta = bi.references()
    words, sources = audit(prior)
    print(sources, flush=True)
    rows, removed = bi.isolate(bi.source(), prior)
    en, val, manifest = bi.partition(rows)
    if meta != report["references"] or removed != report["removed"] or manifest != report["english_split"]:
        raise ValueError("Sai bản chia UCI")
    dev = {"old_dev": parts["old_dev"], "dev": parts["dev"], "en_dev": val}
    if any(bi.evaluate(baseline, data) != report["validation"]["word_lr"][k] for k, data in dev.items()):
        raise ValueError("Sai mốc validation")
    results = {}
    for variant in ROUNDS[stage]:
        scores = {}
        for target, key in zip(CROSS, JOINT[:2], strict=True):
            model = fit(training(parts, en, target), variant, words)
            scores[target] = diagnostic(model, dev[key])
        joint = baseline if variant == "v4" else fit(training(parts, en, "joint"), variant, words)
        scores.update({k: diagnostic(joint, data) for k, data in dev.items()})
        results[variant] = scores
        print(variant, [(round(v["macro_f1"], 4), v["matrix"]) for v in scores.values()], flush=True)
    winner = choose(results)
    output = {"sources": sources, "seed": bi.SEED, "cutoff": .5, "sklearn": bi.sklearn.__version__,
              "v4_lock": digest(encode(lock)), "validation": results, "candidate": winner}
    folder.mkdir()
    if winner:
        model = fit(training(parts, en, "joint"), winner, words)
        if any(diagnostic(model, data) != results[winner][k] for k, data in dev.items()):
            raise ValueError("Không tái lập ứng viên")
        path = folder / "candidate.joblib"
        joblib.dump(model, path, compress=3)
        output["candidate_sha256"] = digest(path.read_bytes())
    (folder / "validation.json").write_bytes(encode(output))
    print("candidate", winner)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage", type=int, choices=ROUNDS, default=1)
    main(parser.parse_args().stage)
