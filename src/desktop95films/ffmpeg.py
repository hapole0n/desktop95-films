"""Finds an ffmpeg that can write AV1: first the one of the system, then the one that comes with imageio-ffmpeg."""

from __future__ import annotations

import shutil
import subprocess
from functools import lru_cache


@lru_cache(None)
def encoders(exe: str) -> frozenset[str]:
    """Names of the video encoders in this ffmpeg."""
    listed = subprocess.run([exe, "-hide_banner", "-encoders"], capture_output=True, text=True, check=False).stdout
    return frozenset(line.split()[1] for line in listed.splitlines() if line.startswith(" V") and len(line.split()) > 1)


@lru_cache(None)
def find_ffmpeg() -> str:
    """Path of the program. Raises RuntimeError with a hint when there is none."""
    found = [shutil.which("ffmpeg")]
    try:
        import imageio_ffmpeg

        found.append(imageio_ffmpeg.get_ffmpeg_exe())
    except (ImportError, RuntimeError):
        pass
    found = [exe for exe in found if exe]
    for exe in found:
        if encoders(exe) & {"libsvtav1", "libaom-av1"}:
            return exe
    if found:
        return found[0]
    raise RuntimeError("ffmpeg was not found. Install it, or run: pip install imageio-ffmpeg")
