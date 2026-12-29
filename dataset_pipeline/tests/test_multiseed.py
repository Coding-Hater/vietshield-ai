"""Fixture kỹ thuật riêng. Không dùng tin nhắn thật khi chạy CI."""
import json
from collections import Counter

import pytest

from dataset_pipeline import adapt, multiseed as ms, reported_sms as sms
from dataset_pipeline.adapt_data import digest, encode
from dataset_pipeline.experiment_data import LABELS
from dataset_pipeline.public_sms import similar_pairs


def entry(key, group, label=1):
    return {"id": key, "group": group, "label": LABELS[label]}


def test_screen_blocks_entire_campaign_and_accent_variants():
    catalog = [entry("a", "one"), entry("b", "one"), entry("c", "two"),
               entry("d", "three", 0), entry("e", "four", 0)]
    text = {"a": "kiem tra bo dau", "b": "thành viên cùng nhóm", "c": "câu khác",
            "d": "hôm nay có mưa", "e": "hom nay co mua"}
    rows, audit = sms.screen(catalog, text, ["kiểm tra bỏ dấu"])
    assert audit["a"] == audit["b"] == "linked_to_prior"
    assert {audit["d"], audit["e"]} == {"selected", "redundant"}
    assert len(rows) == len({r["group_id"] for r in rows}) == 2
    assert sms.screen(catalog, text, ["kiểm tra bỏ dấu"]) == (rows, audit)


def test_conflicts_and_unknown_transcripts():
    catalog = [entry("a", "one"), entry("b", "two", 0)]
    texts = {"a": "câu trùng", "b": "câu trùng"}
    assert sms.screen(catalog, texts, []) == ([], {"a": "conflict", "b": "conflict"})
    with pytest.raises(ValueError, match="danh sách"):
        sms.screen(catalog, {"a": "thiếu tin"}, [])


def test_matching_agrees_with_original_trigram_algorithm():
    base = "trùng mẫu câu dài hơn hai mươi bốn ký tự để kiểm tra đối chiếu gần trùng"
    prior = [base, "mẫu ngắn"]
    keys = [base, base + " a", "mẫu ngắn", "dòng hoàn toàn khác không có điểm chung"]
    near = {j - len(prior) for i, j in similar_pairs(prior + keys) if i < len(prior) <= j}
    assert near == {0, 1}
    assert sms.touches_prior(keys, prior) == near | {2}


def test_holdout_checks_manifest_and_rows(tmp_path):
    payload = encode([{"label": LABELS[0], "group_id": "g1"}])
    manifest = encode({"groups": 1, "labels": {LABELS[0]: 1}, "rows_sha256": digest(payload)})
    (tmp_path / "manifest.json").write_bytes(manifest)
    (tmp_path / "rows.json").write_bytes(payload)
    assert sms.read_holdout(digest(manifest), tmp_path) == json.loads(payload)
    with pytest.raises(ValueError, match="manifest"):
        sms.read_holdout("0" * 64, tmp_path)
    (tmp_path / "rows.json").write_bytes(b"[]")
    with pytest.raises(ValueError, match="đã thay đổi"):
        sms.read_holdout(digest(manifest), tmp_path)


def test_interval_resamples_same_groups_for_both_versions_and_all_seeds():
    y = [LABELS[i % 2] for i in range(12)]
    rows = [{"group_id": str(i), "label": label} for i, label in enumerate(y)]
    wrong = list(y)
    wrong[1] = LABELS[0]
    wrong[4] = LABELS[1]
    paired = {17: (wrong, y), 42: (y, y), 73: (y, wrong)}
    assert ms.paired_interval(rows, paired, 100) == [0., 0.]
    report = ms.compare(rows, paired)
    assert report["summary"]["macro_f1"]["delta"]["mean"] == 0
    assert report["summary"]["macro_f1"]["delta"]["sample_sd"] > 0
    assert ms.describe([0., 1., 2.]) == {"mean": 1., "sample_sd": 1.}
    assert ms.paired_interval(rows, {s: (y[::-1], y) for s in ms.SEEDS}, 100) == [1., 1.]
    with pytest.raises(ValueError, match="thiếu seed"):
        ms.summarize({"17": {}})


def test_wrong_lock_rejected_before_loading_models_or_data(tmp_path, monkeypatch):
    monkeypatch.setattr(ms, "check_selections", lambda: {})
    monkeypatch.setattr(ms, "build_lock", lambda selections: {"a": 1})
    monkeypatch.setattr(ms, "public_json", lambda path: {"a": 1})
    monkeypatch.setattr(ms, "read_holdout", lambda *args: pytest.fail("Đọc tập trước khi khóa"))
    monkeypatch.setattr(adapt, "Encoder", lambda: pytest.fail("Đọc mô hình trước khi khóa"))
    with pytest.raises(ValueError, match="mã băm"):
        ms.evaluate("0" * 64, tmp_path / "result.json")
    output = tmp_path / "result.json"
    output.write_text("{}", encoding="utf8")
    with pytest.raises(ValueError, match="Đã có"):
        ms.evaluate("0" * 64, output)


