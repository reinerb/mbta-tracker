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
