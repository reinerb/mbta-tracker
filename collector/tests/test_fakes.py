from datetime import timedelta

import pytest

from mbta_collector.errors import FetchError, StorageError
from tests.fakes import FakeMbtaClient, FakeSnapshotStore, FakeStoreOpener
from tests.sample_data import FETCHED_AT, PAYLOAD, SOURCE, VALID_ENV

DB_URL = VALID_ENV["DATABASE_URL"]


def test_ensure_schema_is_recorded() -> None:
    store = FakeSnapshotStore()

    store.ensure_schema()

    assert store.schema_ensured is True


def test_new_snapshot_is_saved() -> None:
    store = FakeSnapshotStore()

    saved = store.save_snapshot(SOURCE, FETCHED_AT, PAYLOAD)

    assert saved is True
    assert store.snapshots == {(SOURCE, FETCHED_AT): PAYLOAD}


def test_duplicate_key_is_saved_only_once() -> None:
    store = FakeSnapshotStore()
    store.save_snapshot(SOURCE, FETCHED_AT, PAYLOAD)

    saved_again = store.save_snapshot(SOURCE, FETCHED_AT, {"different": "payload"})

    assert saved_again is False
    assert store.snapshots == {(SOURCE, FETCHED_AT): PAYLOAD}


def test_duplicate_is_detected_even_with_an_empty_payload() -> None:
    store = FakeSnapshotStore()
    store.save_snapshot(SOURCE, FETCHED_AT, {})

    saved_again = store.save_snapshot(SOURCE, FETCHED_AT, PAYLOAD)

    assert saved_again is False
    assert store.snapshots == {(SOURCE, FETCHED_AT): {}}


def test_different_sources_and_times_are_different_snapshots() -> None:
    store = FakeSnapshotStore()
    later = FETCHED_AT + timedelta(minutes=1)

    results = [
        store.save_snapshot(SOURCE, FETCHED_AT, PAYLOAD),
        store.save_snapshot("attleboro-outbound", FETCHED_AT, PAYLOAD),
        store.save_snapshot(SOURCE, later, PAYLOAD),
    ]

    assert results == [True, True, True]
    assert len(store.snapshots) == 3


def test_opener_yields_the_store_it_was_given() -> None:
    store = FakeSnapshotStore()
    store_opener = FakeStoreOpener(store)

    with store_opener.open(DB_URL) as opened:
        assert opened is store


def test_opener_records_each_url() -> None:
    store_opener = FakeStoreOpener(FakeSnapshotStore())

    with store_opener.open(DB_URL):
        pass
    with store_opener.open("postgresql://other"):
        pass

    assert store_opener.urls == [DB_URL, "postgresql://other"]


def test_failing_opener_raises_its_error_and_still_records_the_url() -> None:
    store_opener = FakeStoreOpener(
        FakeSnapshotStore(), error=StorageError("Database error: down")
    )

    with (
        pytest.raises(StorageError, match="Database error: down"),
        store_opener.open(DB_URL),
    ):
        pytest.fail("The body of the with block should never run")

    assert store_opener.urls == [DB_URL]


def test_fake_client_answers_by_direction_and_records_requests() -> None:
    client = FakeMbtaClient({"1": {"data": ["in"]}, "0": {"data": ["out"]}})

    inbound = client.fetch_schedules({"filter[direction_id]": "1"})
    outbound = client.fetch_schedules({"filter[direction_id]": "0"})

    assert inbound == {"data": ["in"]}
    assert outbound == {"data": ["out"]}
    assert client.requests == [
        {"filter[direction_id]": "1"},
        {"filter[direction_id]": "0"},
    ]


def test_fake_client_raises_fetch_error_for_failing_directions() -> None:
    client = FakeMbtaClient({"1": {"data": []}}, fail_for={"1"})

    with pytest.raises(FetchError):
        client.fetch_schedules({"filter[direction_id]": "1"})

    assert client.requests == [{"filter[direction_id]": "1"}]


def test_failing_opener_can_fail_only_on_chosen_calls() -> None:
    opener = FakeStoreOpener(
        FakeSnapshotStore(), error=StorageError("Database error: down"), fail_on={2}
    )

    with opener.open(DB_URL):
        pass
    with pytest.raises(StorageError), opener.open(DB_URL):
        pytest.fail("The second call should fail before the body runs")
    with opener.open(DB_URL):
        pass

    assert len(opener.urls) == 3
