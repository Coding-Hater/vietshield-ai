"""Hiệu chỉnh riêng trên validation Anh, so sánh nhị phân trên các nhóm Việt đã khóa."""
import argparse
import io

import joblib

from . import bilingual as bi
from . import sms_extension as ext
from .adapt_data import digest, encode
from .multiseed import DOCS, public_json
from .policy import measure
from .recheck import choose_thresholds
from .v4_test_once import LOCK, statistics

R1 = "095aa0671f1bc4533775d4cca42237cef7f7d873d645c6edc9f222b0ea0ca57b"
POLICY = "v4-en-uci-val-v1"


def frozen():
    lock = public_json(LOCK)
    report = public_json(DOCS / "BILINGUAL.json")
    payload = (bi.OUTPUT / "model.joblib").read_bytes()
    if (digest(encode(report)) != lock["validation_sha256"]
            or digest(payload) != lock["v4_sha256"] or report["sklearn"] != bi.sklearn.__version__
            or lock["cutoff"] != .5 or lock["seed"] != bi.SEED):
        raise ValueError("Sai mô hình, phiên bản hoặc bản chia đã khóa")
    return lock, report, joblib.load(io.BytesIO(payload))


def calibrate():
    lock, report, model = frozen()
    prior, meta = bi.references()
    rows, removed = bi.isolate(bi.source(), prior)
    _, validation, manifest = bi.partition(rows)
    if (manifest != report["english_split"] or meta != report["references"]
            or removed != report["removed"]
            or bi.evaluate(model, validation) != report["validation"][lock["variant"]]["en_dev"]):
        raise ValueError("Không tái lập validation UCI")
    scores = model.predict_proba([r["text"] for r in validation])[:, 1]
    labels = [r["label"] for r in validation]
    selected = choose_thresholds(scores, labels)
    bounds = (selected["low"], selected["high"])
    if not 0 < bounds[0] < bounds[1] <= 1:
        raise ValueError("Không đủ ba mức cảnh báo")
    return {"policy": POLICY, "validation": manifest["validation"], "model": lock["v4_sha256"],
            "columns": ["ham", "spam"], "thresholds": bounds,
            "counts": measure(scores, labels, bounds),
            "inherited_0.40_0.64": measure(scores, labels, (.40, .64))}


def compare(rows, models, lock):
    predictions, metrics = {}, {}
    for name, model in models.items():
        pred, valid = bi.adapt.linear_batch(model, rows)
        predictions[name] = pred
        metrics[name] = dict(bi.adapt.metrics(rows, pred), zero_vectors=int((~valid).sum()))
    labels = [r["label"] for r in rows]
    intervals = {name: statistics(labels, predictions[name], predictions["v4"], lock)
                 for name in ("v2", "v3")}
    return {"groups": len(rows), "models": metrics, "v4_minus_ci95": intervals}


def vietnamese():
    lock, report, v4 = frozen()
    parts = bi.load_parts(("old_train", "train"), report["v3_manifest"])
    v3 = bi.adapt.fit_linear(parts["old_train"] + parts["train"], "balanced")
    pilot = public_json(ext.ms.LOCK)
    if (bi.adapt.fingerprint(v3) != lock["v3_fingerprint"]
            or digest(encode(pilot)) != ext.PILOT_LOCK):
        raise ValueError("Sai khóa đối chứng")
    models = {"v2": bi.adapt.reference_linear(), "v3": v3, "v4": v4}
    extension, _ = ext.verify_lock(R1, reviewed=True)
    first = ext.sms.read_holdout(pilot["evaluation_manifest_sha256"])
    second = ext.sms.read_holdout(extension["evaluation_manifest_sha256"], ext.paths(True)[0])
    extra = bi.load_parts(("confirmation",), report["v3_manifest"])["confirmation"]
    return {"seed": lock["seed"], "cutoff": lock["cutoff"], "bootstrap": lock["bootstrap"],
            "v4_lock": digest(encode(lock)), "r1_lock": R1,
            "external": compare(first + second, models, lock),
            "confirmation": compare(extra, models, lock)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("en", "vi"))
    stage = parser.parse_args().stage
    name = "V4_EN_POLICY.json" if stage == "en" else "V4_VI.json"
    path = bi.OUTPUT / name
    if path.exists() or (DOCS / name).exists():
        raise FileExistsError("Đã có kết quả")
    result = calibrate() if stage == "en" else vietnamese()
    with path.open("xb") as out:
        out.write(encode(result))
    print(result)
