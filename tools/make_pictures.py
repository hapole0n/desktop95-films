"""Draws the films and pictures of the README: banner, kinds, schemes, icons, sizes, mistakes (all without a name)."""

from __future__ import annotations

import json
import sys
from collections.abc import Iterator
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from desktop95films import Movie, encode, load, text, widgets
from desktop95films.canvas import Box, Canvas
from desktop95films.cli import sheet
from desktop95films.theme import SCHEMES

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "assets"


class FourSchemes:
    """The same scene file four times, only the scheme is another one."""

    GAP = 8

    def __init__(self, path: Path) -> None:
        self.movies = []
        for theme in SCHEMES.values():
            scene = load(path)
            scene.theme = theme
            self.movies.append(Movie(scene))
        w, h = self.movies[0].scene.size
        self.fps, self.size = self.movies[0].fps, (2 * w + self.GAP, 2 * h + self.GAP)

    def __len__(self) -> int:
        return len(self.movies[0])

    def __iter__(self) -> Iterator[np.ndarray]:
        return (self.frame(i) for i in range(len(self)))

    def frame(self, i: int) -> np.ndarray:
        out = Image.new("RGB", self.size, "white")
        for k, movie in enumerate(self.movies):
            w, h = movie.scene.size
            out.paste(movie.canvas(i / movie.fps).image, (k % 2 * (w + self.GAP), k // 2 * (h + self.GAP)))
        return np.asarray(out)


def film(scene: str, name: str) -> None:
    movie = Movie(load(ROOT / "examples" / f"{scene}.yaml"))
    print(name, "avif", encode.write(movie, OUT / f"{name}.avif"), flush=True)
    print(name, "webp", encode.write(encode.Fewer(movie, 5), OUT / f"{name}.webp", 60), flush=True)


def banner() -> None:
    film("header", "banner")


def kinds() -> None:
    film("kinds", "kinds")


def schemes() -> None:
    four = FourSchemes(ROOT / "examples" / "release.yaml")
    print("schemes", encode.write(four, OUT / "schemes.webp", photos=False))


def icons() -> None:
    sheet().save(OUT / "icons.png", optimize=True)


def sizes() -> None:
    """Size against quality for four seconds of the first film."""
    data = json.loads((ROOT / "results.json").read_text(encoding="utf-8"))["quality"]
    c = Canvas(640, 330)
    room = widgets.window(
        c,
        Box(8, 8, 624, 314),
        "size against quality, header.yaml, 4 seconds",
        "chart",
        status=["1680 x 880, 40 frames", "up and left is better"],
    )
    page = widgets.sunken(c, room)
    t = c.theme
    plot = Box(page.x + 46, page.y + 30, page.w - 74, page.h - 66)
    points = {k: (v["bytes"] / 1e6, v["photo_psnr"]) for k, v in data.items()}
    right = max(x for x, _ in points.values()) * 1.08
    low, high = int(min(y for _, y in points.values())) - 1, int(max(y for _, y in points.values())) + 2

    def place(p: tuple[float, float]) -> tuple[int, int]:
        return plot.x + round(p[0] / right * plot.w), plot.bottom - round((p[1] - low) / (high - low) * plot.h)

    for y in range(low + low % 2, high, 2):
        row = place((0, y))[1]
        c.line([(plot.x, row), (plot.right, row)], t.light)
        c.text(plot.x - 6, row - 7, str(y), "small", anchor="ra")
    for x in np.arange(0, right, 1 if right > 3 else 0.5):
        column = place((float(x), low))[0]
        c.line([(column, plot.bottom), (column, plot.bottom + 4)], t.ink)
        c.text(column, plot.bottom + 6, f"{x:g}", "small", anchor="ma")
    c.line([(plot.x, plot.y - 6), (plot.x, plot.bottom), (plot.right, plot.bottom)], t.ink)
    c.text(page.x + 8, page.y + 6, "photo in the window, dB", "small")
    c.text(plot.right, plot.bottom + 20, "size, MB", "small", anchor="ra")
    for kind, colour in (("avif", t.bar), ("webp", (176, 84, 0)), ("gif", (176, 0, 0))):
        line = [(k, place(p)) for k, p in points.items() if k.startswith(kind)]
        if len(line) > 1:
            c.line([p for _, p in line], colour, 2)
        for k, (x, y) in line:
            c.rect(Box(x - 3, y - 3, 7, 7), colour)
            c.text(x + 7, y - 13 if kind != "avif" else y + 2, k.split()[-1], "small", colour)
        x, y = line[0][1]
        c.text(x + 34, y - 8, {"avif": "AVIF", "webp": "WebP", "gif": "256 colours"}[kind], "bold", colour)
    Image.fromarray(c.export()).save(OUT / "sizes.png", optimize=True)


def mistakes() -> None:
    """Two faults and their repairs, enlarged."""
    c = Canvas(760, 372)
    line = "illustrated title, 1111 files"
    w = 356
    for i, (engine, title) in enumerate(
        ((ImageFont.Layout.RAQM, "letters, before"), (ImageFont.Layout.BASIC, "letters, now"))
    ):
        room = widgets.window(
            c, Box(12 + i * (w + 24), 8, w, 110), title, "error" if i == 0 else "notepad", active=bool(i)
        )
        page = widgets.sunken(c, room)
        file, size = text.STYLES["small"]
        im = Image.new("RGB", (page.w // 2, page.h // 2), "white")
        d = ImageDraw.Draw(im)
        d.fontmode = "1"
        font = ImageFont.truetype(str(text.FONTS / file), size, layout_engine=engine)
        d.text((8, 6), line, font=font, fill="black")
        d.text((8, 22), "a WebP in Illinois", font=font, fill="black")
        c.image.paste(im.resize((im.width * 2, im.height * 2), Image.Resampling.NEAREST), (page.x, page.y))
    drawn = np.asarray(Image.open(ROOT / "build" / "sky_drawn.png").convert("RGB")).astype(float)
    for i, (name, title) in enumerate((("sky_30", "sky as WebP, before"), ("sky_1", "sky as WebP, now"))):
        sky = np.asarray(Image.open(ROOT / "build" / f"{name}.png").convert("RGB")).astype(float)
        strong = np.clip((sky - drawn.mean((0, 1))) * 4 + 128, 0, 255).astype(np.uint8)
        b = Box(12 + i * (w + 24), 128, w, 236)
        room = widgets.window(
            c, b, title, "error" if i == 0 else "picture", active=bool(i), status=["contrast raised four times"]
        )
        h = room.h - 2
        picture = Image.fromarray(strong).resize(
            (2 * (room.w - 2), 2 * h), Image.Resampling.NEAREST, box=(0, 0, 70 * (room.w - 2) / h, 70)
        )
        c.picture(Box(room.x + 1, room.y + 1, room.w - 2, h), np.asarray(picture))
    Image.fromarray(c.export()).save(OUT / "mistakes.png", optimize=True)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for job in sys.argv[1:] or ["banner", "kinds", "schemes", "icons", "sizes", "mistakes"]:
        globals()[job]()
