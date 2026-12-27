"""Writes the frames as AVIF, WebP, GIF or MP4, and reads such files back to measure them."""

from __future__ import annotations

import subprocess
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

import numpy as np
from PIL import Image

from .ffmpeg import encoders, find_ffmpeg

# Every pixel of the desktop is 2 x 2 pixels of the picture, so the mean of four pixels (area) loses no colour in 4:2:0.
# setparams writes into the file which formula made the colours. The options -colorspace and -color_primaries are not
# enough: ffmpeg 9 leaves "unknown" in the AVIF, a browser then takes an older formula and teal turns green.
TO_YUV = (
    "scale=in_range=pc:out_range={range}:out_color_matrix=bt709:flags=area+accurate_rnd+full_chroma_int,"
    "format={pixels},setparams=range={range}:color_primaries=bt709:color_trc=iec61966-2-1:colorspace=bt709"
)


class Frames(Protocol):
    """What the writers need: a number of frames that can be drawn again."""

    size: tuple[int, int]
    fps: float

    def __len__(self) -> int: ...
    def __iter__(self) -> Iterator[np.ndarray]: ...
    def frame(self, i: int) -> np.ndarray:
        """One frame, height x width x 3."""
        ...


def _pipe(movie: Frames, path: Path, options: Sequence[str]) -> None:
    """Sends the frames to ffmpeg one after another, so a long film needs no memory."""
    w, h = movie.size
    cmd = [
        find_ffmpeg(),
        "-v",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{w}x{h}",
        "-r",
        f"{movie.fps:g}",
        "-i",
        "-",
        *options,
        "-map_metadata",
        "-1",
        str(path),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE) as p:
        assert p.stdin and p.stderr
        try:
            for frame in movie:
                p.stdin.write(frame.tobytes())
            p.stdin.close()
        except BrokenPipeError:
            pass
        said = p.stderr.read().decode(errors="replace").strip()
    if p.returncode:
        raise RuntimeError(f"ffmpeg could not write {path.name}: {said.splitlines()[-1] if said else 'no message'}")


def write_avif(movie: Frames, path: Path, quality: int = 32, chroma: str = "420", preset: int = 6) -> None:
    """AV1 pictures in an AVIF. A smaller quality number means a better picture and a larger file (0 to 63).

    chroma 420 is written by SVT-AV1, 444 by libaom, which is slower.
    """
    known = encoders(find_ffmpeg())
    colour = TO_YUV.format(range="pc", pixels="yuv444p" if chroma == "444" else "yuv420p")
    key = str(max(1, round(10 * movie.fps)))
    if chroma == "420" and "libsvtav1" in known:
        codec = [
            "-c:v",
            "libsvtav1",
            "-preset",
            str(preset),
            "-crf",
            str(quality),
            "-g",
            key,
            "-svtav1-params",
            "tune=0:scm=1",
        ]
    elif "libaom-av1" in known:
        codec = [
            "-c:v",
            "libaom-av1",
            "-cpu-used",
            str(preset),
            "-crf",
            str(quality),
            "-b:v",
            "0",
            "-g",
            key,
            "-row-mt",
            "1",
            "-aom-params",
            "tune-content=screen",
        ]
    else:
        raise RuntimeError("this ffmpeg cannot write AV1. Run: pip install imageio-ffmpeg, or use a newer ffmpeg")
    _pipe(movie, path, ["-vf", colour, *codec, "-loop", "0"])


def write_mp4(movie: Frames, path: Path, quality: int = 16) -> None:
    """H.264 for places that show only films."""
    colour = TO_YUV.format(range="tv", pixels="yuv420p")
    _pipe(
        movie,
        path,
        [
            "-vf",
            colour,
            "-c:v",
            "libx264",
            "-preset",
            "slow",
            "-crf",
            str(quality),
            "-movflags",
            "+faststart",
        ],
    )


class _Sequence(Image.Image):
    """Lets Pillow ask for one frame after another instead of holding all of them in memory."""

    def __init__(self, movie: Frames, make: object = None) -> None:
        super().__init__()
        self._movie, self._make = movie, make or Image.fromarray
        self._at = -1
        self.n_frames, self.is_animated = len(movie), len(movie) > 1
        self.seek(0)

    def seek(self, frame: int) -> None:
        """Draws the frame when it is not the present one."""
        if frame >= self.n_frames:
            raise EOFError
        if frame != self._at:
            im = self._make(self._movie.frame(frame))
            self._im, self._mode, self._size, self.palette = im.im, im.mode, im.size, im.palette
            self._at = frame

    def tell(self) -> int:
        """Number of the present frame."""
        return self._at


def durations(count: int, fps: float) -> list[int]:
    """Whole milliseconds for every frame whose sum does not drift away from the real length."""
    ends = [round(1000 * (i + 1) / fps) for i in range(count)]
    return [b - a for a, b in zip([0, *ends], ends, strict=False)]


def write_webp(movie: Frames, path: Path, quality: int = 70, lossless: bool = False, every: int = 1) -> None:
    """Animated WebP. A lossless one is exact, and small as long as there are no photos in it.

    every=1 makes every frame complete. With a larger number the encoder may leave out parts that changed only a little:
    in a slow sky the errors of many frames add up to visible blocks. Without loss there are no errors to add up.
    """
    first = _Sequence(movie)
    keys = {"kmin": 0, "kmax": 1} if every == 1 and not lossless else {"kmin": 29, "kmax": max(30, every)}
    first.save(
        path,
        "WEBP",
        save_all=True,
        duration=durations(len(movie), movie.fps),
        loop=0,
        quality=quality,
        lossless=lossless,
        method=4,
        minimize_size=False,
        **keys,
    )


