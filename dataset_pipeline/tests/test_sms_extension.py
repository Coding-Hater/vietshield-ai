from collections import Counter

import pytest

from dataset_pipeline import sms_extension as ext
from dataset_pipeline import multiseed as ms
from dataset_pipeline import reported_sms as sms
from dataset_pipeline.adapt_data import digest, encode

LOCK_SHA = "db36b2d07fd6dcdb921d481aabf34ccb5db6c906db9dd7c73f828d8d3d933537"


def test_extension_blocks_prior_through_campaign_and_masked_variant():
    # Chuỗi kiểm thử kỹ thuật, không dùng trong đánh giá.
    catalog = [{"id": k, "group": "test", "label": "scam", "grade": "A"} for k in "ab"]
    prior = ["[URL] dữ liệu kiểm thử cho thuật toán gộp nhóm [NUM]"]
    current = {"a": "du lieu kiem thu cho thuat toan gop nhom moi", "b": "chuỗi khác"}
    assert sms.screen(catalog, current, prior)[0]
    rows, decisions = sms.screen(catalog, current, prior, extension=True)
    assert rows == []
    assert set(decisions.values()) == {"linked_to_prior"}


def test_extension_prefers_grade_a_and_excludes_disagreement():
    catalog = [{"id": k, "group": k, "label": "scam", "grade": grade}
               for k, grade in zip("ab", "BA", strict=True)]
    texts = {"a": "kiểm thử liên kết giữa các nhóm khác nhau [URL]",
             "b": "kiem thu lien ket giua cac nhom khac nhau [NUM] moi"}
    rows, decisions = sms.screen(catalog, texts, [], extension=True)
    assert [r["id"] for r in rows] == ["b"]
    assert decisions == {"a": "redundant", "b": "selected"}
    catalog[0]["label"] = "legitimate"
    assert sms.screen(catalog, texts, [], extension=True)[1] == dict.fromkeys("ab", "conflict")


@pytest.mark.parametrize("changes", [
    {"grade": "C"}, {"channel": "chat"}, {"label": "spam"}, {"evidence": " "},
    {"source": "https://amp.example.org/story#page=2"},
])
def test_bad_evidence_or_reused_source(changes):
    old = [{"id": "M", "source": "https://example.org/story/"}]
    row = ms.public_json(ext.CATALOG)[0]
    with pytest.raises(ValueError):
        ext.validate_catalog([{**row, **changes}], old)


def test_lock_precedes_prediction(tmp_path, monkeypatch):
    monkeypatch.setattr(ext, "OUTPUT", tmp_path / "result.json")
    monkeypatch.setattr(ms, "check_selections", lambda: pytest.fail("Chưa được nạp mô hình"))
    with pytest.raises(ValueError, match="khóa"):
        ext.evaluate("0" * 64)
    assert not ext.OUTPUT.exists()


def test_public_extension_lock_and_coverage():
    lock, pilot = ext.verify_lock(LOCK_SHA)
    assert lock["pilot_lock_sha256"] == digest(encode(ms.public_json(ms.LOCK)))
    old = ms.public_json(sms.CATALOG)
    catalog = ms.public_json(ext.CATALOG)
    ext.validate_catalog(catalog, old)
    split = ms.public_json(ext.SPLIT)
    assert {r["id"] for r in catalog} == set(split["decisions"])
    assert split["prior_rows"]["reported-sms-v1"] == len(old) > pilot["groups"]
    assert Counter(split["decisions"].values()) == split["counts"]
    selected = [r for r in catalog if split["decisions"][r["id"]] == "selected"]
    assert len({r["group"] for r in selected}) == len(selected) == split["groups"]
    assert ext.coverage(selected) == split["coverage"]
    assert Counter(r["label"] for r in selected) == split["labels"]
    assert all("text" not in r and "message" not in r for r in catalog)


def test_merge_recomputes_f1_not_mean_and_handles_no_alerts():
    score = ext.combined_score([[1, 0], [0, 1]], [[0, 3], [3, 0]])
    assert score["matrix"] == [[1, 3], [3, 1]]
    assert score["macro_f1"] == pytest.approx(.25)
    assert ext.combined_score([[1, 0], [2, 0]], [[1, 0], [1, 0]])["positive_precision"] == 0


