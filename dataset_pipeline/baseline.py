"""Evaluate the fixed VietShield text split locally, without uploading data."""
import argparse
import csv
import json
import platform
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import joblib
import sklearn
from sklearn.dummy import DummyClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.pipeline import Pipeline

from .experiment_data import LABELS, evaluation, read_experiment_release
from .privacy import duplicate_key


def load_release(release: Path) -> tuple[dict, dict]:
    manifest, rows = read_experiment_release(release, key_for_text=duplicate_key)
    return manifest, {
        split: ([row["text"] for row in partition], [row["label"] for row in partition])
        for split, partition in rows.items()
    }


def make_baseline(c: float, seed: int) -> Pipeline:
    return Pipeline([
        ("tfidf", TfidfVectorizer(analyzer="char", ngram_range=(3, 5), sublinear_tf=True)),
        ("classifier", LogisticRegression(C=c, max_iter=1000, random_state=seed)),
    ])


def train_baseline(release: Path, destination: Path, *, training_seed: int | None = None) -> dict:
    if destination.exists():
        raise ValueError("Đầu ra baseline đã tồn tại. Chọn thư mục mới.")
    manifest, splits = load_release(release)
    seed = manifest["seed"] if training_seed is None else training_seed
    train_text, train_labels = splits["train"]
    val_text, val_labels = splits["validation"]
    test_text, test_labels = splits["test"]

    scores = []
    best_model = None
    best_score = -1.0
    best_c = None
    for c in (0.1, 1.0, 10.0):
        model = make_baseline(c, seed)
        model.fit(train_text, train_labels)
        score = f1_score(
            val_labels, model.predict(val_text), labels=LABELS, average="macro", zero_division=0,
        )
        scores.append({"C": c, "macro_f1": score})
        if score > best_score:
            best_model, best_score, best_c = model, score, c

    assert best_model is not None
    dummy = DummyClassifier(strategy="most_frequent").fit(train_text, train_labels)
    report = {
        "dataset_reference": manifest["dataset_reference"],
        "dataset_sha256": manifest["dataset_sha256"],
        "label_semantics": manifest.get("label_semantics"),
        "split_method": manifest["split_method"],
        "split_label_counts": manifest["split_label_counts"],
        "seed": seed,
        "python": platform.python_version(),
        "scikit_learn": sklearn.__version__,
        "joblib": joblib.__version__,
        "configuration": {
            "analyzer": "char",
            "ngram_range": [3, 5],
            "sublinear_tf": True,
            "classifier": "LogisticRegression",
            "max_iter": 1000,
            "C": best_c,
        },
        "validation_scores": scores,
        "test": evaluation(test_labels, best_model.predict(test_text)),
        "majority_class_test": evaluation(test_labels, dummy.predict(test_text)),
    }

    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination.parent) as staging:
        bundle = Path(staging) / "bundle"
        bundle.mkdir()
        (bundle / "baseline_metrics.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        joblib.dump(best_model, bundle / "text_baseline.joblib")
        bundle.rename(destination)
    return report


def main() -> int:
    parser = argparse.ArgumentParser(prog="python -m dataset_pipeline.baseline")
    parser.add_argument("release", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--training-seed", type=int)
    args = parser.parse_args()
    try:
        report = train_baseline(args.release, args.destination, training_seed=args.training_seed)
    except (OSError, ValueError, KeyError, csv.Error) as error:
        print(f"Lỗi: {error}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
