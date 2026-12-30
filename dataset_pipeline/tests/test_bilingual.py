import json
from pathlib import Path

import pytest

from dataset_pipeline import bilingual as bi, field, field_sms
from dataset_pipeline.public_sms import similar_pairs


def test_close_prevents_new_intake(tmp_path, monkeypatch):
    monkeypatch.setattr(field, "ROOT", tmp_path.resolve())
    assert field.main(["init", "unit"]) == field.main(["close", "unit"]) == 0
    study = field.load_study(field.ROOT / "unit")
    with pytest.raises(field_sms.FieldError):
        field.collect(study)
    assert not study["records"]


def test_sparse_prefix_matches_all_pairs():
    text = "technical test for the sparse similarity implementation"
    keys = ["short", text, text + " a", text + " b", text + " c"]
    assert similar_pairs(keys, threshold=.65, query_count=2) == [
        pair for pair in similar_pairs(keys, threshold=.65) if pair[0] < 2]


def test_isolation_blocks_prior_variants_and_conflicts():
    rows, removed = bi.isolate([
        ("dữ liệu kiểm thử", "scam"), ("mã riêng", "legitimate"), ("ma rieng", "scam"),
        ("token alpha", "legitimate"), ("token alpha", "legitimate")], ["du lieu kiem thu"])
    assert removed == {"prior": 1, "conflict": 2, "duplicates": 1}
    assert len(rows) == 1 and rows[0]["text"] == "token alpha"


def test_bilingual_validation_report():
    docs = Path(__file__).resolve().parents[2] / "docs"
    report = json.loads((docs / "BILINGUAL.json").read_text("utf8"))
    lock = json.loads((docs / "V3_SELECTION.json").read_text("utf8"))
    assert report["archive"] == bi.ZIP_SHA
    assert report["v3_fingerprint"] == lock["linear"]["model_digest"]
    assert report["v3_manifest"] == bi.adapt.V3_MANIFEST
    split = report["english_split"]
    assert sum(p["groups"] for p in split.values()) + sum(report["removed"].values()) == 5574
    scores = report["validation"]
    assert report["selected"] == bi.select(scores)
    for model in scores.values():
        assert set(model) == {"old_dev", "dev", "en_dev"}
        for part, n in (("old_dev", 452), ("dev", 712), ("en_dev", split["validation"]["groups"])):
            result = model[part]
            (tn, fp), (fn, tp) = result["matrix"]
            assert tn + fp + fn + tp == n
            assert result["macro_f1"] == pytest.approx(
                tn / (2 * tn + fp + fn) + tp / (2 * tp + fp + fn))
            for key, count in (("n", n), ("fp", fp), ("fn", fn)):
                assert sum(b[key] for b in result["length"].values()) == count
    for name in bi.VARIANTS:
        scores[name]["old_dev"]["macro_f1"] = 0
    assert bi.select(scores) is None
