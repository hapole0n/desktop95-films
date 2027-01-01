**English** | [Polski](README.pl.md)

<picture>
  <source srcset="docs/assets/banner.avif" type="image/avif">
  <img src="docs/assets/banner.webp" width="840" alt="A desktop from 1995. On the left a window types the scene file header.yaml, on the right you see what the file makes: a film of a flight along a river opens, then a plot of the water level, then a dialog">
</picture>

[![CI](https://github.com/hapole0n/desktop95-films/actions/workflows/ci.yml/badge.svg)](https://github.com/hapole0n/desktop95-films/actions/workflows/ci.yml)
[![Licence: MIT](https://img.shields.io/badge/licence-MIT-000080)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-008080)](pyproject.toml)

desktop95-films draws short films of a computer desktop from 1995 for the top of a README. You write one YAML file: which windows
there are and what is clicked. One command makes an AVIF, a WebP for old browsers and the code to paste. The film above has
159 frames of 1680 x 880 pixels and weighs **2.4 MB**. A film without photos is much smaller: 10 seconds in four colour schemes are
**87 kB**, without any loss. The first two films of this page are in the [release](https://github.com/hapole0n/desktop95-films/releases/tag/v0.1.0) as mp4.

## The file that made the film

This is all of it, and it is also what the left window types:

```yaml
desktop:
  size: [840, 440]
  clock: "09:41"
windows:
  scene:
    code: header.yaml
    title: header.yaml
    at: [82, 8]
    size: [340, 394]
    speed: 60
  river:
    film: media/river.mp4
    title: river.avi
    at: [430, 8]
    size: [402, 300]
  level:
    plot: media/level.csv
    title: water level
    at: [560, 236]
    size: [264, 166]
  done:
    dialog: Put it on top of your README?
    buttons: [OK]
already_open: [scene]
steps:
  - wait: 1
  - open: river
  - wait: 4
  - open: level
  - wait: 3
  - drag: {window: level, to: [440, 236]}
  - wait: 1
  - open: done
  - wait: 1
  - click: OK
  - wait: 1.5
```

## Your own in five minutes

```bash
pip install git+https://github.com/hapole0n/desktop95-films
desktop95 new header.yaml
desktop95 render header.yaml header.webp
```

`new` writes a short scene with a page and a terminal. Change the texts, run `render` again, commit `header.webp` and paste the line
that `render` prints at its end, `<img src="header.webp" width="840" alt="...">`.

When a window shows a film or a photo, let it write two files, an AVIF and a WebP for browsers that do not know AVIF. Then the code
to paste looks like this:

```html
<!-- desktop95 render header.yaml header.avif --webp header.webp --webp-fps 5 -->
<picture>
  <source srcset="header.avif" type="image/avif">
  <img src="header.webp" width="840" alt="Describe here what happens in the film">
</picture>
```

The three commands took 18 seconds in a new environment, on two cores that other jobs used as well. You need Python 3.11 or newer.
ffmpeg is taken from your computer, or from the package `imageio-ffmpeg`, which comes with the installation. While you try things,
`desktop95 still header.yaml look.png --at 4` is quicker: it draws a single moment.

## Mistakes in the file

`desktop95 check header.yaml` reports them together, each with its line and with what to write instead. What only follows from another
mistake is left out. A file that is not valid YAML stops at its first mistake.

```text
header.yaml, line 2: there is no scheme 'teel'
    Did you mean 'teal'?
header.yaml, line 6: there is no icon 'foldr'
    Did you mean 'folder'?
header.yaml, line 7: window 'about' ends at 1030, 230, the free desktop at 840, 392
    Make it smaller, move it with at: [510, 202], or give the desktop a larger size.
header.yaml, line 9: there is no window 'abuot'
    Did you mean 'about'?

4 mistakes, nothing was drawn.
```

It also warns when something is allowed but will look bad:

```text
note: film 'river' is seen for 1.9 s. 3 s or more are better: add a wait after it.
note: window 'about' needs 3.3 s and is seen for 1.5 s: add '- wait: typed'.
```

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

`scheme: teal`, `plum`, `dark` or `amber`. Single colours can be changed with `colours: {desk: "#204060"}`, all names are in
[`theme.py`](src/desktop95films/theme.py). A test checks that the letters of pages, buttons, shortcuts, terminals and of the active
title have a contrast of at least 4.5 to 1 in all four. The title of a window in the background is weaker, between 2.2 and 4.0.

![59 pixel icons with their names, each at 32 and at 16 pixels](docs/assets/icons.png)

There are 59 icons of 32 and 16 pixels, and `icon: mine.png` takes your own. `desktop95 icons sheet.png` draws this overview.

## Numbers

| Format | 4 s with a film (`header.yaml`) | Quality of the film | 10.5 s without photos (`release.yaml`) | Error of the windows, pixels off by more than 16 |
|---|---|---|---|---|
| AVIF | 0.72 MB | 35.9 dB | 59 kB | 0.70 and 1.6 % |
| AVIF 4:4:4 |  |  | 25 kB | 0.48 and 0.0 % |
| WebP | 2.32 MB | 36.1 dB |  |  |
| WebP without loss |  |  | 19 kB | 0.00 and 0.0 % |
| GIF, 256 colours | 8.03 MB | 39.0 dB | 141 kB | 0.00 and 0.0 % |

![Chart: AVIF reaches the same quality of the photo as WebP with a fraction of the size](docs/assets/sizes.png)

The error is the mean difference from what was drawn, on a scale of 255. What is left of it in AVIF sits at the edges between two colours:
colour is stored at half the resolution (4:2:0), and the decoder mixes neighbours there. 4:4:4 does not have this. The flat colours of
the desktop and of the windows are off by two steps at most, a test checks it for AVIF, WebP and GIF.

- With a film in a window take AVIF. A WebP of the same quality is 3.2 times as large.
- Without photos take WebP. The program then writes it without loss: 19 kB, the AVIF has 59 kB and the GIF 141 kB.
- A phone loads the same files as a computer, 2.4 MB for the film at the top of this page.
- Drawing one frame of `release.yaml` takes 15 ms on one core.

`python tools/measure.py` measures all of it again and writes [`results.json`](results.json). Pillow reads the files back, not ffmpeg.

## How it works

```mermaid
flowchart LR
  A[scene.yaml] -->|scene.py: checks every line| B[windows and steps]
  B -->|timeline.py| C[state of the desktop at any second]
  C -->|movie.py, widgets.py| D[canvas, 1 unit = 2 x 2 pixels]
  F[photos, films] -->|footage.py, double size| D
  D -->|encode.py| E[AVIF, WebP, GIF, MP4]
```

**Two sizes in one picture.** Windows, letters and icons are drawn at the size of the old desktop, and every pixel becomes four. Photos
and films keep the double size: on the small canvas their place has a key colour, whatever is drawn later covers it as usual, and at
the end the pixels that still have this colour get the sharp picture.

**The pointer goes where the button is drawn.** One function calculates the place of a button, the drawing and the timeline both use it.
The tests follow the pointer and check that it is inside the button in the moment of the click. When another window covers the button
at that moment, `check` says so and names the step that is missing.

**Colours.** Every pixel of the desktop is 2 x 2 pixels of the file, so AVIF may store colour at half the resolution (4:2:0) and the
flat colours stay right. The file says in its header which formula made its colours, a test reads these bytes.

## What went wrong and what I changed

![Letters with uneven gaps above even ones, and a chart in which the error of a sky in a WebP grows and falls back](docs/assets/mistakes.png)

| What went wrong | Why | Now |
|---|---|---|
| Blurred letters | a smooth filter is right for photos, but it gives pixel letters grey edges | every pixel is repeated, only photos and films are scaled. A test checks that four pixels are always equal |
| Uneven letters | the usual text engine of Pillow (raqm) rounds every distance by itself when nothing is smoothed. Twelve equal letters stood 2, 3, 2, 3, 2, 3 pixels apart | the basic engine, always 2 pixels. A test measures it |
| The sky of a WebP changed in jumps | the encoder leaves out parts that changed only a little. In a sky that gets lighter slowly the error grew to 8.37 and fell back at the next complete frame | every frame is complete, the error stays at 0.81. The price: four seconds of the first film need 2.3 instead of 1.4 MB |
| Colours that shifted in the first AVIF | the file did not say which formula made its colours. ffmpeg 9 writes "unknown" for two of three tags even when they are given as options | the tags are set in the filter chain, a test reads the bytes. The shift itself could not be repeated with ffmpeg 9, Pillow and Chrome guessed right |
| Films that were too short | in the first header every clip was seen for 2.25 s | `check` warns under three seconds and when a text is not finished |
| Headings with empty boxes | the pixel font of the headings has no ł, ż or Cyrillic letters | such a heading takes Liberation Sans, `check` names letters that no font has |
| A pressed button that no film showed | the frame before the click cleared the name of the button, only single pictures had it right | the name belongs to one showing of the window. A test draws the same frame alone and after others |
| Messages that help nobody | one space too many gave "expected <block end>, but found '<block mapping start>'" | `check` names the usual slips in plain words: depth, tab, quote, bracket, missing space |

## Limits

- On a phone the film is about 390 pixels wide, and the letters of a desktop of 840 are then 5 pixels high. For readers with phones
  take a smaller desktop, `size: [480, 320]` is still readable.
- The film has no sound. The text cursor blinks about once a second, nothing else flashes. The `alt` text should say what happens.
- `--chroma 444` keeps the colour of every pixel, but it needs the advanced profile of AVIF, and not every program has to know that
  one. The default is 4:2:0, the baseline profile.
- The files were played in Chrome 161 and read by Pillow. Firefox, Safari, Windows and macOS were not tried.
- Films are read into memory at the size of their window: a minute in a large window needs about 700 MB.
- The fonts have Latin, Greek and Cyrillic letters (the terminal only Latin ones), no Chinese, Japanese or Arabic ones. `check` says so
  before anything is drawn.

## Structure

```text
src/desktop95films/   theme, text, icons, canvas, widgets, contents,
                      scene, timeline, movie, footage, encode, cli
examples/             three scene files, film and photo (tools/make_media.py)
tests/                112 tests: messages for wrong files, single pixels,
                      golden pictures, pointer, formats read back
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
everybody. The river and the surveys in the examples are invented, the landscape is computed from noise.

The look is generic: grey windows and pixels, as many systems had them in the nineties. There is no logo, name, sound, icon or picture
of any company in it, and the project has nothing to do with any of them.

Code and icons: [MIT](LICENSE). Fonts: Liberation Sans, Liberation Mono, VT323 and Jersey 10, all under the SIL Open Font License,
its texts lie next to them in [`fonts/`](src/desktop95films/fonts). Films that you make with it are yours.

Oleh Kropyva, Lublin, mail@kropyva.com
