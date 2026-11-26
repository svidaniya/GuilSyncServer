"""Testes das rotas públicas."""


def test_health_and_help_are_public(client):
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json() == {"status": "ok"}

    help_response = client.get("/help")
    assert help_response.status_code == 200
    detail = help_response.json()["detail"]
    assert "Oficial GuiL Sync API" in detail
    assert "https://github.com/svidaniya/GuilSyncServer" in detail


def test_about_is_public_and_recommends_polling_interval_in_seconds(client):
    response = client.get("/about")
    assert response.status_code == 200
    assert response.json() == {"name": "Oficial GuiL Sync API", "auto_refresh": 5}


def test_fastapi_docs_and_openapi_are_disabled(client):
    assert client.get("/docs").status_code == 404
    assert client.get("/redoc").status_code == 404
    assert client.get("/openapi.json").status_code == 404


def test_system_rate_limit_returns_429_with_retry_after(client):
    for _ in range(60):
        assert client.get("/health").status_code == 200
    response = client.get("/health")
    assert response.status_code == 429
    assert int(response.headers["retry-after"]) >= 1
