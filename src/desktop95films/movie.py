"""Draws the frames of a scene."""

from __future__ import annotations

from collections.abc import Iterator

import numpy as np

from . import widgets
from .canvas import SCALE, Box, Canvas
from .scene import Scene
from .timeline import Life, State, Timeline


class Movie:
    """All frames of a scene. They are drawn when they are asked for, in any order."""

    def __init__(self, scene: Scene) -> None:
        self.scene = scene
        self.timeline = Timeline(scene)
        self.fps = scene.fps
        self.count = max(1, round(self.timeline.duration * scene.fps))
        self.size = (SCALE * scene.size[0], SCALE * scene.size[1])

    def __len__(self) -> int:
        return self.count

    def __iter__(self) -> Iterator[np.ndarray]:
        return (self.frame(i) for i in range(self.count))

    @property
    def has_photos(self) -> bool:
        """True when a window shows a film or a picture, False when everything is drawn with a few flat colours."""
        return any(w.kind in {"film", "picture"} for w in self.scene.windows.values())

    @property
    def seconds(self) -> float:
        """Length of the film."""
        return self.count / self.fps

    def frame(self, i: int) -> np.ndarray:
        """Frame number i as an array (height, width, 3)."""
        return self.canvas(i / self.fps).export()

    def canvas(self, t: float) -> Canvas:
        """The desktop at the second t."""
        scene, state = self.scene, self.timeline.state(t + 1e-6)
        c = Canvas(*scene.size, scene.theme)
        for name, b in scene.shortcut_boxes().items():
            widgets.shortcut(c, b, scene.windows[name].icon, scene.windows[name].label, name == state.chosen)
        for life in state.windows:
            self._window(c, life, t, life is state.windows[-1])
        if state.flying:
            self._flight(c, *state.flying)
        self._taskbar(c, state)
        if state.menu:
            names = self.timeline.menu_names()
            rows = [widgets.menu_row(c.h, len(names), i) for i in range(len(names))]
            x, y = state.pointer
            chosen = next((i for i, r in enumerate(rows) if r.x <= x < r.right and r.y <= y < r.bottom), None)
            widgets.start_menu(c, [(scene.windows[n].icon, scene.windows[n].label) for n in names], chosen, scene.start)
        if self.timeline.moves:
            if state.clicking:
                widgets.click_mark(c, *state.pointer)
            widgets.pointer(c, *state.pointer)
        return c

    def _window(self, c: Canvas, life: Life, t: float, active: bool) -> None:
        window = self.scene.windows[life.name]
        pressed = t + 1e-6 >= life.pressed
        dialog = window.kind == "dialog"
        room = widgets.window(
            c,
            life.place(t),
            window.title,
            window.icon,
            active,
            window.menu,
            window.status,
            closing=pressed and not dialog,
            small=dialog,
        )
        if dialog:
            window.content.pressed = window.content.pressed if pressed else None
        window.content.draw(c, room, max(0.0, t - life.begin))

    def _flight(self, c: Canvas, life: Life, part: float) -> None:
        a, b = life.source, life.box
        assert a is not None
        x, y, w = (round(p + (q - p) * part) for p, q in ((a.x, b.x), (a.y, b.y), (a.w, b.w)))
        window = self.scene.windows[life.name]
        widgets.raised(c, Box(x, y, w, widgets.TITLE + 6))
        widgets.title_bar(c, Box(x + 3, y + 3, w - 6, widgets.TITLE), window.title if w > 120 else "", window.icon)

    def _taskbar(self, c: Canvas, state: State) -> None:
        windows = [self.scene.windows[x.name] for x in state.tasks]
        active = state.tasks.index(state.windows[-1]) if state.windows else None
        widgets.taskbar(
            c,
            [(w.icon, w.title) for w in windows],
            active,
            self.scene.clock,
            state.start_pressed,
            self.scene.start,
            self.scene.start_icon,
        )
