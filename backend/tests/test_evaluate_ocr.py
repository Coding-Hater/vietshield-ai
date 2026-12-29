import pytest
from fastapi import HTTPException

import evaluate_ocr as ocr


def test_distance_with_unicode_whitespace_and_missing_prediction():
    stats = ocr.metrics([("Café", "Cafe\u0301"), ("a   b", "a x b"), ("chữ", "")])
    assert stats["unreadable"] == 1
    assert stats["cer"] == pytest.approx(5 / 10)
    assert stats["wer"] == pytest.approx(2 / 4)
    assert ocr.distance("ab", "ac") == 1
    with pytest.raises(ValueError):
        ocr.metrics([(" ", "invalid")])


def test_missing_runtime_is_not_a_recognition_error(monkeypatch):
    def fail(*args):
        raise HTTPException(503)
    monkeypatch.setattr(ocr, "extract", fail)
    with pytest.raises(HTTPException):
        list(ocr.read_images([("a", b"", "PNG")]))


@pytest.mark.parametrize("name,permission", [("../input.jpg", "yes"), ("input.jpg", "no")])
def test_local_ocr_input_requires_permission_and_safe_filename(tmp_path, monkeypatch, name, permission):
    monkeypatch.setattr(ocr, "ROOT", tmp_path)
    folder = tmp_path / "data/private/ocr"
    folder.mkdir(parents=True)
    (folder / "approved.csv").write_text(
        "file,reference,research,privacy_review,permission_ref\n"
        f"{name},title,{permission},approved,review1\n", encoding="utf8")
    with pytest.raises(ValueError):
        list(ocr.approved_images())
