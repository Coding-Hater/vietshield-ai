from typing import Literal

from fastapi import APIRouter, HTTPException, Request, Response, status
from pydantic import BaseModel, Field

from app.api.workspace import selected
from app.history import record
from app.message_model import BILINGUAL, Risk, UnusableMessage, risk_for_score
from app.registry import resolve_model, risk_settings

router = APIRouter(prefix="/api/v1", tags=["messages"])
MAX_MESSAGE_LENGTH = 2000
LABEL_TEXT = {
    "legitimate": "Nghiêng về hợp lệ",
    "scam": "Nghiêng về rác hoặc lừa đảo",
}
RECOMMENDATIONS: dict[Risk, tuple[str, ...]] = {
    "high": (
        "Dừng thao tác trong tin nhắn. Không bấm liên kết, chuyển tiền hoặc cung cấp mã xác thực.",
        "Liên hệ tổ chức được nêu qua ứng dụng hoặc số điện thoại chính thức mà bạn tự tra cứu.",
        "Lưu bằng chứng và dùng chức năng báo cáo tin nhắn của ứng dụng hoặc nhà mạng.",
    ),
    "medium": (
        "Tạm dừng trước khi làm theo yêu cầu trong tin nhắn.",
        "Kiểm tra người gửi qua một kênh chính thức, đặc biệt nếu có yêu cầu đăng nhập, cung cấp mã hoặc thanh toán.",
    ),
    "low": (
        "Nếu tin nhắn yêu cầu chuyển tiền hoặc cung cấp dữ liệu cá nhân, hãy xác minh qua kênh chính thức.",
        "Giữ kín mật khẩu và mã xác thực, kể cả khi người gửi tự xưng là nhân viên hỗ trợ.",
    ),
}


class MessageInput(BaseModel):
    text: str = Field(min_length=1, max_length=MAX_MESSAGE_LENGTH)
    language: Literal["vi", "en"] = "vi"


class Contribution(BaseModel):
    feature: str
    log_odds_contribution: float


class MessageAnalysis(BaseModel):
    label: Literal["legitimate", "scam"]
    label_text: str
    positive_class: Literal["rác hoặc lừa đảo"] = "rác hoặc lừa đảo"
    score: float = Field(ge=0, le=1)
    risk: Risk
    model_version: str
    risk_policy: str
    thresholds: tuple[float, float]
    history: Literal["off", "saved", "unavailable"] = "off"
    contributions: list[Contribution]
    recommendations: tuple[str, ...]


@router.post(
    "/messages/analyze",
    response_model=MessageAnalysis,
    responses={503: {"description": "Model artifact unavailable"}},
)
def analyze_message(body: MessageInput, request: Request, response: Response) -> MessageAnalysis:
    headers = {"Cache-Control": "no-store"}
    if not body.text.strip():
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Hãy nhập nội dung tin nhắn.", headers=headers)

    version = selected(request)
    if body.language == "en" and version != BILINGUAL:
        raise HTTPException(422, "Hãy chọn TF-IDF v4 để phân tích tin tiếng Anh.", headers=headers)
    model = resolve_model(request.app.state, version)
    if model is None:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "Mô hình phân tích hiện chưa sẵn sàng.",
            headers=headers,
        )

    try:
        label, score, explanation = model.predict(body.text)
    except RuntimeError:
        raise HTTPException(503, "Mô hình phân tích hiện chưa sẵn sàng.", headers=headers) from None
    except UnusableMessage as error:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(error), headers=headers) from None

    policy, thresholds = risk_settings(version, body.language)
    risk = risk_for_score(score, *thresholds)
    response.headers.update(headers)
    result = MessageAnalysis(
        label=label,
        label_text=LABEL_TEXT[label],
        score=score,
        risk=risk,
        model_version=version,
        risk_policy=policy,
        thresholds=thresholds,
        contributions=[
            Contribution(feature=feature, log_odds_contribution=weight)
            for feature, weight in explanation
        ],
        recommendations=RECOMMENDATIONS[risk],
    )
    kind = "image" if request.headers.get("X-Input-Kind") == "image" else "message"
    result.history = record(request, response, kind, result)
    return result
