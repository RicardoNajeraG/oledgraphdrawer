"""Rectangle tool — hollow or filled rectangle from press to release."""

from __future__ import annotations

import numpy as np

from oledgraphdrawer.components.tool_manager import BaseTool


class RectangleTool(BaseTool):
    name = "rectangle"
    shortcut = "R"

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

        left = min(x0, x1)
        right = max(x0, x1)
        top = min(y0, y1)
        bottom = max(y0, y1)

        h, w = bitmap.shape
        changes = []

        if self.filled:
            for py in range(max(0, top), min(h, bottom + 1)):
                for px in range(max(0, left), min(w, right + 1)):
                    changes.append((px, py, 1))
        else:
            for px in range(max(0, left), min(w, right + 1)):
                if 0 <= top < h:
                    changes.append((px, top, 1))
                if 0 <= bottom < h:
                    changes.append((px, bottom, 1))
            for py in range(max(0, top + 1), min(h, bottom)):
                if 0 <= left < w:
                    changes.append((left, py, 1))
                if 0 <= right < w:
                    changes.append((right, py, 1))

        return changes

    def reset(self):
        self._start = None
