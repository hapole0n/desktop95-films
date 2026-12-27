"""Mistakes in a scene file: where, what and what to do about it."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Mistake:
    """One mistake. The line counts from 1, as in an editor."""

    line: int
    problem: str
    remedy: str


class SceneError(Exception):
    """All mistakes that were found in one file."""

    def __init__(self, file: str, mistakes: list[Mistake]) -> None:
        self.file = file
        self.mistakes = sorted(mistakes, key=lambda m: m.line)
        super().__init__("\n".join(f"{file}, line {m.line}: {m.problem}\n    {m.remedy}" for m in self.mistakes))
