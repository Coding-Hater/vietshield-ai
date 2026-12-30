import json

import pytest

from dataset_pipeline.v4_test_once import DOCS, LOCK, digest, encode


def test_holdout_matches_locked_selection_and_matrices():
    lock = json.loads(LOCK.read_text("utf8"))
    validation = json.loads((DOCS / "BILINGUAL.json").read_text("utf8"))
    report = json.loads((DOCS / "V4_TEST.json").read_text("utf8"))
    assert digest(encode(lock)) == report["lock_sha256"]
    assert digest(encode(validation)) == lock["validation_sha256"]
    assert validation["english_split"]["test"]["sha256"] == lock["test_sha256"]
    assert validation["model_sha256"] == lock["v4_sha256"]
    assert validation["v3_fingerprint"] == lock["v3_fingerprint"]
    for model in ("v3", "v4"):
        row = report[model]
        (tn, fp), (fn, tp) = row["matrix"]
        assert tn + fp + fn + tp == report["groups"] == lock["groups"]
        assert row["macro_f1"] == pytest.approx(tn/(2*tn+fp+fn) + tp/(2*tp+fp+fn))
        assert row["positive_recall"] == pytest.approx(tp/(tp+fn))
        assert row["positive_precision"] == pytest.approx(tp/(tp+fp))
    assert report["eligible"] == (report["delta_ci95"][0] > 0 and
                                  report["v4"]["positive_recall"] >= report["v3"]["positive_recall"])
