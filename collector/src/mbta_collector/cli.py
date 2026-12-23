import logging
import os
import sys
import time
from collections.abc import Callable, Mapping
from datetime import UTC, datetime

from mbta_collector.client import ClientOpener, MbtaClient, open_mbta_client
from mbta_collector.collect import Outcome, collect_once
from mbta_collector.errors import ConfigError, StorageError
from mbta_collector.settings import Settings, load_settings
from mbta_collector.store import StoreOpener, open_postgres_store

logger = logging.getLogger(__name__)


def utc_now() -> datetime:
    return datetime.now(UTC)


def poll_forever(
    settings: Settings,
    client: MbtaClient,
    open_store: StoreOpener,
    clock: Callable[[], datetime],
    sleep: Callable[[float], None],
    polls: int | None,
) -> None:
    poll_count = 0
    while polls is None or poll_count < polls:
        if poll_count > 0:
            sleep(settings.poll_interval_seconds)
        poll_count += 1

        now = clock()
        try:
            with open_store(settings.database_url) as store:
                outcome = collect_once(client, store, now)
        except StorageError as exc:
            logger.error("Failed to save snapshot: %s", exc)
            continue

        for source, result in outcome.items():
            logger.log(
                logging.WARNING if result is Outcome.FETCH_FAILED else logging.INFO,
                "%s: %s=%s",
                now.isoformat(),
                source,
                result.value,
            )


def run(
    env: Mapping[str, str],
    open_store: StoreOpener = open_postgres_store,
    open_client: ClientOpener = open_mbta_client,
    clock: Callable[[], datetime] = utc_now,
    *,
    sleep: Callable[[float], None] = time.sleep,
    polls: int | None = None,
) -> int:
    try:
        settings = load_settings(env)
    except ConfigError as exc:
        logger.error("Failed to load settings: %s", exc)
        return 1

    try:
        with open_store(settings.database_url) as store:
            store.ensure_schema()
    except StorageError as exc:
        logger.error("Failed to ensure database schema: %s", exc)
        return 1

    with open_client(settings.mbta_api_key) as client:
        poll_forever(
            settings,
            client,
            open_store,
            clock,
            sleep,
            polls,
        )

    return 0


def main() -> None:
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s"
    )
    try:
        sys.exit(run(os.environ))
    except KeyboardInterrupt:
        logger.info("Exiting on user request")
