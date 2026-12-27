**English** | [Polski](README.pl.md)

<picture>
  <source srcset="docs/assets/banner.avif" type="image/avif">
  <img src="docs/assets/banner.webp" width="840" alt="A desktop from 1995. On the left a window types the scene file header.yaml, on the right this file comes true: a film of a flight along a river opens, then a plot of the water level, then a dialog">
</picture>

[![CI](https://github.com/hapole0n/desktop95-films/actions/workflows/ci.yml/badge.svg)](https://github.com/hapole0n/desktop95-films/actions/workflows/ci.yml)
[![Licence: MIT](https://img.shields.io/badge/licence-MIT-000080)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-008080)](pyproject.toml)

desktop95-films draws short films of a computer desktop from 1995 for the top of a README. You write one YAML file: which windows
there are and what is clicked. One command makes an AVIF, a WebP for old browsers and the code to paste. The film above has
@FRAMES@ frames of 1680 x 880 pixels and weighs **@AVIF_MB@ MB**. A film without photos is much smaller: 10 seconds in four colour schemes are
**62 kB**, without any loss.

## The file that made the film

This is all of it, and it is also what the left window types:

```yaml
@HEADER@```

## Your own in five minutes

```bash
pip install git+https://github.com/hapole0n/desktop95-films
desktop95 new header.yaml
desktop95 render header.yaml header.webp
```

`new` writes a short scene with a page and a terminal. Change the texts, run `render` again, commit `header.webp` and paste the line
that `render` prints at its end:

```html
<img src="header.webp" width="840" alt="Describe here what happens in the film">
```

When a window shows a film or a photo, let it write two files, an AVIF and a WebP for browsers that do not know AVIF:

```bash
desktop95 render header.yaml header.avif --webp header.webp --webp-fps 5
```

```html
<picture>
  <source srcset="header.avif" type="image/avif">
  <img src="header.webp" width="840" alt="Describe here what happens in the film">
</picture>
```

In a fresh folder, on two busy processor cores, the three commands took @WAY@ seconds. You need Python 3.11 or newer. ffmpeg is taken from your computer, or from the package `imageio-ffmpeg`, which comes with the
installation. `desktop95 still header.yaml look.png --at 4` draws a single moment, which is quicker while you try things.

## Mistakes in the file

`desktop95 check header.yaml` finds all of them at once and says what to write instead:

```text
@ERRORS@```

It also warns when something is allowed but will look bad:

```text
@NOTES@```

## What a scene can contain

<picture>
  <source srcset="docs/assets/kinds.avif" type="image/avif">
  <img src="docs/assets/kinds.webp" width="840" alt="Eight windows open one after another: a page, a terminal, a picture, a plot, a film, a list, a progress bar and a dialog. The title of each one is the setting that makes it">
</picture>

The title of every window in this film is the setting that makes it ([`examples/kinds.yaml`](examples/kinds.yaml)). A window has exactly one of these:

| Setting | What it shows | More settings |
|---|---|---|
| `text` | a page, typed letter by letter, `# ` begins a heading | `font` (ui, mono, terminal), `speed` in letters per second, 0 shows all at once |
| `code` | a text file, for example the scene file itself | `speed` |
| `terminal` | lines that begin with `$ ` are typed, the others are answers | `speed` |
| `film` | a film with a track and a clock, a short one starts again | `from` (second), `focus: [0.5, 0.5]`, `zoom`, `slow` |
| `picture` | PNG, JPEG or WebP | `focus`, `zoom` |
| `list` | rows with columns | `choose: [1, 3]` lights rows one after another |
| `plot` | numbers, `[1, 4, 2]` or a CSV file | `seconds` until the line is complete |
| `dialog` | a message | `buttons: [Yes, Later]` |
| `progress` | a text over a bar that fills up | `seconds` |

Every window can also have `title`, `icon`, `label` (name of the shortcut), `at: [x, y]`, `size: [w, h]`, `menu`, `status` and
`shortcut: false`. Without a place it gets one. Under `desktop` you can set `size`, `scheme`, `colours`, `fps`, `clock`, `start`
and `start_icon`. `already_open` lists windows that are there from the first frame.

| Step | What happens |
|---|---|
| `open: about` | the pointer goes to the shortcut and clicks, the title bar flies to its place. A window without a shortcut opens by itself |
| `start: about` | the same through the start menu |
| `wait: 2`, `wait: typed` | seconds, or until the text of the front window is complete |
| `click: OK` | a button of a dialog, the dialog closes |
| `drag: {window: about, to: [200, 40]}` | moves a window |
| `focus: about`, `close: about` | brings it to the front, closes it |

## The same scene file, four colour schemes

![One film four times, in the colour schemes teal, plum, dark and amber](docs/assets/schemes.webp)

`scheme: teal`, `plum`, `dark` or `amber`. Single colours can be changed with `colours: {desk: "#204060"}`. A test checks that letters
have a contrast of at least 4.5 to 1 in all four.

![59 pixel icons with their names, each at 32 and at 16 pixels](docs/assets/icons.png)

There are 59 icons of 32 and 16 pixels, and `icon: mine.png` takes your own. `desktop95 icons sheet.png` draws this overview.

## Numbers

@TABLE@

![Chart: AVIF reaches the same quality of the photo as WebP with a fraction of the size](docs/assets/sizes.png)

@NUMBERS_TEXT@

`python tools/measure.py` makes the numbers again and writes [`results.json`](results.json). The files are read back by Pillow, not by
the program that wrote them.

## How it works

```mermaid
flowchart LR
  A[scene.yaml] -->|scene.py: checks every line| B[windows and steps]
  B -->|timeline.py| C[state of the desktop at any second]
  C -->|movie.py, widgets.py| D[canvas, 1 unit = 2 x 2 pixels]
  F[photos, films] -->|footage.py, double size| D
  D -->|encode.py| E[AVIF, WebP, GIF, MP4]
```

**Two sizes in one picture.** Windows, letters and icons are drawn at the size of the old desktop, without smoothing, and every pixel
becomes four. A film drawn like that would be a mosaic, so photos and films are kept at the double size. On the small canvas their
place is filled with a key colour. Whatever is drawn later, a dialog or the pointer, covers it as usual. At the end only the pixels
that still have the key colour are replaced by the sharp picture.

**A click always hits.** The place of a button is calculated by one function, and the drawing and the timeline both use it. The tests
follow the pointer and check that it is inside the button in the moment of the click.

**Colours.** Every pixel of the desktop is 2 x 2 pixels of the file, so AVIF may store colour at half the resolution (4:2:0) and
the flat colours stay right: the scene is converted with the mean of exactly these four pixels. The file says in its header which
formula was used, a test reads these bytes.

## What went wrong and what I changed

![Letters with uneven gaps next to even ones, a sky with blocks next to a smooth one](docs/assets/mistakes.png)

| What went wrong | Why | Now |
|---|---|---|
@WRONG@

## Limits

- On a phone the film is about 390 pixels wide, and the letters of a desktop of 840 are then 5 pixels high. For readers with phones
  take a smaller desktop, `size: [480, 320]` is still readable.
- The film has no sound and cannot be stopped on GitHub. Nothing flashes, and the `alt` text should say what happens.
- 4:4:4 AVIF (`--chroma 444`) keeps the colour of every pixel, but it uses the advanced profile of the format. It was not tried in
  Safari, so 4:2:0 is the default.
- @TESTED@
- Films are read into memory at the size of their window: a minute in a large window needs about 700 MB.
- The six fonts know Latin, Greek and Cyrillic letters, no Chinese, Japanese or Arabic ones. `check` says so before you render.

Ideas for later: minimised windows, a second pointer, text that is marked and copied, a GitHub Action that draws the film again when
the scene file changes.

## Structure

```text
src/desktop95films/   theme, text, icons, canvas, widgets, contents, scene, timeline, movie, footage, encode, cli
examples/             three scene files, a film and a photo, both computed by tools/make_media.py
tests/                @TESTS@ tests: messages for wrong files, single pixels, golden pictures, pointer, every format played back
tools/                measurements, pictures of this page
```

In Python: `Movie(load("scene.yaml")).frame(0)` is a NumPy array, everything else can be built on it.

```bash
git clone https://github.com/hapole0n/desktop95-films && cd desktop95-films
pip install -e ".[dev]"
pytest && ruff check .
```

## About

The program began as the drawing kit for the films in my other repositories, in December 2026. This is a new, smaller version for
everybody. The person, the river and the surveys in the examples are invented, the landscape is computed from noise.

The look is generic: grey windows and pixels, as many systems had them in the nineties. There is no logo, name, sound, icon or picture
of any company in it, and the project has nothing to do with any of them.

Code and icons: [MIT](LICENSE). Fonts: Liberation Sans, Liberation Mono, VT323 and Jersey 10, all under the SIL Open Font License, the texts lie
next to them in [`fonts/`](src/desktop95films/fonts). Films that you make with it are yours.

Oleh Kropyva, Lublin, mail@kropyva.com
