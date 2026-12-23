from datetime import datetime

import pytest

from mbta_collector.cli import SMOKE_TEST_PAYLOAD, SMOKE_TEST_SOURCE, run
from mbta_collector.errors import StorageError
from tests.fakes import FakeSnapshotStore, FakeStoreOpener
from tests.sample_data import FETCHED_AT, VALID_ENV

SECRETS = ["asdfasdfasdf", "s3cret-pw"]


def fixed_clock() -> datetime:
    return FETCHED_AT


def test_valid_env_exits_0_and_reports_the_save(
    capsys: pytest.CaptureFixture[str],
) -> None:
    store_opener = FakeStoreOpener(FakeSnapshotStore())

    exit_code = run(VALID_ENV, open_store=store_opener.open, now=fixed_clock)
    captured = capsys.readouterr()

    assert exit_code == 0
    assert "Loaded " in captured.out
    assert "saved" in captured.out
    assert not captured.err


def test_valid_env_saves_one_smoke_snapshot() -> None:
    store = FakeSnapshotStore()
    store_opener = FakeStoreOpener(store)

    run(VALID_ENV, open_store=store_opener.open, now=fixed_clock)

    assert store_opener.urls == [VALID_ENV["DATABASE_URL"]]
    assert store.schema_ensured is True
    assert store.snapshots == {(SMOKE_TEST_SOURCE, FETCHED_AT): SMOKE_TEST_PAYLOAD}


def test_existing_snapshot_is_reported_as_skipped(
    capsys: pytest.CaptureFixture[str],
) -> None:
    store = FakeSnapshotStore()
    store.save_snapshot(SMOKE_TEST_SOURCE, FETCHED_AT, SMOKE_TEST_PAYLOAD)
    store_opener = FakeStoreOpener(store)

    exit_code = run(VALID_ENV, open_store=store_opener.open, now=fixed_clock)
    captured = capsys.readouterr()

    assert exit_code == 0
    assert "already saved, skipped" in captured.out
    assert len(store.snapshots) == 1


def test_invalid_env_exits_1_without_touching_the_database(
    capsys: pytest.CaptureFixture[str],
) -> None:
    store_opener = FakeStoreOpener(FakeSnapshotStore())

    exit_code = run({}, open_store=store_opener.open, now=fixed_clock)
    captured = capsys.readouterr()

    assert exit_code == 1
    assert not captured.out
    assert "MBTA_API_KEY" in captured.err
    assert store_opener.urls == []


def test_unreachable_database_exits_1_with_a_message(
    capsys: pytest.CaptureFixture[str],
) -> None:
    store = FakeSnapshotStore()
    store_opener = FakeStoreOpener(
        store, error=StorageError("Database error: connection refused")
    )

    exit_code = run(VALID_ENV, open_store=store_opener.open, now=fixed_clock)
    captured = capsys.readouterr()

    assert exit_code == 1
    assert "Database error" in captured.err
    assert "Loaded " in captured.out
    assert "saved" not in captured.out
    assert store.snapshots == {}


@pytest.mark.parametrize(
    "error",
    [None, StorageError("Database error: connection refused")],
    ids=["database-up", "database-down"],
)
def test_secrets_are_never_printed(
    capsys: pytest.CaptureFixture[str], error: StorageError | None
) -> None:
    store_opener = FakeStoreOpener(FakeSnapshotStore(), error=error)

    run(VALID_ENV, open_store=store_opener.open, now=fixed_clock)
    captured = capsys.readouterr()

    for secret in SECRETS:
        assert secret not in captured.out
        assert secret not in captured.err
