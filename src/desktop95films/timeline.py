"""Turns the steps of a scene into times: when the pointer moves, when a window opens, moves and closes.

The timeline is built once. After that the state of the desktop at any second is a plain function of the time, so single
frames can be drawn in any order and the length of the film is known before the first frame.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from . import widgets
from .canvas import Box
from .contents import Dialog, Film
from .scene import Scene, Step

SPEED = 650.0  # pixels of the desktop per second
CLICK = 0.2  # seconds that a click is seen
FLIGHT = 0.3  # seconds of the title bar on its way from the shortcut to the window
END = 1.5  # seconds after the last step when the file does not end with wait
Point = tuple[int, int]


@dataclass
class Move:
    """The pointer on its way."""

    begin: float
    end: float
    a: Point
    b: Point

    def at(self, t: float) -> Point:
        """Slow at both ends, fast in the middle."""
        s = min(1.0, max(0.0, (t - self.begin) / ((self.end - self.begin) or 1)))
        s = s * s * (3 - 2 * s)
        return round(self.a[0] + (self.b[0] - self.a[0]) * s), round(self.a[1] + (self.b[1] - self.a[1]) * s)


@dataclass
class Life:
    """One window from its opening to its end."""

    name: str
    box: Box
    begin: float
    source: Box | None = None  # where its title bar comes from
    end: float = math.inf
    drags: list[Move] = field(default_factory=list)
    fronts: list[float] = field(default_factory=list)
    pressed: float = math.inf  # when its cross or its button is pressed
    button: str | None = None  # the button of a dialog that is pressed then

    def place(self, t: float) -> Box:
        """The box at the second t."""
        x, y = self.box.x, self.box.y
        for d in self.drags:
            if t >= d.begin:
                x, y = d.at(t)
        return Box(x, y, self.box.w, self.box.h)

    def front(self, t: float) -> float:
        """The last moment at which it came to the front."""
        return max((f for f in self.fronts if f <= t), default=self.begin)


@dataclass
class State:
    """The desktop at one moment."""

    pointer: Point
    clicking: bool
    windows: list[Life]  # from the back to the front
    tasks: list[Life]  # in the order of the task bar
    flying: tuple[Life, float] | None
    chosen: str | None  # the shortcut that is dark
    menu: bool
    start_pressed: bool


class Timeline:
    """All times of a scene."""

    def __init__(self, scene: Scene) -> None:
        self.scene = scene
        self.moves: list[Move] = []
        self.clicks: list[float] = []
        self.lives: list[Life] = []
        self.menus: list[tuple[float, float]] = []
        self.chosen: list[tuple[float, float, str]] = []
        self.covered: list[str] = []  # notes about clicks that land on another window
        self._at: Point = (scene.size[0] * 2 // 3, scene.size[1] * 2 // 3)
        self.t = 0.0
        for name in scene.already_open:
            self.lives.append(Life(name, scene.windows[name].box, 0.0))
        for step in scene.steps:
            getattr(self, f"_{step.kind}")(step)
        if scene.steps and scene.steps[-1].kind != "wait":
            self.t += END
        self.duration = self.t
        if self.moves:  # the film is a loop: the pointer begins where it stops
            first = self.moves[0]
            self.moves[0] = Move(first.begin, first.end, self.moves[-1].b, first.b)
        for life in self.lives:
            content = scene.windows[life.name].content
            if isinstance(content, Film):
                content.shown = max(1 / scene.fps, min(life.end, self.duration) - life.begin)
        self._longest_films()

    def _longest_films(self) -> None:
        """A film that is opened twice is loaded once, as long as its longer showing."""
        for window in self.scene.windows.values():
            if isinstance(window.content, Film):
                spans = [min(x.end, self.duration) - x.begin for x in self.lives if x.name == window.name]
                window.content.shown = max([1 / self.scene.fps, *spans])

    # helpers of the steps
    def _life(self, name: str) -> Life:
        return next(x for x in reversed(self.lives) if x.name == name and x.end == math.inf)

    def _go(self, to: Point) -> None:
        way = math.dist(self._at, to)
        if way > 1:
            end = self.t + min(0.95, max(0.35, way / SPEED))
            self.moves.append(Move(self.t, end, self._at, to))
            self._at, self.t = to, end

    def _open_windows(self) -> list[Life]:
        """The windows that are open now, from the back to the front."""
        return sorted((x for x in self.lives if x.end == math.inf), key=lambda x: x.front(self.t))

    def _look(self, target: Life | None, name: str) -> None:
        """Notes when another window lies where the pointer is going to click. Without a target it is a shortcut."""
        windows = self._open_windows()
        above = windows[windows.index(target) + 1 :] if target else windows
        x, y = self._at
        for other in reversed(above):
            b = other.place(self.t)
            if b.x <= x < b.right and b.y <= y < b.bottom:
                what, help_ = ("window", "add '- focus: {}' before") if target else ("shortcut", "use '- start: {}'")
                self.covered.append(
                    f"{what} '{name}' lies under '{other.name}' when it is clicked: {help_.format(name)}."
                )
                return

    def _press(self) -> None:
        self.clicks.append(self.t)
        self.t += CLICK

    def _appear(self, name: str, source: Box | None) -> None:
        self.t += FLIGHT if source else 0.15
        self.lives.append(Life(name, self.scene.windows[name].box, self.t, source))

    # one function for every kind of step
    def _wait(self, step: Step) -> None:
        if step.seconds is not None:
            self.t += step.seconds
            return
        life = self._open_windows()[-1]
        window = self.scene.windows[life.name]
        self.t = max(self.t, life.begin + window.content.seconds(window.room())) + 0.3

    def _open(self, step: Step) -> None:
        box = self.scene.shortcut_boxes().get(step.window)
        if box is None:
            self._appear(step.window, None)
            return
        self._go((box.x + box.w // 2 + 3, box.y + 16))
        self._look(None, step.window)
        self.chosen.append((self.t, self.t + CLICK + FLIGHT, step.window))
        self._press()
        self._appear(step.window, box)

    def _start(self, step: Step) -> None:
        h = self.scene.size[1]
        self._go(widgets.start_box(h).middle)
        self._press()
        opened = self.t - CLICK / 2
        names = self.menu_names()
        row = widgets.menu_row(h, len(names), names.index(step.window))
        self._go((row.x + 128, row.y + 14))
        self._press()
        self.menus.append((opened, self.t))
        self._appear(step.window, row)

    def _close(self, step: Step) -> None:
        life = self._life(step.window)
        self._go(widgets.close_box(life.place(self.t)).middle)
        self._look(life, step.window)
        life.pressed = self.t
        self._press()
        life.end = self.t

    def _click(self, step: Step) -> None:
        life = self._life(step.window)
        window = self.scene.windows[step.window]
        dialog = window.content
        assert isinstance(dialog, Dialog)
        b = dialog.button_boxes(window.room(life.place(self.t)))[dialog.buttons.index(step.button)]
        self._go((b.x + b.w * 3 // 4, b.y + b.h * 2 // 3))  # right of the middle, so that its name can still be read
        self._look(life, step.window)
        life.pressed, life.button = self.t, step.button
        self._press()
        life.end = self.t

    def _drag(self, step: Step) -> None:
        life = self._life(step.window)
        b = life.place(self.t)
        grip = (min(90, b.w // 3), 12)
        self._go((b.x + grip[0], b.y + grip[1]))
        self._look(life, step.window)
        life.fronts.append(self.t)
        self.clicks.append(self.t)
        self.t += 0.1
        end = self.t + min(1.2, max(0.5, math.dist((b.x, b.y), step.to) / SPEED * 1.6))
        life.drags.append(Move(self.t, end, (b.x, b.y), step.to))
        to = (step.to[0] + grip[0], step.to[1] + grip[1])
        self.moves.append(Move(self.t, end, self._at, to))
        self._at, self.t = to, end

    def _focus(self, step: Step) -> None:
        tasks = [x for x in self.lives if x.end == math.inf]
        boxes = widgets.task_boxes(*self.scene.size, len(tasks), self.scene.clock)
        life = self._life(step.window)
        self._go(boxes[tasks.index(life)].middle)
        life.fronts.append(self.t)
        self._press()

    # reading
    def menu_names(self) -> list[str]:
        """The windows in the start menu: all but the dialogs."""
        return [w.name for w in self.scene.windows.values() if w.kind != "dialog"]

    def state(self, t: float) -> State:
        """The desktop at the second t."""
        past = [m for m in self.moves if m.begin <= t]
        pointer = past[-1].at(t) if past else self.moves[0].a if self.moves else self._at
        alive = [x for x in self.lives if x.begin <= t < x.end]
        flying = next(
            ((x, 1 - (x.begin - t) / FLIGHT) for x in self.lives if x.source and x.begin - FLIGHT <= t < x.begin), None
        )
        menu = any(a <= t < b for a, b in self.menus)
        return State(
            pointer,
            any(c <= t < c + CLICK for c in self.clicks),
            sorted(alive, key=lambda x: x.front(t)),
            alive,
            flying,
            next((n for a, b, n in self.chosen if a <= t < b), None),
            menu,
            menu or any(a - CLICK / 2 <= t < b for a, b in self.menus),
        )

    def notes(self) -> list[str]:
        """Advice about things that are allowed but do not look good."""
        out = list(self.covered)
        for life in self.lives:
            window = self.scene.windows[life.name]
            seen = min(life.end, self.duration) - life.begin
            need = window.content.seconds(window.room())
            if isinstance(window.content, Film) and seen < 3:
                out.append(f"film '{life.name}' is seen for {seen:.1f} s. 3 s or more are better: add a wait after it.")
            elif need > seen + 0.05:
                out.append(
                    f"window '{life.name}' needs {need:.1f} s and is seen for {seen:.1f} s: add '- wait: typed'."
                )
        if self.duration > 60:
            out.append(f"the film lasts {self.duration:.0f} s. Few readers of a page wait that long.")
        return out
