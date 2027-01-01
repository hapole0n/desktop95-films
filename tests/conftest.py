"""A short film for the tests, made when it is needed."""

import subprocess

import pytest

from desktop95films.ffmpeg import find_ffmpeg


@pytest.fixture
def clip(tmp_path):
    """Two seconds: the left half is red, the right half is blue."""
    path = tmp_path / "clip.mp4"
    subprocess.run(
        [
            find_ffmpeg(),
            "-v",
            "error",
            "-f",
            "lavfi",
            "-i",
            "color=red:s=160x240:r=10:d=2",
            "-f",
            "lavfi",
            "-i",
            "color=blue:s=160x240:r=10:d=2",
            "-filter_complex",
            "hstack,format=yuv420p",
            "-c:v",
            "libx264",
            str(path),
        ],
        check=True,
    )
    return path
