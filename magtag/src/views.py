def invert_direction(direction: int) -> int:
    if direction not in (0, 1):
        raise ValueError("Direction must be 0 or 1")

    return 1 if direction == 0 else 0


def title_for(direction: int) -> str:
    if direction not in (0, 1):
        raise ValueError("Direction must be 0 or 1")

    return "Outbound" if direction == 0 else "Inbound"
