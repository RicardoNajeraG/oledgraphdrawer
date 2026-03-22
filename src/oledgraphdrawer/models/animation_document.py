"""Animation document model — serialization for .OGDAnimation format."""

from __future__ import annotations

import json
from pathlib import Path

from oledgraphdrawer.models.display_config import DisplayConfig
from oledgraphdrawer.models.frame import Frame
from oledgraphdrawer.models.layer import Layer


class AnimationDocument:

    FORMAT = "OGDAnimation"
    VERSION = "1.0"

    def __init__(
        self,
        display_config: DisplayConfig,
        frames: list[Frame] | None = None,
        fps: int = 10,
    ):
        self.display_config = display_config
        self.frames = frames or [
            Frame(display_config.width, display_config.height, "Frame 1")
        ]
        self.fps = fps
        self.file_path: str | None = None

    def to_dict(self) -> dict:
        return {
            "format": self.FORMAT,
            "version": self.VERSION,
            "display": self.display_config.to_dict(),
            "fps": self.fps,
            "frames": [frame.to_dict() for frame in self.frames],
        }

    def save(self, path: str):
        data = self.to_dict()
        Path(path).write_text(json.dumps(data, indent=2), encoding="utf-8")
        self.file_path = path

    @classmethod
    def load(cls, path: str) -> AnimationDocument:
        try:
            text = Path(path).read_text(encoding="utf-8")
        except IOError as e:
            raise IOError(f"No se pudo leer el archivo: {e}") from e

        try:
            data = json.loads(text)
        except json.JSONDecodeError as e:
            raise ValueError(f"Archivo JSON inválido: {e}") from e

        if data.get("format") != cls.FORMAT:
            raise ValueError(
                f"Formato inválido: se esperaba {cls.FORMAT}, "
                f"se encontró '{data.get('format', '???')}'"
            )

        try:
            display_data = data["display"]
        except KeyError:
            raise ValueError("Falta la sección 'display' en el archivo")

        config = DisplayConfig.from_dict(display_data)
        w, h = config.width, config.height
        fps = data.get("fps", 10)

        frames = []
        for frame_data in data.get("frames", []):
            frames.append(Frame.from_dict(frame_data, w, h))

        if not frames:
            frames = [Frame(w, h, "Frame 1")]

        doc = cls(config, frames, fps)
        doc.file_path = path
        return doc

    @property
    def name(self) -> str:
        if self.file_path:
            return Path(self.file_path).stem
        return "Sin título"
