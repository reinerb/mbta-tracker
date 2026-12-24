from trains import Train


def invert_direction(direction: int) -> int:
    if direction not in (0, 1):
        raise ValueError("Direction must be 0 or 1")

    return 1 if direction == 0 else 0


def title_for(direction: int) -> str:
    if direction not in (0, 1):
        raise ValueError("Direction must be 0 or 1")

    return "Outbound" if direction == 0 else "Inbound"


def format_time(timestamp: str) -> str:
    hour = int(timestamp[11:13]) % 12 or 12
    return f"{hour}:{timestamp[14:16]}"


def format_row(train: Train) -> str:
    if train.cancelled:
        return f"{format_time(train.scheduled)} Cancelled"

    if train.estimated is not None and format_time(train.estimated) == format_time(
        train.scheduled
    ):
        return f"{format_time(train.scheduled)} On time"

    if train.estimated is not None:
        return f"{format_time(train.scheduled)} now {format_time(train.estimated)}"

    return f"{format_time(train.scheduled)}"


def rows_for(trains: list[Train], count: int = 3) -> list[str]:
    rows = [format_row(train) for train in trains[:count]] or ["No trains"]
    return rows + [""] * (count - len(rows))
