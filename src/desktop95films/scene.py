"""Reads a scene file. Every mistake is reported with its line and with what to write instead, all of them at once."""

from __future__ import annotations

import csv
import difflib
import math
import re
from dataclasses import dataclass, field, replace
from pathlib import Path

import yaml
from PIL import Image, UnidentifiedImageError

from . import contents, footage, icons, text, theme, widgets
from .canvas import Box
from .errors import Mistake, SceneError

SHORTCUT_W, SHORTCUT_H = 74, 60
TOP = {"desktop", "windows", "steps", "already_open"}
DESKTOP = {"size", "scheme", "colours", "fps", "clock", "start", "start_icon"}
WINDOW = {"icon", "label", "title", "at", "size", "menu", "status", "shortcut"}
EXTRA = {
    "text": {"font", "speed"},
    "code": {"speed"},
    "terminal": {"speed"},
    "film": {"from", "focus", "zoom", "slow"},
    "picture": {"focus", "zoom"},
    "list": {"choose"},
    "plot": {"seconds"},
    "dialog": {"buttons"},
    "progress": {"seconds"},
}
FONTS = {
    "title": "bold",
    "label": "small",
    "status": "small",
    "menu": "ui",
    "dialog": "ui",
    "buttons": "ui",
    "progress": "ui",
    "list": "mono",
    "clock": "ui",
    "start": "bold",
}
STEPS = {
    "open": "open: about",
    "start": "start: about",
    "close": "close: about",
    "focus": "focus: about",
    "wait": "wait: 2",
    "drag": "drag: {window: about, to: [200, 40]}",
    "click": "click: OK",
}


@dataclass
class Window:
    """A window of the scene, not yet open."""

    name: str
    kind: str
    content: contents.Content
    icon: str
    label: str
    title: str
    box: Box
    menu: list[str] = field(default_factory=list)
    status: list[str] = field(default_factory=list)
    shortcut: bool = True

    def room(self, box: Box | None = None) -> Box:
        """The room for the content, the same that widgets.window returns."""
        b = box or self.box
        top = b.y + widgets.TITLE + 4 + (18 if self.menu else 0)
        return Box(b.x + 4, top, b.w - 8, b.bottom - (23 if self.status else 4) - top)


@dataclass
class Step:
    """One thing that happens."""

    kind: str
    line: int
    window: str = ""
    seconds: float | None = None
    to: tuple[int, int] = (0, 0)
    button: str = ""


