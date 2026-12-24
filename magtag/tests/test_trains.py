import json
from pathlib import Path

import pytest

from trains import Train, next_trains, parse_trains

FIXTURES_DIR = Path(__file__).parent / "fixtures"


def load_fixtures(name: str) -> dict:
    return json.loads((FIXTURES_DIR / name).read_text(encoding="utf-8"))


def build_schedule_response(scheduled: str, prediction: dict | None = None) -> dict:
    link = None if prediction is None else {"id": "prediction-id"}
    included = (
        []
        if prediction is None
        else [{"id": "prediction-id", "attributes": prediction}]
    )

    return {
        "data": [
            {
                "attributes": {"arrival_time": scheduled},
                "relationships": {"prediction": {"data": link}},
            }
        ],
        "included": included,
    }


def test_empty_response_returns_empty_list() -> None:
    response = load_fixtures("schedules_empty.json")

    trains = parse_trains(response)

    assert trains == []


def test_inbound_schedule() -> None:
    response = load_fixtures("schedules_inbound_live.json")
    trains = parse_trains(response)

    assert len(trains) == 2
    assert trains[0].scheduled == "2026-12-22T17:24:00-05:00"
    assert trains[0].estimated == "2026-12-22T17:24:07-05:00"
    assert trains[0].cancelled is False
    assert trains[1].scheduled == "2026-12-22T18:24:00-05:00"
    assert trains[1].estimated is None
    assert trains[1].cancelled is False


def test_outbound_schedule() -> None:
    response = load_fixtures("schedules_outbound_live.json")
    trains = parse_trains(response)

    assert len(trains) == 4
    assert trains[0].scheduled == "2026-12-22T16:29:00-05:00"
    assert trains[0].estimated is None
    assert trains[0].cancelled is False
    assert trains[1].scheduled == "2026-12-22T17:02:00-05:00"
    assert trains[1].estimated is None
    assert trains[1].cancelled is False
    assert trains[2].scheduled == "2026-12-22T17:34:00-05:00"
    assert trains[2].estimated == "2026-12-22T17:35:16-05:00"
    assert trains[2].cancelled is False
    assert trains[3].scheduled == "2026-12-22T18:28:00-05:00"
    assert trains[3].estimated is None
    assert trains[3].cancelled is False


@pytest.mark.parametrize("relationship", ["CANCELLED", "SKIPPED"])
def test_cancelled_train(relationship):
    response = build_schedule_response(
        "2026-12-22T17:24:00-05:00",
        {"arrival_time": None, "schedule_relationship": relationship},
    )

    [train] = parse_trains(response)

    assert train.cancelled is True
    assert train.estimated is None


def test_empty_list_returns_empty_next_trains() -> None:
    next_trains_list = next_trains([], "2026-12-22T17:30:00-05:00")

    assert next_trains_list == []


def test_next_trains_respects_limit() -> None:
    response = load_fixtures("schedules_outbound_live.json")
    trains = parse_trains(response)

    next_trains_list = next_trains(trains, "2026-12-22T17:30:00-05:00", limit=1)

    assert len(next_trains_list) == 1


def test_next_trains_returns_correct_upcoming_trains() -> None:
    response = load_fixtures("schedules_outbound_live.json")
    trains = parse_trains(response)

    next_trains_list = next_trains(trains, "2026-12-22T17:00:00-05:00")

    assert len(next_trains_list) == 3
    assert next_trains_list[0].due == "2026-12-22T17:02:00-05:00"
    assert next_trains_list[1].due == "2026-12-22T17:35:16-05:00"
    assert next_trains_list[2].due == "2026-12-22T18:28:00-05:00"


def test_next_trains_respects_predictions():
    response = load_fixtures("schedules_outbound_live.json")
    trains = parse_trains(response)

    next_trains_list = next_trains(trains, "2026-12-22T17:34:30-05:00")

    assert len(next_trains_list) == 2
    assert next_trains_list[0].due == "2026-12-22T17:35:16-05:00"
    assert next_trains_list[1].due == "2026-12-22T18:28:00-05:00"


def test_late_train_sorts_after_on_time_train():
    trains = [
        Train("2026-12-22T17:24:00-05:00", "2026-12-22T18:30:00-05:00", False),
        Train("2026-12-22T17:50:00-05:00", None, False),
    ]

    next_trains_list = next_trains(trains, "2026-12-22T17:00:00-05:00")

    assert next_trains_list[0].due == "2026-12-22T17:50:00-05:00"
    assert next_trains_list[1].due == "2026-12-22T18:30:00-05:00"


def test_next_trains_keeps_cancelled_train():
    trains = [
        Train("2026-12-22T17:24:00-05:00", None, True),
        Train("2026-12-22T17:50:00-05:00", None, False),
    ]

    next_trains_list = next_trains(trains, "2026-12-22T17:00:00-05:00")

    assert len(next_trains_list) == 2
    assert next_trains_list[0].cancelled is True
    assert next_trains_list[1].cancelled is False
