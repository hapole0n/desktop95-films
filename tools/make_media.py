"""Draws the film and the photo of the examples: a flight along an invented river. python tools/make_media.py

Nothing here is footage of a real place. A height map is made from noise, a river is cut into it, and every column
of the picture looks for the first hill in its way.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import numpy as np
from PIL import Image

from desktop95films.ffmpeg import find_ffmpeg

OUT = Path(__file__).resolve().parents[1] / "examples" / "media"
N = 2048  # the map repeats after N points in both directions
W, H, FPS, SECONDS = 880, 560, 15, 14
SUN = np.array([-0.55, -0.35, 0.76])


def noise(rng: np.random.Generator, slope: float, low: float = 0) -> np.ndarray:
    """Noise that repeats at the edges, from 0 to 1."""
    f = np.hypot(np.fft.fftfreq(N)[:, None], np.fft.rfftfreq(N)[None])
    f[0, 0] = 1
    spectrum = np.fft.rfft2(rng.normal(size=(N, N))) * f**-slope * (f > low)
    a = np.fft.irfft2(spectrum, s=(N, N))
    return (a - a.min()) / np.ptp(a)


def river(x: np.ndarray) -> np.ndarray:
    """The middle of the river for every x."""
    a = 2 * np.pi * x / N
    return N / 2 + 90 * np.sin(2 * a) + 46 * np.sin(5 * a + 1) + 18 * np.sin(11 * a + 2)


def make_map() -> tuple[np.ndarray, np.ndarray]:
    """Heights and colours of the land, y goes down, x is the way of the flight."""
    rng = np.random.default_rng(1995)
    hills, detail, wood, fields = noise(rng, 2.1), noise(rng, 1.2), noise(rng, 1.5), noise(rng, 1.7)
    x, y = np.meshgrid(np.arange(N), np.arange(N))
    away = np.abs(y - river(x))
    bank = np.clip((away - 13) / 300, 0, 1)
    height = 5 + 150 * bank**1.25 * (0.35 + hills * 1.1) + 7 * detail * np.clip(bank * 8, 0, 1)
    water = away < 13 + 5 * detail
    trees = (wood > 0.53) & (away > 24)
    crown = rng.random((N, N))
    crown = (crown + np.roll(crown, 1, 0) + np.roll(crown, 1, 1) + np.roll(crown, (1, 1), (0, 1))) / 4
    height = np.where(trees, height + 5 + 6 * crown, height)
    height[water] = 3
    gy, gx = np.gradient(height)
    normal = np.stack([-gx, -gy, np.full_like(gx, 1.6)], -1)
    light = np.clip((normal / np.linalg.norm(normal, axis=-1, keepdims=True)) @ SUN, 0, 1)
    patch = ((fields * 9).astype(int) % 3)[..., None]
    grass = np.where(patch == 0, (126, 146, 62), np.where(patch == 1, (178, 160, 84), (98, 134, 58)))
    colour = np.where(trees[..., None], (44, 84, 44), grass).astype(float)
    colour = np.where((away < 19)[..., None], (190, 172, 124), colour)
    rock = np.clip((height - 118) / 40, 0, 1)[..., None] * ~trees[..., None]
    colour = colour * (1 - rock) + np.array([148, 138, 128]) * rock
    colour *= (0.42 + 0.85 * light + 0.12 * (detail - 0.5))[..., None]
    colour[water] = (92, 142, 170)
    return height.astype(np.float32), np.clip(colour, 0, 255).astype(np.float32)


def sky(horizon: float) -> np.ndarray:
    """Evening sky, light at the horizon."""
    up = np.clip((horizon - np.arange(H)) / 260, 0, 1)[:, None, None]
    low, high = np.array([250, 214, 166.0]), np.array([92, 138, 190.0])
    return np.broadcast_to(low + (high - low) * up**0.7, (H, W, 3)).copy()


def look(land: tuple[np.ndarray, np.ndarray], x: float, second: float) -> np.ndarray:
    """One picture from the air at the place x."""
    height, colour = land
    ahead = np.arange(0, 260)
    y = float(np.mean(river(x + ahead)))
    turn = float(np.arctan2(np.mean(river(x + 330 + ahead / 4)) - y, 330)) * 0.8
    eye, horizon, focal = 118 + 9 * np.sin(second * 0.5), H * 0.27, W * 0.75
    z = 24 * 1.0065 ** np.arange(620)  # depth steps, finer near the eye
    side = (np.arange(W) - W / 2) / focal
    px = x + z[:, None] * (np.cos(turn) - side * np.sin(turn))
    py = y + z[:, None] * (np.sin(turn) + side * np.cos(turn))
    ix, iy = np.floor(px).astype(int) % N, np.floor(py).astype(int) % N
    row = horizon + (eye - height[iy, ix]) / z[:, None] * focal
    reach = np.minimum.accumulate(row, 0)  # highest row reached so far, hills behind it are hidden
    out = sky(horizon)
    haze = (1 - np.exp(-((z / 880) ** 1.7)))[:, None]
    rows = np.arange(H)
    for c in range(W):
        first = np.searchsorted(-reach[:, c], -rows, side="left")
        seen = first < len(z)
        k = first[seen]
        land_colour = colour[iy[k, c], ix[k, c]]
        wet = height[iy[k, c], ix[k, c]] == 3
        gleam = np.clip(1 - (rows[seen] - horizon) / 330, 0, 1)[:, None]
        spark = np.sin(px[k, c] * 1.9 + second * 5)[:, None] * np.sin(py[k, c] * 2.3 - second * 4)[:, None]
        land_colour = np.where(
            wet[:, None],
            land_colour + (np.array([246, 206, 160]) - land_colour) * gleam * 0.8 + 13 * spark,
            land_colour,
        )
        out[seen, c] = land_colour + (np.array([240, 208, 172]) - land_colour) * haze[k]
    return np.clip(out, 0, 255).astype(np.uint8)


def main() -> None:
    """Writes river.mp4 and river.jpg."""
    OUT.mkdir(parents=True, exist_ok=True)
    land = make_map()
    Image.fromarray(look(land, 1290, 0)).save(OUT / "river.jpg", quality=88)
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
        f"{W}x{H}",
        "-r",
        str(FPS),
        "-i",
        "-",
        "-vf",
        "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
        "-c:v",
        "libx264",
        "-preset",
        "slow",
        "-crf",
        "28",
        "-colorspace",
        "bt709",
        "-color_primaries",
        "bt709",
        "-color_trc",
        "bt709",
        "-movflags",
        "+faststart",
        str(OUT / "river.mp4"),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as p:
        assert p.stdin
        for i in range(FPS * SECONDS):
            p.stdin.write(look(land, 100 + i * 3.4, i / FPS).tobytes())
        p.stdin.close()
    print((OUT / "river.mp4").stat().st_size, (OUT / "river.jpg").stat().st_size)


if __name__ == "__main__":
    main()
