from pathlib import Path

import pytest

from dataset_pipeline.experiment_data import read_experiment_release
from dataset_pipeline.privacy import mask_public_text
from dataset_pipeline.public_sms_v2 import V1_SHA, check_groups


@pytest.mark.parametrize("text,old", [
    ("Em gui roi.Anh xem nhe", "Em gui [URL] xem nhe"),
    ("đường Trần Hưng Đạo", "đường [PERSONAL]"),
    ("Hẹn ở phố Nguyễn Huệ nhé", "Hẹn ở phố [PERSONAL] nhé"),
])
def test_versioned_exceptions(text, old):
    assert mask_public_text(text, legacy=True) == old
    assert mask_public_text(text) == text


@pytest.mark.parametrize("text,marker", [
    ("Mời Trần Hưng Đạo tới", "[PERSONAL]"),
    ("Gặp ở đường Trần Minh An", "[PERSONAL]"),
    ("Họ tên: Trần Hưng Đạo", "[PERSONAL]"),
    ("Địa chỉ: đường Trần Hưng Đạo", "[PERSONAL]"),
    ("Nhà 12 đường Trần Hưng Đạo", "[PERSONAL]"),
    ("Gửi đến anh@example.invalid nhé", "[EMAIL]"),
    ("Liên hệ 0900000000 nhé", "[SO_DIEN_THOAI]"),
    ("OTP: 123456", "[CODE]"),
    ("Mở example.VN để xem", "[URL]"),
    ("Mở example.Anh/path để xem", "[URL]"),
    ("Mở a.abc.Anh để xem", "[URL]"),
    ("Mở https://roi.Anh để xem", "[URL]"),
    ("Mở roi[.]Anh để xem", "[URL]"),
])
def test_keep_masking_identifiers(text, marker):
    masked = mask_public_text(text)
    assert marker in masked
    assert masked == mask_public_text(text, legacy=True)
    assert mask_public_text(masked) == masked


def test_leakage_checks():
    row = dict(text="aabbccddeeffgghhiijjkkllmmnnooppqqrrss", split="train", group_id="a")
    other = dict(row, split="test", group_id="b")
    for suffix, error in [("", "Trùng"), ("!", "Mẫu câu"), ("t", "gần trùng")]:
        with pytest.raises(ValueError, match=error):
            check_groups([row, dict(other, text=row["text"] + suffix)])


def test_real_release_alignment():
    root = Path(__file__).resolve().parents[2] / "data/releases"
    if not (root / "vs-public-sms-v2/manifest.json").exists():
        pytest.skip("Cần bản phát hành cục bộ v1 và v2")
    old, before = read_experiment_release(root / "vs-public-sms-v1")
    new, after = read_experiment_release(root / "vs-public-sms-v2")
    assert old["dataset_sha256"] == new["parent_sha256"] == V1_SHA
    assert new["colab_allowed"] is False
    for split, rows in before.items():
        changed = 0
        for a, b in zip(rows, after[split], strict=True):
            assert (a["label"], a["group_id"]) == (b["label"], b["group_id"])
            changed += a["text"] != b["text"]
        assert changed == new["changed_vs_v1"][split]
