"""The way of a stranger: new, check, render, paste."""

import re
from pathlib import Path

import pytest
from PIL import Image

from desktop95films.cli import main, readme_code


def test_from_nothing_to_the_code_for_the_readme(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    assert main(["new", "header.yaml"]) == 0
    text = Path("header.yaml").read_text(encoding="utf-8")
    Path("header.yaml").write_text(
        text.replace("  - wait: 2\n", "")
        .replace("fps", "fps")
        .replace("size: [840, 400]", "size: [840, 400]\n  fps: 2"),
        encoding="utf-8",
    )
    assert main(["check", "header.yaml"]) == 0
    assert main(["render", "header.yaml", "header.avif", "--webp", "header.webp"]) == 0
    out = capsys.readouterr().out
    assert "the AVIF is not needed" in out  # the starter has no photos
    assert '<source srcset="header.avif" type="image/avif">' in out
    assert '<img src="header.webp" width="840"' in out
    for name in ("header.avif", "header.webp"):
        with Image.open(name) as im:
            assert im.size == (1680, 800) and im.n_frames > 5


def test_new_does_not_overwrite(tmp_path, capsys):
    file = tmp_path / "mine.yaml"
    file.write_text("mine", encoding="utf-8")
    assert main(["new", str(file)]) == 1
    assert file.read_text(encoding="utf-8") == "mine"


def test_mistake_ends_with_line_and_remedy(tmp_path, capsys):
    file = tmp_path / "bad.yaml"
    file.write_text("windows:\n  a:\n    text: Hello\n    icon: foldr\nsteps:\n  - open: a\n", encoding="utf-8")
    assert main(["check", str(file)]) == 1
    said = capsys.readouterr().err
    assert re.search(r"bad\.yaml, line 4: there is no icon 'foldr'\n +Did you mean 'folder'\?", said)
    assert "1 mistake, nothing was drawn" in said


def test_unknown_format(tmp_path, capsys):
    assert main(["render", "x.yaml", "x.png"]) == 2
    assert ".avif" in capsys.readouterr().err


def test_help_shows_the_picture_element(capsys):
    with pytest.raises(SystemExit):
        main(["--help"])
    assert "<picture>" in capsys.readouterr().out


def test_order_of_the_sources():
    code = readme_code([Path("a.gif"), Path("a.avif"), Path("a.webp")], 840, "x")
    assert code.index("a.avif") < code.index("a.webp") < code.index("a.gif")
    assert code.count("<source") == 2 and '<img src="a.gif"' in code
    assert readme_code([Path("a.mp4")], 840, "x") == ""


def test_still_and_icons(tmp_path):
    scene = Path(__file__).resolve().parent / "kit.yaml"
    assert main(["still", str(scene), str(tmp_path / "s.png"), "--at", "3"]) == 0
    assert Image.open(tmp_path / "s.png").size == (1280, 720)
    assert main(["icons", str(tmp_path / "i.png")]) == 0
