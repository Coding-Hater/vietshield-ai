"""Đo các cặp v2 và v3 đã khóa, không tối ưu trên tập SMS ngoài nguồn."""
import argparse
import json
import os
from statistics import mean, stdev

import numpy as np

from . import adapt
from .adapt_data import digest, encode
from .experiment_data import LABELS
from .external_sms import SEED
from .reported_sms import CATALOG, RELEASE, read_holdout

DOCS = adapt.ROOT / "docs"
SEEDS = (17, 42, 73)
FAMILIES = ("linear", "phobert")
LOCK = DOCS / "MULTISEED_LOCK.json"
OUTPUT = adapt.ART / "reported-sms-v1.json"
STATISTICS = ("macro_f1", "positive_precision", "positive_recall", "positive_f1", "accuracy")


def run_dir(seed):
    suffix = "" if seed == SEED else f"-{seed}"
    return adapt.ART / f"sms-adapt-v3{suffix}"


def public_json(path):
    return json.loads(path.read_text("utf8"))


def check_selections():
    selections = {}
    for seed in SEEDS:
        suffix = "" if seed == SEED else f"_{seed}"
        public = public_json(DOCS / f"V3_SELECTION{suffix}.json")
        sha = digest(encode(public))
        lock = adapt.read_selection(run_dir(seed) / "selection.json", sha, seed)
        if lock["manifest_sha256"] != adapt.V3_MANIFEST:
            raise ValueError("Các seed phải dùng cùng bản chia.")
        selections[seed] = lock
    return selections


def build_lock(selections):
    report = public_json(DOCS / "REPORTED_SMS_SPLIT.json")
    if (report["catalog_sha256"] != digest(encode(public_json(CATALOG)))
            or digest(encode(report)) != adapt.file_digest(RELEASE / "manifest.json")):
        raise ValueError("Sai danh mục nguồn hoặc manifest độc lập.")
    if set(selections) != set(SEEDS):
        raise ValueError("Cần đủ ba seed.")
    return {
        "training_manifest_sha256": adapt.V3_MANIFEST,
        "evaluation_manifest_sha256": digest(encode(report)),
        "selection_sha256": {str(s): digest(encode(selections[s])) for s in SEEDS},
        "v2_phobert_sha256": {str(s): adapt.V2_WEIGHTS[s] for s in SEEDS},
        "v2_linear_sha256": adapt.RELEASES[adapt.BASELINE_V2]["files"][
            f"{adapt.BASELINE_V2}/text_baseline.joblib"],
        "seeds": list(SEEDS), "cutoff": .5, "bootstrap_seed": SEED,
        "bootstrap_repeats": adapt.REPEATS,
    }


def verify_lock(expected, selections):
    lock = build_lock(selections)
    if public_json(LOCK) != lock or digest(encode(lock)) != expected:
        raise ValueError("Sai mã băm khóa nhiều seed.")
    return lock


def describe(values):
    return {"mean": mean(values), "sample_sd": stdev(values)}


def validation_summary(selections):
    result = {}
    for family in FAMILIES:
        candidates = [selections[s][family] for s in SEEDS]
        result[family] = {}
        for part in ("old_dev", "dev"):
            old = [item["scores"]["v2"][part]["macro_f1"] for item in candidates]
            new = [item["scores"][item["selected"]][part]["macro_f1"] for item in candidates]
            result[family][part] = {"v2": describe(old), "v3": describe(new)}
    return result


def summarize(pairs):
    if set(pairs) != {str(s) for s in SEEDS}:
        raise ValueError("Không lấy trung bình khi thiếu seed.")
    result = {}
    for key in STATISTICS:
        old, new = [[pairs[str(s)][version][key] for s in SEEDS] for version in ("v2", "v3")]
        result[key] = {"v2": describe(old), "v3": describe(new),
                       "delta": describe([b - a for a, b in zip(old, new, strict=True)])}
    return result


