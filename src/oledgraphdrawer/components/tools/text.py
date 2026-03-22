"""Text tool — renders text onto bitmap using u8g2-style fonts."""

from __future__ import annotations

import numpy as np

from oledgraphdrawer.components.tool_manager import BaseTool
from oledgraphdrawer.utils.u8g2_fonts import render_text_to_bitmap


class TextTool(BaseTool):
    name = "text"
    shortcut = "T"

    def __init__(self):
        self.text = ""
        self.font_name = "u8g2_font_6x10_tf"
        self._pending_placement = False

    def on_press(self, x: int, y: int, bitmap: np.ndarray) -> list[tuple[int, int, int]]:
        if not self.text:
            return []

        h, w = bitmap.shape
        text_bm = render_text_to_bitmap(self.text, self.font_name, w - x, h - y)
        th, tw = text_bm.shape

        changes = []
        for ty in range(th):
            for tx in range(tw):
                if text_bm[ty, tx]:
                    px, py = x + tx, y + ty
                    if 0 <= px < w and 0 <= py < h:
                        changes.append((px, py, 1))
        return changes

    def on_move(self, x: int, y: int, bitmap: np.ndarray) -> list[tuple[int, int, int]]:
        return []

    def on_release(self, x: int, y: int, bitmap: np.ndarray) -> list[tuple[int, int, int]]:
        return []

    def reset(self):
        pass
