"""Sizes, times and errors of every format, written to results.json.

python tools/measure.py files       the two example films in all formats, whole files
python tools/measure.py quality     AVIF, WebP and GIF at several qualities, four seconds of the first film
python tools/measure.py faults      what happens without the colour tags, and with WebP frames that are not complete
"""

from __future__ import annotations

import json
import os
import platform
import sys
import tempfile
import time
from collections.abc import Callable, Iterator
from pathlib import Path

import numpy as np
from PIL import Image

from desktop95films import Movie, encode, load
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


def one(part: Part, name: str, write: Callable[[Path], None], fps_step: int = 1) -> dict[str, float]:
    """Writes one file, measures it and throws it away."""
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / name
        begin = time.perf_counter()
        write(path)
        out = {"bytes": path.stat().st_size, "seconds_to_write": round(time.perf_counter() - begin, 1)}
        if path.suffix != ".mp4" and fps_step == 1 and "half" not in name:
            out |= errors(part, path)
    print(f"{name:28}{out}", flush=True)
    return out


def files() -> dict:
    out = {}
    for scene in ("header", "release"):
        movie = Movie(load(ROOT / "examples" / f"{scene}.yaml"))
        movie.frame(len(movie) - 1)  # loads the film
        begin = time.perf_counter()
        part = Part(movie)
        draw = (time.perf_counter() - begin) / len(movie)
        rows = {
            "avif": one(part, "a.avif", lambda p, m=part: encode.write_avif(m, p)),
            "avif_444": one(part, "b.avif", lambda p, m=part: encode.write_avif(m, p, chroma="444")),
            "webp_lossy": one(part, "c.webp", lambda p, m=part: encode.write_webp(m, p)),
            "webp_5fps": one(part, "d.webp", lambda p, m=part: encode.write_webp(encode.Fewer(m, 5), p, 60), 2),
            "gif": one(part, "e.gif", lambda p, m=part: encode.write_gif(m, p)),
            "gif_half": one(part, "half.gif", lambda p, m=part: encode.write_gif(m, p, half=True)),
            "mp4": one(part, "g.mp4", lambda p, m=part: encode.write_mp4(m, p)),
        }
        if not movie.has_photos:
            rows["webp_lossless"] = one(part, "h.webp", lambda p, m=part: encode.write_webp(m, p, lossless=True))
        out[scene] = {
            "seconds": movie.seconds,
            "frames": len(movie),
            "size": movie.size,
            "ms_to_draw_a_frame": round(1000 * draw, 1),
            "files": rows,
        }
    return out


def quality() -> dict:
    movie = Movie(load(ROOT / "examples" / "header.yaml"))
    part = Part(movie, 60, 40)
    out = {
        f"avif {q}": one(part, "a.avif", lambda p, q=q: encode.write_avif(part, p, q)) for q in (20, 26, 32, 38, 44, 50)
    }
    out |= {f"webp {q}": one(part, "a.webp", lambda p, q=q: encode.write_webp(part, p, q)) for q in (40, 55, 70, 85)}
    return out | {"gif": one(part, "a.gif", lambda p: encode.write_gif(part, p))}


def faults() -> dict:
    movie = Movie(load(ROOT / "examples" / "header.yaml"))
    part = Part(movie, 60, 40)
    out = {}
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "a.avif"
        right = encode.TO_YUV
        for name, chain, extra in (
            ("with_setparams", right, []),
            ("with_options_only", right.split(",setparams")[0], ["-color_primaries", "bt709", "-colorspace", "bt709"]),
        ):
            colour = chain.format(range="pc", pixels="yuv420p")
            encode._pipe(
                part, path, ["-vf", colour, "-c:v", "libsvtav1", "-preset", "8", "-crf", "32", *extra, "-loop", "0"]
            )
            frame = next(encode.frames_of(path))[0]
            out[f"desktop_colour_{name}"] = frame[-100, 1000].tolist()
        out["desktop_colour_drawn"] = part.frames[0][-100, 1000].tolist()
        for every in (1, 30):
            path = Path(folder) / f"{every}.webp"
            encode.write_webp(part, path, 70, every=every)
            last = max(played(path, len(part), part.fps, 1), key=lambda x: x[0])
            sky = np.s_[60:130, 880:1640]
            error = np.abs(last[1][sky].astype(int) - part.frames[last[0]][sky]).mean()
            out[f"webp_complete_every_{every}"] = {
                "bytes": path.stat().st_size,
                "sky_error_last_frame": round(float(error), 2),
            }
            Image.fromarray(last[1][sky]).save(ROOT / "build" / f"sky_{every}.png")
        Image.fromarray(part.frames[-1][sky]).save(ROOT / "build" / "sky_drawn.png")
    print(out)
    return out


if __name__ == "__main__":
    (ROOT / "build").mkdir(exist_ok=True)
    known = json.loads(RESULTS.read_text(encoding="utf-8")) if RESULTS.exists() else {}
    known["computer"] = f"{platform.system()} {platform.machine()}, {os.cpu_count()} cores, shared with other jobs"
    for name in sys.argv[1:] or ["files", "quality", "faults"]:
        known[name] = {"files": files, "quality": quality, "faults": faults}[name]()
        RESULTS.write_text(json.dumps(known, indent=1) + "\n", encoding="utf-8", newline="\n")
