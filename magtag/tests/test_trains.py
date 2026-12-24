import json
from pathlib import Path

import pytest

from trains import parse_trains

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
