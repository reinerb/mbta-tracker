import time


def _first_sunday(utc: time.struct_time) -> int:
    recent_sunday = utc.tm_mday - ((utc.tm_wday + 1) % 7)
    return ((recent_sunday - 1) % 7) + 1


def utc_offset_hours(utc: time.struct_time) -> int:
    if 4 <= utc.tm_mon <= 10:
        return -4

    now = (utc.tm_mday, utc.tm_hour)

    if utc.tm_mon == 3:
        return -4 if now >= (_first_sunday(utc) + 7, 7) else -5

    if utc.tm_mon == 11:
        return -5 if now >= (_first_sunday(utc), 6) else -4

    return -5


def format_timestamp(local: time.struct_time, offset_hours: int) -> str:
    date = f"{local.tm_year}-{local.tm_mon:02d}-{local.tm_mday:02d}"
    clock = f"{local.tm_hour:02d}:{local.tm_min:02d}:{local.tm_sec:02d}"
    return f"{date}T{clock}-{-offset_hours:02d}:00"
