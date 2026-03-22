"""Ellipse tool — hollow or filled ellipse from press to release."""

from __future__ import annotations

import math

import numpy as np

from oledgraphdrawer.components.tool_manager import BaseTool


class EllipseTool(BaseTool):
    name = "ellipse"
    shortcut = "O"

    def __init__(self):
        self._start: tuple[int, int] | None = None
        self.filled = False

    def on_press(self, x: int, y: int, bitmap: np.ndarray) -> list[tuple[int, int, int]]:
        self._start = (x, y)
        return []

    def on_move(self, x: int, y: int, bitmap: np.ndarray) -> list[tuple[int, int, int]]:
        return []

    def on_release(self, x: int, y: int, bitmap: np.ndarray) -> list[tuple[int, int, int]]:
        if self._start is None:
            return []
        x0, y0 = self._start
        x1, y1 = x, y
        self._start = None
        return _rasterize_ellipse(x0, y0, x1, y1, bitmap.shape, self.filled)

    def reset(self):
        self._start = None


def _rasterize_ellipse(
    x0: int, y0: int, x1: int, y1: int, shape: tuple, filled: bool
) -> list[tuple[int, int, int]]:
    h, w = shape
    cx = (x0 + x1) / 2.0
    cy = (y0 + y1) / 2.0
    rx = abs(x1 - x0) / 2.0
    ry = abs(y1 - y0) / 2.0

    if rx < 0.5 and ry < 0.5:
        ix, iy = int(round(cx)), int(round(cy))
        if 0 <= ix < w and 0 <= iy < h:
            return [(ix, iy, 1)]
        return []

    changes = []
    if filled:
        top = max(0, int(cy - ry))
        bottom = min(h - 1, int(cy + ry))
        for py in range(top, bottom + 1):
            if ry > 0:
                dy = (py - cy) / ry
                if abs(dy) > 1.0:
                    continue
                dx = rx * (1.0 - dy * dy) ** 0.5
            else:
                dx = 0
            left = max(0, int(round(cx - dx)))
            right = min(w - 1, int(round(cx + dx)))
            for px in range(left, right + 1):
                changes.append((px, py, 1))
    else:
        steps = max(int(4 * (rx + ry)), 36)
        prev = None
        for i in range(steps + 1):
            angle = 2 * math.pi * i / steps
            px = int(round(cx + rx * math.cos(angle)))
            py = int(round(cy + ry * math.sin(angle)))
            if (px, py) != prev and 0 <= px < w and 0 <= py < h:
                changes.append((px, py, 1))
                prev = (px, py)

    return changes
