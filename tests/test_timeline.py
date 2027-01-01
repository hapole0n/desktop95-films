"""The pointer has to be where the click is, at the time of the click."""

from pathlib import Path

import pytest

from desktop95films import Movie, load, widgets
from desktop95films.timeline import CLICK, Timeline

KIT = Path(__file__).resolve().parent / "kit.yaml"


@pytest.fixture(scope="module")
def timeline():
    return Timeline(load(KIT))


def inside(point, b):
    return b.x <= point[0] < b.right and b.y <= point[1] < b.bottom


def test_windows_open_and_close_in_order(timeline):
    assert [x.name for x in timeline.lives] == ["about", "build", "gauge", "files", "ask", "copy"]
    end = timeline.state(timeline.duration)
    assert {x.name for x in end.windows} == {"about", "build", "gauge", "files"}


def test_pointer_is_on_the_shortcut_when_it_clicks(timeline):
    boxes = timeline.scene.shortcut_boxes()
    for begin, _, name in timeline.chosen:
        assert inside(timeline.state(begin + 0.01).pointer, boxes[name])


def test_pointer_is_on_the_cross_when_the_window_closes(timeline):
    copy = next(x for x in timeline.lives if x.name == "copy")
    state = timeline.state(copy.pressed + 0.01)
    assert state.clicking
    assert inside(state.pointer, widgets.close_box(copy.place(copy.pressed)))
    assert "copy" not in {x.name for x in timeline.state(copy.end).windows}


def test_dialog_closes_after_its_button(timeline):
    ask = next(x for x in timeline.lives if x.name == "ask")
    window = timeline.scene.windows["ask"]
    assert inside(timeline.state(ask.pressed + 0.01).pointer, window.content.button_boxes(window.room())[0])
    assert ask.end == pytest.approx(ask.pressed + CLICK)


def test_dragged_window_follows_the_pointer(timeline):
    build = next(x for x in timeline.lives if x.name == "build")
    move = build.drags[0]
    offsets = set()
    for k in range(11):
        t = move.begin + (move.end - move.begin) * k / 10
        box, (x, y) = build.place(t), timeline.state(t).pointer
        offsets.add((x - box.x, y - box.y))
    assert len(offsets) <= 4  # rounding to whole pixels may differ by one
    assert build.place(move.end)[:2] == (300, 20)


def test_focus_brings_a_window_to_the_front(timeline):
    build = next(x for x in timeline.lives if x.name == "build")
    assert timeline.state(build.fronts[0] + 0.01).windows[-1] is build


def test_film_is_a_loop_for_the_pointer(timeline):
    assert timeline.state(0).pointer == timeline.state(timeline.duration).pointer


def test_wait_typed_waits_for_the_last_letter(tmp_path):
    file = tmp_path / "s.yaml"
    file.write_text(
        "windows:\n  a: {text: Twenty letters are 1 s, speed: 10}\nsteps:\n  - open: a\n  - wait: typed\n",
        encoding="utf-8",
    )
    t = Timeline(load(file))
    window = t.scene.windows["a"]
    assert t.duration - t.lives[0].begin == pytest.approx(window.content.seconds(window.room()) + 0.3)
    assert t.notes() == []


def test_notes_warn_about_a_film_that_is_too_short(tmp_path, clip):
    file = tmp_path / "s.yaml"
    file.write_text(
        f"windows:\n  a: {{film: {clip.name}}}\n  b: {{text: A text that needs more than one second, speed: 5}}\n"
        "steps:\n  - open: a\n  - wait: 1\n  - close: a\n  - open: b\n",
        encoding="utf-8",
    )
    notes = Timeline(load(file)).notes()
    assert "film 'a' is seen for" in notes[0] and "window 'b' needs" in notes[1]


def test_pressed_button_is_seen_in_a_film_too():
    """The frame of a click has to be the same after other frames and without them."""
    alone, film = Movie(load(KIT)), Movie(load(KIT))
    ask = next(x for x in alone.timeline.lives if x.name == "ask")
    i = round(ask.pressed * alone.fps) + 1
    before = film.frame(i - 3)
    assert (alone.frame(i) == film.frame(i)).all()
    window = alone.scene.windows["ask"]
    x, y = (2 * v for v in window.content.button_boxes(window.room())[0][:2])
    assert (film.frame(i)[y, x] == alone.scene.theme.black).all()  # a pressed button is dark at its upper left
    assert (before[y, x] == alone.scene.theme.white).all()


def test_notes_warn_about_a_click_on_a_covered_window(tmp_path):
    file = tmp_path / "s.yaml"
    scene = """\
windows:
  low: {text: Below, at: [90, 30], size: [200, 120]}
  top: {text: Above, at: [200, 10], size: [200, 200]}
steps:
  - open: low
  - open: top
  - wait: 1
"""
    for steps, notes in (
        ("  - close: low\n", ["window 'low' lies under 'top' when it is clicked: add '- focus: low' before."]),
        ("  - focus: low\n  - close: low\n", []),
        ("  - close: top\n  - close: low\n", []),
        ("  - drag: {window: top, to: [0, 0]}\n  - close: low\n", []),
    ):
        file.write_text(scene + steps, encoding="utf-8")
        assert Timeline(load(file)).notes() == notes, steps
    hidden = scene.replace("[200, 10]", "[0, 0]") + "  - close: low\n  - open: low\n"
    file.write_text(hidden, encoding="utf-8")
    assert Timeline(load(file)).notes() == ["shortcut 'low' lies under 'top' when it is clicked: use '- start: low'."]


def test_frames_can_be_drawn_in_any_order():
    a, b = Movie(load(KIT)), Movie(load(KIT))
    last = a.frame(len(a) - 1)
    for i in range(0, len(b), 25):
        b.frame(i)
    assert (last == b.frame(len(b) - 1)).all()
