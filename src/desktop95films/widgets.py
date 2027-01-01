"""Parts of the desktop: boxes, buttons, windows, scroll bars, task bar, start menu, shortcuts, pointer.

Every function draws one thing on a canvas. The functions whose names end in _box, _boxes or _row only calculate a
place. The timeline uses them to know where the pointer has to go, so a click always lands on what is drawn.
"""

from __future__ import annotations

from collections.abc import Sequence

from PIL import Image, ImageDraw

from .canvas import Box, Canvas
from .text import font, shorten, width

TITLE = 18
TASKBAR = 28
MENU_ROW = 24
MENU_WIDTH = 190
POINTER = (
    "#",
    "##",
    "#.#",
    "#..#",
    "#...#",
    "#....#",
    "#.....#",
    "#......#",
    "#.......#",
    "#........#",
    "#.....#####",
    "#..#..#",
    "#.# #..#",
    "##  #..#",
    "#    #..#",
    "     #..#",
    "      ##",
)
CROSS = ("##    ##", " ##  ##", "  ####", "   ##", "  ####", " ##  ##", "##    ##")
ARROW_UP = ("   #", "  ###", " #####", "#######")
ARROW_DOWN = ARROW_UP[::-1]
SHORTCUT = ("  ####", "   ###", "  ####", " ### #", " ##", " ##", "  #")


def stamp(c: Canvas, rows: Sequence[str], x: int, y: int, fill: tuple[int, int, int] | None = None) -> None:
    """Draws a small shape from lines of characters: # is ink, a full stop is white."""
    for j, row in enumerate(rows):
        for i, char in enumerate(row):
            if char == "#":
                c.draw.point((x + i, y + j), fill=fill or c.theme.ink)
            elif char == ".":
                c.draw.point((x + i, y + j), fill=(255, 255, 255))


def raised(c: Canvas, b: Box) -> None:
    """A surface that stands out: windows, buttons."""
    t = c.theme
    c.rect(b, t.face)
    c.edge(b, t.white, t.black)
    c.edge(b.pad(1), t.light, t.shadow)


def sunken(c: Canvas, b: Box, fill: tuple[int, int, int] | None = None) -> Box:
    """A field that lies deeper: pages, lists. Returns the room inside."""
    t = c.theme
    c.rect(b, t.field if fill is None else fill)
    c.edge(b, t.shadow, t.white)
    c.edge(b.pad(1), t.black, t.light)
    return b.pad(2)


def button(c: Canvas, b: Box, label: str = "", pressed: bool = False, style: str = "ui") -> int:
    """A button. Returns by how many pixels its content moves when it is pressed."""
    t = c.theme
    if pressed:
        c.rect(b, t.light)
        c.edge(b, t.black, t.white)
        c.edge(b.pad(1), t.shadow, t.light)
    else:
        raised(c, b)
    if label:
        c.centred(b.moved(int(pressed), int(pressed)), label, style)
    return int(pressed)


def close_box(window: Box) -> Box:
    """The button with the cross."""
    return Box(window.right - 21, window.y + 5, 16, 14)


def title_bar(c: Canvas, b: Box, title: str, icon: str | None = None, active: bool = True) -> None:
    """The coloured bar with the name of the window."""
    t = c.theme
    c.rect(b, t.bar if active else t.shadow)
    x = b.x + 3
    if icon and b.w > 24:
        c.icon(icon, b.x + 2, b.y + 1, 16)
        x += 18
    c.text(x, b.y + 2, shorten(title, "bold", b.right - x - 56), "bold", t.bartext if active else t.asleep)


