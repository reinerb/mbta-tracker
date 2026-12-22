import os
import sys
from collections.abc import Callable, Mapping
from datetime import UTC, datetime

from mbta_collector.errors import CollectorException
from mbta_collector.settings import load_settings
from mbta_collector.store import StoreOpener, open_postgres_store

SMOKE_TEST_SOURCE = "smoke-test"
SMOKE_TEST_PAYLOAD = {"smoke-test": "success"}


def utc_now() -> datetime:
    return datetime.now(UTC)


def run(
    env: Mapping[str, str],
    open_store: StoreOpener = open_postgres_store,
    now: Callable[[], datetime] = utc_now,
) -> int:
    try:
        settings = load_settings(env)
    except CollectorException as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print(f"Loaded {settings}.")

    try:
        with open_store(settings.database_url) as store:
            store.ensure_schema()
            saved = store.save_snapshot(SMOKE_TEST_SOURCE, now(), SMOKE_TEST_PAYLOAD)
    except CollectorException as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print(f"Smoke test {'saved' if saved else 'already saved, skipped'}.")

    return 0


def main() -> None:
    sys.exit(run(os.environ))
