import csv
from pathlib import Path

import joblib
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.message_model import (
    DEFAULT_MODEL_PATH,
    HIGH_BOUNDARY,
    LOW_BOUNDARY,
    MODEL_VERSION,
    load_message_model,
    risk_for_score,
)
from app.text_preprocessing import mask_public_text

ENDPOINT = "/api/v1/messages/analyze"
VALIDATION_DATA = Path(__file__).resolve().parents[2] / "data/releases/vs-public-sms-v1/dataset.csv"


@pytest.fixture
def offline_client(monkeypatch, tmp_path):
    monkeypatch.setenv("VIETSHIELD_MODEL_PATH", str(tmp_path / "missing.joblib"))
    monkeypatch.delenv("POSTGRES_PASSWORD", raising=False)
    with TestClient(app) as client:
        yield client


def test_analysis_returns_503_for_missing_artifact(offline_client):
    response = offline_client.post(ENDPOINT, json={"text": "Nội dung tin nhắn"})

    assert response.status_code == 503
    assert response.headers["cache-control"] == "no-store"
    assert "chưa sẵn sàng" in response.json()["detail"]


@pytest.mark.parametrize("message", ["", "  ", "dữ liệu riêng " * 250])
def test_invalid_input_does_not_echo_content(offline_client, message):
    response = offline_client.post(ENDPOINT, json={"text": message})

    assert response.status_code == 422
    assert response.headers["cache-control"] == "no-store"
    assert "dữ liệu riêng" not in response.text
    assert "input" not in response.text


def test_unverified_artifact_is_never_deserialized(monkeypatch, tmp_path):
    artifact = tmp_path / "unverified.joblib"
    artifact.write_bytes(b"unverified")
    monkeypatch.setenv("VIETSHIELD_MODEL_PATH", str(artifact))
    monkeypatch.setattr("app.message_model.joblib.load", lambda *args: pytest.fail("deserialized"))

    assert load_message_model() is None


@pytest.mark.parametrize(
    ("score", "risk"),
    [(LOW_BOUNDARY - 0.001, "low"), (LOW_BOUNDARY, "medium"),
     (HIGH_BOUNDARY - 0.001, "medium"), (HIGH_BOUNDARY, "high")],
)
def test_risk_boundaries(score, risk):
    assert risk_for_score(score) == risk


@pytest.mark.skipif(
    not DEFAULT_MODEL_PATH.is_file() or not VALIDATION_DATA.is_file(),
    reason="cần artifact đã xác minh và bản chia dữ liệu thật",
)
def test_api_matches_baseline_on_real_validation_samples(monkeypatch):
    monkeypatch.setenv("VIETSHIELD_MODEL_PATH", str(DEFAULT_MODEL_PATH))
    monkeypatch.delenv("POSTGRES_PASSWORD", raising=False)
    baseline = joblib.load(DEFAULT_MODEL_PATH)
    with VALIDATION_DATA.open(newline="", encoding="utf-8") as source:
        texts = [row["text"] for row in csv.DictReader(source) if row["split"] == "validation"]

    seen_risks = set()
    scores = baseline.predict_proba(texts)[:, 1]
    with TestClient(app) as client:
        for text, score in zip(texts, scores, strict=True):
            risk = risk_for_score(score)
            if risk in seen_risks:
                continue
            seen_risks.add(risk)
            assert mask_public_text(text) == text
            response = client.post(ENDPOINT, json={"text": text})
            assert response.status_code == 200
            assert response.headers["cache-control"] == "no-store"
            data = response.json()
            assert "text" not in data
            assert data["positive_class"] == "rác hoặc lừa đảo"
            assert data["model_version"] == MODEL_VERSION
            assert data["score"] == pytest.approx(score, abs=1e-12)
            assert data["label"] == baseline.predict([text])[0]
            assert data["risk"] == risk
            assert data["recommendations"]
            assert data["contributions"]
            vector = baseline.named_steps["tfidf"].transform([text])
            classifier = baseline.named_steps["classifier"]
            names = baseline.named_steps["tfidf"].get_feature_names_out()
            weights = {
                names[index]: weight * classifier.coef_[0, index]
                for index, weight in zip(vector.indices, vector.data, strict=True)
            }
            for contribution in data["contributions"]:
                assert contribution["log_odds_contribution"] == pytest.approx(weights[contribution["feature"]])

        insufficient = client.post(ENDPOINT, json={"text": "https://example.org"})
        assert insufficient.status_code == 422
        assert "example.org" not in insufficient.text
    assert seen_risks == {"low", "medium", "high"}
