"""Chỉ xử lý chuỗi. Không phân giải tên miền hoặc mở liên kết."""
import re
from ipaddress import ip_address
from typing import Literal
from urllib.parse import urlsplit

import idna
from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, Field

from app.history import record

router = APIRouter(prefix="/api/v1", tags=["urls"])
HEADERS = {"Cache-Control": "no-store"}


class URLInput(BaseModel):
    url: str = Field(min_length=1, max_length=4096)


class URLAnalysis(BaseModel):
    risk: Literal["low", "medium", "high"]
    signals: list[str]
    recommendation: str
    version: str = "url-rules-v1"
    history: Literal["off", "saved", "unavailable"] = "off"


def inspect_url(value: str) -> URLAnalysis:
    if any(c.isspace() or not c.isprintable() for c in value) or "\\" in value:
        raise ValueError
    parts = urlsplit(value)
    host = parts.hostname
    if parts.scheme not in ("http", "https") or not host or "%" in host:
        raise ValueError
    port = parts.port
    authority = parts.netloc.rsplit("@", 1)[-1]
    if port == 0 or authority.endswith(":") or parts.netloc.count("@") > 1:
        raise ValueError
    signals = []
    if parts.username is not None:
        signals.append("Có thông tin trước dấu @, dễ gây nhầm lẫn về máy chủ đích.")
    if parts.scheme == "http":
        signals.append("Liên kết dùng HTTP, không có mã hóa HTTPS.")
    if port is not None and port != (443 if parts.scheme == "https" else 80):
        signals.append("Cổng khác mặc định của giao thức.")
    try:
        address = ip_address(host)
    except ValueError:
        if "[" in authority or "]" in authority:
            raise ValueError from None
        domain = idna.encode(host, uts46=True, std3_rules=True).decode().removesuffix(".")
        labels = domain.split(".")
        if len(labels) < 2 or re.fullmatch(r"(?:[0-9]+|0x[0-9a-f]+)", labels[-1]):
            raise ValueError from None
        if any(label.startswith("xn--") for label in labels):
            signals.append("Tên miền quốc tế có ký tự cần kiểm tra kỹ để tránh nhầm lẫn.")
        if len(labels) >= 5:
            signals.append("Tên miền có nhiều tầng, dễ đọc nhầm phần tên chính.")
    else:
        if address.version == 6 and not re.fullmatch(r"\[[0-9a-fA-F:.]+\](?::[0-9]+)?", authority):
            raise ValueError
        signals.append("Địa chỉ IP trực tiếp khiến việc nhận diện tổ chức khó hơn.")
    if len(value) > 200:
        signals.append("Liên kết dài hơn 200 ký tự, khó kiểm tra bằng mắt.")
    high = parts.username is not None or len(signals) >= 2
    return URLAnalysis(
        risk="high" if high else "medium" if signals else "low",
        signals=signals,
        recommendation=(
            "Tạm dừng thao tác và xác minh qua ứng dụng chính thức của tổ chức."
            if signals else "Chưa thể xác nhận an toàn. Hãy xác minh nguồn gửi trước khi thao tác."
        ),
    )


@router.post("/urls/analyze")
def analyze_url(body: URLInput, request: Request, response: Response) -> URLAnalysis:
    response.headers.update(HEADERS)
    try:
        result = inspect_url(body.url)
        result.history = record(request, response, "url", result)
        return result
    except ValueError:
        raise HTTPException(422, "Cần URL HTTP hoặc HTTPS đầy đủ và hợp lệ.", headers=HEADERS) from None