def window(
    c: Canvas,
    b: Box,
    title: str,
    icon: str | None = None,
    active: bool = True,
    menu: Sequence[str] = (),
    status: Sequence[str] = (),
    closing: bool = False,
    small: bool = False,
) -> Box:
    """A window with its buttons, a menu and a status bar. Returns the room for the content.

    A small window (dialogs) has only the button with the cross.
    """
    t = c.theme
    raised(c, b)
    title_bar(c, Box(b.x + 3, b.y + 3, b.w - 6, TITLE), title, icon, active)
    cross = close_box(b)
    o = button(c, cross, pressed=closing)
    stamp(c, CROSS, cross.x + 4 + o, cross.y + 3 + o)
    if not small:
        biggest = cross.moved(-18, 0)
        button(c, biggest)
        c.draw.rectangle([biggest.x + 3, biggest.y + 2, biggest.x + 11, biggest.y + 10], outline=t.ink)
        c.line([(biggest.x + 3, biggest.y + 3), (biggest.x + 11, biggest.y + 3)], t.ink)
        least = biggest.moved(-16, 0)
        button(c, least)
        c.rect(Box(least.x + 4, least.y + 9, 6, 2), t.ink)
    top, bottom = b.y + TITLE + 4, b.bottom - 4
    if menu:
        x = b.x + 8
        for item in menu:
            c.text(x, top + 2, item)
            c.line([(x, top + 15), (x + width(item[0]) - 1, top + 15)], t.ink)
            x += width(item) + 14
        top += 18
    if status:
        x, y, room = b.x + 4, b.bottom - 21, b.w - 8
        for i, cell in enumerate(status):
            w = room if i == len(status) - 1 else min(room, width(cell, "small") + 14)
            field = Box(x, y, w - (2 if i < len(status) - 1 else 0), 17)
            c.edge(field, t.shadow, t.white)
            c.text(field.x + 5, field.y + 3, shorten(cell, "small", field.w - 8), "small")
            x, room = x + w, room - w
        bottom = y - 2
    return Box(b.x + 4, top, b.w - 8, bottom - top)


def scroll_bar(c: Canvas, b: Box, first: float, share: float) -> None:
    """A vertical scroll bar: first is the place of the thumb from 0 to 1, share the part of the text that is seen."""
    t = c.theme
    for y in range(b.y, b.bottom):
        for x in range(b.x + y % 2, b.right, 2):
            c.draw.point((x, y), fill=t.white)
    for arrow, y in ((ARROW_UP, b.y), (ARROW_DOWN, b.bottom - 16)):
        raised(c, Box(b.x, y, b.w, 16))
        stamp(c, arrow, b.x + 4, y + 6)
    way = b.h - 32
    h = max(12, min(way, round(way * share)))
    raised(c, Box(b.x, b.y + 16 + round((way - h) * max(0.0, min(1.0, first))), b.w, h))


def progress(c: Canvas, b: Box, part: float) -> None:
    """A bar of blocks that fills up."""
    inner = sunken(c, b).pad(1)
    blocks = (inner.w + 2) // 10
    for i in range(round(blocks * max(0.0, min(1.0, part)))):
        c.rect(Box(inner.x + i * 10, inner.y, 8, inner.h), c.theme.bar)


def player_bar(c: Canvas, b: Box, part: float, clock: str) -> None:
    """The controls under a film: three buttons, a track with a thumb, the time."""
    t = c.theme
    for i, kind in enumerate(("play", "pause", "stop")):
        o = button(c, Box(b.x + i * 21, b.y, 20, 19), pressed=kind == "play")
        x, y = b.x + i * 21 + 6 + o, b.y + 5 + o
        if kind == "play":
            for k in range(5):
                c.line([(x + 1 + k, y + k), (x + 1 + k, y + 8 - k)], t.ink)
        elif kind == "pause":
            c.rect(Box(x, y, 3, 9), t.ink)
            c.rect(Box(x + 5, y, 3, 9), t.ink)
        else:
            c.rect(Box(x, y, 8, 8), t.ink)
    w = width("00:00", "mono") + 10
    field = Box(b.right - w, b.y, w, 19)
    sunken(c, field, t.screen)
    c.text(field.x + 5, field.y + 3, clock, "mono", t.phosphor)
    track = Box(b.x + 71, b.y + 8, field.x - b.x - 79, 4)
    c.edge(track, t.shadow, t.white)
    c.line([(track.x + 1, track.y + 1), (track.right - 2, track.y + 1)], t.black)
    for i in range(11):
        x = track.x + 4 + i * (track.w - 9) // 10
        c.line([(x, b.y + 15), (x, b.y + 17)], t.shadow)
    raised(c, Box(track.x + round(max(0.0, min(1.0, part)) * (track.w - 9)), b.y + 1, 9, 13))


def start_box(h: int) -> Box:
    """The start button on a desktop of this height."""
    return Box(3, h - TASKBAR + 4, 58, 22)


