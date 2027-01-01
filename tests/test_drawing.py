"""Pixels of the windows: exact colours, no smoothing, nothing between two pixels, golden pictures."""

from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from desktop95films import Movie, icons, load, text, theme, widgets
from desktop95films.canvas import Box, Canvas

HERE = Path(__file__).resolve().parent
GOLDEN = HERE / "golden"
KIT = HERE / "kit.yaml"


@pytest.fixture(scope="module")
def movie():
    return Movie(load(KIT))


def test_edges_of_a_raised_box():
    c = Canvas(40, 30)
    widgets.raised(c, Box(4, 4, 20, 12))
    t, px = c.theme, c.image.load()
    assert px[3, 3] == t.desk
    assert px[4, 4] == t.white
    assert px[5, 5] == t.light
    assert px[23, 15] == t.black
    assert px[22, 14] == t.shadow
    assert px[10, 10] == t.face


def test_pressed_button_moves_its_content_by_one_pixel():
    up, down = Canvas(60, 30), Canvas(60, 30)
    widgets.button(up, Box(2, 2, 50, 22), "OK")
    widgets.button(down, Box(2, 2, 50, 22), "OK", pressed=True)
    a = np.argwhere(np.all(np.asarray(up.image)[5:21, 6:48] == 0, -1))
    b = np.argwhere(np.all(np.asarray(down.image)[5:21, 6:48] == 0, -1))
    assert len(a) and (a + 1 == b).all()


def test_every_desktop_pixel_becomes_four_equal_ones(movie):
    f = movie.frame(3)
    assert (f[::2, ::2] == f[1::2, 1::2]).all() and (f[::2, ::2] == f[::2, 1::2]).all()


def test_only_known_colours_without_photos(movie):
    """Smoothed letters would bring mixed colours."""
    c = Canvas(300, 200)
    widgets.window(c, Box(10, 10, 280, 180), "Zażółć gęślą jaźń", None, True, ["File", "Edit"], ["ready", "2026"])
    allowed = {getattr(c.theme, n) for n in theme.COLOUR_NAMES}
    assert {tuple(p) for p in np.asarray(c.image).reshape(-1, 3).tolist()} <= allowed


def test_letter_spacing_is_even():
    """The other layout engine of Pillow leaves gaps of different width between the same letters."""
    mask = text.font("small").getmask("iiiiiiiiiiii", "1")
    ink = np.asarray(mask).reshape(mask.size[::-1]).any(0)
    starts = np.flatnonzero(ink[1:] & ~ink[:-1])
    assert set(np.diff(starts)) == {int(np.diff(starts)[0])}


def test_picture_is_sharp_and_covered_by_what_comes_later():
    rng = np.random.default_rng(1)
    pixels = rng.integers(0, 255, (80, 120, 3), np.uint8)
    c = Canvas(100, 70)
    c.picture(Box(10, 10, 60, 40), pixels)
    widgets.raised(c, Box(40, 30, 50, 30))
    out = c.export()
    assert (out[20:60, 20:80] == pixels[:40, :60]).all()
    assert (out[64:70, 84:90] == c.theme.face).all()


def test_picture_may_stick_out_of_the_desktop():
    c = Canvas(50, 50)
    c.picture(Box(30, -10, 40, 30), np.full((60, 80, 3), 7, np.uint8))
    assert (c.export()[:40, 60:] == 7).all()


def test_wrapped_text_fits():
    rows = text.wrap("A long line with averyveryverylongwordthatdoesnotfit inside", "ui", 90)
    assert all(text.width(r) <= 90 for r in rows)
    assert "".join(rows).replace(" ", "") == "Alonglinewithaveryveryverylongwordthatdoesnotfitinside"


def test_heading_with_letters_that_the_pixel_font_does_not_have():
    assert text.heading("Mill Bridge") == "heading"
    for name in ("Łukasz Żak", "Привіт", "Ελλάδα"):
        assert text.heading(name) == "heading2"
        assert all(text.has_glyph(char, "heading2") for char in name)


def test_code_keeps_its_indentation():
    assert text.wrap("    size: [1, 2]", "mono", 400) == ["    size: [1, 2]"]


def test_icons_have_two_sizes_and_hard_edges():
    assert len(set(icons.NAMES)) == len(icons.NAMES)
    for name in icons.NAMES:
        for size in (16, 32):
            alpha = np.asarray(icons.icon(name, size))[..., 3]
            assert alpha.shape == (size, size)
            assert set(np.unique(alpha)) <= {0, 255}
            assert 0.1 < (alpha > 0).mean() <= 1, name


@pytest.mark.parametrize("name", theme.SCHEMES)
def test_schemes_can_be_read(name):
    t = theme.SCHEMES[name]
    for ink, ground in (
        (t.ink, t.face),
        (t.ink, t.field),
        (t.bartext, t.bar),
        (t.label, t.desk),
        (t.bar, t.field),
        (t.phosphor, t.screen),
        (t.ink, t.light),  # a pressed button
    ):
        assert theme.contrast(ink, ground) >= 4.5, (name, ink, ground)


def test_title_of_a_window_in_the_background_can_be_seen():
    """It is weaker than the active title in every scheme, but it does not disappear."""
    for name, t in theme.SCHEMES.items():
        weak, strong = theme.contrast(t.asleep, t.shadow), theme.contrast(t.bartext, t.bar)
        assert (2 if name == "teal" else 3) <= weak < strong, name
    c = Canvas(200, 40, theme.SCHEMES["amber"])
    widgets.title_bar(c, Box(0, 0, 200, 18), "release.txt", active=False)
    assert c.theme.asleep in {tuple(p) for p in np.asarray(c.image).reshape(-1, 3).tolist()}


@pytest.mark.parametrize("second", [2.0, 5.3, 6.5, 9.0, 9.7, 12.5])
def test_golden_pictures(movie, second):
    """The pictures in golden/ were looked at. Make them again with: python tests/test_drawing.py"""
    known = np.asarray(Image.open(GOLDEN / f"kit_{second:g}.png").convert("RGB"))
    now = np.asarray(movie.canvas(second).image)
    assert now.shape == known.shape
    different = (now != known).any(-1).mean()
    assert different < 0.002, (
        f"{different:.2%} of the pixels changed"
    )  # another version of FreeType may move single pixels


if __name__ == "__main__":
    GOLDEN.mkdir(exist_ok=True)
    m = Movie(load(KIT))
    for s in (2.0, 5.3, 6.5, 9.0, 9.7, 12.5):
        m.canvas(s).image.save(GOLDEN / f"kit_{s:g}.png")
