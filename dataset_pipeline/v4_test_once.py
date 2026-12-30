"""Đánh giá một lần trên nhóm UCI giữ riêng. Không thử lại cấu hình."""
import io
import json

import joblib
import numpy as np

from . import bilingual as bi
from .adapt_data import digest, encode
from .grouping import split_groups

DOCS = bi.adapt.ROOT / "docs"
LOCK = DOCS / "V4_LOCK.json"


def statistics(y, old, new, lock):
    # Cùng chỉ số nhóm ở hai mô hình, giữ số lượng mỗi lớp.
    rng = np.random.default_rng(lock["seed"])
    truth = np.asarray(y) == "scam"
    predicted = np.asarray([old, new]) == "scam"
    def draw(value):
        ids = np.flatnonzero(truth == value)
        counts = []
        for _ in range(lock["bootstrap"] // 100):
            batch = rng.choice(ids, (100, len(ids)))
            counts.append(predicted[:, batch].sum(axis=2))
        return np.concatenate(counts, axis=1)
    fp, tp = draw(False), draw(True)
    tn, fn = (~truth).sum() - fp, truth.sum() - tp
    macro = tn / (2 * tn + fp + fn) + tp / (2 * tp + fp + fn)
    return np.quantile(macro[1] - macro[0], [.025, .975]).tolist()


def main():
    destination = bi.OUTPUT / "test.json"
    marker = bi.OUTPUT / "test.started"
    if destination.exists() or marker.exists() or (DOCS / "V4_TEST.json").exists():
        raise FileExistsError("Đã mở lượt chấm.")
    lock = json.loads(LOCK.read_text("utf8"))
    report = json.loads((DOCS / "BILINGUAL.json").read_text("utf8"))
    payload = (bi.OUTPUT / "model.joblib").read_bytes()
    if (digest(encode(report)) != lock["validation_sha256"]
            or digest(payload) != lock["v4_sha256"] or lock["variant"] != report["selected"]
            or lock["cutoff"] != .5 or lock["seed"] != bi.SEED or lock["bootstrap"] != 10000
            or report["sklearn"] != bi.sklearn.__version__):
        raise ValueError("Khóa cấu hình không khớp.")
    v4 = joblib.load(io.BytesIO(payload))
    parts = bi.load_parts(("old_train", "train"), report["v3_manifest"])
    v3 = bi.adapt.fit_linear(parts["old_train"] + parts["train"], "balanced")
    if bi.adapt.fingerprint(v3) != lock["v3_fingerprint"]:
        raise ValueError("Sai mô hình đối chứng.")
    prior, meta = bi.references()
    rows, removed = bi.isolate(bi.source(), prior)
    splits = split_groups([r["label"] for r in rows], [r["group_id"] for r in rows])
    test = [r for r, s in zip(rows, splits, strict=True) if s == "test"]
    if (meta != report["references"] or removed != report["removed"]
            or len(test) != lock["groups"] or digest(encode(test)) != lock["test_sha256"]):
        raise ValueError("Sai bản chia.")
    with marker.open("x") as stream:
        stream.write(digest(encode(lock)))
    result = {"lock_sha256": digest(encode(lock)), "groups": len(test)}
    predictions = []
    for name, model in (("v3", v3), ("v4", v4)):
        pred, valid = bi.adapt.linear_batch(model, test)
        predictions.append(pred)
        result[name] = {**bi.adapt.metrics(test, pred), "zero_vectors": int((~valid).sum())}
    ci = statistics([r["label"] for r in test], *predictions, lock)
    result["delta_ci95"] = ci
    result["eligible"] = ci[0] > 0 and result["v4"]["positive_recall"] >= result["v3"]["positive_recall"]
    with destination.open("xb") as stream:
        stream.write(encode(result))
    print(result)


if __name__ == "__main__":
    main()
