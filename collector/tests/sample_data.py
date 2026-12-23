import json
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

import httpx

from mbta_collector.client import BASE_API_URL, HttpMbtaClient

SOURCE = "attleboro-inbound"
FETCHED_AT = datetime(2026, 12, 21, 12, 0, tzinfo=UTC)
PAYLOAD = {"result": "Hello world"}
VALID_ENV = {
    "MBTA_API_KEY": "asdfasdfasdf",
    "DATABASE_URL": "postgresql://user:s3cret-pw@localhost:5432/mbta",
}
FIXTURES_DIR = Path(__file__).parent / "fixtures"
TEST_API_KEY = "test-key-xyz"


def load_fixtures(name: str) -> object:
    return json.loads((FIXTURES_DIR / name).read_text(encoding="utf-8"))


def make_client(handler: Callable[[httpx.Request], httpx.Response]) -> HttpMbtaClient:
    transport = httpx.MockTransport(handler)
    http = httpx.Client(base_url=BASE_API_URL, transport=transport)
    return HttpMbtaClient(http, TEST_API_KEY)
