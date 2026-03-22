"""Line tool — Bresenham line from press to release."""

from __future__ import annotations

import numpy as np

from oledgraphdrawer.components.tool_manager import BaseTool
from oledgraphdrawer.components.tools.pencil import _bresenham_line


class LineTool(BaseTool):
    name = "line"
    shortcut = "L"

    def __init__(self):
        self._start: tuple[int, int] | None = None

    def on_press(self, x: int, y: int, bitmap: np.ndarray) -> list[tuple[int, int, int]]:
        self._start = (x, y)
        return []

    def on_move(self, x: int, y: int, bitmap: np.ndarray) -> list[tuple[int, int, int]]:
        return []

    def on_release(self, x: int, y: int, bitmap: np.ndarray) -> list[tuple[int, int, int]]:
        if self._start is None:
            return []
        points = _bresenham_line(self._start[0], self._start[1], x, y, bitmap.shape)
        self._start = None
        return [(px, py, 1) for px, py in points]

    def reset(self):
        self._start = None
