"""The command desktop95."""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

from PIL import Image

from . import __version__, encode, icons
from .canvas import Canvas
from .errors import SceneError
from .movie import Movie
from .scene import load
from .text import width
from .theme import SCHEMES

STARTER = Path(__file__).resolve().parent / "starter.yaml"
TYPES = {".avif": "image/avif", ".webp": "image/webp", ".gif": "image/gif"}


def readme_code(files: list[Path], shown: int, alt: str) -> str:
    """The lines for a README. The browser takes the first file that it can play, the last one is for all others."""
    names = sorted((f for f in files if f.suffix.lower() in TYPES), key=lambda f: list(TYPES).index(f.suffix.lower()))
    if not names:
        return ""
    image = f'<img src="{names[-1].as_posix()}" width="{shown}" alt="{alt}">'
    if len(names) == 1:
        return image
    sources = [f'  <source srcset="{f.as_posix()}" type="{TYPES[f.suffix.lower()]}">' for f in names[:-1]]
    return "\n".join(["<picture>", *sources, f"  {image}", "</picture>"])


EPILOG = "Code for the README (render prints it with your names):\n\n" + readme_code(
    [Path("header.avif"), Path("header.webp")], 840, "What happens in the film, for people who cannot see it"
)


def new(a: argparse.Namespace) -> int:
    """Writes a scene file to begin with."""
    if a.scene.exists():
        print(f"{a.scene} exists already, nothing was written. Choose another name.", file=sys.stderr)
        return 1
    a.scene.write_text(
        STARTER.read_text(encoding="utf-8").replace("header.yaml", a.scene.name), encoding="utf-8", newline="\n"
    )
    print(f"{a.scene} written. Next: desktop95 render {a.scene} {a.scene.with_suffix('.webp')}")
    return 0


def _open(path: Path) -> Movie:
    movie = Movie(load(path))
    w, h = movie.size
    print(f"{path}: {movie.seconds:.1f} s, {len(movie)} frames of {w} x {h}")
    for note in movie.timeline.notes():
        print(f"  note: {note}")
    return movie


def check(a: argparse.Namespace) -> int:
    """Reads the scene file and draws nothing."""
    _open(a.scene)
    return 0


def still(a: argparse.Namespace) -> int:
    """One frame as a PNG."""
    movie = _open(a.scene)
    i = min(len(movie) - 1, max(0, round(a.at * movie.fps)))
    Image.fromarray(movie.frame(i)).save(a.out)
    print(f"{a.out}: second {i / movie.fps:.1f}")
    return 0


def render(a: argparse.Namespace) -> int:
    """Draws the film in every format that was asked for."""
    outs = [(a.out, a.quality), (a.webp, a.webp_quality), (a.gif, None), (a.mp4, None)]
    for path, _ in outs:
        if path and path.suffix.lower() not in {*TYPES, ".mp4"}:
            print(f"unknown format '{path.suffix}' of {path}. Use .avif, .webp, .gif or .mp4", file=sys.stderr)
            return 2
    movie = _open(a.scene)
    if not movie.has_photos and a.out.suffix.lower() == ".avif":
        print("  note: without photos and films a WebP is exact and smaller, the AVIF is not needed.")
    for path, quality in outs:
        if path:
            begin = time.perf_counter()
            film = encode.Fewer(movie, a.webp_fps) if path is a.webp and a.webp_fps else movie
            size = encode.write(film, path, quality, a.chroma, a.half_gif, movie.has_photos)
            print(f"{path}: {size / 1e6:.2f} MB, {time.perf_counter() - begin:.0f} s")
    code = readme_code([p for p, _ in outs if p], movie.scene.size[0], "Describe here what happens in the film")
    if code:
        print(f"\nCode for the README:\n\n{code}")
    return 0


def sheet(scheme: str = "teal") -> Image.Image:
    """All icons with their names, at both sizes."""
    columns, w, h = 10, 84, 62
    c = Canvas(columns * w, -(-len(icons.NAMES) // columns) * h + 8, SCHEMES[scheme])
    for i, name in enumerate(icons.NAMES):
        x, y = i % columns * w, i // columns * h + 8
        c.icon(name, x + 12, y)
        c.icon(name, x + 52, y + 16, 16)
        c.text(x + 40 - width(name, "small") // 2, y + 36, name, "small", c.theme.label)
    return Image.fromarray(c.export())


def draw_icons(a: argparse.Namespace) -> int:
    """Writes the sheet with all icons."""
    sheet().save(a.out)
    print(f"{a.out}: {len(icons.NAMES)} icons")
    return 0


def parser() -> argparse.ArgumentParser:
    """All commands and their options."""
    p = argparse.ArgumentParser(
        "desktop95",
        description="Draws films of a desktop from 1995 for README files.",
        epilog=EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("--version", action="version", version=__version__)
    sub = p.add_subparsers(required=True, metavar="COMMAND")

    def command(name: str, run: object, text: str) -> argparse.ArgumentParser:
        q = sub.add_parser(
            name, help=text, description=text, epilog=EPILOG, formatter_class=argparse.RawDescriptionHelpFormatter
        )
        q.set_defaults(run=run)
        return q

    q = command("new", new, "write a short scene file to begin with")
    q.add_argument("scene", type=Path)
    q = command("check", check, "look for mistakes in a scene file, without drawing")
    q.add_argument("scene", type=Path)
    q = command("still", still, "draw one frame as a PNG")
    q.add_argument("scene", type=Path)
    q.add_argument("out", type=Path)
    q.add_argument("--at", type=float, default=0.0, help="second of the film")
    q = command("render", render, "draw the film")
    q.add_argument("scene", type=Path)
    q.add_argument("out", type=Path, help="file with the ending .avif, .webp, .gif or .mp4")
    q.add_argument("--webp", type=Path, help="the same film for browsers without AVIF")
    q.add_argument("--gif", type=Path)
    q.add_argument("--mp4", type=Path)
    q.add_argument(
        "--quality", type=int, help="AVIF: 0 to 63, smaller is better (32). WebP: 0 to 100, larger is better (70)"
    )
    q.add_argument("--webp-quality", type=int, help="0 to 100, without it 70 with photos and no loss without photos")
    q.add_argument(
        "--webp-fps", type=float, help="fewer frames per second in the file after --webp, to make it smaller"
    )
    q.add_argument(
        "--chroma", choices=("420", "444"), default="420", help="AVIF: 444 keeps the colour of every pixel, slower"
    )
    q.add_argument(
        "--half-gif",
        action="store_true",
        help="GIF at half the size, one pixel of the desktop is one pixel of the file",
    )
    q = command("icons", draw_icons, "draw all icons with their names")
    q.add_argument("out", type=Path)
    return p


def main(argv: list[str] | None = None) -> int:
    """Entry point. Mistakes in a scene file end with code 1 and without a traceback."""
    a = parser().parse_args(argv)
    try:
        return a.run(a)
    except SceneError as e:
        print(e, file=sys.stderr)
        n = len(e.mistakes)
        print(f"\n{n} {'mistake' if n == 1 else 'mistakes'}, nothing was drawn.", file=sys.stderr)
    except (RuntimeError, ValueError, OSError) as e:
        print(f"desktop95: {e}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
