"""Colours of the desktop. Four schemes are built in, own ones are written in the scene file."""

from __future__ import annotations

from dataclasses import dataclass, fields

Colour = tuple[int, int, int]


@dataclass(frozen=True)
class Theme:
    """Every colour that the windows use. Colours without a value are those of the scheme teal."""

    desk: Colour = (0, 128, 128)  # the empty desktop
    face: Colour = (192, 192, 192)  # windows and buttons
    light: Colour = (223, 223, 223)  # inner light edge
    white: Colour = (255, 255, 255)  # outer light edge
    shadow: Colour = (128, 128, 128)  # inner dark edge, title bar of a window in the background
    black: Colour = (0, 0, 0)  # outer dark edge
    ink: Colour = (0, 0, 0)  # letters on windows and pages
    bar: Colour = (0, 0, 128)  # title of the active window, chosen rows, headings
    bartext: Colour = (255, 255, 255)
    asleep: Colour = (192, 192, 192)  # letters in the title bar of a window in the background
    field: Colour = (255, 255, 255)  # page
    label: Colour = (255, 255, 255)  # names of the shortcuts
    screen: Colour = (6, 24, 32)  # ground of terminals and plots
    grid: Colour = (22, 66, 74)
    phosphor: Colour = (46, 230, 110)  # letters of a terminal, first line of a plot
    accent: Colour = (242, 178, 51)  # second line of a plot


SCHEMES: dict[str, Theme] = {
    "teal": Theme(),
    "plum": Theme(
        desk=(74, 34, 84),
        face=(204, 196, 206),
        light=(228, 222, 230),
        shadow=(136, 124, 140),
        black=(26, 8, 30),
        ink=(24, 10, 28),
        bar=(110, 26, 112),
        asleep=(255, 255, 255),
        screen=(30, 10, 36),
        grid=(78, 40, 88),
        phosphor=(240, 150, 255),
        accent=(226, 150, 40),
    ),
    "dark": Theme(
        desk=(16, 20, 34),
        face=(58, 62, 74),
        light=(78, 83, 98),
        white=(112, 118, 136),
        shadow=(34, 37, 46),
        black=(8, 9, 13),
        ink=(236, 238, 244),
        bar=(126, 172, 255),
        bartext=(8, 12, 24),
        field=(26, 29, 38),
        label=(236, 238, 244),
        asleep=(112, 118, 136),
        screen=(8, 10, 16),
        grid=(36, 42, 58),
    ),
    "amber": Theme(
        desk=(14, 9, 0),
        face=(44, 29, 6),
        light=(70, 47, 12),
        white=(150, 100, 24),
        shadow=(24, 15, 2),
        black=(6, 4, 0),
        ink=(255, 206, 104),
        bar=(255, 176, 0),
        bartext=(30, 18, 0),
        field=(18, 11, 0),
        label=(255, 206, 104),
        asleep=(150, 100, 24),
        screen=(10, 6, 0),
        grid=(60, 40, 6),
        phosphor=(255, 176, 0),
        accent=(255, 224, 150),
    ),
}
COLOUR_NAMES = tuple(f.name for f in fields(Theme))


def colour(text: str) -> Colour:
    """'#008080' becomes (0, 128, 128). Raises ValueError for anything else."""
    text = text.strip()
    if len(text) != 7 or text[0] != "#":
        raise ValueError(text)
    return int(text[1:3], 16), int(text[3:5], 16), int(text[5:7], 16)


def contrast(a: Colour, b: Colour) -> float:
    """Contrast of two colours as in WCAG 2, from 1 to 21."""

    def luminance(c: Colour) -> float:
        linear = [v / 3294.6 if v <= 10.31 else ((v / 255 + 0.055) / 1.055) ** 2.4 for v in c]
        return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]

    hi, lo = sorted((luminance(a), luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)
