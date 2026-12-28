"""Đọc ảnh trong RAM. Chỉ chuyển mảng điểm ảnh cho PaddleOCR."""
import asyncio
import os
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from io import BytesIO
from pathlib import Path
from threading import BoundedSemaphore

import numpy as np
from fastapi import APIRouter, HTTPException, Request, Response
from PIL import Image, ImageOps
from pydantic import BaseModel

router = APIRouter(prefix="/api/v1", tags=["ocr"])
MAX_BYTES = 5 * 1024 * 1024
MAX_PIXELS = 10_000_000
FORMATS = {"image/jpeg": "JPEG", "image/png": "PNG"}
HEADERS = {"Cache-Control": "no-store"}
# Một luồng duy nhất cho cả khởi tạo và suy luận Paddle trên CPU.
worker = ThreadPoolExecutor(max_workers=1)
slots = BoundedSemaphore(2)
DET = "PP-OCRv5_mobile_det"
REC = "latin_PP-OCRv5_mobile_rec"


class Extraction(BaseModel):
    text: str
    lines: int


def fail(status: int, message: str):
    return HTTPException(status, message, headers=HEADERS)


@lru_cache(maxsize=1)
def engine():
    default = Path(__file__).resolve().parents[3] / "artifacts" / "ocr"
    root = Path(os.getenv("VIETSHIELD_OCR_DIR", default))
    for model in (DET, REC):
        for name in ("inference.json", "inference.yml", "inference.pdiparams"):
            if not (root / model / name).is_file():
                raise FileNotFoundError
    os.environ["PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK"] = "True"
    from paddleocr import PaddleOCR

    return PaddleOCR(
        device="cpu", enable_mkldnn=False, cpu_threads=2,
        text_detection_model_name=DET, text_detection_model_dir=str(root / DET),
        text_recognition_model_name=REC, text_recognition_model_dir=str(root / REC),
        use_doc_orientation_classify=False, use_doc_unwarping=False,
        use_textline_orientation=False,
    )


def extract(data: BytesIO, fmt: str) -> Extraction:
    try:
        with Image.open(data, formats=[fmt]) as image:
            if image.width * image.height > MAX_PIXELS or max(image.size) > 8192:
                raise fail(413, "Ảnh vượt quá 10 triệu điểm ảnh hoặc 8.192 px mỗi chiều.")
            if getattr(image, "is_animated", False):
                raise fail(415, "Chỉ hỗ trợ ảnh tĩnh.")
            rgb = ImageOps.exif_transpose(image).convert("RGB")
            bgr = np.ascontiguousarray(np.asarray(rgb)[:, :, ::-1])
    except Image.DecompressionBombError:
        raise fail(413, "Kích thước ảnh quá lớn.") from None
    except (OSError, ValueError, SyntaxError, OverflowError):
        raise fail(422, "Ảnh bị hỏng hoặc không khớp định dạng.") from None
    try:
        page = next(iter(engine().predict(bgr, text_rec_score_thresh=0.5)))
        lines = [line.strip() for line in page["rec_texts"] if line.strip()]
    except Exception:
        raise fail(503, "PaddleOCR chưa sẵn sàng hoặc không thể xử lý ảnh.") from None
    if not lines:
        raise fail(422, "Không đọc được chữ. Hãy cắt sát tin nhắn và chọn ảnh rõ hơn.")
    return Extraction(text="\n".join(lines), lines=len(lines))


@router.post("/images/extract", openapi_extra={"requestBody": {
    "required": True,
    "content": {mime: {"schema": {"type": "string", "format": "binary"}} for mime in FORMATS},
}})
async def extract_image(request: Request, response: Response) -> Extraction:
    fmt = FORMATS.get(request.headers.get("content-type", "").lower())
    if not fmt:
        raise fail(415, "Hãy gửi ảnh PNG hoặc JPEG.")
    if not slots.acquire(blocking=False):
        raise fail(503, "PaddleOCR đang bận. Hãy thử lại sau.")
    try:
        data = BytesIO()
        async for chunk in request.stream():
            if data.tell() + len(chunk) > MAX_BYTES:
                raise fail(413, "Ảnh vượt quá 5 MiB.")
            data.write(chunk)
        response.headers.update(HEADERS)
        return await asyncio.get_running_loop().run_in_executor(worker, extract, data, fmt)
    finally:
        slots.release()
