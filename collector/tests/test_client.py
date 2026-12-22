from datetime import UTC, datetime

import pytest

from mbta_collector.client import (
    BOSTON_TZ,
    ROUTE_ID,
    STOP_ID,
    Direction,
    build_schedule_params,
)


@pytest.mark.parametrize(
    ("direction", "expected_id"),
    [(Direction.INBOUND, "1"), (Direction.OUTBOUND, "0")],
)
def test_builder_builds_with_correct_fixed_params(
    direction: Direction, expected_id: str
) -> None:
    params = build_schedule_params(
        datetime(2026, 12, 21, 12, 30, tzinfo=BOSTON_TZ), direction
    )

    assert params["filter[stop]"] == STOP_ID
    assert params["filter[route]"] == ROUTE_ID
    assert params["filter[direction_id]"] == expected_id
    assert params["include"] == "prediction"
    assert params["sort"] == "arrival_time"


def test_typical_window_creates_correct_time_range() -> None:
    params = build_schedule_params(
        datetime(2026, 12, 21, 12, 30, tzinfo=BOSTON_TZ), Direction.INBOUND
    )

    assert params["filter[min_time]"] == "11:30"
    assert params["filter[max_time]"] == "14:00"


def test_early_window_begins_at_midnight() -> None:
    params = build_schedule_params(
        datetime(2026, 12, 21, 0, 30, tzinfo=BOSTON_TZ), Direction.INBOUND
    )

    assert params["filter[min_time]"] == "00:00"
    assert params["filter[max_time]"] == "02:00"


def test_late_window_passes_midnight() -> None:
    params = build_schedule_params(
        datetime(2026, 12, 21, 23, 30, tzinfo=BOSTON_TZ), Direction.INBOUND
    )

    assert params["filter[min_time]"] == "22:30"
    assert params["filter[max_time]"] == "25:00"


def test_builds_time_in_correct_time_zone() -> None:
    params = build_schedule_params(
        datetime(2026, 12, 21, 12, 30, tzinfo=UTC), Direction.INBOUND
    )

    assert params["filter[min_time]"] == "06:30"
    assert params["filter[max_time]"] == "09:00"


def test_builder_accounts_for_daylight_savings() -> None:
    params = build_schedule_params(
        datetime(2026, 8, 21, 12, 30, tzinfo=UTC), Direction.INBOUND
    )

    assert params["filter[min_time]"] == "07:30"
    assert params["filter[max_time]"] == "10:00"


def test_naive_datetime_raises() -> None:
    with pytest.raises(
        ValueError, match="now argument must include explicit time zone info"
    ):
        build_schedule_params(datetime(2026, 12, 21, 12, 30), Direction.INBOUND)  # noqa: DTZ001
