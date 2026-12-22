from collections.abc import Callable, Generator
from contextlib import AbstractContextManager, contextmanager
from datetime import datetime
from typing import Protocol

import psycopg
from psycopg.types.json import Jsonb

from mbta_collector.errors import StorageError
from mbta_collector.schema import SCHEMA_QUERY


class SnapshotStore(Protocol):
    def ensure_schema(self) -> None: ...
    def save_snapshot(
        self, source: str, fetched_at: datetime, payload: object
    ) -> bool: ...


type StoreOpener = Callable[[str], AbstractContextManager[SnapshotStore]]


class PostgresSnapshotStore:
    def __init__(self, conn: psycopg.Connection) -> None:
        self._conn = conn

    def ensure_schema(self) -> None:
        self._conn.execute(SCHEMA_QUERY)

    def save_snapshot(self, source: str, fetched_at: datetime, payload: object) -> bool:
        result = self._conn.execute(
            """
                INSERT INTO raw_snapshots (source, fetched_at, payload)
                VALUES (%s, %s, %s)
                ON CONFLICT (source, fetched_at) DO NOTHING
                RETURNING id
            """,
            (source, fetched_at, Jsonb(payload)),
        ).fetchone()

        return result is not None


@contextmanager
def open_postgres_store(db_url: str) -> Generator[SnapshotStore]:
    try:
        with psycopg.connect(db_url) as conn:
            yield PostgresSnapshotStore(conn)
    except psycopg.Error as exc:
        raise StorageError(f"Database error: {exc}") from exc
