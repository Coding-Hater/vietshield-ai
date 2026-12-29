"""Chạy tại backend trước buổi bảo vệ. Không ghi lịch sử hoặc in nội dung SMS."""
import os
from io import BytesIO

from fastapi.testclient import TestClient
from PIL import Image, ImageDraw, ImageFont

from app.main import app
from app.message_model import BASELINE_V2, MODEL_VERSION
from app.registry import PHOBERT, PHOBERT_V2, RELEASES

API = "/api/v1"


def check(client, name, action):
    try:
        passed = bool(action(client))
    except Exception:
        passed = False
    print(f"{name}: {'OK' if passed else 'FAIL'}", flush=True)
    return passed


def predict(client, version):
    selected = client.post(f"{API}/models/{version}/select", headers={"X-VietShield": "1"})
    if not selected.is_success:
        return False
    result = client.post(f"{API}/messages/analyze", json={"text": "Phân tích tin nhắn"})
    return result.is_success and result.json()["model_version"] == version and result.json()["history"] == "off"


def ocr(client):
    image = Image.new("RGB", (640, 100), "white")
    font = ImageFont.truetype(os.environ["OCR_TEST_FONT"], 44)
    ImageDraw.Draw(image).text((20, 15), "Phân tích tin nhắn", font=font, fill="black")
    data = BytesIO()
    image.save(data, format="PNG")
    result = client.post(f"{API}/images/extract", content=data.getvalue(), headers={"Content-Type": "image/png"})
    return result.is_success and result.json()["text"].strip()


def main():
    with TestClient(app) as client:
        checks = {
            "FastAPI": lambda c: c.get(API + "/health").is_success,
            "PostgreSQL": lambda c: c.get(API + "/ready").is_success,
            "Catalog": lambda c: {item["version"] for item in c.get(API + "/models").json()["items"]} == set(RELEASES),
            "URL": lambda c: c.post(API + "/urls/analyze", json={"url": "https://example.invalid"}).is_success,
            "Baseline": lambda c: predict(c, MODEL_VERSION),
            "PhoBERT": lambda c: predict(c, PHOBERT),
            "Baseline v2": lambda c: predict(c, BASELINE_V2),
            "PhoBERT v2": lambda c: predict(c, PHOBERT_V2),
            "PaddleOCR": ocr,
        }
        results = [check(client, name, action) for name, action in checks.items()]
        return 0 if all(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
