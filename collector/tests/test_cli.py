import logging
from collections.abc import Mapping
from datetime import datetime, timedelta
from typing import Any

import pytest

from mbta_collector.cli import run
from mbta_collector.errors import StorageError
from tests.fakes import (
    FakeClientOpener,
    FakeMbtaClient,
    FakeSnapshotStore,
    FakeStoreOpener,
)
from tests.sample_data import FETCHED_AT, VALID_ENV, load_fixtures

INBOUND = "attleboro-inbound"
OUTBOUND = "attleboro-outbound"
DEFAULT_INTERVAL = 60
SECRETS = [VALID_ENV["MBTA_API_KEY"], "s3cret-pw"]
TIMES = [FETCHED_AT + timedelta(minutes=minute) for minute in range(3)]


class Harness:
    def __init__(
        self,
        store_error: StorageError | None = None,
        fail_on: set[int] | None = None,
        fetch_fails_for: set[str] | None = None,
    ) -> None:
        self.store = FakeSnapshotStore()
        self.store_opener = FakeStoreOpener(
            self.store, error=store_error, fail_on=fail_on or set()
        )
        self.client = FakeMbtaClient(
            {
                "1": load_fixtures("schedules_inbound_live.json"),
                "0": load_fixtures("schedules_outbound_live.json"),
            },
            fail_for=fetch_fails_for or set(),
        )
        self.client_opener = FakeClientOpener(self.client)
        self.sleeps: list[float] = []
        self._times = iter(TIMES)

    def clock(self) -> datetime:
        return next(self._times)

    def sleep(self, seconds: float) -> None:
        self.sleeps.append(seconds)

    def run(self, env: Mapping[str, str] = VALID_ENV, polls: int | None = 3) -> int:
        return run(
            env,
            open_store=self.store_opener.open,
            open_client=self.client_opener.open,
            clock=self.clock,
            sleep=self.sleep,
            polls=polls,
        )


@pytest.fixture(autouse=True)
def capture_info_logs(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO)


def test_three_polls_save_both_sources_at_each_time() -> None:
    harness = Harness()

    exit_code = harness.run(polls=3)

    assert exit_code == 0
    assert set(harness.store.snapshots) == {
        (source, time) for source in (INBOUND, OUTBOUND) for time in TIMES
    }


def test_sleeps_between_polls_but_not_after_the_last() -> None:
    harness = Harness()

    harness.run(polls=3)

    assert harness.sleeps == [DEFAULT_INTERVAL, DEFAULT_INTERVAL]


def test_uses_the_configured_poll_interval() -> None:
    harness = Harness()

    harness.run(env={**VALID_ENV, "POLL_INTERVAL_SECONDS": "30"}, polls=3)

    assert harness.sleeps == [30, 30]


def test_schema_is_ensured_and_store_opened_once_per_poll_plus_startup() -> None:
    harness = Harness()

    harness.run(polls=3)

    assert harness.store.schema_ensured is True
    assert harness.store_opener.urls == [VALID_ENV["DATABASE_URL"]] * 4


def test_client_is_opened_once_with_the_api_key() -> None:
    harness = Harness()

    harness.run(polls=3)

    assert harness.client_opener.api_keys == [VALID_ENV["MBTA_API_KEY"]]


def test_no_poll_limit_keeps_polling() -> None:
    class StopPolling(Exception):
        pass

    harness = Harness()
    sleeps: list[float] = []

    def sleep_then_stop(seconds: float) -> None:
        sleeps.append(seconds)
        if len(sleeps) == 2:
            raise StopPolling

    with pytest.raises(StopPolling):
        run(
            VALID_ENV,
            open_store=harness.store_opener.open,
            open_client=harness.client_opener.open,
            clock=harness.clock,
            sleep=sleep_then_stop,
            polls=None,
        )

    assert len(harness.store.snapshots) == 4


def test_storage_error_during_one_poll_does_not_stop_the_loop(
    caplog: pytest.LogCaptureFixture,
) -> None:
    harness = Harness(store_error=StorageError("Database error: gone"), fail_on={3})

    exit_code = harness.run(polls=3)

    assert exit_code == 0
    saved_times = {time for _, time in harness.store.snapshots}
    assert saved_times == {TIMES[0], TIMES[2]}
    assert harness.sleeps == [DEFAULT_INTERVAL, DEFAULT_INTERVAL]
    assert any(
        record.levelname == "ERROR" and "Database error: gone" in record.getMessage()
        for record in caplog.records
    )


def test_startup_storage_error_exits_1_without_polling(
    caplog: pytest.LogCaptureFixture,
) -> None:
    harness = Harness(store_error=StorageError("Database error: refused"))

    exit_code = harness.run(polls=3)

    assert exit_code == 1
    assert harness.store_opener.urls == [VALID_ENV["DATABASE_URL"]]
    assert harness.client_opener.api_keys == []
    assert harness.sleeps == []
    assert any(record.levelname == "ERROR" for record in caplog.records)


def test_config_error_exits_1_without_opening_anything(
    caplog: pytest.LogCaptureFixture,
) -> None:
    harness = Harness()

    exit_code = harness.run(env={}, polls=3)

    assert exit_code == 1
    assert harness.store_opener.urls == []
    assert harness.client_opener.api_keys == []
    assert "MBTA_API_KEY" in caplog.text


def test_each_poll_logs_each_source_at_info(caplog: pytest.LogCaptureFixture) -> None:
    Harness().run(polls=1)

    info = [r.getMessage() for r in caplog.records if r.levelname == "INFO"]
    assert any(f"{INBOUND}=saved" in message for message in info)
    assert any(f"{OUTBOUND}=saved" in message for message in info)


def test_failed_fetch_is_logged_as_warning(caplog: pytest.LogCaptureFixture) -> None:
    Harness(fetch_fails_for={"1"}).run(polls=1)

    warnings = [r.getMessage() for r in caplog.records if r.levelname == "WARNING"]
    assert any(f"{INBOUND}=fetch failed" in message for message in warnings)
    assert not any(OUTBOUND in message for message in warnings)


@pytest.mark.parametrize(
    "harness_options",
    [
        {},
        {"fetch_fails_for": {"0", "1"}},
        {"store_error": StorageError("Database error: gone"), "fail_on": {2}},
        {"store_error": StorageError("Database error: refused")},
    ],
    ids=["healthy", "fetch-failures", "poll-storage-error", "startup-storage-error"],
)
def test_secrets_are_never_logged(
    harness_options: dict[str, Any], caplog: pytest.LogCaptureFixture
) -> None:
    Harness(**harness_options).run(polls=2)

    for secret in SECRETS:
        assert secret not in caplog.text
