"""Photos and films for the windows, cut to the window at the double size."""

from __future__ import annotations

import math
import re
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

from .canvas import SCALE
from .ffmpeg import find_ffmpeg


def photo(path: Path, w: int, h: int, focus: tuple[float, float] = (0.5, 0.5), zoom: float = 1.0) -> np.ndarray:
    """A picture that fills a box of w x h. The focus (0 to 1) stays in the middle as far as possible."""
    with Image.open(path) as im:
        im = ImageOps.exif_transpose(im).convert("RGB")
    out_w, out_h = SCALE * w, SCALE * h
    k = max(out_w / im.width, out_h / im.height) * zoom
    cut_w, cut_h = out_w / k, out_h / k
    x = max(0.0, min(im.width * focus[0] - cut_w / 2, im.width - cut_w))
    y = max(0.0, min(im.height * focus[1] - cut_h / 2, im.height - cut_h))
    box = (x, y, min(im.width, x + cut_w), min(im.height, y + cut_h))
    return np.asarray(im.resize((out_w, out_h), Image.Resampling.LANCZOS, box=box))


def length(path: Path) -> float | None:
    """Seconds of a film, infinite when the file does not say it, None when ffmpeg finds no film in it."""
    done = subprocess.run([find_ffmpeg(), "-hide_banner", "-i", str(path)], capture_output=True, check=False)
    said = done.stderr.decode(errors="replace")
    if "Video:" not in said:
        return None
    found = re.search(r"Duration: (\d+):(\d+):([\d.]+)", said)
    return 3600 * int(found[1]) + 60 * int(found[2]) + float(found[3]) if found else math.inf


def film(
    path: Path,
    w: int,
    h: int,
    fps: float,
    seconds: float,
    start: float = 0.0,
    focus: tuple[float, float] = (0.5, 0.5),
    zoom: float = 1.0,
    slow: float = 1.0,
    sharpen: float = 0.4,
) -> np.ndarray:
    """Frames of a film for a box of w x h, an array (frames, height, width, 3).

    slow=2 shows every second for two seconds. The small film is sharpened a little after it was made smaller.
    """
    out_w, out_h = SCALE * w, SCALE * h
    fill_w, fill_h = 2 * round(out_w * zoom / 2), 2 * round(out_h * zoom / 2)
    chain = (
        f"setpts={slow}*(PTS-STARTPTS),fps={fps},scale={fill_w}:{fill_h}:force_original_aspect_ratio=increase:flags=lanczos,"
        f"crop={out_w}:{out_h}:'max(0,min(iw*{focus[0]}-ow/2,iw-ow))':'max(0,min(ih*{focus[1]}-oh/2,ih-oh))',unsharp=5:5:{sharpen}"
    )
    cmd = [
        find_ffmpeg(),
        "-v",
        "error",
        "-ss",
        str(start),
        "-t",
        str(seconds / slow + 0.5),
        "-i",
        str(path),
        "-an",
        "-vf",
        chain,
        "-frames:v",
        str(max(1, round(seconds * fps))),
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-",
    ]
    done = subprocess.run(cmd, capture_output=True, check=False)
    frames = np.frombuffer(done.stdout, np.uint8)
    if done.returncode or not frames.size:
        why = done.stderr.decode(errors="replace").strip().splitlines()
        raise ValueError(f"no frames in {path.name} from second {start:g}" + (f": {why[-1]}" if why else ""))
    return frames.reshape(-1, out_h, out_w, 3)
