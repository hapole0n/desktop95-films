"""Every written file is played back by another decoder and compared with what was drawn."""

import re
import subprocess

import numpy as np
import pytest
from PIL import Image

from desktop95films import Movie, encode, load
from desktop95films.ffmpeg import find_ffmpeg

SCENE = """\
desktop: {size: [320, 240], fps: 10}
windows:
  about: {text: Hello, at: [80, 10], size: [220, 90]}
steps:
  - open: about
  - wait: 0.6
"""


@pytest.fixture(scope="module")
def movie(tmp_path_factory):
    file = tmp_path_factory.mktemp("scene") / "scene.yaml"
    file.write_text(SCENE, encoding="utf-8")
    return Movie(load(file))


def played(movie, path):
    """Frames of the file at the times of the drawn frames. Equal frames may have been put together by the writer."""
    frames = list(encode.frames_of(path))
    ends = np.cumsum([length for _, length in frames])
    assert ends[-1] == pytest.approx(movie.seconds, abs=0.02)
    return [frames[int(np.searchsorted(ends, (i + 0.5) / movie.fps))][0] for i in range(len(movie))]


@pytest.mark.parametrize(
    ("name", "chroma", "mean", "worst"),
    [("a.avif", "420", 1.2, None), ("b.avif", "444", 0.8, 40), ("c.webp", "420", 1.5, None), ("d.gif", "420", 0, 0)],
)
def test_colours_after_encoding(movie, tmp_path, name, chroma, mean, worst):
    path = tmp_path / name
    assert encode.write(movie, path, chroma=chroma) == path.stat().st_size > 0
    shown = played(movie, path)
    for i in (0, len(movie) // 2, len(movie) - 1):
        error = np.abs(shown[i].astype(int) - movie.frame(i))
        assert error.mean() <= mean
        if worst is not None:
            assert error.max() <= worst
    flat = {"desk": (400, 300), "face": (490, 466)}  # places without letters: x, y
    for colour, (x, y) in flat.items():
        want = np.array(getattr(movie.scene.theme, colour))
        assert np.abs(shown[-1][y, x].astype(int) - want).max() <= 2, colour


def test_avif_says_which_colours_it_has(movie, tmp_path):
    """The colour box has to name BT.709 with the sRGB curve and full range: 1, 13, 1, full."""
    path = tmp_path / "a.avif"
    encode.write_avif(movie, path)
    data = path.read_bytes()
    boxes = [data[m.end() : m.end() + 7] for m in re.finditer(b"colrnclx", data)]
    assert boxes and all(b == bytes([0, 1, 0, 13, 0, 1, 0x80]) for b in boxes)
    assert b"avis" in data[:40]


def test_mp4_plays(movie, tmp_path):
    path = tmp_path / "a.mp4"
    encode.write(movie, path)
    raw = subprocess.run(
        [find_ffmpeg(), "-v", "error", "-i", str(path), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
        capture_output=True,
        check=True,
    ).stdout
    assert len(raw) == len(movie) * 640 * 480 * 3


def test_half_gif_is_exact(movie, tmp_path):
    path = tmp_path / "h.gif"
    encode.write(movie, path, half_gif=True)
    assert (played(movie, path)[-1] == np.asarray(movie.canvas((len(movie) - 1) / movie.fps).image)).all()


def test_gif_with_many_colours(tmp_path, clip):
    Image.effect_noise((160, 120), 90).convert("RGB").save(tmp_path / "noise.png")
    gradient = np.linspace(0, 255, 160).astype(np.uint8)
    Image.fromarray(
        np.stack(
            [np.tile(gradient, (160, 1)), np.tile(gradient[:, None], (1, 160)), np.full((160, 160), 90, np.uint8)], -1
        )
    ).save(tmp_path / "g.png")
    (tmp_path / "s.yaml").write_text(
        "desktop: {size: [320, 240]}\nwindows:\n  a: {picture: g.png, size: [180, 150]}\nsteps:\n  - open: a\n",
        encoding="utf-8",
    )
    movie = Movie(load(tmp_path / "s.yaml"))
    encode.write(movie, tmp_path / "a.gif")
    assert np.abs(played(movie, tmp_path / "a.gif")[-1].astype(int) - movie.frame(len(movie) - 1)).mean() < 4


def test_film_fills_its_window(tmp_path, clip):
    (tmp_path / "s.yaml").write_text(
        f"desktop: {{size: [320, 240]}}\nwindows:\n  a: {{film: {clip.name}, size: [200, 160], at: [90, 10],"
        " focus: [0, 0.5], zoom: 2}\n"
        "steps:\n  - open: a\n  - wait: 3\n",
        encoding="utf-8",
    )
    movie = Movie(load(tmp_path / "s.yaml"))
    frames = movie.scene.windows["a"].content.frames(190, 107)
    assert frames.shape[1:] == (214, 380, 3)
    assert len(frames) == 20  # the clip has two seconds, then it starts again
    left = frames[5].reshape(-1, 3).mean(0)
    assert left[0] > 200 and left[2] < 40  # focus on the left half: only red
    movie.frame(len(movie) - 1)


def test_durations_do_not_drift():
    for fps in (7, 9, 12, 15, 24, 30):
        assert sum(encode.durations(1000, fps)) == round(1_000_000 / fps)
