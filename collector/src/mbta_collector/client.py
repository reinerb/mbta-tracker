from collections.abc import Mapping
from datetime import datetime
from enum import IntEnum
from typing import Protocol
from zoneinfo import ZoneInfo

BOSTON_TZ = ZoneInfo("America/New_York")
STOP_ID = "place-NEC-1969"
ROUTE_ID = "CR-Providence"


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
    def fetch_schedules(self, params: Mapping[str, str]) -> object: ...
