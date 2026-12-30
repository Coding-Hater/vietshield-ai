import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.main import app
from app.history import purge
from app.message_model import BASELINE_V2, MODEL_VERSION, risk_for_score
from app.registry import PHOBERT, PHOBERT_V2, RELEASES, risk_settings
from app.phobert_worker import verify

PG = pytest.mark.skipif(os.getenv("RUN_POSTGRES_TESTS") != "1", reason="Cần PostgreSQL đã migration")
BASE = "/api/v1"
SAVE = {"X-Save-History": "1"}
URL = BASE + "/urls/analyze"
HISTORY = BASE + "/history"
DASH = BASE + "/dashboard"
MODELS = BASE + "/models"
SWITCH = {"X-VietShield": "1"}


@pytest.mark.parametrize("version,low,high", [
    (PHOBERT, .0089, .69), (MODEL_VERSION, .40, .64),
    (PHOBERT_V2, .01, .83), (BASELINE_V2, .40, .64),
])
def test_release_boundaries(version, low, high):
    _, thresholds = risk_settings(version)
    assert risk_for_score(low - .00001, *thresholds) == "low"
    assert risk_for_score(low, *thresholds) == "medium"
    assert risk_for_score(high - .00001, *thresholds) == "medium"
    assert risk_for_score(high, *thresholds) == "high"


def test_without_postgres(monkeypatch):
    monkeypatch.delenv("POSTGRES_PASSWORD", raising=False)
    monkeypatch.delenv("VIETSHIELD_PHOBERT_PYTHON", raising=False)
    with TestClient(app) as client:
        result = client.post(URL, json={"url": "https://example.invalid"}, headers=SAVE)
        assert result.json()["history"] == "unavailable"
        assert client.get(HISTORY).status_code == 401
        assert client.get(DASH).status_code == 401
        catalog = client.get(MODELS).json()
        configured = {item["version"] for item in catalog["items"] if item["configured"]}
        assert catalog["selected"] == (BASELINE_V2 if BASELINE_V2 in configured else MODEL_VERSION)
        assert client.post(f"{MODELS}/{PHOBERT_V2}/select", headers=SWITCH).status_code == 503
        assert client.post(f"{MODELS}/{PHOBERT}/select", headers=SWITCH).status_code == 503
        assert client.post(f"{MODELS}/invalid/select", headers=SWITCH).status_code == 404
        assert client.post(f"{MODELS}/{MODEL_VERSION}/select").status_code == 403


def test_sms_readiness_does_not_load_or_echo(monkeypatch, tmp_path):
    monkeypatch.delenv("POSTGRES_PASSWORD", raising=False)
    for key in ("VIETSHIELD_MODEL_PATH", "VIETSHIELD_MODEL_V2_PATH"):
        monkeypatch.setenv(key, str(tmp_path / "missing"))
    with TestClient(app) as client:
        path = BASE + "/ready/sms"
        assert client.get(BASE + "/health").status_code == 200
        assert client.get(path).status_code == 503
        client.cookies.set("vs_model", PHOBERT_V2)
        result = client.get(path)
        assert result.status_code == 503
        assert result.headers["cache-control"] == "no-store"
        assert app.state.models[PHOBERT_V2].process is None
        client.cookies.set("vs_model", "unknown")
        assert client.get(path).json() == {
            "status": "not_ready", "model_version": None, "source": None
        }


def test_reject_modified_artifacts(tmp_path):
    (tmp_path / "config.json").write_text("{}")
    with pytest.raises(ValueError):
        verify(tmp_path, {"config.json": "0" * 64})


@PG
def test_history_isolation_and_retention():
    with TestClient(app) as client:
        body = {"url": "https://private.invalid/never-retain"}
        assert client.post(URL, json=body).json()["history"] == "off"
        assert client.get(HISTORY).status_code == 401
        result = client.post(URL, headers=SAVE, json=body)
        assert result.json()["history"] == "saved"
        assert "HttpOnly" in result.headers["set-cookie"]
        client.post(URL, headers=SAVE, json={"url": "http://192.0.2.1"})
        first = client.get(HISTORY + "?size=1").json()
        second = client.get(HISTORY + "?size=1&page=2").json()
        assert first["has_more"] and not second["has_more"]
        assert client.get(HISTORY + "?size=51").status_code == 422
        assert client.get(DASH + "?days=31").status_code == 422
        assert client.get(DASH).json()["total"] == 2
        assert sorted(row["risk"] for row in client.get(DASH).json()["groups"]) == ["high", "low"]
        assert "never-retain" not in client.get(HISTORY).text
        item = first["items"][0]
        assert set(item) == {"id", "created_at", "kind", "risk", "risk_policy", "label", "score", "version"}
        assert item["risk_policy"] == "url-rules-v2"
        path = HISTORY + "/" + item["id"]
        token = client.cookies.get("vs_history")
        client.cookies.clear()
        assert client.delete(path).status_code == 401
        client.post(URL, json=body, headers=SAVE)
        assert client.delete(path).status_code == 404
        assert client.get(DASH).json()["total"] == 1
        assert client.get(HISTORY).json()["items"][0]["id"] != item["id"]
        client.cookies.clear()
        client.cookies.set("vs_history", token, path="/api/v1")
        assert client.delete(path).status_code == 204
        assert client.get(DASH).json()["total"] == 1
        engine = app.state.database_engine
        params = {"id": second["items"][0]["id"]}
        with engine.begin() as db:
            db.execute(text("UPDATE analysis_runs SET created_at=now()-interval '8 days' WHERE id=:id"), params)
        assert client.get(DASH + "?days=7").json()["total"] == 0
        assert client.get(DASH + "?days=30").json()["total"] == 1
        with engine.begin() as db:
            db.execute(text("UPDATE analysis_runs SET created_at=now()-interval '31 days' WHERE id=:id"), params)
        assert client.get(HISTORY).json()["items"] == []
        assert client.get(DASH).json()["total"] == 0
        purge(engine)
        with engine.connect() as db:
            assert db.scalar(text("SELECT count(*) FROM analysis_runs WHERE id=:id"), params) == 0


@PG
@pytest.mark.skipif(not os.getenv("VIETSHIELD_PHOBERT_PYTHON"), reason="Cần checkpoint và Python PhoBERT")
def test_switch_verified_models():
    with TestClient(app) as client:
        catalog = client.get(MODELS).json()
        assert {item["version"] for item in catalog["items"] if item["configured"]} == set(RELEASES)
        assert catalog["selected"] == BASELINE_V2
        for version, source in [(PHOBERT_V2, "image"), (BASELINE_V2, "message"),
                                (PHOBERT, "image"), (MODEL_VERSION, "message"),
                                ("vs-public-sms-v4-bilingual", "message")]:
            result = client.post(f"{MODELS}/{version}/select", headers=SWITCH)
            assert result.status_code == 200, result.text
            assert client.get(MODELS).json()["selected"] == version
            assert client.get(BASE + "/ready/sms").json() == {
                "status": "ready", "model_version": version, "source": "artifact"
            }
            prediction = client.post(BASE + "/messages/analyze", json={"text": "Phân tích tin nhắn"},
                                     headers={**SAVE, "X-Input-Kind": source})
            assert prediction.status_code == 200
            assert prediction.json()["model_version"] == version
            assert 0 <= prediction.json()["score"] <= 1
            row = client.get(HISTORY).json()["items"][0]
            assert row["version"] == version and row["kind"] == source
            assert row["risk_policy"] == prediction.json()["risk_policy"]
            assert row["score"] == pytest.approx(prediction.json()["score"])
        assert client.get(DASH).json()["total"] == len(RELEASES)