def test_model_choice_is_bound_to_seed(tmp_path):
    selection = ms.public_json(ms.DOCS / "V3_SELECTION.json")
    payload = encode(selection)
    path = tmp_path / "selection.json"
    path.write_bytes(payload)
    with pytest.raises(ValueError, match="giao thức"):
        adapt.read_selection(path, digest(payload), 17)


def test_published_split_and_no_transcripts():
    catalog = ms.public_json(sms.CATALOG)
    split = ms.public_json(ms.DOCS / "REPORTED_SMS_SPLIT.json")
    assert digest(encode(catalog)) == split["catalog_sha256"]
    assert split["prior_sha256"]["original"] == sms.SOURCE_SHA256
    for name, pack in sms.PACKS.items():
        assert split["prior_sha256"][name] == pack[2]
    assert all(set(s) == {"id", "group", "source", "topic", "label"} for s in catalog)
    assert len(catalog) == len(split["decisions"]) == sum(split["counts"].values())
    assert {s["id"] for s in catalog} == split["decisions"].keys()
    assert Counter(split["decisions"].values()) == split["counts"]
    chosen = [s for s in catalog if split["decisions"][s["id"]] == "selected"]
    assert len({s["group"] for s in chosen}) == len(chosen) == split["groups"]
    assert Counter(s["label"] for s in chosen) == split["labels"]


def load_published_locks(tmp_path):
    lock = ms.public_json(ms.LOCK)
    assert lock["seeds"] == list(ms.SEEDS) == [17, 42, 73]
    assert lock["cutoff"] == .5
    assert lock["bootstrap_seed"] == 42
    assert lock["bootstrap_repeats"] == adapt.REPEATS == 10000
    assert lock["training_manifest_sha256"] == adapt.V3_MANIFEST
    assert lock["v2_phobert_sha256"] == {str(s): adapt.V2_WEIGHTS[s] for s in ms.SEEDS}
    split = ms.public_json(ms.DOCS / "REPORTED_SMS_SPLIT.json")
    assert digest(encode(split)) == lock["evaluation_manifest_sha256"]
    selections = {}
    for seed in ms.SEEDS:
        suffix = "" if seed == 42 else f"_{seed}"
        path = tmp_path / f"{seed}.json"
        path.write_bytes(encode(ms.public_json(ms.DOCS / f"V3_SELECTION{suffix}.json")))
        choice = adapt.read_selection(path, lock["selection_sha256"][str(seed)], seed)
        assert choice["manifest_sha256"] == adapt.V3_MANIFEST
        pho = choice["phobert"]
        assert (pho["learning_rate"], pho["epochs"], pho["batch_size"]) == (1e-5, 2, 8)
        assert pho["max_tokens"] == 128
        for kind in ms.FAMILIES:
            trials = choice[kind]["scores"]
            for trial in trials.values():
                for name, n in (("old_dev", 452), ("dev", 712)):
                    assert sum(map(sum, trial[name]["matrix"])) == n
        selections[seed] = choice
    return lock, selections, split


def test_published_validation_selections(tmp_path):
    _, selections, _ = load_published_locks(tmp_path)
    summary = ms.validation_summary(selections)
    for family in ms.FAMILIES:
        old = summary[family]["old_dev"]
        assert old["v3"]["mean"] >= old["v2"]["mean"] - adapt.MAX_DROP
        assert 0 <= summary[family]["dev"]["v3"]["mean"] <= 1


def test_paired_report_metrics_and_bilingual_summary(tmp_path):
    lock, selections, split = load_published_locks(tmp_path)
    result = ms.public_json(ms.DOCS / "MULTISEED_RESULTS.json")
    assert digest(encode(lock)) == result["lock_sha256"]
    assert ms.validation_summary(selections) == result["validation_macro_f1"]
    assert result["groups"] == split["groups"]
    assert result["positive"] == split["labels"]["scam"]
    for kind in ms.FAMILIES:
        comparisons = result[kind]
        assert ms.summarize(comparisons["pairs"]) == comparisons["summary"]
        low, high = comparisons["mean_macro_f1_delta_ci95"]
        assert -1 <= low <= high <= 1
        for pair in comparisons["pairs"].values():
            for score in pair.values():
                (tn, fp), (fn, tp) = score["matrix"]
                assert tn + fp == split["labels"]["legitimate"]
                assert fn + tp == result["positive"]
                assert score["accuracy"] == pytest.approx((tn + tp) / result["groups"])
                assert score["positive_recall"] == pytest.approx(tp / (tp + fn))
                assert score["positive_precision"] == pytest.approx(tp / (tp + fp) if tp + fp else 0)
                assert score["positive_f1"] == pytest.approx(2 * tp / (2 * tp + fp + fn))
                assert score["macro_f1"] == pytest.approx(
                    tn / (2 * tn + fp + fn) + tp / (2 * tp + fp + fn))
        for name, decimal in (("README.md", ","), ("README.en.md", ".")):
            content = (adapt.ROOT / name).read_text("utf8")
            assert "(docs/MULTISEED.md)" in content
            for version in ("v2", "v3"):
                avg = comparisons["summary"]["macro_f1"][version]["mean"]
                assert format(avg, ".2%").replace(".", decimal) in content
