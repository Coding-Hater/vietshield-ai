"""So sánh trên validation v2. Không huấn luyện hoặc chọn bằng test."""
import json
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score

from .diagnostics import transform
from .experiment_data import read_experiment_release

ROOT = Path(__file__).resolve().parents[1]


def augment(texts, labels):
    # Giữ nguyên tổng trọng số của mỗi SMS, kể cả khi bản bỏ dấu trùng bản gốc.
    plain = [transform(text, "plain") for text in texts]
    return texts + plain, labels * 2, [0.5] * (2 * len(texts))


def evaluate(train, validation):
    texts = [row["text"] for row in train]
    labels = [row["label"] for row in train]
    original = [row["text"] for row in validation]
    truth = [row["label"] for row in validation]
    plain = [transform(text, "plain") for text in original]
    changed = [i for i, text in enumerate(plain) if text != original[i]]
    if not changed:
        raise ValueError("Không có cặp bỏ dấu.")
    result = {"split": "validation", "train": len(train), "validation": len(original),
              "changed_pairs": len(changed), "seed": 42, "C": 10}
    for name, analyzer, ngram in [("word", "word", (1, 2)), ("char", "char", (3, 5)),
                                  ("char_augmented", "char", (3, 5))]:
        if name == "char_augmented":
            x, y, weights = augment(texts, labels)
        else:
            x, y, weights = texts, labels, None
        vectorizer = TfidfVectorizer(analyzer=analyzer, ngram_range=ngram, sublinear_tf=True)
        model = LogisticRegression(C=10.0, max_iter=1000, random_state=42)
        model.fit(vectorizer.fit_transform(x), y, sample_weight=weights)
        clean = model.predict(vectorizer.transform(original))
        noisy = model.predict(vectorizer.transform(plain))
        paired = [truth[i] for i in changed]
        result[name] = {
            "ngram": ngram,
            "clean_macro_f1": f1_score(truth, clean, average="macro"),
            "paired_clean_macro_f1": f1_score(paired, clean[changed], average="macro"),
            "paired_plain_macro_f1": f1_score(paired, noisy[changed], average="macro"),
        }
    return result


if __name__ == "__main__":
    manifest, partitions = read_experiment_release(ROOT / "data/releases/vs-public-sms-v2")
    reference = json.loads((ROOT / "docs/RECHECK_V2.json").read_text("utf8"))
    if manifest["dataset_sha256"] != reference["dataset_sha256"]:
        raise ValueError("Sai bản phát hành.")
    report = evaluate(partitions["train"], partitions["validation"])
    print(json.dumps(dict(dataset_sha256=manifest["dataset_sha256"], **report), indent=2))
