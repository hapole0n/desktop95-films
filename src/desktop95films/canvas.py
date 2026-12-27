"""The canvas: one unit is one pixel of the old desktop and becomes 2 x 2 pixels of the exported picture.

Lines, letters and icons are drawn at that small size without smoothing. Photos and films are not: they are kept at the
double size. On the small canvas their place is filled with a key colour, whatever is drawn later covers it as usual,
and the places that still have the key colour are filled with the sharp picture at the end.
"""

from __future__ import annotations

from typing import NamedTuple

import numpy as np
from PIL import Image, ImageDraw

from .icons import icon
from .text import font, width
from .theme import Colour, Theme

SCALE = 2


class Box(NamedTuple):
    """A rectangle: left, top, width, height."""

    x: int
    y: int
    w: int
    h: int

    @property
    def right(self) -> int:
        """First column behind the box."""
        return self.x + self.w

    @property
    def bottom(self) -> int:
        """First row under the box."""
        return self.y + self.h

    @property
    def middle(self) -> tuple[int, int]:
        """The point in the middle."""
        return self.x + self.w // 2, self.y + self.h // 2

    def pad(self, a: int, b: int | None = None) -> Box:
        """The box made smaller on every side, by a left and right, by b at the top and bottom."""
        b = a if b is None else b
        return Box(self.x + a, self.y + b, self.w - 2 * a, self.h - 2 * b)

    def moved(self, dx: int, dy: int) -> Box:
        """The same box at another place."""
        return Box(self.x + dx, self.y + dy, self.w, self.h)


class Canvas:
    """A desktop to draw on."""

    def __init__(self, w: int, h: int, theme: Theme | None = None) -> None:
        self.theme = theme or Theme()
        self.w, self.h = w, h
        self.image = Image.new("RGB", (w, h), self.theme.desk)
        self.draw = ImageDraw.Draw(self.image)
        self.draw.fontmode = "1"
        self._pictures: list[tuple[Box, np.ndarray, Colour]] = []

    def rect(self, b: Box, fill: Colour) -> None:
        """A filled rectangle."""
        if b.w > 0 and b.h > 0:
            self.draw.rectangle([b.x, b.y, b.right - 1, b.bottom - 1], fill=fill)

    def edge(self, b: Box, top_left: Colour, bottom_right: Colour) -> None:
        """The outline of a box: one colour on the side of the light, one on the other."""
        x0, y0, x1, y1 = b.x, b.y, b.right - 1, b.bottom - 1
        self.draw.line([(x0, y1), (x0, y0), (x1, y0)], fill=top_left)
        self.draw.line([(x1, y0), (x1, y1), (x0, y1)], fill=bottom_right)

    def line(self, points: list[tuple[int, int]], fill: Colour, thick: int = 1) -> None:
        """A line through whole pixels."""
        self.draw.line(points, fill=fill, width=thick)

    def text(
        self, x: int, y: int, text: str, style: str = "ui", fill: Colour | None = None, anchor: str = "la"
    ) -> None:
        """A line of text. The anchor is the one of Pillow: la left, ra right, ma middle."""
        self.draw.text((x, y), text, font=font(style), fill=fill or self.theme.ink, anchor=anchor)

    def centred(self, b: Box, text: str, style: str = "ui", fill: Colour | None = None) -> None:
        """A line of text in the middle of a box."""
        self.text(b.x + (b.w - width(text, style)) // 2, b.y + (b.h - 14) // 2, text, style, fill)

    def icon(self, name: str, x: int, y: int, size: int = 32, tint: Colour | None = None) -> None:
        """An icon, mixed with a colour when it is chosen."""
        im = icon(name, size)
        if tint:
            im = Image.merge(
                "RGBA",
                (*Image.blend(im.convert("RGB"), Image.new("RGB", im.size, tint), 0.5).split(), im.getchannel("A")),
            )
        self.image.paste(im, (x, y), im)

    def picture(self, b: Box, pixels: np.ndarray) -> None:
        """A sharp picture. It has to have exactly twice the size of its box."""
        if pixels.shape != (SCALE * b.h, SCALE * b.w, 3):
            raise ValueError(f"picture of {pixels.shape[1]} x {pixels.shape[0]} for a box of {b.w} x {b.h}")
        key = (1, 254, len(self._pictures) + 1)
        self._pictures.append((b, pixels, key))
        self.rect(b, key)

    def photo_mask(self) -> np.ndarray:
        """True where a photo or a film is seen, at the size of the desktop."""
        small, mask = np.asarray(self.image), np.zeros((self.h, self.w), bool)
        for _, _, key in self._pictures:
            mask |= (small == key).all(-1)
        return mask

    def export(self) -> np.ndarray:
        """The finished frame at the double size, as an array (height, width, 3)."""
        small = np.asarray(self.image)
        big = small.repeat(SCALE, 0).repeat(SCALE, 1)
        for b, pixels, key in self._pictures:
            x0, y0, x1, y1 = max(b.x, 0), max(b.y, 0), min(b.right, self.w), min(b.bottom, self.h)
            if x0 >= x1 or y0 >= y1:
                continue
            seen = (small[y0:y1, x0:x1] == key).all(-1).repeat(SCALE, 0).repeat(SCALE, 1)
            part = pixels[SCALE * (y0 - b.y) : SCALE * (y1 - b.y), SCALE * (x0 - b.x) : SCALE * (x1 - b.x)]
            big[SCALE * y0 : SCALE * y1, SCALE * x0 : SCALE * x1][seen] = part[seen]
        return big
