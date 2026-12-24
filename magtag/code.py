import time

import board
import displayio
import keypad
import terminalio
from adafruit_display_text import label  # pyright: ignore[reportMissingImports]
from epaperdisplay import EPaperDisplay

from views import invert_direction, title_for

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
display.root_group = screen

time.sleep(display.time_to_refresh)
display.refresh()

shown_direction = direction

button_pins = (board.BUTTON_A, board.BUTTON_B, board.BUTTON_C, board.BUTTON_D)
buttons = keypad.Keys(button_pins, value_when_pressed=False)

while True:
    event = buttons.events.get()
    if event and event.pressed and event.key_number == 0:
        direction = invert_direction(direction)

    if (
        direction != shown_direction
        and display.time_to_refresh == 0
        and not display.busy
    ):
        title.text = title_for(direction)
        display.refresh()
        shown_direction = direction

    time.sleep(0.1)
