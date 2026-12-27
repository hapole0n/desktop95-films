"""Pixel icons: one sheet, every icon at 32 and at 16 pixels. The names stand in icons.txt in the order of the sheet."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
COLUMNS = 16
NAMES = tuple((HERE / "icons.txt").read_text(encoding="utf-8").split())


@lru_cache(1)
def _sheet() -> Image.Image:
    return Image.open(HERE / "icons.png").convert("RGBA")


@lru_cache(None)
def icon(name: str, size: int = 32) -> Image.Image:
    """An icon of the sheet, or a picture of your own (path to a PNG, best with 32 x 32 pixels)."""
    if name in NAMES:
        i = NAMES.index(name)
        x, y = i % COLUMNS * 32, i // COLUMNS * 48
        return _sheet().crop((x, y, x + 32, y + 32) if size == 32 else (x + 8, y + 32, x + 24, y + 48))
    own = Image.open(name).convert("RGBA")
    if own.size == (size, size):
        return own
    own = own.resize((size, size), Image.Resampling.BOX)
    own.putalpha(own.getchannel("A").point(lambda a: 255 if a > 127 else 0))
    return own
