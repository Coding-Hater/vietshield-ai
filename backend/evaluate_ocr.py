"""CER/WER cục bộ. Tách phép thử tiêu đề UI khỏi ảnh SMS được phép sử dụng."""
import argparse
import csv
import hashlib
import json
import re
import unicodedata
from io import BytesIO
from pathlib import Path

from fastapi import HTTPException
from PIL import Image

from app.api.ocr import DET, MAX_BYTES, REC, extract

ROOT = Path(__file__).resolve().parents[1]
TITLES = {
    "sms": "Phân tích tin nhắn",
    "url": "Kiểm tra đường dẫn",
    "ocr": "Đọc ảnh chụp tin nhắn",
    "history": "Lịch sử",
    "dashboard": "Thống kê",
    "models": "Mô hình AI",
}


def normalize(value):
    return " ".join(unicodedata.normalize("NFC", value).split())


def distance(reference, output):
    """Levenshtein với một hàng bộ nhớ, áp dụng cho ký tự hoặc danh sách từ."""
    previous = list(range(len(output) + 1))
    for i, a in enumerate(reference, 1):
        row = [i]
        for j, b in enumerate(output, 1):
            row.append(min(row[-1] + 1, previous[j] + 1, previous[j - 1] + (a != b)))
        previous = row
    return previous[-1]


def metrics(pairs):
    n = empty = characters = words = char_edits = word_edits = 0
    for reference, prediction in pairs:
        ref, out = normalize(reference), normalize(prediction)
        if not ref:
            raise ValueError("Bản chép đối chiếu rỗng.")
        n += 1
        empty += int(not out)
        characters += len(ref)
        words += len(ref.split())
        char_edits += distance(ref, out)
        word_edits += distance(ref.split(), out.split())
    if not n:
        raise ValueError("Thiếu ảnh đối chiếu.")
    return {"samples": n, "unreadable": empty, "characters": characters, "words": words,
            "character_edits": char_edits, "word_edits": word_edits,
            "cer": char_edits / characters, "wer": word_edits / words}


def demo_images():
    for name, reference in TITLES.items():
        with Image.open(ROOT / f"docs/demo/{name}.png") as image:
            # Giữ nguyên độ phân giải ảnh. Mỗi tiêu đề khác nhau được tính một lần.
            box = (195, 278, 845, 345) if name in ("sms", "url", "ocr") else (195, 164, 575, 225)
            stream = BytesIO()
            image.crop(box).save(stream, format="PNG")
            yield reference, stream.getvalue(), "PNG"


def approved_images():
    folder = ROOT / "data/private/ocr"
    seen = set()
    with (folder / "approved.csv").open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream, strict=True):
            name = row["file"]
            if (not re.fullmatch(r"[a-zA-Z0-9_-]+\.(png|jpg|jpeg)", name)
                    or row["research"] != "yes" or row["privacy_review"] != "approved"
                    or not row["permission_ref"].strip()):
                raise ValueError("Thiếu phê duyệt hoặc tên ảnh không hợp lệ.")
            path = folder / name
            if path.is_symlink() or path.stat().st_size > MAX_BYTES:
                raise ValueError("Tệp ảnh không được hỗ trợ.")
            data = path.read_bytes()
            digest = hashlib.sha256(data).digest()
            if digest in seen:
                raise ValueError("Ảnh trùng.")
            seen.add(digest)
            yield row["reference"], data, "PNG" if name.endswith(".png") else "JPEG"


def read_images(samples):
    for reference, data, fmt in samples:
        try:
            prediction = extract(BytesIO(data), fmt).text
        except HTTPException as error:
            if error.status_code != 422:
                raise
            # Ảnh bị hỏng phải sửa ở nguồn, chỉ tính ảnh hợp lệ mà OCR không đọc được.
            with Image.open(BytesIO(data), formats=[fmt]) as image:
                image.load()
            prediction = ""
        yield reference, prediction


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--approved-sms", action="store_true")
    args = parser.parse_args()
    inputs = approved_images() if args.approved_sms else demo_images()
    print(json.dumps({"scope": "approved_sms" if args.approved_sms else "ui_titles_only",
                      "models": [DET, REC], **metrics(read_images(inputs))}, indent=2))
