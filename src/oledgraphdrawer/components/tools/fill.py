"""Flood fill tool."""

from __future__ import annotations

from collections import deque

import numpy as np

from oledgraphdrawer.components.tool_manager import BaseTool


class FillTool(BaseTool):
    name = "fill"
    shortcut = "F"

    def on_press(self, x: int, y: int, bitmap: np.ndarray) -> list[tuple[int, int, int]]:
        h, w = bitmap.shape
        if not (0 <= x < w and 0 <= y < h):
            return []

        target = bitmap[y, x]
        replacement = 0 if target else 1

        changes = []
        visited = set()
        queue = deque()
        queue.append((x, y))
        visited.add((x, y))

        while queue:
            cx, cy = queue.popleft()
            if bitmap[cy, cx] != target:
                continue
            changes.append((cx, cy, replacement))
            for nx, ny in ((cx - 1, cy), (cx + 1, cy), (cx, cy - 1), (cx, cy + 1)):
                if 0 <= nx < w and 0 <= ny < h and (nx, ny) not in visited:
                    visited.add((nx, ny))
                    if bitmap[ny, nx] == target:
                        queue.append((nx, ny))

        return changes

    def on_move(self, x: int, y: int, bitmap: np.ndarray) -> list[tuple[int, int, int]]:
        return []

    def on_release(self, x: int, y: int, bitmap: np.ndarray) -> list[tuple[int, int, int]]:
        return []
