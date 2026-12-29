"""Fixture tối thiểu cho logic lọc, không dùng các chuỗi kiểm thử để báo cáo."""
from zipfile import ZipFile

import pytest

from dataset_pipeline import external_sms as external


def test_overlap_removes_entire_linked_component():
    rows = [("thông tin mẫu dài", 1, "same"),
            ("văn bản khác hẳn", 0, "same"),
            ("nội dung kiểm thử", 0, "")]
    picked, counts = external.select_groups(["THÔNG TIN MẪU DÀI!"], rows)
    assert [r[0] for r in picked] == [rows[-1][0]]
    assert counts["linked_to_original"] == 2


def test_near_match_and_conflicting_labels_are_excluded():
    ref = "một hai ba bốn năm sáu bảy tám chín mười mười một mười hai"
    rows = [(ref + " a", 1, ""), ("a b c", 0, ""), ("a b c!", 1, "")]
    picked, counts = external.select_groups([ref], rows)
    assert not picked
    assert counts["linked_to_original"] == 1
    assert counts["label_conflict"] == 2


def test_limit_is_reproducible_and_counts_conserve_rows():
    rows = [("đoạn một", 0, ""), ("đoạn hai", 1, ""), ("đoạn hai", 1, ""),
            ("bỏ qua", None, ""), ("", 0, ""), ("từ", 0, "")]
    picked, counts = external.select_groups([], rows, limit=1)
    assert len(picked) == 1
    assert (picked, counts) == external.select_groups([], reversed(rows), limit=1)
    assert counts == {"above_cap": 1, "uncertain": 1, "empty_or_too_long": 1,
                      "preprocessing_rejected": 1, "same_group": 1}


def test_archive_mismatch_fails_before_parsing(tmp_path, monkeypatch):
    monkeypatch.setattr(external, "EXTERNAL", tmp_path)
    folder, member, _ = external.PACKS["spam"]
    (tmp_path / folder).mkdir()
    with ZipFile(tmp_path / folder / "source.zip", "w") as archive:
        archive.writestr(member, b"invalid")
    with pytest.raises(ValueError, match="mã băm"):
        list(external.read_pack("spam"))


def test_risk_and_binary_cutoffs_are_separate():
    truth = ["legitimate", "scam"]
    report = external.summarize(truth, truth, [.45, .70], external.BASELINE_V2)
    assert report["matrix"] == [[1, 0], [0, 1]]
    assert report["risk_counts"]["medium"] == [1, 0]
    assert report["risk_counts"]["high"] == [0, 1]
    with pytest.raises(ValueError):
        external.summarize(truth[:1], truth[:1], [.4], external.BASELINE_V2)
