from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

from clock import format_timestamp, utc_offset_hours

BOSTON = ZoneInfo("America/New_York")


def test_utc_offset_matches_zoneinfo() -> None:
    timestamp = datetime(2026, 1, 1, 0, 0, 0, tzinfo=UTC)
    mismatched = []

    while timestamp.year < 2030:
        check = utc_offset_hours(timestamp.timetuple())
        offset = timestamp.astimezone(BOSTON).utcoffset()
        assert offset is not None
        expected = offset // timedelta(hours=1)
        if check != expected:
            mismatched.append(timestamp)

        timestamp += timedelta(hours=1)

    assert mismatched == []


def test_format_timestamp_pads_every_field():
    local = datetime(2026, 3, 5, 9, 7, 2).timetuple()

    assert format_timestamp(local, -5) == "2026-03-05T09:07:02-05:00"


def test_format_timestamp_works_for_dst():
    local = datetime(2026, 8, 5, 9, 7, 2).timetuple()

    assert format_timestamp(local, -4) == "2026-08-05T09:07:02-04:00"
