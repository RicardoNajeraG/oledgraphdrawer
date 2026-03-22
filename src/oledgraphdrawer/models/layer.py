"""Layer model with numpy bitmap."""

from __future__ import annotations

import base64
import uuid

import numpy as np


class Layer:

    def __init__(
        self,
        width: int,
        height: int,
        name: str = "Layer 1",
        layer_id: str | None = None,
    ):
        self.id = layer_id or f"layer_{uuid.uuid4().hex[:8]}"
        self.name = name
        self.visible = True
        self.locked = False
        self.bitmap = np.zeros((height, width), dtype=np.uint8)

    @property
    def width(self) -> int:
        return self.bitmap.shape[1]

    @property
    def height(self) -> int:
        return self.bitmap.shape[0]

    def set_pixel(self, x: int, y: int, value: int = 1) -> bool:
        """Set a pixel. Returns True if changed."""
        if 0 <= x < self.width and 0 <= y < self.height and not self.locked:
            old = self.bitmap[y, x]
            self.bitmap[y, x] = value
            return old != value
        return False

    def get_pixel(self, x: int, y: int) -> int:
        if 0 <= x < self.width and 0 <= y < self.height:
            return int(self.bitmap[y, x])
        return 0

    def clear(self):
        self.bitmap.fill(0)

    def clone(self) -> Layer:
        layer = Layer(self.width, self.height, self.name + " (copia)")
        layer.bitmap = self.bitmap.copy()
        layer.visible = self.visible
        layer.locked = self.locked
        return layer

    def to_dict(self) -> dict:
        raw = self.bitmap.tobytes()
        b64 = base64.b64encode(raw).decode("ascii")
        return {
            "id": self.id,
            "name": self.name,
            "visible": self.visible,
            "locked": self.locked,
            "bitmap": b64,
        }

    @classmethod
    def from_dict(cls, data: dict, width: int, height: int) -> Layer:
        layer = cls(width, height, data.get("name", "Layer"), data.get("id"))
        layer.visible = data.get("visible", True)
        layer.locked = data.get("locked", False)
        if "bitmap" in data and data["bitmap"]:
            try:
                raw = base64.b64decode(data["bitmap"])
                layer.bitmap = np.frombuffer(raw, dtype=np.uint8).reshape(
                    (height, width)
                ).copy()
            except (ValueError, base64.binascii.Error):
                pass
        return layer
