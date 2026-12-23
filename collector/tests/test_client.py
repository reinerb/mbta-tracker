from collections.abc import Callable
from datetime import UTC, datetime

import httpx
import pytest

from mbta_collector.client import (
    BOSTON_TZ,
    ROUTE_ID,
    STOP_ID,
    Direction,
    build_schedule_params,
)
from mbta_collector.errors import FetchError
from tests.sample_data import TEST_API_KEY, load_fixtures, make_client

PARAMS = {
    "filter[stop]": "place-NEC-1969",
    "filter[direction_id]": "1",
    "include": "prediction",
}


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


def recording_handler(
    body: object,
) -> tuple[list[httpx.Request], Callable[[httpx.Request], httpx.Response]]:
    """A handler that answers 200 with `body` and saves every request it receives."""
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json=body)

    return requests, handler


def raising_handler(
    error: type[httpx.TransportError], message: str
) -> Callable[[httpx.Request], httpx.Response]:
    """A handler that fails the way a broken network would."""

    def handler(request: httpx.Request) -> httpx.Response:
        raise error(message, request=request)

    return handler


def test_sends_one_get_to_schedules() -> None:
    requests, handler = recording_handler(load_fixtures("schedules_empty.json"))

    make_client(handler).fetch_schedules(PARAMS)

    assert len(requests) == 1
    assert requests[0].method == "GET"
    assert requests[0].url.path == "/schedules"


def test_passes_params_through_unchanged() -> None:
    requests, handler = recording_handler(load_fixtures("schedules_empty.json"))

    make_client(handler).fetch_schedules(PARAMS)

    assert dict(requests[0].url.params) == PARAMS


def test_sends_api_key_in_header_not_url() -> None:
    requests, handler = recording_handler(load_fixtures("schedules_empty.json"))

    make_client(handler).fetch_schedules(PARAMS)

    assert requests[0].headers["x-api-key"] == TEST_API_KEY
    assert TEST_API_KEY not in str(requests[0].url)


@pytest.mark.parametrize(
    "fixture_name",
    [
        "schedules_inbound_live.json",
        "schedules_outbound_live.json",
        "schedules_empty.json",
    ],
)
def test_returns_body_unchanged(fixture_name: str) -> None:
    fixture = load_fixtures(fixture_name)
    _, handler = recording_handler(fixture)

    result = make_client(handler).fetch_schedules(PARAMS)

    assert result == fixture


@pytest.mark.parametrize("status", [403, 429, 500, 503])
def test_error_status_raises_fetch_error_with_status(status: int) -> None:
    client = make_client(
        lambda request: httpx.Response(
            status, json={"errors": [{"status": str(status)}]}
        )
    )

    with pytest.raises(FetchError, match=f"HTTP {status}"):
        client.fetch_schedules(PARAMS)


def test_error_status_message_is_one_short_line() -> None:
    client = make_client(lambda request: httpx.Response(403))

    with pytest.raises(FetchError) as excinfo:
        client.fetch_schedules(PARAMS)

    message = str(excinfo.value)
    assert "\n" not in message
    assert "://" not in message


@pytest.mark.parametrize(
    ("error", "message"),
    [(httpx.ConnectError, "refused"), (httpx.ReadTimeout, "timed out")],
    ids=["connect-error", "timeout"],
)
def test_network_failure_raises_fetch_error(
    error: type[httpx.TransportError], message: str
) -> None:
    client = make_client(raising_handler(error, message))

    with pytest.raises(FetchError, match=message):
        client.fetch_schedules(PARAMS)


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(200, text="<html>Service unavailable</html>"),
        httpx.Response(200, json=[1, 2, 3]),
        httpx.Response(200, json={"oops": True}),
        httpx.Response(200, json={"data": "nope"}),
    ],
    ids=["not-json", "json-array", "no-data-key", "data-not-a-list"],
)
def test_unexpected_body_raises_fetch_error(response: httpx.Response) -> None:
    client = make_client(lambda request: response)

    with pytest.raises(FetchError):
        client.fetch_schedules(PARAMS)


def test_fetch_error_keeps_the_original_cause() -> None:
    client = make_client(lambda request: httpx.Response(500))

    with pytest.raises(FetchError) as excinfo:
        client.fetch_schedules(PARAMS)

    assert isinstance(excinfo.value.__cause__, httpx.HTTPStatusError)


@pytest.mark.parametrize(
    "handler",
    [
        lambda request: httpx.Response(500),
        raising_handler(httpx.ConnectError, "refused"),
        lambda request: httpx.Response(200, text="<html></html>"),
    ],
    ids=["http-500", "connect-error", "not-json"],
)
def test_api_key_never_appears_in_errors(
    handler: Callable[[httpx.Request], httpx.Response],
) -> None:
    client = make_client(handler)

    with pytest.raises(FetchError) as excinfo:
        client.fetch_schedules(PARAMS)

    assert TEST_API_KEY not in str(excinfo.value)
    assert TEST_API_KEY not in str(excinfo.value.__cause__)
