"""FastAPI integration tests."""

import os

from fastapi.testclient import TestClient

from server.main import app

TOKEN = os.getenv("API_TOKEN", "dev-secret-token-change-me")
HEADERS = {"Authorization": f"Bearer {TOKEN}"}


def test_status_endpoint():
    with TestClient(app) as client:
        resp = client.get("/api/v1/status", headers=HEADERS)
        assert resp.status_code == 200
        data = resp.json()
        assert "state" in data
        assert "fps" in data


def test_command_pause():
    with TestClient(app) as client:
        resp = client.post(
            "/api/v1/command",
            headers=HEADERS,
            json={"action": "pause"},
        )
        assert resp.status_code == 200
        assert resp.json()["ok"] is True


def test_command_unauthorized():
    with TestClient(app) as client:
        resp = client.get("/api/v1/status")
        assert resp.status_code == 401
