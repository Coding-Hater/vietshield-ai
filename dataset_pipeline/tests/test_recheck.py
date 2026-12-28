import pytest

from dataset_pipeline.recheck import bootstrap, choose_thresholds


def test_thresholds_only_use_given_scores():
    labels = ["legitimate"] * 3 + ["scam"] * 20
    result = choose_thresholds([.51, .51, .51] + [.37] + [.9] * 19 + [.9],
                               labels + ["scam"])
    assert result["low"] == .5
    assert result["high"] == .52
    assert result["above"] == [20, 20]
    with pytest.raises(ValueError):
        choose_thresholds([.6], ["scam"])


def test_paired_bootstrap_retains_groups():
    rows = [{"group_id": "same", "label": value} for value in ("scam", "legitimate")]
    good = [row["label"] for row in rows]
    assert bootstrap(rows, good, good, 100) == [0, 0]
    assert bootstrap(rows, good[::-1], good, 100) == [1, 1]
