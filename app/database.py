"""Acesso ao banco. SQLite para testes e PostgreSQL em produção. Sem ORM."""

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Any

from app.config import settings


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


@contextmanager
def connection() -> Iterator[Any]:
    if settings.backend == "sqlite":
        settings.sqlite_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(settings.sqlite_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA secure_delete = ON")
        conn.execute("PRAGMA journal_mode = DELETE")
    else:
        try:
            import psycopg
            from psycopg.rows import dict_row
        except ImportError as error:
            raise RuntimeError(
                "Instale psycopg[binary] para usar PostgreSQL."
            ) from error
        conn = psycopg.connect(settings.database_url, row_factory=dict_row)
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    with connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS tokens (
                token_hash TEXT PRIMARY KEY,
                created_at TEXT NOT NULL,
                data TEXT,
                updated_at TEXT
            )
            """
        )


def insert_token(token_hash: str) -> bool:
    with connection() as conn:
        cursor = conn.execute(
            f"""
            INSERT INTO tokens (token_hash, created_at)
            VALUES ({settings.placeholder}, {settings.placeholder})
            ON CONFLICT (token_hash) DO NOTHING
            """,
            (token_hash, now_iso()),
        )
        inserted = cursor.rowcount > 0
    return inserted


def token_exists(token_hash: str) -> bool:
    with connection() as conn:
        row = conn.execute(
            f"SELECT 1 FROM tokens WHERE token_hash = {settings.placeholder}",
            (token_hash,),
        ).fetchone()
    return row is not None


def delete_token(token_hash: str) -> bool:
    with connection() as conn:
        cursor = conn.execute(
            f"DELETE FROM tokens WHERE token_hash = {settings.placeholder}",
            (token_hash,),
        )
        deleted = cursor.rowcount > 0
    return deleted


def save_data(token_hash: str, data: str) -> str | None:
    updated_at = now_iso()
    with connection() as conn:
        cursor = conn.execute(
            f"UPDATE tokens SET data = {settings.placeholder}, "
            f"updated_at = {settings.placeholder} "
            f"WHERE token_hash = {settings.placeholder}",
            (data, updated_at, token_hash),
        )
        saved = cursor.rowcount > 0
    return updated_at if saved else None


def load_data(token_hash: str) -> tuple[str | None, str | None] | None:
    with connection() as conn:
        row = conn.execute(
            f"SELECT data, updated_at FROM tokens WHERE token_hash = {settings.placeholder}",
            (token_hash,),
        ).fetchone()
    if row is None:
        return None
    return row["data"], row["updated_at"]
