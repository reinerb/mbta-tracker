import os
import time

import adafruit_connection_manager  # pyright: ignore[reportMissingImports]
import adafruit_ntp  # pyright: ignore[reportMissingImports]
import adafruit_requests  # pyright: ignore[reportMissingImports]
import board
import displayio
import keypad
import terminalio
import wifi
from adafruit_display_text import label  # pyright: ignore[reportMissingImports]
from epaperdisplay import EPaperDisplay

from clock import format_timestamp, utc_offset_hours
from mbta import build_url
from trains import next_trains, parse_trains
from views import invert_direction, rows_for, title_for

pool = adafruit_connection_manager.get_radio_socketpool(wifi.radio)
ntp = adafruit_ntp.NTP(pool, cache_seconds=3600)


def current_time() -> str:
    utc_seconds = ntp.utc_ns // 1_000_000_000
    offset = utc_offset_hours(time.localtime(utc_seconds))
    return format_timestamp(time.localtime(utc_seconds + offset * 3600), offset)


session = adafruit_requests.Session(
    pool, adafruit_connection_manager.get_radio_ssl_context(wifi.radio)
)


def load_trains(direction: int, now: str) -> list:
    headers = {"x-api-key": os.getenv("MBTA_API_KEY")}
    with session.get(
        build_url(now, direction), headers=headers, timeout=10
    ) as response:
        if response.status_code != 200:
            raise RuntimeError(f"MBTA returned {response.status_code}")
        return parse_trains(response.json())


display: EPaperDisplay = board.DISPLAY  # pyright: ignore[reportAttributeAccessIssue]

background = displayio.Bitmap(display.width, display.height, 1)
palette = displayio.Palette(1)
palette[0] = 0xFFFFFF

direction = 1

title = label.Label(terminalio.FONT, text=title_for(direction), color=0x000000, scale=3)
title.anchor_point = (0, 0)
title.anchored_position = (10, 10)

screen = displayio.Group()
screen.append(displayio.TileGrid(background, pixel_shader=palette))
screen.append(title)
row_labels = [
    label.Label(terminalio.FONT, text="", color=0x000000, scale=2) for _ in range(3)
]
for index, row in enumerate(row_labels):
    row.anchor_point = (0, 0)
    row.anchored_position = (10, 52 + (24 * index))
    screen.append(row)

display.root_group = screen

button_pins = (board.BUTTON_A, board.BUTTON_B, board.BUTTON_C, board.BUTTON_D)
buttons = keypad.Keys(button_pins, value_when_pressed=False)


def fetch_rows(direction: int) -> list:
    if not wifi.radio.connected:
        wifi.radio.connect(
            os.getenv("CIRCUITPY_WIFI_SSD"), os.getenv("CIRCUITPY_WIFI_PASSWORD")
        )

    now = current_time()
    return rows_for(next_trains(load_trains(direction, now), now))


def draw(direction: int, rows: list) -> None:
    title.text = title_for(direction)
    for label_, text in zip(row_labels, rows):
        label_.text = text
    display.refresh()


CHECK_NS = 120 * 1_000_000_000

wanted: tuple[int, list[str]] | None = None
shown: tuple[int, list[str]] | None = None
next_check = 0
failures = 0

while True:
    event = buttons.events.get()
    if event and event.pressed and event.key_number == 0:
        direction = invert_direction(direction)
        next_check = 0

    if len(buttons.events) == 0 and time.monotonic_ns() >= next_check:
        try:
            wanted = (direction, fetch_rows(direction))
            failures = 0
        except Exception as error:  # noqa: BLE001 - any failure means try again later
            print("Update failed:", repr(error))
            failures += 1
            if wanted is None or wanted[0] != direction or failures >= 3:
                wanted = (direction, ["No connection", "", ""])
        next_check = time.monotonic_ns() + CHECK_NS

    if (
        wanted is not None
        and wanted != shown
        and display.time_to_refresh == 0
        and not display.busy
    ):
        draw(*wanted)
        shown = wanted

    time.sleep(0.1)
