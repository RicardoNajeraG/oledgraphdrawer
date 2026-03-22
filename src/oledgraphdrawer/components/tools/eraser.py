"""Eraser tool — clear pixels."""

from __future__ import annotations

import numpy as np

from oledgraphdrawer.components.tool_manager import BaseTool
from oledgraphdrawer.components.tools.pencil import _bresenham_line


class EraserTool(BaseTool):
    name = "eraser"
    shortcut = "E"

    def __init__(self):
        self._last: tuple[int, int] | None = None

    def on_press(self, x: int, y: int, bitmap: np.ndarray) -> list[tuple[int, int, int]]:
        self._last = (x, y)
        h, w = bitmap.shape
        if 0 <= x < w and 0 <= y < h:
            return [(x, y, 0)]
        return []

    def on_move(self, x: int, y: int, bitmap: np.ndarray) -> list[tuple[int, int, int]]:
        if self._last is None:
            return self.on_press(x, y, bitmap)
        changes = _bresenham_line(self._last[0], self._last[1], x, y, bitmap.shape)
        self._last = (x, y)
        return [(px, py, 0) for px, py in changes]

    def on_release(self, x: int, y: int, bitmap: np.ndarray) -> list[tuple[int, int, int]]:
        self._last = None
        return []

    def reset(self):
        self._last = None
