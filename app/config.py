"""Configuração da API. Todas as variáveis de ambiente usam o prefixo GUILSYNC_."""

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Literal
from urllib.parse import unquote

PROJECT_ROOT = Path(__file__).resolve().parent.parent
ENV_FILE = PROJECT_ROOT / ".env"

DatabaseBackend = Literal["sqlite", "postgres"]


def _load_env_file(path: Path) -> None:
    """Load KEY=VALUE lines without overriding variables already set in the process."""
    if not path.is_file():
        return
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key:
            os.environ.setdefault(key, value)


_load_env_file(ENV_FILE)


def _positive_int(name: str, default: int) -> int:
    raw = os.getenv(name, str(default))
    try:
        value = int(raw)
    except ValueError as error:
        raise ValueError(f"{name} deve ser um inteiro positivo.") from error
    if value <= 0:
        raise ValueError(f"{name} deve ser um inteiro positivo.")
    return value


def _boolean(name: str, default: bool = False) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def database_backend(url: str) -> DatabaseBackend:
    if url.startswith("sqlite:///"):
        return "sqlite"
    if url.startswith(("postgresql://", "postgres://")):
        return "postgres"
    raise ValueError(
        "GUILSYNC_DATABASE_URL deve usar sqlite:/// (testes) ou postgresql:// (produção)."
    )


def sqlite_path_from_url(url: str) -> Path:
    if not url.startswith("sqlite:///"):
        raise ValueError("GUILSYNC_DATABASE_URL não é uma URL SQLite.")
    raw = unquote(url.removeprefix("sqlite:///"))
    if not raw or raw == ":memory:":
        raise ValueError("Use um arquivo SQLite; banco em memória não é suportado.")
    path = Path(raw)
    return path if path.is_absolute() else PROJECT_ROOT / path


def _database_url() -> str:
    url = os.getenv("GUILSYNC_DATABASE_URL", "sqlite:///guilsync.sqlite3").strip()
    # psycopg/libpq expects the postgresql:// scheme.
    if url.startswith("postgres://"):
        url = "postgresql://" + url.removeprefix("postgres://")
    return url


@dataclass(frozen=True)
class Settings:
    database_url: str
    backend: DatabaseBackend
    max_data_bytes: int
    rate_limit_tokens: str
    rate_limit_data: str
    rate_limit_last_commit: str
    rate_limit_system: str
    trust_forwarded_for: bool

    @property
    def max_body_bytes(self) -> int:
        # Room for the JSON envelope; the opaque data itself is capped by max_data_bytes.
        return self.max_data_bytes + 1024

    @property
    def placeholder(self) -> str:
        return "?" if self.backend == "sqlite" else "%s"

    @property
    def sqlite_path(self) -> Path:
        return sqlite_path_from_url(self.database_url)


_database = _database_url()

settings = Settings(
    database_url=_database,
    backend=database_backend(_database),
    max_data_bytes=_positive_int("GUILSYNC_MAX_DATA_BYTES", 5 * 1024 * 1024),
    rate_limit_tokens=os.getenv("GUILSYNC_RATE_LIMIT_TOKENS", "3/hour"),
    rate_limit_data=os.getenv("GUILSYNC_RATE_LIMIT_DATA", "20/minute"),
    rate_limit_last_commit=os.getenv("GUILSYNC_RATE_LIMIT_LAST_COMMIT", "60/minute"),
    rate_limit_system=os.getenv("GUILSYNC_RATE_LIMIT_SYSTEM", "60/minute"),
    trust_forwarded_for=_boolean("GUILSYNC_TRUST_FORWARDED_FOR"),
)
