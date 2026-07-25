import sqlite3
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import app


@pytest.fixture()
def client(tmp_path, monkeypatch):
    db_path = tmp_path / "test_links.db"
    monkeypatch.setattr(app, "DB_PATH", str(db_path))
    app.init_db()
    return TestClient(app.app)


def test_create_short_url_and_redirect(client):
    response = client.post("/shorten", json={"long_url": "https://example.com/very/long/path"})

    assert response.status_code == 200
    payload = response.json()
    assert payload["long_url"] == "https://example.com/very/long/path"
    assert payload["short_url"].startswith("http://127.0.0.1:8000/")

    short_code = payload["short_url"].rsplit("/", 1)[-1]
    redirect = client.get(f"/{short_code}", follow_redirects=False)

    assert redirect.status_code == 301
    assert redirect.headers["location"] == "https://example.com/very/long/path"


def test_same_long_url_reuses_existing_short_code(client):
    first = client.post("/shorten", json={"long_url": "https://example.com/same"})
    second = client.post("/shorten", json={"long_url": "https://example.com/same"})

    assert first.json()["short_url"] == second.json()["short_url"]


def test_generate_short_code_retries_when_code_exists(monkeypatch):
    values = iter(["abc123", "def456"])

    class FakeHash:
        def hexdigest(self):
            return next(values)

    monkeypatch.setattr(app.hashlib, "sha256", lambda value: FakeHash())

    code = app.generate_short_code("https://example.com", {"abc123"})
    assert code == "def456"
