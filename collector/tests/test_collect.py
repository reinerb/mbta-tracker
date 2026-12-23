from datetime import datetime

import pytest

from mbta_collector.client import Direction
from mbta_collector.collect import Outcome, collect_once
from mbta_collector.errors import StorageError
from tests.fakes import FakeMbtaClient, FakeSnapshotStore
from tests.sample_data import FETCHED_AT, load_fixtures

INBOUND = "attleboro-inbound"
OUTBOUND = "attleboro-outbound"
INBOUND_PAYLOAD = load_fixtures("schedules_inbound_live.json")
OUTBOUND_PAYLOAD = load_fixtures("schedules_outbound_live.json")


def make_fake_client(fail_for: set[str] | None = None) -> FakeMbtaClient:
    return FakeMbtaClient(
        {"1": INBOUND_PAYLOAD, "0": OUTBOUND_PAYLOAD}, fail_for=fail_for or set()
    )


class FailingSnapshotStore(FakeSnapshotStore):
    """A store whose database is down: every save raises StorageError."""

    def save_snapshot(self, source: str, fetched_at: datetime, payload: object) -> bool:
        raise StorageError("Database error: connection lost")


def test_saves_one_snapshot_per_source_at_the_same_time() -> None:
    store = FakeSnapshotStore()

    collect_once(make_fake_client(), store, FETCHED_AT)

    assert set(store.snapshots) == {(INBOUND, FETCHED_AT), (OUTBOUND, FETCHED_AT)}


def test_saves_each_payload_under_its_own_source() -> None:
    store = FakeSnapshotStore()

    collect_once(make_fake_client(), store, FETCHED_AT)

    assert store.snapshots[(INBOUND, FETCHED_AT)] == INBOUND_PAYLOAD
    assert store.snapshots[(OUTBOUND, FETCHED_AT)] == OUTBOUND_PAYLOAD


def test_requests_each_source_with_its_own_direction() -> None:
    client = make_fake_client()

    collect_once(client, FakeSnapshotStore(), FETCHED_AT)

    direction_ids = [request["filter[direction_id]"] for request in client.requests]
    assert sorted(direction_ids) == ["0", "1"]


def test_reports_saved_for_every_source() -> None:
    outcomes = collect_once(make_fake_client(), FakeSnapshotStore(), FETCHED_AT)

    assert outcomes == {INBOUND: Outcome.SAVED, OUTBOUND: Outcome.SAVED}


def test_one_failed_fetch_does_not_stop_the_other_source() -> None:
    store = FakeSnapshotStore()

    outcomes = collect_once(make_fake_client(fail_for={"1"}), store, FETCHED_AT)

    assert outcomes == {INBOUND: Outcome.FETCH_FAILED, OUTBOUND: Outcome.SAVED}
    assert set(store.snapshots) == {(OUTBOUND, FETCHED_AT)}


def test_every_fetch_failing_saves_nothing() -> None:
    store = FakeSnapshotStore()

    outcomes = collect_once(make_fake_client(fail_for={"0", "1"}), store, FETCHED_AT)

    assert outcomes == {INBOUND: Outcome.FETCH_FAILED, OUTBOUND: Outcome.FETCH_FAILED}
    assert store.snapshots == {}


def test_existing_snapshot_is_reported_as_duplicate_and_left_alone() -> None:
    store = FakeSnapshotStore()
    store.save_snapshot(INBOUND, FETCHED_AT, {"earlier": "payload"})

    outcomes = collect_once(make_fake_client(), store, FETCHED_AT)

    assert outcomes == {INBOUND: Outcome.DUPLICATE, OUTBOUND: Outcome.SAVED}
    assert store.snapshots[(INBOUND, FETCHED_AT)] == {"earlier": "payload"}


def test_only_the_given_sources_are_collected() -> None:
    client = make_fake_client()
    store = FakeSnapshotStore()

    outcomes = collect_once(
        client, store, FETCHED_AT, sources={"just-outbound": Direction.OUTBOUND}
    )

    assert outcomes == {"just-outbound": Outcome.SAVED}
    assert len(client.requests) == 1
    assert set(store.snapshots) == {("just-outbound", FETCHED_AT)}


def test_storage_errors_are_not_caught() -> None:
    with pytest.raises(StorageError):
        collect_once(make_fake_client(), FailingSnapshotStore(), FETCHED_AT)
