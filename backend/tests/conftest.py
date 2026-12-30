import os

# Tests use their own database so they never touch your local data.
# This must be set before the app is imported.
TEST_DATABASE_URL = os.environ.setdefault(
    "TEST_DATABASE_URL",
    "postgresql+psycopg://ecommerce:ecommerce@localhost:5433/ecommerce_test",
)
os.environ["DATABASE_URL"] = TEST_DATABASE_URL

import pytest  # noqa: E402
from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine, make_url, text  # noqa: E402

from app.db import engine  # noqa: E402
from app.main import app  # noqa: E402


def _create_test_database():
    url = make_url(TEST_DATABASE_URL)
    admin = create_engine(url.set(database="postgres"), isolation_level="AUTOCOMMIT")
    with admin.connect() as conn:
        exists = conn.scalar(
            text("SELECT 1 FROM pg_database WHERE datname = :name"),
            {"name": url.database},
        )
        if not exists:
            conn.execute(text(f'CREATE DATABASE "{url.database}"'))
    admin.dispose()


@pytest.fixture(scope="session", autouse=True)
def database():
    """Create the test database once and run the real migrations on it."""
    _create_test_database()
    command.upgrade(Config("alembic.ini"), "head")
    yield


@pytest.fixture(autouse=True)
def empty_tables(database):
    """Each test starts with no stores."""
    yield
    with engine.begin() as conn:
        conn.execute(text("TRUNCATE stores"))


@pytest.fixture
def client():
    return TestClient(app)


def login(user_id: str, role: str) -> dict:
    """The headers the fake login reads."""
    return {"X-User-Id": user_id, "X-User-Role": role}
