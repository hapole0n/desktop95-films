"""Sizes, times and errors of every format, written to results.json.

python tools/measure.py files       the example without photos in all formats
python tools/measure.py quality     AVIF, WebP and GIF at several qualities, four seconds of the first film
python tools/measure.py faults      partial WebP frames, AVIF without colour tags, uneven letters
python tools/measure.py readme      sizes of the films in the README
python tools/measure.py way         time of the three commands of the README in a new environment
"""

from __future__ import annotations

import json
import os
import platform
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable, Iterator
from pathlib import Path

import numpy as np
from PIL import ImageFont

from desktop95films import Movie, encode, load, text
from desktop95films.canvas import SCALE

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results.json"


class Part:
    """Some frames of a film, drawn once and kept."""

    def __init__(self, movie: Movie, first: int = 0, count: int | None = None) -> None:
        self.fps, self.size = movie.fps, movie.size
        canvases = [movie.canvas((first + i) / movie.fps) for i in range(count or len(movie))]
        self.frames = [c.export() for c in canvases]
        self.masks = [c.photo_mask().repeat(SCALE, 0).repeat(SCALE, 1) for c in canvases]

    def __len__(self) -> int:
        return len(self.frames)

    def __iter__(self) -> Iterator[np.ndarray]:
        return iter(self.frames)

    def frame(self, i: int) -> np.ndarray:
        return self.frames[i]


def played(path: Path, count: int, fps: float, step: int) -> Iterator[tuple[int, np.ndarray]]:
    """Every step-th frame at the time at which it was drawn, read by Pillow, not by the program that wrote the file."""
    wanted, end = iter(range(0, count, step)), 0.0
    i = next(wanted)
    for frame, seconds in encode.frames_of(path):
        end += seconds
        while i is not None and (i + 0.5) / fps < end:
            yield i, frame
            i = next(wanted, None)
        if i is None:
            return


def errors(part: Part, path: Path, step: int = 5) -> dict[str, float]:
    """Desktop: mean error and share of pixels that are wrong by more than 16 of 255. Photos: signal to noise in dB."""
    desk, wrong, photo = [], [], []
    for i, frame in played(path, len(part), part.fps, step):
        d = np.abs(frame.astype(int) - part.frames[i])
        mask = part.masks[i]
        desk.append(d[~mask].mean())
        wrong.append((d[~mask].max(-1) > 16).mean() * 100)
        if mask.any():
            photo.append(((d[mask]) ** 2).mean())
    out = {"desktop_error": round(float(np.mean(desk)), 3), "desktop_wrong_percent": round(float(np.mean(wrong)), 3)}
    if photo:
        out["photo_psnr"] = round(float(10 * np.log10(255**2 / np.mean(photo))), 1)
    return out


def one(part: Part, name: str, write: Callable[[Path], None]) -> dict[str, float]:
    """Writes one file, measures it and throws it away."""
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / name
        begin = time.perf_counter()
        write(path)
        out = {"bytes": path.stat().st_size, "seconds_to_write": round(time.perf_counter() - begin, 1)}
        if "half" not in name:
            out |= errors(part, path)
    print(f"{name:28}{out}", flush=True)
    return out


def files() -> dict:
    """The whole film without photos in every format."""
    movie = Movie(load(ROOT / "examples" / "release.yaml"))
    begin = time.perf_counter()
    part = Part(movie)
    draw = (time.perf_counter() - begin) / len(movie)
    rows = {
        "webp_lossless": one(part, "a.webp", lambda p: encode.write_webp(part, p, lossless=True)),
        "avif": one(part, "a.avif", lambda p: encode.write_avif(part, p)),
        "gif": one(part, "a.gif", lambda p: encode.write_gif(part, p)),
        "gif_half": one(part, "half.gif", lambda p: encode.write_gif(part, p, half=True)),
        "avif_444": one(part, "b.avif", lambda p: encode.write_avif(part, p, chroma="444")),
    }
    return {
        "seconds": movie.seconds,
        "frames": len(movie),
        "size": movie.size,
        "ms_to_draw_a_frame": round(1000 * draw, 1),
        "files": rows,
    }


def readme() -> dict:
    """Sizes and lengths of the films in the README."""
    out = {}
    for path in sorted((ROOT / "docs" / "assets").glob("*")):
        if path.suffix != ".png":
            film = encode.inspect(path)
            out[path.name] = {"bytes": path.stat().st_size, "seconds": round(film.seconds, 1), "size": film.size}
            print(path.name, out[path.name], flush=True)
    return out


def way() -> dict:
    """The three commands of the README in a new environment. The package is installed from this repository."""
    with tempfile.TemporaryDirectory() as folder:
        subprocess.run([sys.executable, "-m", "venv", "venv"], cwd=folder, check=True)
        programs = Path(folder) / "venv" / ("Scripts" if os.name == "nt" else "bin")
        commands = (
            ("install", [programs / "pip", "install", "-q", "--no-cache-dir", f"git+{ROOT.as_uri()}"]),
            ("new", [programs / "desktop95", "new", "header.yaml"]),
            ("render", [programs / "desktop95", "render", "header.yaml", "header.webp"]),
        )
        out: dict = {"python": platform.python_version(), "load_of_the_computer": round(os.getloadavg()[0], 1)}
        for name, command in commands:
            begin = time.perf_counter()
            subprocess.run([str(part) for part in command], cwd=folder, check=True, capture_output=True)
            out[f"seconds_to_{name}"] = round(time.perf_counter() - begin, 1)
        out["bytes_of_header_webp"] = (Path(folder) / "header.webp").stat().st_size
    print(out)
    return out


