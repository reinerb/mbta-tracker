from collections.abc import Generator
from contextlib import contextmanager
from datetime import datetime

from mbta_collector.errors import StorageError
from tests.sample_data import FETCHED_AT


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


class FakeOpener:
    def __init__(
        self, store: FakeSnapshotStore, error: StorageError | None = None
    ) -> None:
        self.store = store
        self.error = error
        self.urls: list[str] = []

    @contextmanager
    def open(self, db_url: str) -> Generator[FakeSnapshotStore]:
        self.urls.append(db_url)

        if self.error is not None:
            raise self.error

        yield self.store
