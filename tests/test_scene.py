"""Mistakes in a scene file have to be found with their line and with a remedy."""

from pathlib import Path

import pytest

from desktop95films import SceneError, load
from desktop95films.scene import EXTRA, STEPS, WINDOW
from desktop95films.timeline import Timeline

GOOD = """\
desktop:
  size: [640, 360]
windows:
  about:
    text: Hello
    at: [90, 10]
  ask:
    dialog: Continue?
    buttons: [Yes, Later]
steps:
  - open: about
  - open: ask
  - click: Later
  - wait: 1
"""


def mistakes(tmp_path: Path, text: str) -> list[tuple[int, str, str]]:
    file = tmp_path / "scene.yaml"
    file.write_text(text, encoding="utf-8")
    with pytest.raises(SceneError) as e:
        load(file)
    return [(m.line, m.problem, m.remedy) for m in e.value.mistakes]


def test_good_scene_is_read(tmp_path):
    file = tmp_path / "scene.yaml"
    file.write_text(GOOD, encoding="utf-8")
    scene = load(file)
    assert scene.size == (640, 360)
    assert list(scene.windows) == ["about", "ask"]
    assert [s.kind for s in scene.steps] == ["open", "open", "click", "wait"]
    assert scene.windows["ask"].content.buttons == ["Yes", "Later"]  # YAML 1.1 would read Yes as true


@pytest.mark.parametrize(
    ("old", "new", "line", "problem", "remedy"),
    [
        ("    text: Hello", "    txt: Hello", 5, "has no content", "text"),
        ("    text: Hello", "    text: Hello\n    tittle: x", 6, "no setting 'tittle'", "Did you mean 'title'?"),
        ("    text: Hello", "    text: Hello\n    icon: noteped", 6, "no icon 'noteped'", "Did you mean 'notepad'?"),
        ("    text: Hello", "    film: nowhere.mp4", 5, "no file 'nowhere.mp4'", "folder of the scene file"),
        ("    text: Hello", "    text: Hello\n    plot: [1, 2]", 5, "has text and plot", "exactly one"),
        ("    text: Hello", "    text: Hello\n    text: Again", 6, "stands twice", "Delete one"),
        ("    text: Hello", '    text: "\u4f60\u597d"', 5, "font has no letter", "Use other letters"),
        ("    text: Hello", '    text: Hello\n    title: "\u4f60"', 6, "font has no letter", "Use other letters"),
        ("    at: [90, 10]", "    at: [500, 10]", 6, "ends at 830, 200", "at: [310, 142]"),
        ("    at: [90, 10]", "    at: 90", 6, "needs two numbers", "square brackets"),
        ("    at: [90, 10]", "    size: [90, ten]", 6, "size is 'ten'", "Write a number from 60 to 1600"),
        ("  - open: about", "  - open: abut", 11, "no window 'abut'", "Did you mean 'about'?"),
        ("  - open: about", "  - opn: about", 11, "no setting 'opn'", "Did you mean 'open'?"),
        ("  - open: about", "  - close: about", 11, "is not open here", "- open: about"),
        ("  - wait: 1", "  - open: about", 14, "already open", "focus: about"),
        ("  - wait: 1", "  - wait: soon", 14, "wait is 'soon'", "Write a number"),
        ("  - click: Later", "  - click: Never", 13, "no open window has a button 'Never'", "Open a dialog"),
        ("  - wait: 1", "  - drag: {window: about, to: [600, 0]}", 14, "would leave the desktop", "[310, 142]"),
        ("  - wait: 1", "  - drag: about", 14, "drag has to be", "{window: about, to: [200, 40]}"),
        ("  size: [640, 360]", "  scheme: teel", 2, "no scheme 'teel'", "Did you mean 'teal'?"),
        ("  size: [640, 360]", "  colours: {desk: green}", 2, "'desk' cannot be read", "#008080"),
        ("  size: [640, 360]", "\tsize: [640, 360]", 2, "begins with a tab", "two spaces"),
        ("    text: Hello", "    text: Note: today", 5, "second colon", "in quotes"),
        ("    text: Hello", "    text: {Hello?, you}", 5, "special sign", "in quotes"),
        ("steps:", "step:", 10, "no setting 'step'", "Did you mean 'steps'?"),
    ],
)
def test_mistake_names_line_and_remedy(tmp_path, old, new, line, problem, remedy):
    found = mistakes(tmp_path, GOOD.replace(old, new, 1))
    assert any(at == line and problem in what and remedy in how for at, what, how in found), found


def test_all_mistakes_at_once(tmp_path):
    text = (
        GOOD.replace("[640, 360]", "[640, wide]")
        .replace("text: Hello", "text: Hello\n    icn: folder")
        .replace("- open: ask", "- open: asc")
    )
    assert [line for line, _, _ in mistakes(tmp_path, text)] == [2, 6, 13]


@pytest.mark.parametrize(
    "text",
    [
        "",
        "- a\n- b\n",
        "windows: 3\nsteps: 4\n",
        "{",
        "windows: {a: }\nsteps: [[1]]\n",
        "\x07",
        "a: &x [*x]\n",
        "windows:\n  a: {list: []}\nsteps: []\n",
        "windows: {a: {plot: [1]}}\nsteps:\n- wait\n",
    ],
)
def test_nonsense_never_ends_in_a_traceback(tmp_path, text):
    assert mistakes(tmp_path, text)


def test_missing_file_says_how_to_make_one(tmp_path):
    with pytest.raises(SceneError, match="desktop95 new"):
        load(tmp_path / "none.yaml")


def test_every_key_and_step_is_in_the_readme():
    root = Path(__file__).resolve().parents[1]
    for name in ("README.md", "README.pl.md"):
        text = (root / name).read_text(encoding="utf-8")
        for key in {*WINDOW, *EXTRA, *STEPS, *(k for keys in EXTRA.values() for k in keys)}:
            assert f"`{key}" in text, f"{name} does not explain {key}"


@pytest.mark.parametrize("name", ["README.md", "README.pl.md"])
def test_readme_shows_the_file_of_the_banner(name):
    root = Path(__file__).resolve().parents[1]
    assert (root / "examples" / "header.yaml").read_text(encoding="utf-8") in (root / name).read_text(encoding="utf-8")


def test_examples_have_no_mistakes_and_no_notes():
    for path in (Path(__file__).resolve().parents[1] / "examples").glob("*.yaml"):
        assert Timeline(load(path)).notes() == [], path.name
