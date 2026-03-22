"""Image document model — serialization for .OGDImage format."""

from __future__ import annotations

import json
from pathlib import Path

from oledgraphdrawer.models.display_config import DisplayConfig
from oledgraphdrawer.models.layer import Layer


class ImageDocument:

    FORMAT = "OGDImage"
    VERSION = "1.0"

    def __init__(self, display_config: DisplayConfig, layers: list[Layer] | None = None):
        self.display_config = display_config
        self.layers = layers or [
            Layer(display_config.width, display_config.height, "Layer 1")
        ]
        self.file_path: str | None = None

    def to_dict(self) -> dict:
        return {
            "format": self.FORMAT,
            "version": self.VERSION,
            "display": self.display_config.to_dict(),
            "layers": [layer.to_dict() for layer in self.layers],
        }

    def save(self, path: str):
        data = self.to_dict()
        Path(path).write_text(json.dumps(data, indent=2), encoding="utf-8")
        self.file_path = path

    @classmethod
    def load(cls, path: str) -> ImageDocument:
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

        layers = []
        for layer_data in data.get("layers", []):
            layers.append(Layer.from_dict(layer_data, w, h))

        if not layers:
            layers = [Layer(w, h, "Layer 1")]

        doc = cls(config, layers)
        doc.file_path = path
        return doc

    @property
    def name(self) -> str:
        if self.file_path:
            return Path(self.file_path).stem
        return "Sin título"
