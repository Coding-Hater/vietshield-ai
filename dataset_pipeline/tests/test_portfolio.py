import json
from pathlib import Path

import pytest

import demo
from dataset_pipeline.ablation import augment
from dataset_pipeline.policy import BASELINE_V2, PHOBERT_V2, measure

DOCS = Path(__file__).resolve().parents[2] / "docs"


def test_download_is_explicit_and_never_overwrites(tmp_path, monkeypatch):
    path = tmp_path / "source.csv"
    monkeypatch.setattr(demo, "urlopen", lambda *a, **kw: pytest.fail("unexpected network"))
    with pytest.raises(ValueError):
        demo.ensure_source(path, False)
    path.write_bytes(b"wrong")
    with pytest.raises(ValueError):
        demo.ensure_source(path, True)
    assert path.read_bytes() == b"wrong"


def test_augmentation_weights_and_alignment():
    x, y, weights = augment(["Đã gửi", "ok"], [0, 1])
    assert x == ["Đã gửi", "ok", "Da gui", "ok"]
    assert y == [0, 1, 0, 1]
    assert sum(weights) == 2


def test_risk_buckets():
    assert measure([.39, .4, .64], ["legitimate", "scam", "scam"], (.4, .64)) == {
        "low": [1, 0], "medium": [0, 1], "high": [0, 1]
    }
    with pytest.raises(ValueError):
        measure([float("nan")], ["scam"], (.4, .64))


def test_fixed_policy_matches_release():
    audit = json.loads((DOCS / "RECHECK_V2.json").read_text("utf8"))
    results = json.loads((DOCS / "POLICY.json").read_text("utf8"))
    assert results["dataset_sha256"] == audit["dataset_sha256"]
    for name in (BASELINE_V2, PHOBERT_V2):
        val = audit[name]["validation"]
        assert results[name]["thresholds"] == [val["low"], val["high"]]
        counts = results[name]["counts"].values()
        assert [sum(c) for c in zip(*counts)] == [sum(row) for row in audit[name]["confusion_matrix"]]
