"""Đối chiếu bản chia, lựa chọn và thống kê đã công bố, không cần các SMS."""
import json

import pytest

from dataset_pipeline import adapt
from dataset_pipeline.adapt_data import PARTITIONS, digest, encode
from dataset_pipeline.external_sms import LIMIT, PACKS, SEED
from dataset_pipeline.public_sms import SOURCE_SHA256


def report(name):
    return json.loads((adapt.ROOT / "docs" / f"V3_{name}.json").read_text("utf8"))


def assert_metrics(result, part):
    (tn, fp), (fn, tp) = result["matrix"]
    assert all(type(n) is int and n >= 0 for n in (tn, fp, fn, tp))
    assert tn + fp == part["labels"]["legitimate"]
    assert tp + fn == part["labels"]["scam"]
    assert result["positive_precision"] == pytest.approx(tp / (tp + fp) if tp + fp else 0)
    assert result["positive_recall"] == pytest.approx(tp / (tp + fn))
    assert result["accuracy"] == pytest.approx((tn + tp) / part["rows"])
    assert result["positive_f1"] == pytest.approx(2 * tp / (2 * tp + fp + fn))
    assert result["macro_f1"] == pytest.approx(tn / (2 * tn + fp + fn) + tp / (2 * tp + fp + fn))


def test_source_partitions_match_v2_and_prior_group_exclusions():
    split = report("SPLIT")
    assert split["seed"] == SEED
    assert split["original_sha256"] == SOURCE_SHA256
    assert split["pack_sha256"] == {k: v[2] for k, v in PACKS.items()}
    for key in (adapt.BASELINE_V2, adapt.PHOBERT_V2):
        assert split["v2_sha256"] == adapt.RELEASES[key]["dataset_sha256"]
    parts = split["partitions"]
    assert set(parts) == set(PARTITIONS)
    assert [parts[k]["rows"] for k in ("old_train", "old_dev")] == [1357, 452]
    assert split["prior_groups_reserved"] == LIMIT
    assert split["candidate_groups"] + LIMIT == 4060
    remaining = split["candidate_groups"] - sum(split["excluded"].values())
    assert remaining == sum(parts[k]["rows"] for k in ("train", "dev", "confirmation"))
    for key, part in parts.items():
        assert sum(part["labels"].values()) == part["rows"]
        if not key.startswith("old_"):
            assert part["groups"] == part["rows"]
    assert len({p["sha256"] for p in parts.values()}) == len(parts)


def test_validation_decisions_and_ngram_diagnostics(tmp_path):
    split, choice, audit = report("SPLIT"), report("SELECTION"), report("AUDIT")
    assert digest(encode(split)) == choice["manifest_sha256"]
    assert audit["split"] == "dev"
    # Khôi phục LF sau khi Git chuyển đổi xuống dòng trên Windows.
    path = tmp_path / "selection.json"
    path.write_bytes(encode(choice))
    assert adapt.read_selection(path, audit["selection_sha256"]) == choice
    for kind in ("linear", "phobert"):
        for score in choice[kind]["scores"].values():
            for part in ("old_dev", "dev"):
                assert_metrics(score[part], split["partitions"][part])
    for key in ("v2", choice["linear"]["selected"]):
        matrix = choice["linear"]["scores"][key]["dev"]["matrix"]
        assert audit[key]["matrix"] == matrix
        for group, values in zip(("negative", "positive"), matrix, strict=True):
            sample = audit[key][group]
            assert 0 <= sample["median_known_ngram_fraction"] <= 1
            assert sample["count"] == sum(values)
            assert sample["predicted_positive"] == values[1]


def test_confirmation_links_to_locked_selection_and_same_holdout():
    split, choice, final = report("SPLIT"), report("SELECTION"), report("CONFIRMATION")
    part = split["partitions"]["confirmation"]
    assert final["selection_sha256"] == digest(encode(choice))
    assert final["manifest_sha256"] == digest(encode(split))
    assert final["seed"] == SEED
    assert final["bootstrap_repeats"] == 10_000
    assert final["cutoff"] == choice["cutoff"] == .5
    assert final["rows"] == part["groups"]
    assert final["positives"] == part["labels"]["scam"]
    for family in ("linear", "phobert"):
        result = final[family]
        assert result["choice"] == choice[family]["selected"]
        for version in ("v2", "selected"):
            assert_metrics(result[version], part)
        delta = result["selected"]["macro_f1"] - result["v2"]["macro_f1"]
        assert result["macro_f1_delta"] == pytest.approx(delta)
        low, high = result["delta_ci95"]
        assert -1 <= low <= high <= 1
    linear = final["linear"]
    common = linear["common_support"]
    missing = list(linear["zero_vectors"].values())
    assert max(missing) <= final["rows"] - common["rows"] <= sum(missing)
    assert 0 <= final["positives"] - common["positives"] <= final["rows"] - common["rows"]
    for key in ("v2", "selected"):
        assert_metrics(common[key], {
            "rows": common["rows"],
            "labels": {"scam": common["positives"], "legitimate": common["rows"] - common["positives"]},
        })
        for full_row, shared_row in zip(linear[key]["matrix"], common[key]["matrix"], strict=True):
            assert all(a >= b for a, b in zip(full_row, shared_row, strict=True))
    difference = common["selected"]["macro_f1"] - common["v2"]["macro_f1"]
    assert common["macro_f1_delta"] == pytest.approx(difference)


def test_both_readmes_show_the_locked_holdout_comparison():
    final = report("CONFIRMATION")
    for name, decimal in (("README.md", ","), ("README.en.md", ".")):
        content = (adapt.ROOT / name).read_text("utf8")
        assert "(docs/ADAPTATION.md)" in content
        for family in ("linear", "phobert"):
            for version in ("v2", "selected"):
                f1 = final[family][version]["macro_f1"]
                assert format(f1, ".2%").replace(".", decimal) in content
