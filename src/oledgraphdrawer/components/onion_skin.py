"""Onion skinning overlay for animation canvas."""

from __future__ import annotations

import numpy as np
from PySide6.QtCore import QRectF
from PySide6.QtGui import QColor, QImage, QPainter, QPixmap
from PySide6.QtWidgets import QGraphicsItem, QGraphicsPixmapItem, QGraphicsScene

from oledgraphdrawer.models.frame import Frame


class OnionSkinItem(QGraphicsPixmapItem):
    """Semi-transparent overlay showing a neighboring frame's composite."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setZValue(0.5)
        self.setOpacity(0.3)

    def render_frame(
        self,
        frame: Frame,
        width: int,
        height: int,
        pixel_size: int,
        tint: QColor,
    ):
        composite = np.zeros((height, width), dtype=np.uint8)
        for layer in frame.layers:
            if layer.visible:
                composite = np.maximum(composite, layer.bitmap)

        img_w = width * pixel_size
        img_h = height * pixel_size
        img = QImage(img_w, img_h, QImage.Format.Format_ARGB32_Premultiplied)
        img.fill(QColor(0, 0, 0, 0))

        painter = QPainter(img)
        color = QColor(tint)
        for y in range(height):
            for x in range(width):
                if composite[y, x]:
                    painter.fillRect(
                        x * pixel_size, y * pixel_size,
                        pixel_size, pixel_size,
                        color,
                    )
        painter.end()

        self.setPixmap(QPixmap.fromImage(img))

    def clear_content(self):
        self.setPixmap(QPixmap())


class OnionSkinManager:
    """Manages onion skin overlay items on a QGraphicsScene."""

    def __init__(self, scene: QGraphicsScene, pixel_size: int):
        self._scene = scene
        self._pixel_size = pixel_size
        self._enabled = False
        self._opacity = 0.3
        self._prev_item = OnionSkinItem()
        self._next_item = OnionSkinItem()
        self._prev_tint = QColor(255, 80, 80, 180)
        self._next_tint = QColor(80, 255, 80, 180)

    @property
    def enabled(self) -> bool:
        return self._enabled

    @property
    def opacity(self) -> float:
        return self._opacity

    def set_enabled(self, on: bool):
        self._enabled = on
        if on:
            if self._prev_item.scene() is None:
                self._scene.addItem(self._prev_item)
            if self._next_item.scene() is None:
                self._scene.addItem(self._next_item)
        else:
            self._remove_items()

    def set_opacity(self, value: float):
        self._opacity = max(0.05, min(value, 1.0))
        self._prev_item.setOpacity(self._opacity)
        self._next_item.setOpacity(self._opacity)

    def update(
        self,
        frames: list[Frame],
        active_index: int,
        width: int,
        height: int,
    ):
        if not self._enabled:
            return

        if active_index > 0:
            self._prev_item.render_frame(
                frames[active_index - 1], width, height,
                self._pixel_size, self._prev_tint,
            )
            self._prev_item.setVisible(True)
        else:
            self._prev_item.clear_content()
            self._prev_item.setVisible(False)

        if active_index < len(frames) - 1:
            self._next_item.render_frame(
                frames[active_index + 1], width, height,
                self._pixel_size, self._next_tint,
            )
            self._next_item.setVisible(True)
        else:
            self._next_item.clear_content()
            self._next_item.setVisible(False)

    def cleanup(self):
        self._remove_items()

    def _remove_items(self):
        if self._prev_item.scene() is not None:
            self._scene.removeItem(self._prev_item)
        if self._next_item.scene() is not None:
            self._scene.removeItem(self._next_item)
        self._prev_item.clear_content()
        self._next_item.clear_content()
