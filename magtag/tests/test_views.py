import pytest

from trains import Train
from views import format_row, format_time, invert_direction, rows_for, title_for


def train_at(time: str) -> Train:
    return Train(f"2026-12-22T{time}:00-05:00", None, False)


def test_invert_direction():
    assert invert_direction(0) == 1
    assert invert_direction(1) == 0


def test_title_for():
    assert title_for(0) == "Outbound"
    assert title_for(1) == "Inbound"


def test_inverting_direction_changes_title():
    assert title_for(invert_direction(0)) == "Inbound"
    assert title_for(invert_direction(1)) == "Outbound"


@pytest.mark.parametrize("direction", [2, -1])
def test_inverting_invalid_direction_raises_value_error(direction):
    with pytest.raises(ValueError):
        invert_direction(direction)


@pytest.mark.parametrize("direction", [2, -1])
def test_title_for_invalid_direction_raises_value_error(direction):
    with pytest.raises(ValueError):
        title_for(direction)


@pytest.mark.parametrize(
    ("timestamp, expected"),
    [
        ("2026-12-22T12:30:07-05:00", "12:30"),
        ("2026-12-22T09:07:07-05:00", "9:07"),
        ("2026-12-22T00:05:07-05:00", "12:05"),
        ("2026-12-22T17:24:07-05:00", "5:24"),
    ],
)
def test_format_time(timestamp, expected):
    assert format_time(timestamp) == expected


@pytest.mark.parametrize(
    ("train", "expected"),
    [
        (
            Train(
                scheduled="2026-12-22T12:30:07-05:00", estimated=None, cancelled=False
            ),
            "12:30",
        ),
        (
            Train(
                scheduled="2026-12-22T12:30:07-05:00",
                estimated="2026-12-22T12:30:07-05:00",
                cancelled=False,
            ),
            "12:30 On time",
        ),
        (
            Train(
                scheduled="2026-12-22T12:30:07-05:00",
                estimated="2026-12-22T12:45:07-05:00",
                cancelled=False,
            ),
            "12:30 now 12:45",
        ),
        (
            Train(
                scheduled="2026-12-22T12:30:07-05:00", estimated=None, cancelled=True
            ),
            "12:30 Cancelled",
        ),
    ],
)
def test_format_row(train, expected) -> None:
    assert format_row(train) == expected


@pytest.mark.parametrize(
    ("trains", "expected"),
    [
        ([], ["No trains", "", ""]),
        ([train_at("17:24")], ["5:24", "", ""]),
        (
            [train_at("17:24"), train_at("17:50"), train_at("18:24")],
            ["5:24", "5:50", "6:24"],
        ),
        (
            [
                train_at("17:24"),
                train_at("17:50"),
                train_at("18:24"),
                train_at("19:24"),
            ],
            ["5:24", "5:50", "6:24"],
        ),
    ],
    ids=["none", "fewer than count", "exactly count", "more than count"],
)
def test_rows_for(trains, expected):
    assert rows_for(trains) == expected
