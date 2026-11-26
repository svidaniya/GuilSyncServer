"""Testa o caminho PostgreSQL sem exigir um servidor."""

import sys
import types

from app import database
from app.config import Settings


def test_postgres_branch_uses_psycopg_and_percent_placeholders(monkeypatch):
    statements = []

    class FakeCursor:
        rowcount = 1

        def fetchone(self):
            return {"data": "pacote", "updated_at": "2026-01-01T00:00:00+00:00"}

    class FakeConnection:
        def execute(self, statement, parameters=None):
            statements.append((statement, parameters))
            return FakeCursor()

        def commit(self):
            statements.append(("COMMIT", None))

        def close(self):
            statements.append(("CLOSE", None))

    def connect(url, row_factory):
        statements.append(("CONNECT", (url, row_factory)))
        return FakeConnection()

    psycopg = types.ModuleType("psycopg")
    psycopg.connect = connect
    rows = types.ModuleType("psycopg.rows")
    rows.dict_row = object()
    psycopg.rows = rows
    monkeypatch.setitem(sys.modules, "psycopg", psycopg)
    monkeypatch.setitem(sys.modules, "psycopg.rows", rows)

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
    monkeypatch.setattr(database, "settings", postgres)

    assert database.load_data("abc") == ("pacote", "2026-01-01T00:00:00+00:00")
    assert database.delete_token("abc") is True

    assert statements[0] == ("CONNECT", (postgres.database_url, rows.dict_row))
    select_sql, select_parameters = statements[1]
    assert "WHERE token_hash = %s" in select_sql
    assert select_parameters == ("abc",)
    assert not any(
        isinstance(statement, str) and "PRAGMA" in statement
        for statement, _parameters in statements
    )
    assert ("COMMIT", None) in statements
    assert ("CLOSE", None) in statements
