"""Display configuration model."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class ZoneConfig:
    color: str
    start_row: int
    end_row: int

    @property
    def height(self) -> int:
        return self.end_row - self.start_row + 1

    def contains_row(self, row: int) -> bool:
        return self.start_row <= row <= self.end_row

    def to_dict(self) -> dict:
        return {"color": self.color, "rows": [self.start_row, self.end_row]}

    @classmethod
    def from_dict(cls, data: dict) -> ZoneConfig:
        return cls(
            color=data["color"],
            start_row=data["rows"][0],
            end_row=data["rows"][1],
        )


@dataclass
class DisplayConfig:
    width: int = 128
    height: int = 64
    display_type: str = "mono"
    zoom: int = 6
    zone1: ZoneConfig | None = None
    zone2: ZoneConfig | None = None

    @property
    def is_bicolor(self) -> bool:
        return self.display_type == "bicolor"

    def color_for_row(self, row: int) -> str:
        """Return the display color for a pixel row."""
        if not self.is_bicolor:
            return "#FFFFFF"
        if self.zone1 and self.zone1.contains_row(row):
            return self.zone1.color
        if self.zone2 and self.zone2.contains_row(row):
            return self.zone2.color
        return "#FFFFFF"

    def to_dict(self) -> dict:
        d: dict = {
            "width": self.width,
            "height": self.height,
            "type": self.display_type,
            "zoom": self.zoom,
        }
        if self.is_bicolor and self.zone1 and self.zone2:
            d["zone1"] = self.zone1.to_dict()
            d["zone2"] = self.zone2.to_dict()
        return d

    @classmethod
    def from_dict(cls, data: dict) -> DisplayConfig:
        cfg = cls(
            width=data["width"],
            height=data["height"],
            display_type=data.get("type", "mono"),
            zoom=data.get("zoom", 6),
        )
        if cfg.is_bicolor:
            if "zone1" in data:
                cfg.zone1 = ZoneConfig.from_dict(data["zone1"])
            if "zone2" in data:
                cfg.zone2 = ZoneConfig.from_dict(data["zone2"])
        return cfg

    @classmethod
    def from_dialog_dict(cls, data: dict) -> DisplayConfig:
        cfg = cls(
            width=data["width"],
            height=data["height"],
            display_type=data["type"],
            zoom=data.get("zoom", 6),
        )
        if cfg.is_bicolor:
            if "zone1" in data:
                z1 = data["zone1"]
                cfg.zone1 = ZoneConfig(
                    color=z1["color"], start_row=z1["rows"][0], end_row=z1["rows"][1]
                )
            if "zone2" in data:
                z2 = data["zone2"]
                cfg.zone2 = ZoneConfig(
                    color=z2["color"], start_row=z2["rows"][0], end_row=z2["rows"][1]
                )
        return cfg
