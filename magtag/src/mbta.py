BASE_URL = "https://api-v3.mbta.com/schedules"
SERVICE_DAY_START_HOUR = 3


def _min_time(now: str) -> str:
    hour = int(now[11:13])
    minute = int(now[14:16])

    if hour < SERVICE_DAY_START_HOUR:
        hour += 24

    return f"{hour - 1:02d}:{minute:02d}"


def _build_params(now: str, direction: int) -> dict:
    return {
        "filter[stop]": "place-NEC-1969",
        "filter[route]": "CR-Providence",
        "filter[direction_id]": direction,
        "filter[min_time]": _min_time(now),
        "include": "prediction",
        "sort": "arrival_time",
        "page[limit]": "8",
        "fields[schedule]": "arrival_time",
        "fields[prediction]": "arrival_time,schedule_relationship",
    }


def build_url(now: str, direction: int) -> str:
    params = "&".join(
        [f"{key}={value}" for key, value in _build_params(now, direction).items()]
    )
    return f"{BASE_URL}?{params}"
