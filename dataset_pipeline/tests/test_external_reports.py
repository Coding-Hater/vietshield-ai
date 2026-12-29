"""Kiểm tra các bảng tổng hợp trên CI mà không cần quyền đọc SMS, ảnh hoặc URL."""
import json
from pathlib import Path

import pytest

from dataset_pipeline.external_sms import LIMIT, PACKS, SEED
from dataset_pipeline.public_sms import SOURCE_SHA256
from dataset_pipeline.recheck import BASELINE_V2, PHOBERT_V2
from app.registry import RELEASES, risk_settings

ROOT = Path(__file__).resolve().parents[2]


def report(name):
    return json.loads((ROOT / "docs" / name).read_text("utf8"))


def test_external_sms_counts_and_metrics():
    result = report("EXTERNAL_SMS.json")
    assert result["source_sha256"] == SOURCE_SHA256
    assert result["seed"] == SEED
    assert result["max_groups_per_source"] == LIMIT
    assert set(result["sources"]) == set(PACKS)
    for name, sample in result["sources"].items():
        assert sample["sha256"] == PACKS[name][2]
        size = sample["evaluated"]
        assert sample["rows"] == size + sum(sample["excluded"].values())
        assert 0 < size <= LIMIT
        for version in (BASELINE_V2, PHOBERT_V2):
            assert result["dataset_sha256"] == RELEASES[version]["dataset_sha256"]
            model = sample[version]
            policy, thresholds = risk_settings(version)
            assert model["policy"] == policy
            assert model["thresholds"] == list(thresholds)
            (tn, fp), (fn, tp) = model["matrix"]
            assert fn + tp == sample["positives"]
            assert tn + fp + fn + tp == size
            assert [sum(col) for col in zip(*model["risk_counts"].values())] == [tn + fp, fn + tp]
            assert model["accuracy"] == pytest.approx((tn + tp) / size)
            assert model["positive_recall"] == pytest.approx(tp / (tp + fn))
            assert model["positive_precision"] == pytest.approx(tp / (tp + fp) if tp + fp else 0)
            assert model["macro_f1"] == pytest.approx(
                tn / (2 * tn + fp + fn) + tp / (2 * tp + fp + fn)
            )


def test_batch_audit_matches_online_inference():
    batch = report("EXTERNAL_AUDIT.json")
    expected = {"test": report("RECHECK_V2.json")[BASELINE_V2]["confusion_matrix"]}
    for name, sample in report("EXTERNAL_SMS.json")["sources"].items():
        expected[name] = sample[BASELINE_V2]["matrix"]
    for name, matrix in expected.items():
        assert batch[name]["matrix"] == matrix
        for label, row in zip(("negative", "positive"), matrix, strict=True):
            group = batch[name][label]
            assert group["count"] == sum(row)
            assert group["predicted_positive"] == row[1]
            assert 0 <= group["median_known_ngram_fraction"] <= 1


def test_url_tiers_and_rejections():
    result = report("EXTERNAL_URL.json")
    combined = result["combined"]
    counts = combined["risk_counts"]
    assert result["rows"] == sum(result["excluded"].values()) + sum(map(sum, counts.values()))
    for level, values in counts.items():
        parts = [tier["risk_counts"][level] for tier in result["by_tier"].values()]
        assert values == list(map(sum, zip(*parts)))
    (tn, fp), (fn, tp) = combined["matrix"]
    assert counts["low"] == [tn, fn]
    assert [fp, tp] == list(map(sum, zip(counts["medium"], counts["high"])))
    assert combined["precision"] == pytest.approx(tp / (tp + fp))
    assert combined["recall"] == pytest.approx(tp / (tp + fn))


def test_ui_ocr_scope_and_edit_rates():
    result = report("OCR_UI.json")
    assert result["scope"] == "ui_titles_only"
    assert result["cer"] == pytest.approx(result["character_edits"] / result["characters"])
    assert result["wer"] == pytest.approx(result["word_edits"] / result["words"])


def test_bilingual_readme_links_and_results():
    for path, decimal in [("README.md", ","), ("README.en.md", ".")]:
        content = (ROOT / path).read_text("utf8")
        for sample in report("EXTERNAL_SMS.json")["sources"].values():
            for version in (BASELINE_V2, PHOBERT_V2):
                score = sample[version]["macro_f1"]
                assert format(score, ".2%").replace(".", decimal) in content
        assert "(docs/EXTERNAL.md#sms)" in content
        assert "(docs/EXTERNAL.md#url)" in content
        assert "13" + decimal + "51%" in content
