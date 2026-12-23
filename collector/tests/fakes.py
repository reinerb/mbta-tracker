from collections.abc import Collection, Generator, Mapping
from contextlib import contextmanager
from datetime import datetime

from mbta_collector.errors import FetchError, StorageError


class FakeSnapshotStore:
    def __init__(self) -> None:
        self.schema_ensured = False
        self.snapshots: dict[tuple[str, datetime], object] = {}

    def ensure_schema(self) -> None:
        self.schema_ensured = True

    def save_snapshot(self, source: str, fetched_at: datetime, payload: object) -> bool:
        if (source, fetched_at) in self.snapshots:
            return False

        self.snapshots[(source, fetched_at)] = payload
        return True


class FakeStoreOpener:
    def __init__(
        self,
        store: FakeSnapshotStore,
        error: StorageError | None = None,
        fail_on: Collection[int] = (),
    ) -> None:
        self.store = store
        self.error = error
        self.fail_on = set(fail_on)
        self.urls: list[str] = []

    @contextmanager
    def open(self, db_url: str) -> Generator[FakeSnapshotStore]:
        self.urls.append(db_url)
        call_number = len(self.urls)

        if self.error is not None and (not self.fail_on or call_number in self.fail_on):
            raise self.error

        yield self.store


class FakeMbtaClient:
    def __init__(
        self, responses: Mapping[str, object], fail_for: Collection[str] = ()
    ) -> None:
        self.responses = dict(responses)
        self.fail_for = set(fail_for)
        self.requests: list[dict[str, str]] = []

    def fetch_schedules(self, params: Mapping[str, str]) -> object:
        self.requests.append(dict(params))
        direction_id = params["filter[direction_id]"]

        if direction_id in self.fail_for:
            raise FetchError(f"Fake fetch failure for direction {direction_id}")

        return self.responses[direction_id]


class FakeClientOpener:
    def __init__(self, client: FakeMbtaClient) -> None:
        self.client = client
        self.api_keys: list[str] = []

    @contextmanager
    def open(self, api_key: str) -> Generator[FakeMbtaClient]:
        self.api_keys.append(api_key)

        yield self.client
