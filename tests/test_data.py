"""Testes de autenticação, tamanho e conteúdo do pacote opaco."""

from datetime import datetime


def test_valid_token_without_data_returns_nulls(client, auth_headers):
    response = client.get("/data", headers=auth_headers)
    assert response.status_code == 200
    assert response.json() == {"data": None, "updated_at": None}

    last = client.get("/last_commit", headers=auth_headers)
    assert last.status_code == 200
    assert last.json() == {"last_commit": None}


def test_save_replaces_the_previous_package(client, auth_headers):
    first = client.post("/data", headers=auth_headers, json={"data": "primeiro-pacote"})
    assert first.status_code == 200
    first_updated = first.json()["updated_at"]

    second = client.post("/data", headers=auth_headers, json={"data": "segundo-pacote"})
    assert second.status_code == 200
    second_updated = second.json()["updated_at"]
    assert datetime.fromisoformat(second_updated) >= datetime.fromisoformat(first_updated)

    stored = client.get("/data", headers=auth_headers)
    assert stored.status_code == 200
    assert stored.json() == {"data": "segundo-pacote", "updated_at": second_updated}

    last = client.get("/last_commit", headers=auth_headers)
    assert last.status_code == 200
    assert last.json() == {"last_commit": second_updated}


def test_missing_or_invalid_token_returns_the_same_401(client, token):
    in_query = client.get(f"/data?token={token}")
    assert in_query.status_code == 401

    for headers in (
        {},
        {"Authorization": "Bearer invalido"},
        {"Authorization": "Basic abc"},
        {"Authorization": "Bearer"},
    ):
        response = client.get("/data", headers=headers)
        assert response.status_code == 401
        assert response.json() == {"detail": "Token ausente ou inválido."}


def test_invalid_bodies_return_422(client, auth_headers):
    for body in ({}, {"data": ""}, {"data": 1}, {"data": "ok", "extra": True}):
        response = client.post("/data", headers=auth_headers, json=body)
        assert response.status_code == 422

    malformed = client.post("/data", headers=auth_headers, content=b"{")
    assert malformed.status_code == 422


def test_package_over_the_limit_returns_413(client, auth_headers):
    oversized_data = client.post("/data", headers=auth_headers, json={"data": "x" * 65})
    assert oversized_data.status_code == 413

    oversized_body = client.post("/data", headers=auth_headers, json={"data": "x" * 2000})
    assert oversized_body.status_code == 413


def test_failed_authentication_counts_toward_the_rate_limit(client):
    headers = {"Authorization": "Bearer invalido"}
    for _ in range(20):
        assert client.get("/data", headers=headers).status_code == 401
    response = client.get("/data", headers=headers)
    assert response.status_code == 429
    assert int(response.headers["retry-after"]) >= 1


def test_last_commit_rate_limit(client, auth_headers):
    for _ in range(60):
        assert client.get("/last_commit", headers=auth_headers).status_code == 200
    response = client.get("/last_commit", headers=auth_headers)
    assert response.status_code == 429
    assert int(response.headers["retry-after"]) >= 1
