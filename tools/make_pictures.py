"""Draws the films and pictures of the README: banner, kinds, schemes, icons, sizes, mistakes (all without a name)."""

from __future__ import annotations

import json
import sys
from collections.abc import Iterator
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from desktop95films import Movie, encode, load, text, widgets
from desktop95films.canvas import SCALE, Box, Canvas
from desktop95films.cli import sheet
from desktop95films.contents import Plot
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
        self.fps, self.size = self.movies[0].fps, (SCALE * (2 * w + self.GAP), SCALE * (2 * h + self.GAP))

    def __len__(self) -> int:
        return len(self.movies[0])

    def __iter__(self) -> Iterator[np.ndarray]:
        return (self.frame(i) for i in range(len(self)))

    def frame(self, i: int) -> np.ndarray:
        out = Image.new("RGB", self.size, "white")
        for k, movie in enumerate(self.movies):
            w, h = movie.scene.size
            place = (SCALE * (k % 2) * (w + self.GAP), SCALE * (k // 2) * (h + self.GAP))
            out.paste(Image.fromarray(movie.frame(i)), place)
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
            if kind != "gif":
                c.text(x + 8, y + 1, k.split()[-1], "small", colour)
        x, y = line[-1 if kind == "webp" else 0][1]
        if kind == "gif":
            c.text(x - 9, y - 8, "GIF, 256 colours", "bold", colour, "ra")
        else:
            c.text(x + 34, y - 8, {"avif": "AVIF", "webp": "WebP"}[kind], "bold", colour)
    Image.fromarray(c.export()).save(OUT / "sizes.png", optimize=True)


def mistakes() -> None:
    """Two faults and their repairs: uneven letters, enlarged, and a sky whose errors add up."""
    c, w = Canvas(760, 330), 364
    for i, (engine, title) in enumerate(
        ((ImageFont.Layout.RAQM, "letters, before"), (ImageFont.Layout.BASIC, "letters, now"))
    ):
        room = widgets.window(c, Box(12, 8 + i * 158, w, 148), title, "notepad" if i else "error", active=bool(i))
        page = widgets.sunken(c, room)
        file, size = text.STYLES["small"]
        im = Image.new("RGB", (page.w // 3, page.h // 3), "white")
        d = ImageDraw.Draw(im)
        d.fontmode = "1"
        font = ImageFont.truetype(str(text.FONTS / file), size, layout_engine=engine)
        d.text((5, 4), "still willing, little lilies", font=font, fill="black")
        d.text((5, 20), "1111 files in Illinois", font=font, fill="black")
        c.image.paste(im.resize((im.width * 3, im.height * 3), Image.Resampling.NEAREST), (page.x, page.y))
    data = json.loads((ROOT / "results.json").read_text(encoding="utf-8"))["faults"]
    lines = [data[f"webp_{k}_frames"]["sky_error_by_frame"] for k in ("complete", "partial")]
    status = [f"partial frames {lines[1][-1]:.1f}", f"complete frames {lines[0][-1]:.1f}", "after 6 seconds, of 255"]
    room = widgets.window(c, Box(w + 24, 8, w, 306), "mean error of a slow sky in a WebP", "picture", status=status)
    Plot(lines, 0).draw(c, room, 1)
    c.text(room.x + 10, room.y + 10, "partial frames: errors add up", "small", c.theme.accent)
    c.text(room.x + 92, room.bottom - 27, "complete frames", "small", c.theme.phosphor)
    Image.fromarray(c.export()).save(OUT / "mistakes.png", optimize=True)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for job in sys.argv[1:] or ["banner", "kinds", "schemes", "icons", "sizes", "mistakes"]:
        globals()[job]()
