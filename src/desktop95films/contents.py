"""What can be inside a window. Every kind draws itself at a given age (seconds since its window opened)."""

from __future__ import annotations

import textwrap
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import numpy as np

from . import footage, widgets
from .canvas import Box, Canvas
from .text import LINE, heading, width, wrap

BAR = 16  # width of a scroll bar
PLAYER_BAR = 25  # height of the controls under a film


@dataclass
class Content:
    """Base of all kinds."""

    size = (330, 200)
    icon = "window"

    def seconds(self, room: Box) -> float:
        """How long it takes until everything has been shown once."""
        return 0.0

    def draw(self, c: Canvas, room: Box, age: float) -> None:
        """Draws the content into the room that the window left for it."""


@dataclass
class Page(Content):
    """A white page on which a text is typed. A line that begins with '# ' is a heading."""

    lines: list[str]
    style: str = "ui"
    speed: float = 30.0
    headings: bool = True  # False for code, where # begins a comment
    size = (330, 190)
    icon = "notepad"

    def rows(self, room: Box) -> list[tuple[str, str]]:
        """Pairs of text and style, broken so that they fit into the window."""
        out = []
        for line in self.lines:
            style = self.style
            if self.headings and line.startswith("# "):
                line = line[2:]
                style = heading(line)
            out += [(part, style) for part in wrap(line, style, room.w - BAR - 16)]
        return out

    def seconds(self, room: Box) -> float:
        """Letters divided by the speed."""
        return sum(len(text) + 1 for text, _ in self.rows(room)) / self.speed if self.speed else 0.0

    def draw(self, c: Canvas, room: Box, age: float) -> None:
        """The view follows the line that is typed, the scroll bar shows where it is."""
        t = c.theme
        inner = widgets.sunken(c, room)
        rows = self.rows(room)
        left = round(age * self.speed) if self.speed else 10**9
        typed = []
        for text, style in rows:
            typed.append((text[:left], style))
            left -= len(text) + 1
            if left < 0:
                break
        heights = [LINE[style] for _, style in rows]
        view = inner.h - 8
        first = 0
        while sum(heights[first : len(typed)]) > view:
            first += 1
        y = inner.y + 4
        for text, style in typed[first:]:
            large = style.startswith("heading")
            c.text(inner.x + 7, y + large, text, style, t.bar if large else t.ink)
            y += LINE[style]
        if left < 0 or age % 1 < 0.6:
            text, style = typed[-1]
            x, h = inner.x + 8 + width(text, style), LINE[style]
            c.rect(Box(x, y - h + (6 if h > 20 else 1), 2 if h > 20 else 1, h - (8 if h > 20 else 3)), t.ink)
        if sum(heights) > view:
            last = next(n for n in range(len(rows)) if sum(heights[n:]) <= view)
            widgets.scroll_bar(
                c, Box(inner.right - BAR, inner.y, BAR, inner.h), first / max(1, last), view / sum(heights)
            )


