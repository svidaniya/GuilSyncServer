"""Testes de criação, hash e remoção de token."""

import hashlib

from app import database
from app.config import settings


def test_create_token_returns_only_the_token_and_stores_hash(client):
    response = client.post("/tokens")
    assert response.status_code == 201
    payload = response.json()
    assert set(payload) == {"token"}
    token = payload["token"]
    assert token

    with database.connection() as connection:
        row = connection.execute("SELECT token_hash FROM tokens").fetchone()
    assert row["token_hash"] == hashlib.sha256(token.encode("utf-8")).hexdigest()
    assert token.encode("utf-8") not in settings.sqlite_path.read_bytes()


def test_tokens_are_unique(client):
    first = client.post("/tokens").json()["token"]
    second = client.post("/tokens").json()["token"]
    assert first != second


def test_delete_token_removes_the_saved_package(client, token, auth_headers):
    data = "pacote-secreto-123"
    saved = client.post("/data", headers=auth_headers, json={"data": data})
    assert saved.status_code == 200
    assert data.encode("utf-8") in settings.sqlite_path.read_bytes()

    response = client.delete("/tokens", headers=auth_headers)
    assert response.status_code == 204
    assert response.content == b""
    assert client.get("/data", headers=auth_headers).status_code == 401
    assert data.encode("utf-8") not in settings.sqlite_path.read_bytes()


def test_token_creation_rate_limit(client):
    for _ in range(3):
        assert client.post("/tokens").status_code == 201
    response = client.post("/tokens")
    assert response.status_code == 429
    assert int(response.headers["retry-after"]) >= 1
