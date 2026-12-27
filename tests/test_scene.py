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
        ("    text: Hello", "    txt: Hello", 5, "no setting 'txt'", "Did you mean 'text'?"),
        ("    text: Hello", "    title: Hello", 5, "has no content", "exactly one"),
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
        ("  - open: ask", "  - start: ask", 12, "a dialog is not in the start menu", "- open: ask"),
        ("  - wait: 1", "  - wait: soon", 14, "wait is 'soon'", "Write a number"),
        ("  - click: Later", "  - click: Never", 13, "no open window has a button 'Never'", "Open a dialog"),
        ("  - wait: 1", "  - drag: {window: about, to: [600, 0]}", 14, "would leave the desktop", "[310, 142]"),
        ("  - wait: 1", "  - drag: about", 14, "drag has to be", "{window: about, to: [200, 40]}"),
        ("  size: [640, 360]", "  scheme: teel", 2, "no scheme 'teel'", "Did you mean 'teal'?"),
        ("  size: [640, 360]", "  colours: {desk: green}", 2, "'desk' cannot be read", "#008080"),
        ("  size: [640, 360]", "\tsize: [640, 360]", 2, "begins with a tab", "two spaces"),
        ("    text: Hello", "    text: Note: today", 5, "second colon", "in quotes"),
        ("    text: Hello", "    text: {Hello?, you}", 5, "special sign", "needs quotes"),
        ("    at: [90, 10]", "    at: [90, 10", 6, "brackets are not finished", "Close them"),
        ("    at: [90, 10]", "   at: [90, 10]", 6, "does not begin as deep", "same number of spaces"),
        ("    at: [90, 10]", "      at: [90, 10]", 6, "begins deeper", "same number of spaces"),
        ("    text: Hello", "    text:Hello", 5, "no space behind the colon", "with a space"),
        ("    text: Hello", '    text: "Hello', 5, "a quote is opened here", "closing quote"),
        ("    text: Hello", "    text: - Hello", 5, "a dash stands behind a colon", "in quotes"),
        ("    text: Hello", "    text: |\n    Hello", 6, "a line without a colon", "two spaces deeper"),
        ("dialog: Continue?", "dialog: 'What's up?'", 8, "behind the closing quote", "double quotes"),
        ("dialog: Continue?", "dialog: *Now*", 8, "special sign of YAML", "in quotes"),
        ("steps:", "step:", 10, "no setting 'step'", "Did you mean 'steps'?"),
    ],
)
def test_mistake_names_line_and_remedy(tmp_path, old, new, line, problem, remedy):
    found = mistakes(tmp_path, GOOD.replace(old, new, 1))
    assert any(at == line and problem in what and remedy in how for at, what, how in found), found


def test_mistakes_in_windows_and_steps_come_together(tmp_path):
    """A window that cannot be read does not hide the mistakes in the steps, and it is reported once."""
    text = GOOD.replace("text: Hello", "txt: Hello\n    icon: foldr").replace("open: ask", "open: asc")
    text = text.replace("wait: 1", "wait: soon\n  - close: about\n  - wait: typed")
    assert [(line, what) for line, what, _ in mistakes(tmp_path, text)] == [
        (5, "window 'about' has no setting 'txt'"),
        (6, "there is no icon 'foldr'"),
        (13, "there is no window 'asc'"),
        (15, "wait is 'soon'"),
    ]


def test_nothing_is_reported_that_only_follows(tmp_path):
    """After a step that cannot be read nobody knows which windows are open."""
    assert [m[0] for m in mistakes(tmp_path, GOOD.replace("- open: about", "- opn: about\n  - close: about"))] == [11]
    assert [m[0] for m in mistakes(tmp_path, GOOD.replace("windows:", "windows: 3\nwindow:"))] == [3, 4]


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


def test_film_is_looked_at_before_it_is_drawn(tmp_path, clip):
    (tmp_path / "notes.mp4").write_text("no film", encoding="utf-8")
    text = GOOD.replace("text: Hello", "film: clip.mp4\n    from: 1.5\n    size: [200, 150]")
    (tmp_path / "scene.yaml").write_text(text, encoding="utf-8")
    assert load(tmp_path / "scene.yaml").windows["about"].content.start == 1.5
    ((line, problem, remedy),) = mistakes(tmp_path, text.replace("1.5", "2.5"))
    assert (line, problem, remedy) == (6, "the film has only 2.0 s, from is 2.5", "Write a smaller number.")
    ((line, problem, _),) = mistakes(tmp_path, text.replace("clip.mp4", "notes.mp4"))
    assert (line, problem) == (5, "'notes.mp4' is not a film that ffmpeg can read")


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