def test_review_corrects_campaign_without_changing_labels_or_transcripts():
    lock, _ = ext.verify_lock("095aa0671f1bc4533775d4cca42237cef7f7d873d645c6edc9f222b0ea0ca57b", reviewed=True)
    original = ms.public_json(ext.SPLIT)
    revised = ms.public_json(ext.paths(True)[1])
    assert lock["evaluation_manifest_sha256"] == digest(encode(revised))
    assert original["transcripts_sha256"] == revised["transcripts_sha256"]
    assert original["prior_sha256"] == revised["prior_sha256"]
    assert revised["decisions"] == {**original["decisions"], "N07": "redundant"}
    catalog = ext.load_catalog(True)
    ext.validate_catalog(catalog, ms.public_json(sms.CATALOG))
    assert [r["id"] for r in catalog if r["group"] == "transfer"] == ["N06", "N07"]
    assert all(r["group"].isascii() and r["group"].isalpha() for r in catalog)
    assert [r["label"] for r in catalog] == [r["label"] for r in ext.load_catalog(False)]
    selected = [r for r in catalog if revised["decisions"][r["id"]] == "selected"]
    assert ext.coverage(selected) == revised["coverage"]
    assert Counter(r["label"] for r in selected) == revised["labels"]
    assert len(selected) == len({r["group"] for r in selected}) == revised["groups"]
    with pytest.raises(ValueError, match="khóa"):
        ext.verify_lock(LOCK_SHA, reviewed=True)


@pytest.mark.parametrize("reviewed", [False, True])
def test_published_extension_recomputes_each_pair_and_checks_slices(reviewed):
    name = "SMS_EXTENSION_R1_RESULTS.json" if reviewed else "SMS_EXTENSION_RESULTS.json"
    result = ms.public_json(ms.DOCS / name)
    expected = ("a3c0d7447f4c39e9eb8e8cc0f3c667b2052eac740aa6305434c087d6a6d7ef7b" if reviewed
                else ms.public_json(ext.REVIEW)["initial_result_sha256"])
    assert digest(encode(result)) == expected
    lock, pilot = ext.verify_lock(result["lock_sha256"], reviewed)
    split = ms.public_json(ext.paths(reviewed)[1])
    new, combined = result["new"], result["combined"]
    assert new["groups"] == split["groups"]
    assert new["positive"] == split["labels"]["scam"]
    for key in ("positive", "groups"):
        assert combined[key] == new[key] + pilot[key]
    for family in ms.FAMILIES:
        fresh = new[family]
        assert combined[family] == ext.combine(pilot[family]["pairs"], fresh["pairs"])
        low, high = fresh["mean_macro_f1_delta_ci95"]
        assert -1 <= low <= high <= 1
        assert set(fresh["slices"]) == set(lock["slices"])
        for wave in (new, combined):
            pairs = wave[family]["pairs"]
            assert ms.summarize(pairs) == wave[family]["summary"]
            for seed, pair in pairs.items():
                for version, score in pair.items():
                    (tn, fp), (fn, tp) = score["matrix"]
                    assert tn + fp == wave["groups"] - wave["positive"]
                    assert tp + fn == wave["positive"]
                    assert score["accuracy"] == pytest.approx((tn + tp) / wave["groups"])
                    assert score["positive_precision"] == pytest.approx(tp / (tp + fp) if tp + fp else 0)
                    assert score["positive_recall"] == pytest.approx(tp / (tp + fn))
                    assert score["positive_f1"] == pytest.approx(2 * tp / (2 * tp + fp + fn))
                    assert score["macro_f1"] == pytest.approx(
                        tn / (2 * tn + fp + fn) + tp / (2 * tp + fp + fn))
                    if wave is new:
                        for key, value in lock["slices"].items():
                            subset = fresh["slices"][key][seed][version]
                            counts = split["coverage"][key][value]
                            assert list(map(sum, subset)) == [counts[c] for c in ext.LABELS]
                            for row, total in zip(subset, score["matrix"], strict=True):
                                assert all(0 <= n <= m for n, m in zip(row, total, strict=True))


def test_bilingual_summary_and_detailed_report():
    result = ms.public_json(ms.DOCS / "SMS_EXTENSION_R1_RESULTS.json")
    pilot = ms.public_json(ms.DOCS / "MULTISEED_RESULTS.json")
    detail = (ms.DOCS / "SMS_EXTENSION.md").read_text("utf8")
    for family, title in (("linear", "TF-IDF"), ("phobert", "PhoBERT")):
        columns = []
        for wave in (pilot, result["new"], result["combined"]):
            summary = wave[family]["summary"]
            columns.append(" → ".join(f"{summary['macro_f1'][v]['mean']:.2%}" for v in ("v2", "v3")))
            if wave is pilot:
                continue
            for v in ("v2", "v3"):
                fields = [summary[m][v] for m in ("macro_f1", "positive_precision",
                                                  "positive_recall", "accuracy")]
                row = " | ".join(f"{x['mean']*100:.2f} ± {x['sample_sd']*100:.2f}%" for x in fields)
                assert f"| {title} {v} | {row.replace('.', ',')} |" in detail
        for path, decimal in (("README.md", ","), ("README.en.md", ".")):
            readme = (ms.DOCS.parent / path).read_text("utf8")
            assert "(docs/SMS_EXTENSION.md)" in readme
            assert f"| {title} | " + " | ".join(columns).replace(".", decimal) + " |" in readme
