from collections.abc import Mapping
from datetime import datetime
from enum import Enum

from mbta_collector.client import SOURCES, Direction, MbtaClient, build_schedule_params
from mbta_collector.errors import FetchError
from mbta_collector.store import SnapshotStore


class Outcome(Enum):
    SAVED = "saved"
    DUPLICATE = "duplicate"
    FETCH_FAILED = "fetch failed"


def collect_once(
    client: MbtaClient,
    store: SnapshotStore,
    now: datetime,
    sources: Mapping[str, Direction] = SOURCES,
) -> dict[str, Outcome]:
    results: dict[str, Outcome] = {}

    for source, direction in sources.items():
        params = build_schedule_params(now, direction)
        try:
            payload = client.fetch_schedules(params)
        except FetchError:
            results[source] = Outcome.FETCH_FAILED
        else:
            saved = store.save_snapshot(source, now, payload)
            results[source] = Outcome.SAVED if saved else Outcome.DUPLICATE

    return results