def quality() -> dict:
    movie = Movie(load(ROOT / "examples" / "header.yaml"))
    part = Part(movie, 60, 40)
    out = {
        f"avif {q}": one(part, "a.avif", lambda p, q=q: encode.write_avif(part, p, q)) for q in (20, 26, 32, 38, 44, 50)
    }
    out |= {f"webp {q}": one(part, "a.webp", lambda p, q=q: encode.write_webp(part, p, q)) for q in (40, 55, 70, 85)}
    return out | {"gif": one(part, "a.gif", lambda p: encode.write_gif(part, p))}


class Dawn:
    """A sky that gets lighter very slowly over hills that move. Six seconds."""

    size, fps, sky = (640, 300), 10.0, 200

    def __init__(self) -> None:
        self.texture = np.random.default_rng(3).integers(30, 90, (300, 640, 3))

    def __len__(self) -> int:
        return 60

    def __iter__(self) -> Iterator[np.ndarray]:
        return (self.frame(i) for i in range(len(self)))

    def frame(self, i: int) -> np.ndarray:
        y, x = np.linspace(0, 1, 300)[:, None, None], np.linspace(-1, 1, 640)[None, :, None]
        a = np.array([70, 90, 130]) * (1 - y) + np.array([200, 170, 140]) * y
        a = np.broadcast_to(a + 0.35 * i * (1 - 0.4 * x**2) + 6 * np.sin(5 * x + 0.02 * i), (300, 640, 3)).copy()
        row, column = np.mgrid[:300, :640]
        hill = row > 230 + 20 * np.sin((column + 6 * i) / 60)
        a[hill] = np.roll(self.texture, -6 * i, 1)[hill]
        return np.clip(a, 0, 255).astype(np.uint8)


def faults() -> dict:
    out: dict = {}
    dawn = Dawn()
    with tempfile.TemporaryDirectory() as folder:
        for name, every in (("complete_frames", 1), ("partial_frames", 30)):
            path = Path(folder) / f"{name}.webp"
            encode.write_webp(dawn, path, every=every)
            sky = [
                round(float(np.abs(f[: dawn.sky].astype(int) - dawn.frame(i)[: dawn.sky]).mean()), 2)
                for i, f in played(path, len(dawn), dawn.fps, 1)
            ]
            out[f"webp_{name}"] = {"bytes": path.stat().st_size, "sky_error_by_frame": sky}
        river = Part(Movie(load(ROOT / "examples" / "header.yaml")), 60, 40)
        for name, every in (("complete_frames", 1), ("partial_frames", 30)):
            path = Path(folder) / f"river_{name}.webp"
            encode.write_webp(river, path, every=every)
            out[f"webp_{name}"]["bytes_of_the_river_film"] = path.stat().st_size
        path, part = Path(folder) / "a.avif", Part(Movie(load(ROOT / "examples" / "release.yaml")), 40, 5)
        chain = encode.TO_YUV.format(range="pc", pixels="yuv420p")
        options = ["-color_primaries", "bt709", "-color_trc", "iec61966-2-1", "-colorspace", "bt709"]
        for name, filters in (("setparams", chain), ("options_only", chain.split(",setparams")[0])):
            encode._pipe(part, path, ["-vf", filters, "-c:v", "libsvtav1", "-crf", "32", *options, "-loop", "0"])
            data = path.read_bytes()
            box = data[data.index(b"colrnclx") + 8 :][:7]
            pixel = next(encode.frames_of(path))[0][-100, 20].tolist()
            out[f"avif_{name}"] = {"primaries": box[1], "transfer": box[3], "matrix": box[5], "desktop_colour": pixel}
    file, size = text.STYLES["small"]
    for name, engine in (("raqm", ImageFont.Layout.RAQM), ("basic", ImageFont.Layout.BASIC)):
        mask = ImageFont.truetype(str(text.FONTS / file), size, layout_engine=engine).getmask("i" * 12, "1")
        ink = np.asarray(mask).reshape(mask.size[::-1]).any(0)
        starts = np.flatnonzero(np.diff(ink.astype(int), prepend=0) == 1)
        out[f"distance_between_letters_{name}"] = np.diff(starts).tolist()
    print(out)
    return out


JOBS = {"files": files, "quality": quality, "faults": faults, "readme": readme, "way": way}

if __name__ == "__main__":
    for name in sys.argv[1:] or JOBS:
        measured = JOBS[name]()
        known = json.loads(RESULTS.read_text(encoding="utf-8")) if RESULTS.exists() else {}
        known["computer"] = f"{platform.system()} {platform.machine()}, {os.cpu_count()} cores, shared with other jobs"
        known[name] = measured
        RESULTS.write_text(json.dumps(known, indent=1) + "\n", encoding="utf-8", newline="\n")
