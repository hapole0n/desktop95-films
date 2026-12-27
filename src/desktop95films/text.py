"""Letters without smoothing. All fonts are free (SIL Open Font License) and lie in the package."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from PIL import ImageFont

FONTS = Path(__file__).resolve().parent / "fonts"
STYLES = {
    "ui": ("LiberationSans-Regular.ttf", 12),
    "bold": ("LiberationSans-Bold.ttf", 12),
    "small": ("LiberationSans-Regular.ttf", 11),
    "mono": ("LiberationMono-Regular.ttf", 12),
    "monobold": ("LiberationMono-Bold.ttf", 12),
    "terminal": ("VT323-Regular.ttf", 16),
    "heading": ("Jersey10-Regular.ttf", 30),
    "heading2": ("LiberationSans-Bold.ttf", 22),  # for letters that the font of the headings does not have
}
LINE = {"ui": 16, "bold": 16, "small": 14, "mono": 16, "monobold": 16, "terminal": 16, "heading": 30, "heading2": 30}


@lru_cache(None)
def font(style: str) -> ImageFont.FreeTypeFont:
    """The basic layout engine matters: the other one (raqm) places unsmoothed letters at rounded, uneven distances."""
    file, size = STYLES[style]
    return ImageFont.truetype(str(FONTS / file), size, layout_engine=ImageFont.Layout.BASIC)


@lru_cache(8192)
def width(text: str, style: str = "ui") -> int:
    """Length of a text in pixels of the desktop."""
    return round(font(style).getlength(text))


@lru_cache(None)
def has_glyph(char: str, style: str) -> bool:
    """False when the font would draw its empty box instead of the letter."""
    if char.isspace():
        return True
    f = font(style)
    box, missing = f.getmask(char, "1"), f.getmask("\U0010fffd", "1")
    return box.size != missing.size or bytes(box) != bytes(missing)


def heading(line: str) -> str:
    """The style for a heading: pixel letters, or Liberation Sans when one of them is missing there (ł, я, ω)."""
    return "heading" if all(has_glyph(char, "heading") for char in line) else "heading2"


def wrap(line: str, style: str, room: int) -> list[str]:
    """Breaks a line at spaces so that every part fits into the room. A word that is too long is cut."""
    words = line.lstrip(" ").split(" ")
    words[0] = " " * (len(line) - len(line.lstrip(" "))) + words[0]  # code keeps its indentation
    rows, row = [], ""
    for word in words:
        longer = f"{row} {word}" if row else word
        if width(longer, style) <= room:
            row = longer
            continue
        if row:
            rows.append(row)
        while width(word, style) > room and len(word) > 1:
            cut = next(n for n in range(len(word) - 1, 0, -1) if n == 1 or width(word[:n], style) <= room)
            rows.append(word[:cut])
            word = word[cut:]
        row = word
    return [*rows, row]


def shorten(text: str, style: str, room: int) -> str:
    """The text, or its beginning with two dots when it does not fit."""
    if width(text, style) <= room:
        return text
    while text and width(text + "..", style) > room:
        text = text[:-1]
    return text.rstrip() + ".." if text else ""
