import hashlib
import io
import logging
import os
import warnings
from pathlib import Path
from typing import Literal

import joblib
from sklearn.exceptions import InconsistentVersionWarning

from app.text_preprocessing import RESIDUAL, mask_public_text, significant_text

MODEL_VERSION = "vs-public-sms-v1-baseline"
MODEL_SHA256 = "96759b002e71a3f70a0586b3315209a40d0ee99528d87a93e01e5b9f705507c9"
DEFAULT_MODEL_PATH = (
    Path(__file__).resolve().parents[2] / "artifacts" / MODEL_VERSION / "text_baseline.joblib"
)
LABELS = ("legitimate", "scam")
LOW_BOUNDARY = 0.40
HIGH_BOUNDARY = 0.64
Risk = Literal["low", "medium", "high"]
logger = logging.getLogger(__name__)


class UnusableMessage(ValueError):
    pass


def risk_for_score(score: float, low: float = LOW_BOUNDARY, high: float = HIGH_BOUNDARY) -> Risk:
    if score < low:
        return "low"
    if score < high:
        return "medium"
    return "high"


def checked_text(text: str) -> str:
    masked = mask_public_text(text, legacy=True)
    if len(significant_text(masked).split()) < 2:
        raise UnusableMessage("Hãy nhập ít nhất hai từ có nội dung sau khi che thông tin định danh.")
    if RESIDUAL.search(masked):
        raise UnusableMessage("Hãy xóa thông tin định danh còn sót rồi thử lại.")
    return masked


class MessageModel:
    def __init__(self, pipeline):
        if tuple(pipeline.classes_) != LABELS:
            raise ValueError("Unexpected model classes")
        self.vectorizer = pipeline.named_steps["tfidf"]
        self.classifier = pipeline.named_steps["classifier"]
        self.feature_names = self.vectorizer.get_feature_names_out()

    def predict(self, text: str) -> tuple[str, float, list[tuple[str, float]]]:
        masked = checked_text(text)

        features = self.vectorizer.transform([masked])
        if not features.nnz:
            raise UnusableMessage("Tin nhắn thiếu cụm ký tự mà mô hình có thể phân tích.")
        decision = float(self.classifier.decision_function(features)[0])
        label = "scam" if decision > 0 else "legitimate"
        score = float(self.classifier.predict_proba(features)[0, 1])
        weighted = [
            (str(self.feature_names[index]), float(weight * self.classifier.coef_[0, index]))
            for index, weight in zip(features.indices, features.data, strict=True)
        ]
        # Use both signs so the user can see evidence in either direction.
        increasing = sorted((item for item in weighted if item[1] > 0), key=lambda item: -item[1])[:3]
        decreasing = sorted((item for item in weighted if item[1] < 0), key=lambda item: item[1])[:3]
        return label, score, increasing + decreasing


def load_message_model() -> MessageModel | None:
    path = Path(os.getenv("VIETSHIELD_MODEL_PATH") or DEFAULT_MODEL_PATH)
    try:
        payload = path.read_bytes()
    except OSError:
        logger.info("SMS model artifact unavailable")
        return None

    # Joblib deserialization is restricted to the exact reviewed artifact bytes.
    if hashlib.sha256(payload).hexdigest() != MODEL_SHA256:
        logger.warning("SMS model artifact checksum mismatch")
        return None

    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", InconsistentVersionWarning)
            pipeline = joblib.load(io.BytesIO(payload))
        return MessageModel(pipeline)
    except Exception:
        logger.error("Verified SMS model could not be loaded")
        return None