class Fewer:
    """The same film with fewer frames per second, for the file that only old browsers load."""

    def __init__(self, movie: Frames, fps: float) -> None:
        self.step = max(1, round(movie.fps / fps))
        self._movie, self.fps, self.size = movie, movie.fps / self.step, movie.size

    def __len__(self) -> int:
        return -(-len(self._movie) // self.step)

    def __iter__(self) -> Iterator[np.ndarray]:
        return (self.frame(i) for i in range(len(self)))

    def frame(self, i: int) -> np.ndarray:
        """Every step-th frame of the film."""
        return self._movie.frame(i * self.step)


class _Half:
    """The same film at the size of the old desktop."""

    def __init__(self, movie: Frames) -> None:
        self._movie, self.fps, self.size = movie, movie.fps, (movie.size[0] // 2, movie.size[1] // 2)

    def __len__(self) -> int:
        return len(self._movie)

    def __iter__(self) -> Iterator[np.ndarray]:
        return (self.frame(i) for i in range(len(self)))

    def frame(self, i: int) -> np.ndarray:
        """Mean of 2 x 2 pixels: exact for the desktop, smooth for photos."""
        f = self._movie.frame(i)
        h, w = f.shape[:2]
        return (f.reshape(h // 2, 2, w // 2, 2, 3).astype(np.uint16).sum((1, 3)) + 2 >> 2).astype(np.uint8)


def _palette(movie: Frames) -> Image.Image:
    """256 colours for the whole film: all of them when they are enough, otherwise a choice from some of the frames."""
    colours: set[int] = set()
    for frame in movie:
        packed = frame.astype(np.uint32) @ np.array([65536, 256, 1], np.uint32)
        colours |= set(np.unique(packed).tolist())
        if len(colours) > 256:
            break
    if len(colours) <= 256:
        out = Image.new("P", (1, 1))
        flat = [v for c in sorted(colours) for v in (c >> 16, c >> 8 & 255, c & 255)]
        out.putpalette(flat + flat[-3:] * (256 - len(flat) // 3))
        return out
    picks = np.linspace(0, len(movie) - 1, min(16, len(movie))).astype(int)
    return Image.fromarray(np.concatenate([movie.frame(int(i))[::2, ::2] for i in picks])).quantize(
        256, Image.Quantize.MEDIANCUT, kmeans=1
    )


def write_gif(movie: Frames, path: Path, half: bool = False) -> None:
    """GIF with one palette for the whole film, without dithering. half writes it at the size of the old desktop."""
    source = _Half(movie) if half else movie
    palette = _palette(source)
    known = np.array(palette.getpalette()[:768], np.uint32).reshape(-1, 3) @ np.array([65536, 256, 1], np.uint32)
    order = np.argsort(known, kind="stable")

    def indexed(frame: np.ndarray) -> Image.Image:
        packed = frame.astype(np.uint32) @ np.array([65536, 256, 1], np.uint32)
        found = order[np.minimum(np.searchsorted(known, packed, sorter=order), 255)]
        if (known[found] == packed).all():
            im = Image.fromarray(found.astype(np.uint8))
            im.putpalette(palette.getpalette())
            return im
        return Image.fromarray(frame).quantize(palette=palette, dither=Image.Dither.NONE)

    ends = [round(100 * (i + 1) / movie.fps) * 10 for i in range(len(movie))]  # a GIF counts in hundredths of a second
    _Sequence(source, indexed).save(
        path,
        "GIF",
        save_all=True,
        duration=[b - a for a, b in zip([0, *ends], ends, strict=False)],
        loop=0,
        optimize=False,
        disposal=1,
    )


def write(
    movie: Frames,
    path: Path,
    quality: int | None = None,
    chroma: str = "420",
    half_gif: bool = False,
    photos: bool = True,
) -> int:
    """Writes the format that the name of the file asks for. Returns the size in bytes.

    Without photos and without a wish for the quality a WebP is written without loss: exact and smaller than all others.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    q = {} if quality is None else {"quality": quality}
    kind = path.suffix.lower()
    if kind == ".avif":
        write_avif(movie, path, chroma=chroma, **q)
    elif kind == ".webp":
        write_webp(movie, path, **(q or {"lossless": not photos, "quality": 70}))
    elif kind == ".gif":
        write_gif(movie, path, half_gif)
    elif kind == ".mp4":
        write_mp4(movie, path, **q)
    else:
        raise ValueError(f"unknown format '{path.suffix}'. Use .avif, .webp, .gif or .mp4")
    return path.stat().st_size


@dataclass
class Decoded:
    """A file that was read back."""

    count: int
    seconds: float
    size: tuple[int, int]


def frames_of(path: Path) -> Iterator[tuple[np.ndarray, float]]:
    """Every frame of a written file with its length in seconds, read by Pillow (AVIF, WebP, GIF)."""
    with Image.open(path) as im:
        for i in range(getattr(im, "n_frames", 1)):
            im.seek(i)
            im.load()
            yield np.asarray(im.convert("RGB")), im.info.get("duration", 0) / 1000


def inspect(path: Path) -> Decoded:
    """Plays a whole file and says how long it is."""
    count, seconds, size = 0, 0.0, (0, 0)
    for frame, length in frames_of(path):
        count, seconds, size = count + 1, seconds + length, (frame.shape[1], frame.shape[0])
    return Decoded(count, seconds, size)
