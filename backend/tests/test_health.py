import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.exc import OperationalError

from app.main import app


@pytest.fixture
def client(monkeypatch):
    monkeypatch.delenv("POSTGRES_PASSWORD", raising=False)
    with TestClient(app) as client:
        yield client


def test_health_without_database(client):
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_readiness_without_database(client):
    response = client.get("/api/v1/ready")

    assert response.status_code == 503
    assert response.json() == {"status": "not_ready", "database": "not_configured"}


def test_readiness_when_probe_succeeds(client):
    engine = create_engine("sqlite://")
    app.state.database_engine = engine
    try:
        response = client.get("/api/v1/ready")
    finally:
        engine.dispose()

    assert response.status_code == 200
    assert response.json() == {"status": "ready", "database": "connected"}


def test_readiness_when_probe_fails(client, monkeypatch):
    def fail_probe(engine):
        raise OperationalError(None, None, Exception("internal database details"))

    app.state.database_engine = object()
    monkeypatch.setattr("app.api.health.check_database", fail_probe)

    response = client.get("/api/v1/ready")

    assert response.status_code == 503
    assert response.json() == {"status": "not_ready", "database": "unavailable"}
