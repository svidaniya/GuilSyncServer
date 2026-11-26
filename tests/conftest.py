"""Fixtures dos testes. O ambiente é definido antes de importar a aplicação."""

import itertools
import os
import shutil
import tempfile
from pathlib import Path

import pytest

TEST_DIRECTORY = Path(tempfile.mkdtemp(prefix="guilsync-tests-"))
test_database = (TEST_DIRECTORY / "guilsync.sqlite3").as_posix()
os.environ["GUILSYNC_DATABASE_URL"] = f"sqlite:///{test_database}"
os.environ["GUILSYNC_MAX_DATA_BYTES"] = "64"
os.environ["GUILSYNC_RATE_LIMIT_TOKENS"] = "3/hour"
os.environ["GUILSYNC_RATE_LIMIT_DATA"] = "20/minute"
os.environ["GUILSYNC_RATE_LIMIT_LAST_COMMIT"] = "60/minute"
os.environ["GUILSYNC_RATE_LIMIT_SYSTEM"] = "60/minute"
os.environ["GUILSYNC_TRUST_FORWARDED_FOR"] = "true"

from fastapi.testclient import TestClient  # noqa: E402

from app import database  # noqa: E402
from app.main import app  # noqa: E402

ADDRESSES = itertools.count(1)


@pytest.fixture(scope="session", autouse=True)
def remove_test_directory():
    yield
    shutil.rmtree(TEST_DIRECTORY, ignore_errors=True)


@pytest.fixture(autouse=True)
def clean_database():
    database.init_db()
    with database.connection() as connection:
        connection.execute("DELETE FROM tokens")
    yield


@pytest.fixture
def client():
    address = f"198.51.100.{next(ADDRESSES)}"
    with TestClient(app, headers={"X-Forwarded-For": address}) as test_client:
        yield test_client


@pytest.fixture
def token(client) -> str:
    response = client.post("/tokens")
    assert response.status_code == 201
    return response.json()["token"]


@pytest.fixture
def auth_headers(token) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}
