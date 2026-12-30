"""Đối chiếu từ báo cáo tổng hợp, không mở lại tập test."""
import pytest

from dataset_pipeline.v4_followup import DOCS, LOCK, digest, encode, public_json


def test_english_validation_policy():
    result = public_json(DOCS / "V4_EN_POLICY.json")
    development = public_json(DOCS / "BILINGUAL.json")
    assert result["validation"] == development["english_split"]["validation"]
    assert result["model"] == public_json(LOCK)["v4_sha256"]
    assert 0 < result["thresholds"][0] <= .5 <= result["thresholds"][1] < 1
    counts = result["counts"]
    (tn, fp), (fn, tp) = development["validation"]["word_lr"]["en_dev"]["matrix"]
    for table in (counts, result["inherited_0.40_0.64"]):
        assert [sum(col) for col in zip(*table.values())] == [tn + fp, fn + tp]
    assert 1 - counts["low"][1] / (fn + tp) >= .95
    assert sum(counts["high"]) >= 20
    assert counts["high"][1] / sum(counts["high"]) >= .95


def test_vietnamese_matrices_and_frozen_controls():
    report = public_json(DOCS / "V4_VI.json")
    assert report["v4_lock"] == digest(encode(public_json(LOCK)))
    assert report["r1_lock"] == digest(encode(public_json(DOCS / "SMS_EXTENSION_R1_LOCK.json")))
    assert report["cutoff"] == .5 and report["seed"] == 42
    external = public_json(DOCS / "SMS_EXTENSION_R1_RESULTS.json")["combined"]["linear"]["pairs"]["42"]
    prior = public_json(DOCS / "V3_CONFIRMATION.json")["linear"]
    for version, old in (("v2", "v2"), ("v3", "selected")):
        assert report["external"]["models"][version]["matrix"] == external[version]["matrix"]
        assert report["confirmation"]["models"][version]["matrix"] == prior[old]["matrix"]
    for split, totals in (("external", (16, 25)), ("confirmation", (641, 71))):
        assert report[split]["groups"] == sum(totals)
        for name in ("v2", "v3", "v4"):
            model = report[split]["models"][name]
            (tn, fp), (fn, tp) = model["matrix"]
            assert (tn + fp, fn + tp) == totals
            assert model["macro_f1"] == pytest.approx(tn/(2*tn+fp+fn) + tp/(2*tp+fp+fn))
            assert model["positive_recall"] == pytest.approx(tp/(tp+fn))
            assert model["positive_precision"] == pytest.approx(tp/(tp+fp))
