import os
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.config import Settings
from app.db import create_db_engine
from app.main import create_app
from tests.fakes import FakeEmbedder

TEST_DATABASE_URL = os.getenv(
    "TEST_DATABASE_URL", "postgresql+psycopg://nevis:nevis@localhost:5432/nevis_test"
)


# The fake embedder's similarity scale differs from the real model's calibrated cutoff.
FAKE_MIN_SIMILARITY = 0.1


@pytest.fixture(scope="session")
def api() -> Iterator[TestClient]:
    settings = Settings(database_url=TEST_DATABASE_URL, min_similarity=FAKE_MIN_SIMILARITY)
    with TestClient(create_app(settings, embedder=FakeEmbedder())) as client:
        yield client


@pytest.fixture(scope="session")
def real_model_api() -> Iterator[TestClient]:
    with TestClient(create_app(Settings(database_url=TEST_DATABASE_URL))) as client:
        yield client


@pytest.fixture(autouse=True)
def clean_tables(api: TestClient) -> None:
    engine = create_db_engine(TEST_DATABASE_URL)
    with engine.begin() as connection:
        connection.execute(text("TRUNCATE clients, documents CASCADE"))
    engine.dispose()