@dataclass
class Scene:
    """Everything that stands in the file."""

    path: Path
    size: tuple[int, int] = (840, 420)
    theme: theme.Theme = field(default_factory=theme.Theme)
    fps: float = 10.0
    clock: str = "12:30"
    start: str = "Start"
    start_icon: str = "computer"
    windows: dict[str, Window] = field(default_factory=dict)
    steps: list[Step] = field(default_factory=list)
    already_open: list[str] = field(default_factory=list)

    def shortcut_boxes(self) -> dict[str, Box]:
        """Places of the shortcuts: down the first column, then down the next one."""
        rows = max(1, (self.size[1] - widgets.TASKBAR - 8) // SHORTCUT_H)
        names = [w.name for w in self.windows.values() if w.shortcut]
        return {
            n: Box(4 + i // rows * SHORTCUT_W, 10 + i % rows * SHORTCUT_H, SHORTCUT_W, SHORTCUT_H - 6)
            for i, n in enumerate(names)
        }


class _Reader:
    """Walks through the nodes of the YAML file and collects the mistakes."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self.mistakes: list[Mistake] = []
        self.names: tuple[str, ...] | None = None  # all windows of the file, None when that part cannot be read

    # small helpers
    def wrong(self, node: yaml.Node | int, problem: str, remedy: str) -> None:
        line = node if isinstance(node, int) else node.start_mark.line + 1
        self.mistakes.append(Mistake(line, problem, remedy))

    def mapping(self, node: yaml.Node, what: str, allowed: set[str] | None, example: str) -> dict[str, yaml.Node]:
        """The keys of a mapping. Unknown and repeated keys are mistakes."""
        if not isinstance(node, yaml.MappingNode):
            self.wrong(node, f"{what} has to be a list of 'name: value' lines", f"Write it like this: {example}")
            return {}
        out: dict[str, yaml.Node] = {}
        for key, value in node.value:
            name = key.value if isinstance(key, yaml.ScalarNode) else "?"
            if name in out:
                self.wrong(key, f"'{name}' stands twice in {what}", "Delete one of the two lines.")
            elif allowed is not None and name not in allowed:
                self.wrong(key, f"{what} has no setting '{name}'", self.nearest(name, allowed))
            else:
                out[name] = value
        return out

    @staticmethod
    def nearest(name: str, allowed: set[str] | tuple[str, ...]) -> str:
        close = difflib.get_close_matches(name, sorted(allowed), 1, 0.6)
        return f"Did you mean '{close[0]}'?" if close else f"Possible here: {', '.join(sorted(allowed))}."

    def text(self, node: yaml.Node, what: str) -> str:
        if isinstance(node, yaml.ScalarNode) and node.value.strip():
            if what in FONTS:
                self.letters(node, node.value, FONTS[what])
            return node.value
        self.wrong(
            node,
            f"{what} has to be a text",
            f'Write it behind the colon. With a colon or a # in it, it needs quotes: {what}: "12:30"',
        )
        return ""

    def number(self, node: yaml.Node, what: str, low: float, high: float, default: float) -> float:
        try:
            value = float(node.value) if isinstance(node, yaml.ScalarNode) else None
        except ValueError:
            value = None
        if value is None or not low <= value <= high:
            shown = f"'{node.value}'" if isinstance(node, yaml.ScalarNode) else "a list"
            self.wrong(node, f"{what} is {shown}", f"Write a number from {low:g} to {high:g}.")
            return default
        return value

    def pair(
        self, node: yaml.Node, what: str, low: float, high: float, default: tuple[float, float]
    ) -> tuple[float, float]:
        if not isinstance(node, yaml.SequenceNode) or len(node.value) != 2:
            self.wrong(
                node,
                f"{what} needs two numbers",
                f"Write them in square brackets: {what}: [{default[0]:g}, {default[1]:g}]",
            )
            return default
        a, b = (self.number(n, what, low, high, d) for n, d in zip(node.value, default, strict=True))
        return a, b

    def texts(self, node: yaml.Node, what: str) -> list[str]:
        if isinstance(node, yaml.SequenceNode):
            return [self.text(n, what) for n in node.value]
        return [self.text(node, what)]

    def file(self, node: yaml.Node, what: str) -> Path:
        path = self.path.parent / self.text(node, what)
        if not path.is_file():
            self.wrong(
                node,
                f"there is no file '{node.value}'",
                f"The path starts in the folder of the scene file, here: {self.path.parent.name or '.'}/",
            )
        return path

    def picture(self, node: yaml.Node, path: Path) -> bool:
        """True when the file is a picture."""
        try:
            Image.open(path).close()
        except UnidentifiedImageError:
            self.wrong(
                node,
                f"'{node.value}' is not a picture that can be read",
                "Use PNG, JPEG or WebP. For a film write film: instead of picture:",
            )
            return False
        return True

    def find(self, node: yaml.Node, name: str, scene: Scene) -> bool:
        """True when the window can be used. One with mistakes of its own is not reported a second time."""
        if name and self.names is not None and name not in self.names:
            self.wrong(node, f"there is no window '{name}'", self.nearest(name, self.names))
        return name in scene.windows

    def icon(self, node: yaml.Node) -> str:
        name = self.text(node, "icon")
        if name in icons.NAMES or not name:
            return name
        own = self.path.parent / name
        if own.suffix.lower() != ".png":
            self.wrong(
                node,
                f"there is no icon '{name}'",
                self.nearest(name, icons.NAMES)
                if difflib.get_close_matches(name, icons.NAMES, 1, 0.6)
                else "The command 'desktop95 icons' draws all of them. For your own icon write the name of a PNG file.",
            )
        elif self.file(node, "icon").is_file() and self.picture(node, own):
            return str(own)
        return "window"

    # parts of the file
    def desktop(self, node: yaml.Node, scene: Scene) -> None:
        d = self.mapping(node, "desktop", DESKTOP, "size: [840, 420]")
        if "size" in d:
            w, h = self.pair(d["size"], "size", 200, 1600, scene.size)
            scene.size = int(w), int(h)
        if "scheme" in d:
            name = self.text(d["scheme"], "scheme")
            if name in theme.SCHEMES:
                scene.theme = theme.SCHEMES[name]
            elif name:
                self.wrong(d["scheme"], f"there is no scheme '{name}'", self.nearest(name, tuple(theme.SCHEMES)))
        if "colours" in d:
            for name, value in self.mapping(
                d["colours"], "colours", set(theme.COLOUR_NAMES), 'desk: "#008080"'
            ).items():
                try:
                    scene.theme = replace(scene.theme, **{name: theme.colour(value.value)})
                except (ValueError, AttributeError):
                    self.wrong(
                        value,
                        f"colour '{name}' cannot be read",
                        'Write six digits in quotes, without the quotes # starts a comment: "#008080"',
                    )
        if "fps" in d:
            scene.fps = self.number(d["fps"], "fps", 1, 30, 10)
        for key in ("clock", "start"):
            if key in d:
                setattr(scene, key, self.text(d[key], key))
        if "start_icon" in d:
            scene.start_icon = self.icon(d["start_icon"])

    def window(self, name: str, node: yaml.Node) -> tuple[Window, dict[str, yaml.Node]] | None:
        """One window with all its settings, None when it has no content that can be shown."""
        what = f"window '{name}'"
        whole = isinstance(node, yaml.MappingNode)
        keys = [k.value for k, _ in node.value if isinstance(k, yaml.ScalarNode)] if whole else []
        kinds = [k for k in contents.KINDS if k in keys]
        allowed = WINDOW | set(kinds or contents.KINDS) | set().union(*(EXTRA[k] for k in kinds or EXTRA))
        unknown = [k for k in keys if k not in allowed]
        d = self.mapping(node, what, allowed, "text: Hello")
        kind = kinds[0] if len(kinds) == 1 else ""
        if len(kinds) > 1:
            self.wrong(
                node, f"{what} has {' and '.join(kinds)}", f"Give it exactly one of: {', '.join(contents.KINDS)}."
            )
        elif whole and not kinds and not any(difflib.get_close_matches(k, contents.KINDS, 1, 0.6) for k in unknown):
            self.wrong(node, f"{what} has no content", f"Give it exactly one of: {', '.join(contents.KINDS)}.")
        content = self.content(kind, d) if kind in d else None
        label = self.text(d["label"], "label") if "label" in d else name.replace("_", " ").capitalize()
        title = self.text(d["title"], "title") if "title" in d else label
        icon = self.icon(d["icon"]) if "icon" in d else content.icon if content else ""
        size = content.size if content else (300, 200)
        w, h = (int(v) for v in self.pair(d["size"], "size", 60, 1600, size)) if "size" in d else size
        x, y = (int(v) for v in self.pair(d["at"], "at", 0, 1600, (100, 14))) if "at" in d else (-1, -1)
        menu = self.texts(d["menu"], "menu") if "menu" in d else []
        status = self.texts(d["status"], "status") if "status" in d else []
        shown = kind != "dialog"
        if "shortcut" in d:
            answer = self.text(d["shortcut"], "shortcut").lower()
            if answer not in {"true", "false", "yes", "no"}:
                self.wrong(d["shortcut"], f"shortcut is '{answer}'", "Write true or false.")
            shown = answer in {"true", "yes"}
        if content is None:
            return None
        if isinstance(content, contents.Dialog):
            content.icon = icon
        return Window(name, kind, content, icon, label, title, Box(x, y, w, h), menu, status, shown), d

    def content(self, kind: str, d: dict[str, yaml.Node]) -> contents.Content | None:
        node = d[kind]
        speed = (
            {"speed": self.number(d["speed"], "speed", 1 if kind == "terminal" else 0, 500, 30)} if "speed" in d else {}
        )
        view = {k: self.pair(d[k], k, 0, 1, (0.5, 0.5)) for k in ("focus",) if k in d}
        view |= {k: self.number(d[k], k, 1, 20, 1) for k in ("zoom",) if k in d}
        seconds = {"duration": self.number(d["seconds"], "seconds", 0.1, 120, 3)} if "seconds" in d else {}
        if kind in {"text", "terminal"}:
            lines = (
                self.texts(node, kind)
                if isinstance(node, yaml.SequenceNode)
                else contents.as_lines(self.text(node, kind))
            )
            style = "terminal" if kind == "terminal" else "ui"
            if "font" in d:
                style = self.text(d["font"], "font")
                if style not in {"ui", "mono", "terminal"}:
                    self.wrong(
                        d["font"], f"there is no font '{style}'", self.nearest(style, ("ui", "mono", "terminal"))
                    )
                    style = "ui"
            headings = [x[2:] for x in lines if x.startswith("# ")] if kind == "text" else []
            self.letters(node, "".join(headings), "heading2")
            self.letters(node, "".join(x for x in lines if x[2:] not in headings), style)
            return contents.Terminal(lines, **speed) if kind == "terminal" else contents.Page(lines, style, **speed)
        if kind == "code":
            return self.code(node, **speed)
        if kind == "film":
            start = self.number(d["from"], "from", 0, 36000, 0) if "from" in d else 0.0
            slow = self.number(d["slow"], "slow", 0.1, 20, 1) if "slow" in d else 1.0
            path = self.file(node, kind)
            length = footage.length(path) if path.is_file() else math.inf
            if length is None:
                self.wrong(
                    node,
                    f"'{node.value}' is not a film that ffmpeg can read",
                    "Use MP4, WebM or GIF. For a photo write picture: instead of film:",
                )
            elif start >= length:
                self.wrong(d["from"], f"the film has only {length:.1f} s, from is {start:g}", "Write a smaller number.")
            return contents.Film(path, start, slow=slow, **view)
        if kind == "picture":
            path = self.file(node, kind)
            if path.is_file():
                self.picture(node, path)
            return contents.Picture(path, **view)
        if kind == "list":
            return self.listing(node, d.get("choose"))
        if kind == "plot":
            series = self.series(node)
            return contents.Plot(series, **seconds) if series else None
        if kind == "dialog":
            return contents.Dialog(
                self.text(node, kind), self.texts(d["buttons"], "buttons") if "buttons" in d else ["OK"]
            )
        return contents.Progress(self.text(node, kind), **seconds)

    def code(self, node: yaml.Node, **speed: float) -> contents.Content | None:
        """The lines of a text file, for example of the scene file itself."""
        path = self.file(node, "code")
        if not path.is_file():
            return None
        try:
            lines = path.read_text(encoding="utf-8").expandtabs(4).rstrip().split("\n")
        except UnicodeDecodeError:
            self.wrong(node, f"'{node.value}' is not a text file", "Give the name of a file with code, saved as UTF-8.")
            return None
        self.letters(node, "".join(lines), "mono")
        return contents.Page(lines, "mono", headings=False, **speed)

    def letters(self, node: yaml.Node, written: str, style: str) -> None:
        """Letters that the font does not have would become empty boxes."""
        missing = sorted({ch for ch in written if not text.has_glyph(ch, style)})
        if missing:
            self.wrong(
                node,
                f"the font has no letter {' '.join(missing[:8])}",
                "Use other letters, or in a text window the setting font: ui, which knows the most.",
            )

    def listing(self, node: yaml.Node, choose: yaml.Node | None) -> contents.Content | None:
        if not isinstance(node, yaml.SequenceNode) or not node.value:
            self.wrong(node, "list has no rows", "Write every row on its own line: - [name, what it is, 2026]")
            return None
        rows = [self.texts(row, "list") for row in node.value]
        chosen = []
        for n in [] if choose is None else choose.value if isinstance(choose, yaml.SequenceNode) else [choose]:
            chosen.append(int(self.number(n, "choose", 1, len(rows), 1)))
        return contents.Listing(rows, chosen)

    def series(self, node: yaml.Node) -> list[list[float]]:
        """Numbers in the file itself, or the columns of a CSV file."""
        if isinstance(node, yaml.ScalarNode):
            path = self.file(node, "plot")
            if not path.is_file():
                return []
            with path.open(encoding="utf-8", newline="") as f:
                table = [row for row in csv.reader(f) if row]
            columns: list[list[float]] = []
            for column in zip(*table, strict=False):
                try:
                    columns.append([float(v) for v in (column if _is_number(column[0]) else column[1:])])
                except ValueError:
                    self.wrong(
                        node,
                        f"'{node.value}' has a column that is not made of numbers",
                        "Keep only columns with numbers, separated by commas.",
                    )
                    return []
        else:
            rows = node.value if isinstance(node, yaml.SequenceNode) else []
            nested = bool(rows) and all(isinstance(r, yaml.SequenceNode) for r in rows)
            columns = (
                [[self.number(n, "plot", -1e12, 1e12, 0) for n in r.value] for r in rows]
                if nested
                else [[self.number(n, "plot", -1e12, 1e12, 0) for n in rows]]
            )
        if not columns or min(map(len, columns)) < 2:
            self.wrong(
                node,
                "plot needs at least two numbers",
                "Write them in brackets, [1, 4, 2], or give the name of a CSV file.",
            )
            return []
        return columns

    def place(self, scene: Scene, nodes: dict[str, dict[str, yaml.Node]]) -> None:
        """Windows without a place are laid one behind the other, all of them have to fit on the desktop."""
        w, h = scene.size[0], scene.size[1] - widgets.TASKBAR
        left = max((b.right for b in scene.shortcut_boxes().values()), default=0) + 12
        cascade = 0
        for window in scene.windows.values():
            b = window.box
            if b.x < 0:
                room_x, room_y = max(1, w - left - b.w - 8), max(1, h - b.h - 12)
                b = Box(left + cascade * 28 % room_x, 8 + cascade * 28 % room_y, b.w, b.h)
                if window.kind == "dialog":
                    b = Box((w - b.w) // 2, (h - b.h) // 2, b.w, b.h)
                else:
                    cascade += 1
                window.box = b
            d = nodes[window.name]
            if b.right > w or b.bottom > h:
                self.wrong(
                    d.get("size") or d.get("at") or d[window.kind],
                    f"window '{window.name}' ends at {b.right}, {b.bottom}, the free desktop at {w}, {h}",
                    f"Make it smaller, move it with at: [{max(0, w - b.w)}, {max(0, h - b.h)}],"
                    " or give the desktop a larger size.",
                )
            elif window.room().h < 30:
                self.wrong(
                    d.get("size") or d[window.kind],
                    f"window '{window.name}' has no room for its content",
                    "Give it a larger second number in size.",
                )
        if left - 12 > w:
            self.wrong(1, "the shortcuts need more than the whole desktop", "Hide some of them with shortcut: false.")

    def steps(self, node: yaml.Node, scene: Scene) -> None:
        if not isinstance(node, yaml.SequenceNode) or not node.value:
            self.wrong(node, "steps is empty", "Write one step on every line: - open: about")
            return
        opened = list(scene.already_open)
        lost = (
            False  # after a step that cannot be done nobody knows which windows are open: no mistakes that only follow
        )
        for item in node.value:
            line = item.start_mark.line + 1
            d = self.mapping(item, "a step", set(STEPS), "- open: about")
            if len(d) != 1:
                if len(d) > 1:
                    self.wrong(item, "one step does two things", "Give every one its own line with a dash.")
                lost = True
                continue
            kind, value = next(iter(d.items()))
            step = Step(kind, line)
            if kind == "wait":
                if not (isinstance(value, yaml.ScalarNode) and value.value == "typed"):
                    step.seconds = self.number(value, "wait", 0.1, 120, 1)
                elif not opened and not lost:
                    self.wrong(
                        value, "wait: typed, but no window is open", "Open a window first, or write seconds: wait: 2"
                    )
            elif kind == "click":
                step.button = self.text(value, "click")
                step.window = next(
                    (n for n in reversed(opened) if step.button in getattr(scene.windows[n].content, "buttons", [])), ""
                )
                if not step.window:
                    if not lost:
                        self.wrong(
                            value,
                            f"no open window has a button '{step.button}'",
                            "Open a dialog with this button in a step before.",
                        )
                    lost = True
                    continue
                opened.remove(step.window)
            else:
                named = value
                if kind == "drag":
                    parts = self.mapping(value, "drag", {"window", "to"}, STEPS["drag"])
                    if set(parts) != {"window", "to"}:
                        self.wrong(value, "drag needs a window and a place", f"Write: {STEPS['drag']}")
                        continue
                    named = parts["window"]
                step.window = self.text(named, kind)
                if not self.find(named, step.window, scene):
                    lost = True
                    continue
                is_open = step.window in opened
                if is_open == (kind in {"open", "start"}):
                    if lost:
                        pass
                    elif is_open:
                        self.wrong(
                            named,
                            f"window '{step.window}' is already open",
                            f"Close it before, or bring it to the front with focus: {step.window}",
                        )
                    else:
                        self.wrong(
                            named,
                            f"window '{step.window}' is not open here",
                            f"Put this line before it: - open: {step.window}",
                        )
                    continue
                if kind == "start":
                    rows = sum(w.kind != "dialog" for w in scene.windows.values())
                    if scene.windows[step.window].kind == "dialog":
                        self.wrong(named, "a dialog is not in the start menu", f"Write - open: {step.window}")
                        continue
                    if widgets.menu_box(scene.size[1], rows).y < 0:
                        self.wrong(
                            named, f"a start menu with {rows} rows is higher than the desktop", "Write open: instead."
                        )
                        continue
                if kind == "drag":
                    b = scene.windows[step.window].box
                    x, y = self.pair(parts["to"], "to", 0, 1600, (b.x, b.y))
                    step.to = int(x), int(y)
                    if x + b.w > scene.size[0] or y + b.h > scene.size[1] - widgets.TASKBAR:
                        self.wrong(
                            parts["to"],
                            f"window '{step.window}' would leave the desktop",
                            f"The largest place is [{scene.size[0] - b.w}, {scene.size[1] - widgets.TASKBAR - b.h}].",
                        )
                elif kind == "close":
                    opened.remove(step.window)
                elif kind != "focus":
                    opened.append(step.window)
            scene.steps.append(step)


def _is_number(value: str) -> bool:
    try:
        float(value)
    except ValueError:
        return False
    return True


SAME_LEVEL = "Give lines of the same level the same number of spaces, two more for every level."
QUOTES = 'Put the text in quotes: dialog: "Go on?"'
# What the parser of YAML says, what is usually wrong there, and what helps.
SYNTAX = (
    (
        "expected ',' or",
        "the brackets are not finished, or a text in them has a special sign",
        'Close them. A text with ? : , or # needs quotes: dialog: "Go on?"',
    ),
    ("found '<scalar>'", "there is something behind the closing quote", "Put the whole text in double quotes."),
    ("<block end>", "the line does not begin as deep as the others of its group", SAME_LEVEL),
    ("mapping values", "there is a second colon in this line", 'Put the text in quotes: title: "Notes: today"'),
    ("sequence entries", "a dash stands behind a colon", "Put the text in quotes, or begin a new line for a list."),
    ("cannot start any token", "the text begins with a special sign of YAML", QUOTES),
    ("alphabetic or numeric", "the text begins with a special sign of YAML", QUOTES),
    ("undefined alias", "the text begins with a special sign of YAML", QUOTES),
    ("a comment or a line break", "the text begins with a special sign of YAML", QUOTES),
)


def _depth(row: str) -> int:
    return len(row) - len(row.lstrip())


def _syntax(error: yaml.MarkedYAMLError, written: str) -> Mistake:
    """The parser of YAML says where it stopped. This says what is usually wrong there."""
    mark = error.problem_mark or error.context_mark
    line, said, rows = mark.line + 1 if mark else 1, error.problem or "", written.split("\n")
    row = rows[line - 1] if line <= len(rows) else ""
    before = next((n for n in range(line - 1, 0, -1) if rows[n - 1].strip()), 1)
    above = rows[before - 1].rstrip()
    if "\t" in row[: _depth(row)]:
        return Mistake(line, "the line begins with a tab", "YAML knows only spaces: use two spaces for every level.")
    if "expected ',' or" in said and error.context_mark:
        line = error.context_mark.line + 1  # where the bracket was opened
    if "end of stream" in said and error.context_mark:
        return Mistake(error.context_mark.line + 1, "a quote is opened here and not closed", "Write the closing quote.")
    if "mapping values" in said and re.match(r"\s*(- )?\w+:\S", above):
        return Mistake(before, "there is no space behind the colon", "Write 'name: value', with a space.")
    if "mapping values" in said and _depth(row) > _depth(above) and not above.endswith(":"):
        return Mistake(line, "the line begins deeper than the one above it, which has a value already", SAME_LEVEL)
    if "could not find expected ':'" in said:
        remedy = "Write 'name: value', with a space behind the colon. A text after | begins two spaces deeper."
        return Mistake(before, "there is a line without a colon", remedy)
    for part, problem, remedy in SYNTAX:
        if part in said:
            return Mistake(line, problem, remedy)
    return Mistake(line, said or "this is not YAML", "Look at the spaces at its beginning, at brackets and at quotes.")


def load(path: str | Path) -> Scene:
    """Reads and checks a scene file. Raises SceneError with all mistakes."""
    path = Path(path)
    try:
        written = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        raise SceneError(
            str(path), [Mistake(1, "there is no such file", "Make one with: desktop95 new " + str(path))]
        ) from None
    except (UnicodeDecodeError, IsADirectoryError):
        raise SceneError(
            str(path), [Mistake(1, "this is not a text file", "Give the name of a scene file, saved as UTF-8.")]
        ) from None
    try:
        root = yaml.compose(written, Loader=yaml.SafeLoader)
    except yaml.MarkedYAMLError as e:
        raise SceneError(str(path), [_syntax(e, written)]) from None
    except yaml.YAMLError:
        raise SceneError(
            str(path),
            [Mistake(1, "there is a sign in the file that YAML does not allow", "Save the file as plain UTF-8 text.")],
        ) from None
    reader, scene = _Reader(path), Scene(path)
    if root is None:
        raise SceneError(str(path), [Mistake(1, "the file is empty", "Start with: desktop95 new " + str(path))])
    top = reader.mapping(root, "the file", TOP, "windows:")
    for key, example in (("windows", "windows:"), ("steps", "steps:")):
        if isinstance(root, yaml.MappingNode) and key not in top:
            reader.wrong(
                root, f"the file has no '{key}'", f"Add a line '{example}', the command 'desktop95 new' shows how."
            )
    if "desktop" in top:
        reader.desktop(top["desktop"], scene)
    nodes: dict[str, dict[str, yaml.Node]] = {}
    windows = reader.mapping(top["windows"], "windows", None, "about: {text: Hello}") if "windows" in top else {}
    if windows:
        reader.names = tuple(windows)
    elif isinstance(top.get("windows"), yaml.MappingNode):
        reader.wrong(top["windows"], "windows is empty", "Write at least one: about: {text: Hello}")
    for name, node in windows.items():
        made = reader.window(name, node)
        if made:
            scene.windows[name], nodes[name] = made
    for window in scene.windows.values():
        if isinstance(window.content, contents.Film):
            window.content.fps = scene.fps
    reader.place(scene, nodes)
    if "already_open" in top:
        node = top["already_open"]
        names = zip(
            node.value if isinstance(node, yaml.SequenceNode) else [node],
            reader.texts(node, "already_open"),
            strict=True,
        )
        scene.already_open = [name for n, name in names if reader.find(n, name, scene)]
    if "steps" in top:
        reader.steps(top["steps"], scene)
    if reader.mistakes:
        raise SceneError(str(path), reader.mistakes)
    return scene
