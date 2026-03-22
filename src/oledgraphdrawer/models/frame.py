"""Frame model for animation sequences."""

from __future__ import annotations

import uuid

from oledgraphdrawer.models.layer import Layer


class Frame:

    def __init__(
        self,
        width: int,
        height: int,
        name: str = "Frame 1",
        frame_id: str | None = None,
    ):
        self.id = frame_id or f"frame_{uuid.uuid4().hex[:8]}"
        self.name = name
        self.layers: list[Layer] = [Layer(width, height, "Layer 1")]

    def clone(self) -> Frame:
        f = Frame.__new__(Frame)
        f.id = f"frame_{uuid.uuid4().hex[:8]}"
        f.name = self.name + " (copia)"
        f.layers = [layer.clone() for layer in self.layers]
        return f

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "layers": [layer.to_dict() for layer in self.layers],
        }

    @classmethod
    def from_dict(cls, data: dict, width: int, height: int) -> Frame:
        f = cls.__new__(cls)
        f.id = data.get("id", f"frame_{uuid.uuid4().hex[:8]}")
        f.name = data.get("name", "Frame")
        f.layers = []
        for ld in data.get("layers", []):
            f.layers.append(Layer.from_dict(ld, width, height))
        if not f.layers:
            f.layers = [Layer(width, height, "Layer 1")]
        return f
