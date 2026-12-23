from collections.abc import Callable, Generator, Mapping
from contextlib import AbstractContextManager, contextmanager
from datetime import datetime
from enum import IntEnum
from typing import Protocol, cast
from zoneinfo import ZoneInfo

import httpx

from mbta_collector.errors import FetchError

BOSTON_TZ = ZoneInfo("America/New_York")
STOP_ID = "place-NEC-1969"
ROUTE_ID = "CR-Providence"
BASE_API_URL = "https://api-v3.mbta.com"


class Direction(IntEnum):
    INBOUND = 1
    OUTBOUND = 0


SOURCES = {
    "attleboro-inbound": Direction.INBOUND,
    "attleboro-outbound": Direction.OUTBOUND,
}


def _format_minutes(m: int) -> str:
    return f"{m // 60:02d}:{m % 60:02d}"


def build_schedule_params(now: datetime, direction: Direction) -> dict[str, str]:
    """
    Builds parameters for the MBTA API query.

    Args:
        now (datetime): the time to build the range around
        direction (Direction): the travel direction to request

    Returns:
        dict[str, str]: query parameters
    """

    if now.tzinfo is None:
        raise ValueError("now argument must include explicit time zone info")

    local_time = now.astimezone(BOSTON_TZ)
    minutes_since_midnight = local_time.hour * 60 + local_time.minute

    min_time = max(0, minutes_since_midnight - 60)
    max_time = minutes_since_midnight + 90

    return {
        "filter[stop]": STOP_ID,
        "filter[route]": ROUTE_ID,
        "filter[direction_id]": str(direction.value),
        "filter[min_time]": _format_minutes(min_time),
        "filter[max_time]": _format_minutes(max_time),
        "include": "prediction",
        "sort": "arrival_time",
    }


class MbtaClient(Protocol):
    """
    A client for retrieving data for the MBTA collector.
    """

    def fetch_schedules(self, params: Mapping[str, str]) -> object: ...


class HttpMbtaClient:
    """
    The main HTTP client for connecting to the MBTA API.
    """

    def __init__(self, http: httpx.Client, api_key: str) -> None:
        self._http = http
        self._api_key = api_key

    def fetch_schedules(self, params: Mapping[str, str]) -> object:
        try:
            response = self._http.get(
                "/schedules", params=params, headers={"x-api-key": self._api_key}
            )
            response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            raise FetchError(f"MBTA returned HTTP {exc.response.status_code}") from exc
        except httpx.HTTPError as exc:
            raise FetchError(f"MBTA request failed: {exc}") from exc

        try:
            body: object = response.json()
        except ValueError as exc:
            raise FetchError(f"Fetch error: {exc}") from exc

        if not isinstance(body, dict):
            raise FetchError("Fetch error: response body is not a dict")

        document = cast(dict[str, object], body)
        if not isinstance(document.get("data"), list):
            raise FetchError("Fetch error: response is not of the expected shape")

        return document


type ClientOpener = Callable[[str], AbstractContextManager[MbtaClient]]


@contextmanager
def open_mbta_client(api_key: str) -> Generator[MbtaClient]:
    with httpx.Client(base_url=BASE_API_URL, timeout=10) as http:
        yield HttpMbtaClient(http, api_key)
