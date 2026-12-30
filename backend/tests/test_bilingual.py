import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.message_model import BILINGUAL, load_message_model
from app.registry import RELEASES

ROOT = Path(__file__).resolve().parents[2]
MODEL = ROOT / "artifacts/bilingual-v4/model.joblib"
SELECT = f"/api/v1/models/{BILINGUAL}/select"


def test_v4_catalog_and_checksum(monkeypatch, tmp_path):
    meta = RELEASES[BILINGUAL]
    lock = json.loads((ROOT / "docs/V4_LOCK.json").read_text())
    report = json.loads((ROOT / "docs/V4_TEST.json").read_text())
    assert report["eligible"] and meta["macro_f1"] == report["v4"]["macro_f1"]
    assert meta["files"]["bilingual-v4/model.joblib"] == lock["v4_sha256"]
    assert meta["dataset_sha256"] == lock["test_sha256"]
    bad = tmp_path / "model.joblib"
    bad.write_bytes(b"invalid")
    monkeypatch.setenv("VIETSHIELD_MODEL_V4_PATH", str(bad))
    monkeypatch.setattr("app.message_model.joblib.load", lambda *_: pytest.fail("unsafe load"))
    assert load_message_model(BILINGUAL) is None


@pytest.mark.skipif(not MODEL.is_file(), reason="Cần mô hình v4 riêng")
def test_opt_in_v4_real_artifact(monkeypatch):
    monkeypatch.delenv("POSTGRES_PASSWORD", raising=False)
    with TestClient(app) as client:
        assert app.state.default_version != BILINGUAL
        assert client.post(SELECT).status_code == 403
        assert client.post(SELECT, headers={"X-VietShield": "1"}).status_code == 200
        assert client.get("/api/v1/ready/sms").json()["model_version"] == BILINGUAL
        for text in ("English message check", "Kiểm tra tin nhắn"):
            result = client.post("/api/v1/messages/analyze", json={"text": text})
            assert result.status_code == 200
            body = result.json()
            assert body["model_version"] == BILINGUAL and body["history"] == "off"
            assert body["risk_policy"] == "bilingual-v4-inherited"
            assert body["contributions"] and all(item["feature"].startswith(("Từ · ", "Ký tự · "))
                                                 for item in body["contributions"])