def paired_interval(rows, predictions, repeats=adapt.REPEATS):
    """Giữ nguyên số âm/dương. Mỗi lượt rút dùng chung chỉ số cho mọi seed và phiên bản."""
    y = np.array([r["label"] == LABELS[1] for r in rows], dtype=int)
    strata = [np.flatnonzero(y == label) for label in (0, 1)]
    if any(len(indices) == 0 for indices in strata):
        raise ValueError("Cần đủ hai lớp.")
    predicted = np.asarray([predictions[s] for s in SEEDS]) == LABELS[1]
    if predicted.shape != (len(SEEDS), 2, len(rows)):
        raise ValueError("Sai số dự đoán.")
    rng = np.random.default_rng(SEED)
    draws = [rng.choice(idx, size=(repeats, len(idx))) for idx in strata]
    fp, tp = [predicted[:, :, draw].sum(axis=-1) for draw in draws]
    tn, fn = len(strata[0]) - fp, len(strata[1]) - tp
    macro = tn / (2 * tn + fp + fn) + tp / (2 * tp + fp + fn)
    delta = (macro[:, 1] - macro[:, 0]).mean(axis=0)
    return np.quantile(delta, [.025, .975]).tolist()


def compare(rows, predictions):
    pairs = {}
    for seed in SEEDS:
        v2, v3 = predictions[seed]
        if any(p not in LABELS for seq in (v2, v3) for p in seq):
            raise ValueError("Sai nhãn dự đoán.")
        pairs[str(seed)] = {"v2": adapt.metrics(rows, v2), "v3": adapt.metrics(rows, v3)}
    return {"pairs": pairs, "summary": summarize(pairs),
            "mean_macro_f1_delta_ci95": paired_interval(rows, predictions)}


def predict_pairs(selections, manifest_sha, folder):
    """Dùng cùng đường suy luận cho mọi đợt đã kiểm tra khóa."""
    return predict_checked(selections, lambda: read_holdout(manifest_sha, folder))


def predict_checked(selections, load_checked_rows):
    """Chỉ lấy nội dung từ nguồn đã đối chiếu khóa sau khi kiểm tra mô hình."""
    import torch

    torch.set_num_threads(4)
    encoder = adapt.Encoder()
    models = {}
    for seed, item in selections.items():
        original = adapt.v2_checkpoint(seed)
        chosen = adapt.selected_checkpoint(run_dir(seed), item["phobert"], original)
        models[seed] = (adapt.restore_linear(item), (original, chosen))

    rows = load_checked_rows()
    loader = encoder.loader(rows)
    linear, pho, zeros = {}, {}, {}
    for seed, (classifiers, checkpoints) in models.items():
        batch = [adapt.linear_batch(model, rows) for model in classifiers]
        linear[seed] = [labels for labels, _ in batch]
        zeros[str(seed)] = {version: int((~valid).sum())
                            for version, (_, valid) in zip(("v2", "v3"), batch, strict=True)}
        pho[seed] = [encoder.predict(encoder.load(path), loader) for path in checkpoints]
    return rows, linear, pho, zeros


def evaluate(expected, output=OUTPUT):
    if output.exists():
        raise ValueError("Đã có báo cáo đánh giá.")
    selections = check_selections()
    lock = verify_lock(expected, selections)
    rows, linear, pho, zeros = predict_pairs(selections, lock["evaluation_manifest_sha256"], RELEASE)
    result = {"lock_sha256": expected, "groups": len(rows),
              "positive": sum(r["label"] == LABELS[1] for r in rows),
              "validation_macro_f1": validation_summary(selections),
              "linear": {**compare(rows, linear), "zero_vectors": zeros},
              "phobert": compare(rows, pho)}
    payload = encode(result)
    with output.open("xb") as file:
        file.write(payload)
    print("result_sha256", digest(payload))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("phase", choices=("lock", "evaluate"))
    parser.add_argument("sha256", nargs="?")
    args = parser.parse_args()
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    if args.phase == "lock":
        payload = encode(build_lock(check_selections()))
        with LOCK.open("xb") as stream:
            stream.write(payload)
        print("lock_sha256", digest(payload))
    elif not args.sha256:
        parser.error("Cần mã băm của khóa.")
    else:
        evaluate(args.sha256)


if __name__ == "__main__":
    main()
