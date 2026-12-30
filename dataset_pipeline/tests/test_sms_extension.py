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
