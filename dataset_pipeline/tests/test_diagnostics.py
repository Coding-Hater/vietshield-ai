import json
from xml.etree.ElementTree import fromstring

import pytest

from dataset_pipeline.diagnostics import ART, reliability, signal, transform
from dataset_pipeline.study import DOCS, MODELS, SEEDS, aggregate, diagram


def test_binning_includes_extremes_and_omits_empty_bins():
    results = reliability([0., .1, .9, 1.], [0, 1, 1, 1])
    assert [row["bin"] for row in results["bins"]] == [0, 1, 9]
    assert results["ece"] == pytest.approx(.25)
    assert results["brier"] == pytest.approx(.205)
    assert not reliability([0., 1.], [0, 1])["ece"]
    for sample in ([], [float("nan")], [-.1], [1.1]):
        with pytest.raises(ValueError):
            reliability(sample, [1])


def test_generated_inputs_preserve_placeholders():
    assert transform("Đường đi [URL]", "plain") == "Duong di [URL]"
    assert transform("Bạn không [URL]", "teencode") == "bn ko [URL]"
    assert transform("thanh toán [PERSONAL]", "insert") == "th*anh toán [PERSONAL]"
    assert signal("ưu đãi [URL]") == "promotion"
    assert signal("otp [URL]") == "sensitive"
    assert signal("[URL]") == "link"


def test_public_aggregates():
    data = json.loads((DOCS / "STUDY.json").read_text("utf8"))
    ref = json.loads((DOCS / "RECHECK_V2.json").read_text("utf8"))
    assert data["dataset_sha256"] == ref["dataset_sha256"]
    for name in MODELS:
        entry = data[name]
        assert [r["seed"] for r in entry["runs"]] == list(SEEDS)
        assert sum(b["n"] for b in entry["calibration"]["bins"]) == 454
        errors = sum(entry["errors"].values(), [])
        tn_fp, fn_tp = ref["vs-public-sms-v2-"+name]["confusion_matrix"]
        assert errors.count("FP") == tn_fp[1] and errors.count("FN") == fn_tp[0]
        for item in entry["stress"].values():
            assert 0 <= item["flips"] <= item["n"] <= 454
    assert fromstring(diagram(data)).tag.endswith("svg")
    assert diagram(data) == (DOCS / "reliability.svg").read_text("utf8").strip()
    device = data["phobert_device"]
    path = "diagnostics-v2.json" if device == "cpu" else "diagnostics-v2-cuda.json"
    if (ART / path).exists() and (ART / "v2-phobert-73/phobert_metrics.json").exists():
        assert aggregate(device) == data
