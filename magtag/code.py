import json
import time

import board
import displayio
import keypad
import terminalio
from adafruit_display_text import label  # pyright: ignore[reportMissingImports]
from epaperdisplay import EPaperDisplay

from trains import next_trains, parse_trains
from views import format_row, invert_direction, title_for

NOW = "2026-12-22T17:00:00-05:00"


def load_trains(direction: int) -> list:
    with open(f"/sample_{direction}.json") as f:
        return parse_trains(json.load(f))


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


def show(direction):
    trains = next_trains(load_trains(direction), NOW)
    title.text = title_for(direction)

    if len(trains) == 0:
        row_labels[0].text = "No trains"
        row_labels[1].text = ""
        row_labels[2].text = ""
    else:
        for index, row in enumerate(row_labels):
            if index >= len(trains):
                row.text = ""
            else:
                row.text = format_row(trains[index])


show(direction)

time.sleep(display.time_to_refresh)
display.refresh()

shown_direction = direction

while True:
    event = buttons.events.get()
    if event and event.pressed and event.key_number == 0:
        direction = invert_direction(direction)

    if (
        direction != shown_direction
        and display.time_to_refresh == 0
        and not display.busy
    ):
        show(direction)
        display.refresh()
        shown_direction = direction

    time.sleep(0.1)
