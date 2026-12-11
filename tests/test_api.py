import pytest
pytest.importorskip("chess")
from fastapi.testclient import TestClient

import app as application


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(application.engine, "start", lambda: None)
    monkeypatch.setattr(application.engine, "close", lambda: None)
    monkeypatch.setattr(application.models, "load", lambda: None)
    monkeypatch.setattr(application.engine, "_engine", None)
    application.engine.error = "Test engine not configured"
    with TestClient(application.app) as test_client:
        yield test_client


def test_health_endpoint_reports_missing_engine_without_crashing(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.json()["engine_ready"] is False


def test_new_game_explains_unavailable_engine(client):
    response = client.post("/api/new-game", json={"human_color": "white"})
    assert response.status_code == 503
    assert "Stockfish" in response.json()["detail"] or "engine" in response.json()["detail"].lower()


def test_frontend_and_security_headers_are_served(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "Boardwise" in response.text
    assert response.headers["x-content-type-options"] == "nosniff"
    assert "frame-ancestors 'none'" in response.headers["content-security-policy"]
    js = client.get("/static/app.js")
    assert js.status_code == 200
    assert "textContent" in js.text


def test_move_request_validation_rejects_malformed_uci(client):
    response = client.post("/api/move", json={"session_id": "a" * 36, "uci": "<script>"})
    assert response.status_code == 422


def test_api_docs_csp_allows_swagger_assets_only_on_docs_route(client):
    docs = client.get("/api/docs")
    home = client.get("/")
    assert docs.status_code == 200
    assert "https://cdn.jsdelivr.net" in docs.headers["content-security-policy"]
    assert "unsafe-inline" in docs.headers["content-security-policy"]
    assert "https://cdn.jsdelivr.net" not in home.headers["content-security-policy"]
