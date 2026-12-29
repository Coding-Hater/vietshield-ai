import os
import socket
from difflib import SequenceMatcher
from io import BytesIO
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw, ImageFont

from app.api import ocr
from app.main import app

URL = "/api/v1/urls/analyze"
OCR = "/api/v1/images/extract"
PNG = {"Content-Type": "image/png"}


@pytest.fixture
def client(monkeypatch):
    attempts = []

    def deny(*args, **kwargs):
        attempts.append(True)
        pytest.fail("Không được truy cập mạng")

    with TestClient(app) as api:
        monkeypatch.setattr(socket, "getaddrinfo", deny)
        monkeypatch.setattr(socket, "gethostbyname", deny)
        monkeypatch.setattr(socket.socket, "connect", deny)
        monkeypatch.setattr(socket.socket, "connect_ex", deny)
        yield api
    assert not attempts


@pytest.mark.parametrize("url,risk", [
    ("https://example.invalid/path?private=1", "low"),
    ("http://example.invalid", "medium"),
    ("https://vídụ.invalid", "medium"),
    ("https://[2001:db8::1]", "medium"),
    ("http://192.0.2.1", "high"),
    ("https://example.invalid@other.invalid", "high"),
    ("vietcombank-xacthuc.top", "high"),
    ("vcb-digibank.xyz", "high"),
    ("bit.ly/abc", "medium"),
    ("https://Vietcombank-XacThuc.TOP/", "high"),
    ("https://vcb-digibank.example", "high"),
    ("https://vietcombank.com.vn.example", "high"),
    ("https://notvietcombank.com.vn", "high"),
    ("https://vietcombank.com.vn", "low"),
    ("https://WWW.VIETCOMBANK.COM.VN./", "low"),
    ("https://digibankm5.vietcombank.com.vn/", "low"),
    ("https://user@vietcombank.com.vn", "high"),
    ("http://www.vietcombank.com.vn", "medium"),
    ("https://example.invalid/vietcombank?to=bit.ly", "low"),
    ("https://BIT.LY./abc", "medium"),
    ("https://t.co/a", "medium"),
    ("https://notbit.ly/abc", "low"),
    ("https://bit.ly.example/abc", "low"),
    ("https://other.xyz/", "medium"),
    ("other.top", "medium"),
    ("example.invalid", "low"),
])
def test_offline(client, url, risk):
    result = client.post(URL, json={"url": url})
    assert result.status_code == 200
    assert result.headers["cache-control"] == "no-store"
    assert url not in result.text
    assert result.json()["risk"] == risk
    assert result.json()["version"] == "url-rules-v2"
    assert bool(result.json()["signals"]) == (risk != "low")


@pytest.mark.parametrize("url", [
    "javascript:void(0)", "https://", "ftp://example.invalid", "https://a..invalid",
    "//example.invalid", "user@example.invalid", "example.invalid:80", "bad",
    "https://[::1]extra", "http://bad host.invalid", "https://a.invalid:70000",
    "https://a.invalid\\x", "https://999.999.999.999", "https://a.invalid/" + "a" * 4096,
])
def test_invalid(client, url):
    result = client.post(URL, json={"url": url})
    assert result.status_code == 422 and url not in result.text


def encode(image, fmt="PNG"):
    buffer = BytesIO()
    image.save(buffer, format=fmt)
    return buffer.getvalue()


def test_image_limits(client, monkeypatch):
    image = encode(Image.new("RGB", (80, 80)))
    assert client.post(OCR, content=image).status_code == 415
    for raw in (b"", b"https://example.invalid", image[:24], encode(Image.new("RGB", (8, 8)), "JPEG")):
        result = client.post(OCR, content=raw, headers=PNG)
        assert result.status_code == 422 and "example.invalid" not in result.text
    monkeypatch.setattr(ocr, "MAX_PIXELS", 6000)
    assert client.post(OCR, content=image, headers=PNG).status_code == 413
    monkeypatch.setattr(ocr, "MAX_BYTES", 10)
    assert client.post(OCR, content=iter([image[:8], image[8:]]), headers=PNG).status_code == 413


def test_missing_and_empty(client, monkeypatch, tmp_path):
    monkeypatch.setenv("VIETSHIELD_OCR_DIR", str(tmp_path))
    ocr.engine.cache_clear()
    image = encode(Image.new("RGB", (80, 80)))
    assert client.post(OCR, content=image, headers=PNG).status_code == 503
    monkeypatch.setattr(ocr, "engine", lambda: SimpleNamespace(
        predict=lambda *args, **kwargs: [{"rec_texts": []}]))
    assert client.post(OCR, content=image, headers=PNG).status_code == 422


@pytest.mark.skipif(not os.getenv("OCR_TEST_FONT"), reason="Cần PaddleOCR, trọng số và font tiếng Việt")
def test_local_ocr(client):
    # Kiểm thử chức năng với tiêu đề giao diện, không phải mẫu nghiên cứu.
    image = Image.new("RGB", (640, 100), "white")
    title = "Phân tích tin nhắn"
    font = ImageFont.truetype(os.environ["OCR_TEST_FONT"], 44)
    ImageDraw.Draw(image).text((20, 15), title, font=font, fill="black")
    for mime, fmt in [("image/png", "PNG"), ("image/jpeg", "JPEG")]:
        result = client.post(OCR, content=encode(image, fmt), headers={"Content-Type": mime})
        assert result.status_code == 200, result.text
        assert result.headers["cache-control"] == "no-store"
        # Bản Latin v5 bỏ sót ắ. Cho phép tối đa một ký tự bị mất, không tự sửa đầu ra.
        text = result.json()["text"]
        matches = sum(block.size for block in SequenceMatcher(None, title, text).get_matching_blocks())
        assert len(title) - 1 <= matches == len(text)
        assert result.json()["lines"] == 1
        if app.state.models[app.state.default_version] is not None:
            assert client.post("/api/v1/messages/analyze", json={"text": result.json()["text"]}).status_code == 200
    blank = encode(Image.new("RGB", (640, 100), "white"))
    assert client.post(OCR, content=blank, headers=PNG).status_code == 422
