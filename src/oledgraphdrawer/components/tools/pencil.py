"""Pencil tool — draw pixel by pixel."""

from __future__ import annotations

import numpy as np

from oledgraphdrawer.components.tool_manager import BaseTool


class PencilTool(BaseTool):
    name = "pencil"
    shortcut = "B"

    def __init__(self):
        self._last: tuple[int, int] | None = None

    def on_press(self, x: int, y: int, bitmap: np.ndarray) -> list[tuple[int, int, int]]:
        self._last = (x, y)
        h, w = bitmap.shape
        if 0 <= x < w and 0 <= y < h:
            return [(x, y, 1)]
        return []

    def on_move(self, x: int, y: int, bitmap: np.ndarray) -> list[tuple[int, int, int]]:
        if self._last is None:
            return self.on_press(x, y, bitmap)
        changes = _bresenham_line(self._last[0], self._last[1], x, y, bitmap.shape)
        self._last = (x, y)
        return [(px, py, 1) for px, py in changes]

    def on_release(self, x: int, y: int, bitmap: np.ndarray) -> list[tuple[int, int, int]]:
        self._last = None
        return []

    def reset(self):
        self._last = None


def _bresenham_line(x0, y0, x1, y1, shape) -> list[tuple[int, int]]:
    h, w = shape
    points = []
    dx = abs(x1 - x0)
    dy = abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx - dy

    while True:
        if 0 <= x0 < w and 0 <= y0 < h:
            points.append((x0, y0))
        if x0 == x1 and y0 == y1:
            break
        e2 = 2 * err
        if e2 > -dy:
            err -= dy
            x0 += sx
        if e2 < dx:
            err += dx
            y0 += sy
    return points