@dataclass
class Terminal(Content):
    """A dark console. Lines that begin with '$ ' are typed, the others are answers and come line by line."""

    lines: list[str]
    speed: float = 24.0
    size = (360, 200)
    icon = "terminal"
    ANSWER = 0.12  # seconds between two lines of an answer
    PAUSE = 0.35  # seconds after a typed line

    def _spent(self, line: str) -> float:
        return (len(line) - 2) / self.speed + self.PAUSE if line.startswith("$ ") else self.ANSWER

    def seconds(self, room: Box) -> float:
        """Typing, pauses and answers together."""
        return sum(self._spent(line) for line in self.lines)

    def draw(self, c: Canvas, room: Box, age: float) -> None:
        """The last lines stay in view."""
        t = c.theme
        inner = widgets.sunken(c, room, t.screen)
        shown, typing = [], False
        for line in self.lines:
            if age < 0:
                break
            if line.startswith("$ "):
                n = int(age * self.speed)
                typing = n < len(line) - 2
                shown += [(part, True) for part in wrap(line[: 2 + n], "terminal", inner.w - 14)]
            else:
                shown += [(part, False) for part in wrap(line, "terminal", inner.w - 14)]
            age -= self._spent(line)
        shown = shown[-((inner.h - 8) // LINE["terminal"]) :]
        y = inner.y + 3
        for text, typed in shown:
            c.text(inner.x + 7, y, text, "terminal", t.label if typed else t.phosphor)
            y += LINE["terminal"]
        if typing or age % 1 < 0.6:
            x = inner.x + 8 + width(shown[-1][0], "terminal") if shown and shown[-1][1] else inner.x + 7
            y -= LINE["terminal"] if shown and shown[-1][1] else 0
            if y + 13 < inner.bottom:
                c.rect(Box(x, y + 3, 7, 11), t.phosphor)


@dataclass
class Film(Content):
    """A film in a player with a track and a clock. A short one starts again at its end."""

    path: Path
    start: float = 0.0
    focus: tuple[float, float] = (0.5, 0.5)
    zoom: float = 1.0
    slow: float = 1.0
    fps: float = 10.0
    shown: float = 5.0  # seconds that the scene shows, set by the timeline
    size = (400, 300)
    icon = "film"

    def frames(self, w: int, h: int) -> np.ndarray:
        """All frames that the scene needs."""
        return _film(self.path, w, h, self.fps, self.shown, self.start, self.focus, self.zoom, self.slow)

    def draw(self, c: Canvas, room: Box, age: float) -> None:
        """The picture at the double size, the controls under it."""
        pic = Box(room.x + 1, room.y + 1, room.w - 2, room.h - PLAYER_BAR - 2)
        frames = self.frames(pic.w, pic.h)
        i = max(0, int(age * self.fps + 0.001)) % len(frames)
        c.picture(pic, frames[i])
        length = len(frames) / self.fps
        clock = f"{int(i / self.fps) // 60:02d}:{int(i / self.fps) % 60:02d}"
        widgets.player_bar(
            c, Box(room.x + 2, room.bottom - PLAYER_BAR + 3, room.w - 4, 19), i / self.fps / length, clock
        )


@lru_cache(3)
def _film(*a: object) -> np.ndarray:
    return footage.film(*a)


@dataclass
class Picture(Content):
    """A photo at the double size."""

    path: Path
    focus: tuple[float, float] = (0.5, 0.5)
    zoom: float = 1.0
    size = (300, 250)
    icon = "picture"

    def draw(self, c: Canvas, room: Box, age: float) -> None:
        """The photo fills the window."""
        b = room.pad(1)
        c.picture(b, _photo(self.path, b.w, b.h, self.focus, self.zoom))


@lru_cache(16)
def _photo(*a: object) -> np.ndarray:
    return footage.photo(*a)


@dataclass
class Listing(Content):
    """Rows with columns. The rows named in choose are lit one after another, one second each."""

    rows: list[list[str]]
    choose: list[int] = field(default_factory=list)
    size = (340, 150)
    icon = "folder"

    def seconds(self, room: Box) -> float:
        """One second for every chosen row."""
        return float(len(self.choose))

    def draw(self, c: Canvas, room: Box, age: float) -> None:
        """The first column is bold, the last one stands on the right when there are three or more."""
        t = c.theme
        inner = widgets.sunken(c, room)
        chosen = self.choose[min(int(age), len(self.choose) - 1)] - 1 if self.choose else -1
        fit = (inner.h - 6) // 18
        first = max(0, min(chosen - fit + 2, len(self.rows) - fit))
        count = max(len(r) for r in self.rows)
        columns, x = [], inner.x + 8
        for i in range(count):
            columns.append(x)
            x += max(width(r[i], "mono") for r in self.rows if len(r) > i) + 14
        for j, row in enumerate(self.rows[first : first + fit]):
            y = inner.y + 4 + j * 18
            lit = first + j == chosen
            if lit:
                c.rect(Box(inner.x + 2, y - 1, inner.w - 4, 17), t.bar)
            for i, cell in enumerate(row):
                colour = t.bartext if lit else t.bar if i == 0 else t.ink
                if i == count - 1 and count > 2:
                    c.text(inner.right - 8, y, cell, "mono", colour, "ra")
                else:
                    c.text(columns[i], y, cell, "monobold" if i == 0 else "mono", colour)


@dataclass
class Plot(Content):
    """Lines on a dark screen with a grid, drawn from left to right."""

    series: list[list[float]]
    duration: float = 3.0
    size = (340, 220)
    icon = "scope"

    def seconds(self, room: Box) -> float:
        """The time in which the line reaches the right side."""
        return self.duration

    def draw(self, c: Canvas, room: Box, age: float) -> None:
        """All series share one scale."""
        t = c.theme
        b = widgets.sunken(c, room, t.screen)
        for i in range(1, 10):
            for y in range(b.y, b.bottom, 3):
                c.draw.point((b.x + i * b.w // 10, y), fill=t.grid)
        for j in range(1, 6):
            for x in range(b.x, b.right, 3):
                c.draw.point((x, b.y + j * b.h // 6), fill=t.grid)
        low, high = min(map(min, self.series)), max(map(max, self.series))
        part = min(1.0, age / self.duration) if self.duration else 1.0
        for k, values in enumerate(self.series):
            xs = np.linspace(0, b.w - 1, len(values))
            fine = np.arange(max(2, round(part * b.w)))
            ys = np.interp(fine, xs, values)
            rows = b.bottom - 6 - (ys - low) / ((high - low) or 1) * (b.h - 12)
            points = [(b.x + int(x), round(float(y))) for x, y in zip(fine, rows, strict=True)]
            c.line(points, (t.phosphor, t.accent, t.label)[k % 3])


@dataclass
class Dialog(Content):
    """A question or a message with buttons. A click on a button closes it."""

    text: str
    buttons: list[str] = field(default_factory=lambda: ["OK"])
    size = (320, 118)
    icon = "info"
    pressed: str | None = None

    def button_boxes(self, room: Box) -> list[Box]:
        """Places of the buttons, in the middle of the lower edge."""
        w = 76
        x = room.x + (room.w - len(self.buttons) * (w + 8) + 8) // 2
        return [Box(x + i * (w + 8), room.bottom - 31, w, 23) for i in range(len(self.buttons))]

    def draw(self, c: Canvas, room: Box, age: float) -> None:
        """Icon on the left, text next to it."""
        c.icon(self.icon, room.x + 12, room.y + 12, 32)
        for i, line in enumerate(wrap(self.text, "ui", room.w - 72)):
            c.text(room.x + 58, room.y + 13 + i * 16, line)
        for label, b in zip(self.buttons, self.button_boxes(room), strict=True):
            widgets.button(c, b, label, pressed=label == self.pressed)


@dataclass
class Progress(Content):
    """A line of text over a bar that fills up."""

    text: str
    duration: float = 3.0
    size = (320, 96)
    icon = "disk"

    def seconds(self, room: Box) -> float:
        """The time until the bar is full."""
        return self.duration

    def draw(self, c: Canvas, room: Box, age: float) -> None:
        """Text, bar, percent."""
        part = min(1.0, age / self.duration) if self.duration else 1.0
        c.text(room.x + 12, room.y + 9, self.text)
        c.text(room.right - 12, room.y + 9, f"{int(part * 100)} %", anchor="ra")
        widgets.progress(c, Box(room.x + 12, room.y + 30, room.w - 24, 20), part)


KINDS: dict[str, type[Content]] = {
    "text": Page,
    "code": Page,
    "terminal": Terminal,
    "film": Film,
    "picture": Picture,
    "list": Listing,
    "plot": Plot,
    "dialog": Dialog,
    "progress": Progress,
}


def as_lines(text: str) -> list[str]:
    """A block of text as lines, without the empty ones at its end."""
    return textwrap.dedent(text).rstrip().split("\n")
