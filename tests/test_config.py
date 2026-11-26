"""Testes da escolha do banco e da resolução da URL."""

import pytest

from app.config import Settings, PROJECT_ROOT, database_backend, settings, sqlite_path_from_url


def test_database_backend_detection():
    assert database_backend("sqlite:///guilsync.sqlite3") == "sqlite"
    assert database_backend("postgresql://user:pass@localhost:5432/guilsync") == "postgres"
    assert database_backend("postgres://user:pass@localhost:5432/guilsync") == "postgres"
    with pytest.raises(ValueError):
        database_backend("mysql://localhost/guilsync")


def test_sqlite_path_resolves_against_project_root():
    assert sqlite_path_from_url("sqlite:///guilsync.sqlite3") == PROJECT_ROOT / "guilsync.sqlite3"


def test_sqlite_in_memory_is_rejected():
    with pytest.raises(ValueError):
        sqlite_path_from_url("sqlite:///:memory:")


def test_tests_use_sqlite_with_question_mark_placeholders():
    assert settings.backend == "sqlite"
    assert settings.placeholder == "?"


def test_postgres_settings_use_percent_placeholders():
    postgres = Settings(
        database_url="postgresql://user:pass@localhost:5432/guilsync",
        backend="postgres",
        max_data_bytes=1024,
        rate_limit_tokens="3/hour",
        rate_limit_data="20/minute",
        rate_limit_last_commit="60/minute",
        rate_limit_system="60/minute",
        trust_forwarded_for=False,
    )
    assert postgres.placeholder == "%s"
