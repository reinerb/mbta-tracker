import pytest

from mbta import build_url


@pytest.mark.parametrize(
    ("time", "expected"),
    [
        ("17:00", "16:00"),
        ("09:05", "08:05"),
        ("00:30", "23:30"),
        ("02:59", "25:59"),
        ("03:00", "02:00"),
    ],
)
def test_min_time_is_an_hour_earlier_in_the_service_day(time, expected):
    url = build_url(f"2026-12-24T{time}:00-05:00", 1)

    assert f"filter[min_time]={expected}" in url


@pytest.mark.parametrize("direction", [0, 1])
def test_url_includes_direction(direction):
    url = build_url("2026-12-24T17:00:00-05:00", direction)

    assert f"filter[direction_id]={direction}" in url
