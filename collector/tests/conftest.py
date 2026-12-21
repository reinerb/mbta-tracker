import os
from collections.abc import Iterator
from datetime import UTC, datetime

import psycopg
import pytest

from mbta_collector.store import PostgresSnapshotStore

pytestmark = pytest.mark.integration

SOURCE = "attleboro-inbound"
FETCHED_AT = datetime(2026, 12, 21, 12, 0, tzinfo=UTC)
PAYLOAD = {"result": "Hello world!"}


@pytest.fixture
def db_conn() -> Iterator[psycopg.Connection]:
    db_url = os.environ.get("TEST_DATABASE_URL")

    if not db_url:
        pytest.skip(reason="TEST_DATABASE_URL is not set, check .env")

    conn = psycopg.connect(db_url)

    yield conn

    try:
        conn.rollback()
    finally:
        conn.close()


@pytest.fixture
def store(db_conn: psycopg.Connection) -> PostgresSnapshotStore:
    snapshot_store = PostgresSnapshotStore(db_conn)
    snapshot_store.ensure_schema()
    return snapshot_store