def task_boxes(w: int, h: int, count: int, clock: str) -> list[Box]:
    """The buttons of the open windows in the task bar."""
    left, right = start_box(h).right + 6, w - width(clock) - 27
    each = min(158, (right - left) // max(1, count) - 4)
    return [Box(left + i * (each + 4), h - TASKBAR + 4, each, 22) for i in range(count)]


def taskbar(
    c: Canvas,
    tasks: Sequence[tuple[str, str]],
    active: int | None,
    clock: str,
    start_pressed: bool = False,
    start_label: str = "Start",
    start_icon: str = "computer",
) -> None:
    """The bar at the bottom: start button, one button for every open window (icon, title), clock."""
    t = c.theme
    c.rect(Box(0, c.h - TASKBAR, c.w, TASKBAR), t.face)
    c.line([(0, c.h - TASKBAR), (c.w, c.h - TASKBAR)], t.light)
    c.line([(0, c.h - TASKBAR + 1), (c.w, c.h - TASKBAR + 1)], t.white)
    b = start_box(c.h)
    o = button(c, b, pressed=start_pressed)
    c.icon(start_icon, b.x + 4 + o, b.y + 3 + o, 16)
    c.text(b.x + 23 + o, b.y + 4 + o, start_label, "bold")
    w = width(clock) + 18
    field = Box(c.w - w - 3, c.h - TASKBAR + 4, w, 22)
    c.edge(field, t.shadow, t.white)
    c.text(field.x + 9, field.y + 4, clock)
    for i, (b, (icon, title)) in enumerate(zip(task_boxes(c.w, c.h, len(tasks), clock), tasks, strict=True)):
        o = button(c, b, pressed=i == active)
        c.icon(icon, b.x + 5 + o, b.y + 3 + o, 16)
        style = "bold" if i == active else "ui"
        c.text(b.x + 25 + o, b.y + 4 + o, shorten(title, style, b.w - 30), style)


def menu_box(h: int, count: int) -> Box:
    """The open start menu."""
    height = count * MENU_ROW + 6
    return Box(3, h - TASKBAR + 2 - height, MENU_WIDTH, height)


def menu_row(h: int, count: int, i: int) -> Box:
    """One row of the start menu."""
    b = menu_box(h, count)
    return Box(b.x + 24, b.y + 3 + i * MENU_ROW, b.w - 27, MENU_ROW)


def start_menu(c: Canvas, items: Sequence[tuple[str, str]], chosen: int | None, name: str) -> None:
    """The start menu with a strip on the left and the chosen row in the colour of the title bars."""
    t = c.theme
    b = menu_box(c.h, len(items))
    raised(c, b)
    c.rect(Box(b.x + 3, b.y + 3, 19, b.h - 6), t.bar)
    strip = Image.new("1", (b.h - 14, 16))
    ImageDraw.Draw(strip).text((0, 1), shorten(name, "bold", b.h - 14), font=font("bold"), fill=1)
    c.image.paste(t.bartext, (b.x + 4, b.y + 7), strip.transpose(Image.Transpose.ROTATE_90))
    for i, (icon, label) in enumerate(items):
        row = menu_row(c.h, len(items), i)
        if i == chosen:
            c.rect(row, t.bar)
        c.icon(icon, row.x + 6, row.y + 4, 16)
        c.text(row.x + 30, row.y + 5, shorten(label, "ui", row.w - 36), "ui", t.bartext if i == chosen else t.ink)


def shortcut(c: Canvas, b: Box, icon: str, label: str, chosen: bool = False) -> None:
    """An icon on the desktop with its small arrow and its name."""
    t = c.theme
    x = b.x + b.w // 2
    c.icon(icon, x - 16, b.y, 32, t.bar if chosen else None)
    c.rect(Box(x - 20, b.y + 22, 11, 11), (0, 0, 0))
    c.rect(Box(x - 19, b.y + 23, 9, 9), (255, 255, 255))
    stamp(c, SHORTCUT, x - 18, b.y + 24, (0, 0, 0))
    label = shorten(label, "small", b.w)
    w = width(label, "small")
    if chosen:
        c.rect(Box(x - w // 2 - 3, b.y + 35, w + 6, 14), t.bar)
    c.text(x - w // 2, b.y + 36, label, "small", t.bartext if chosen else t.label)


def pointer(c: Canvas, x: int, y: int) -> None:
    """The arrow of the mouse. Its tip is at x, y."""
    stamp(c, POINTER, x, y, (0, 0, 0))


def click_mark(c: Canvas, x: int, y: int) -> None:
    """Three short lines at the tip of the pointer: without a sound a click has to be seen."""
    for x0, y0, x1, y1 in ((-3, -3, -7, -7), (3, -4, 5, -9), (-4, 3, -9, 5)):
        c.line([(x + x0, y + y0), (x + x1, y + y1)], (0, 0, 0), 3)
        c.line([(x + x0, y + y0), (x + x1, y + y1)], (255, 255, 255))
