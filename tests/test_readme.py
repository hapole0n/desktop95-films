"""The READMEs have to say what the program does and what was measured."""

import json
import re
from pathlib import Path

import pytest

from desktop95films.contents import KINDS
from desktop95films.scene import DESKTOP, EXTRA, STEPS, WINDOW

ROOT = Path(__file__).resolve().parents[1]
RESULTS = json.loads((ROOT / "results.json").read_text(encoding="utf-8"))


@pytest.fixture(params=["README.md", "README.pl.md"])
def readme(request):
    return (ROOT / request.param).read_text(encoding="utf-8")


def test_every_setting_and_step_is_explained(readme):
    for key in {*KINDS, *WINDOW, *DESKTOP, *STEPS, *(k for keys in EXTRA.values() for k in keys), "already_open"}:
        assert f"`{key}" in readme, key


def test_scene_of_the_banner_is_the_file_itself(readme):
    assert (ROOT / "examples" / "header.yaml").read_text(encoding="utf-8") in readme


def test_numbers_are_the_measured_ones(readme):
    """After a new measurement this test says which number in the text is an old one."""
    quality, films, short, way = (RESULTS[k] for k in ("quality", "readme", "files", "way"))
    sky = [RESULTS["faults"][f"webp_{k}_frames"]["sky_error_by_frame"][-1] for k in ("partial", "complete")]
    wanted = [f"{films['banner.avif']['bytes'] / 1e6:.1f} MB", f"{films['schemes.webp']['bytes'] / 1e3:.0f} kB"]
    wanted += [
        f"{quality[k]['bytes'] / 1e6:.2f} MB | {quality[k]['photo_psnr']} dB" for k in ("avif 32", "webp 70", "gif")
    ]
    wanted += [f"{short['files'][k]['bytes'] / 1e3:.0f} kB" for k in ("avif", "avif_444", "webp_lossless", "gif")]
    wanted += [
        f" {quality['webp 70']['bytes'] / quality['avif 32']['bytes']:.1f} ",
        f" {short['ms_to_draw_a_frame']:.0f} ms",
    ]
    wanted += [f" {sum(way[f'seconds_to_{k}'] for k in ('install', 'new', 'render')):.0f} se", *(f" {v}" for v in sky)]
    for value in wanted:
        assert (value.replace(".", ",") if "Ograniczenia" in readme else value) in readme, value


def test_files_of_the_readme_are_the_measured_ones(readme):
    for path in set(re.findall(r"(?:src|srcset)=\"([^\":]+)\"|\]\(([^):#]+)\)", readme)):
        name = "".join(path)
        assert name.startswith("header.") or (ROOT / name).exists(), name
    for name, film in RESULTS["readme"].items():
        assert (ROOT / "docs" / "assets" / name).stat().st_size == film["bytes"], name
