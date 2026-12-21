from datetime import UTC, datetime
from zoneinfo import ZoneInfo

import psycopg
import pytest

from mbta_collector.store import PostgresSnapshotStore

pytestmark = pytest.mark.integration

SOURCE = "attleboro-inbound"
FETCHED_AT = datetime(2026, 12, 21, 12, 0, tzinfo=UTC)
PAYLOAD = {"result": "Hello world"}


def test_ensure_schema_creates_table(db_conn: psycopg.Connection) -> None:
    store = PostgresSnapshotStore(db_conn)

    store.ensure_schema()

    row = db_conn.execute(
        """
            SELECT EXISTS (
                SELECT 1
                FROM information_schema.tables
                WHERE table_schema = %s
                    AND table_name = %s
            );
        """,
        ("public", "raw_snapshots"),
    ).fetchone()
    assert row == (True,)


def test_ensure_schema_twice_does_not_throw(db_conn: psycopg.Connection) -> None:
    store = PostgresSnapshotStore(db_conn)
    store.ensure_schema()
    store.ensure_schema()


def test_new_snapshot_is_saved(
    store: PostgresSnapshotStore, db_conn: psycopg.Connection
) -> None:
    inserted = store.save_snapshot(SOURCE, FETCHED_AT, PAYLOAD)

    rows = db_conn.execute("SELECT source, fetched_at FROM raw_snapshots").fetchall()

    assert inserted is True
    assert rows == [(SOURCE, FETCHED_AT)]


def test_duplicate_key_is_saved_only_once(
    store: PostgresSnapshotStore, db_conn: psycopg.Connection
) -> None:
    inserted = store.save_snapshot(SOURCE, FETCHED_AT, PAYLOAD)
    not_inserted = store.save_snapshot(SOURCE, FETCHED_AT, PAYLOAD)

    rows = db_conn.execute(
        """
            SELECT source, fetched_at
            FROM raw_snapshots
            WHERE source = %s
                AND fetched_at = %s;
        """,
        (SOURCE, FETCHED_AT),
    ).fetchall()

    assert inserted is True
    assert not_inserted is False
    assert len(rows) == 1


def test_different_sources_are_different_snapshots(
    store: PostgresSnapshotStore, db_conn: psycopg.Connection
) -> None:
    inbound = store.save_snapshot(SOURCE, FETCHED_AT, PAYLOAD)
    outbound = store.save_snapshot("attleboro-outbound", FETCHED_AT, PAYLOAD)

    rows = db_conn.execute(
        """
            SELECT source
            FROM raw_snapshots
            WHERE fetched_at = %s;
        """,
        (FETCHED_AT,),
    ).fetchall()

    assert inbound is True
    assert outbound is True
    assert len(rows) == 2
    assert sorted(rows) == [("attleboro-inbound",), ("attleboro-outbound",)]


def test_different_times_are_different_snapshots(
    store: PostgresSnapshotStore, db_conn: psycopg.Connection
) -> None:
    today = store.save_snapshot(SOURCE, FETCHED_AT, PAYLOAD)
    yesterday = store.save_snapshot(
        SOURCE, datetime(2026, 12, 20, 12, 0, tzinfo=UTC), PAYLOAD
    )

    rows = db_conn.execute(
        """
            SELECT fetched_at
            FROM raw_snapshots
            WHERE source = %s;
        """,
        (SOURCE,),
    ).fetchall()

    assert today is True
    assert yesterday is True
    assert len(rows) == 2


def test_payload_round_trips(
    store: PostgresSnapshotStore, db_conn: psycopg.Connection
) -> None:
    test_payload = {
        "bool": True,
        "dict": {"hello": "Hello world"},
        "number": 12345,
        "list": [4, "yes", False],
        "none": None,
    }
    store.save_snapshot(SOURCE, FETCHED_AT, test_payload)

    row = db_conn.execute(
        """
            SELECT payload
            FROM raw_snapshots
            WHERE source = %s;
        """,
        (SOURCE,),
    ).fetchone()

    assert row is not None
    assert row[0] == test_payload


def test_datetime_round_trips(
    store: PostgresSnapshotStore, db_conn: psycopg.Connection
) -> None:
    test_fetched_at = datetime(2026, 12, 21, 12, 0, tzinfo=ZoneInfo("America/New_York"))
    store.save_snapshot(SOURCE, test_fetched_at, PAYLOAD)

    row = db_conn.execute(
        """
            SELECT fetched_at
            FROM raw_snapshots
            WHERE source = %s;
        """,
        (SOURCE,),
    ).fetchone()

    assert row is not None
    assert row[0].tzinfo is not None
    assert row[0] == test_fetched_at
