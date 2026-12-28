import json
from pathlib import Path

import pytest

from dataset_pipeline.experiment_data import (
    check_baseline,
    group_errors,
    read_experiment_release,
)
from dataset_pipeline.phobert import segment_message

ROOT = Path(__file__).resolve().parents[2]
RELEASE = ROOT / "data/releases/vs-public-sms-v1"
BASELINE_REPORT = ROOT / "artifacts/vs-public-sms-v1-baseline/baseline_metrics.json"


def test_hosted_manifest_gate_runs_before_reading_a_csv(tmp_path):
    (tmp_path / "manifest.json").write_text(
        '{"manifest_version":1,"colab_allowed":false}', encoding="utf-8"
    )

    with pytest.raises(ValueError, match="chưa được phép chạy trên Colab"):
        read_experiment_release(tmp_path, hosted=True)


@pytest.mark.skipif(
    not (RELEASE / "dataset.csv").is_file() or not BASELINE_REPORT.is_file(),
    reason="cần bản phát hành và báo cáo baseline thật ngoài Git",
)
def test_actual_release_and_baseline_use_the_same_test_rows():
    manifest, partitions = read_experiment_release(RELEASE)
    baseline = json.loads(BASELINE_REPORT.read_text(encoding="utf-8"))

    metrics = check_baseline(manifest, baseline)
    assert 0 <= metrics["positive_f1"] <= 1
    assert len(partitions["test"]) == sum(sum(row) for row in baseline["test"]["confusion_matrix"])

    baseline["dataset_sha256"] = "0" * 64
    with pytest.raises(ValueError, match="dataset_sha256"):
        check_baseline(manifest, baseline)


def test_group_errors_only_outputs_counts():
    metadata = [
        {"group_id": "g1", "label": "scam"},
        {"group_id": "g2", "label": "scam"},
        {"group_id": "g2", "label": "legitimate"},
    ]
    counts = group_errors(metadata, ["legitimate", "scam", "legitimate"])

    assert counts["single_message"] == {
        "groups": 1, "groups_with_error": 1, "messages": 1, "errors": 1,
    }
    assert counts["multiple_messages"] == {
        "groups": 1, "groups_with_error": 0, "messages": 2, "errors": 0,
    }


def test_segmenter_joins_sentences_without_losing_word_boundaries():
    class Segmenter:
        def word_segment(self, text):
            assert text == "A B"
            return ["A_A", "B"]

    assert segment_message(Segmenter(), "A B") == "A_A B"
