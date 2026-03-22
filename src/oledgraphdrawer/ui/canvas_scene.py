"""QGraphicsScene that renders the pixel grid, color zones, and layer compositing."""

from __future__ import annotations

from PySide6.QtCore import QRectF, Qt, Signal
from PySide6.QtGui import QBrush, QColor, QPen, QPainter
from PySide6.QtWidgets import QGraphicsScene, QGraphicsSceneMouseEvent

from oledgraphdrawer.models.display_config import DisplayConfig
from oledgraphdrawer.models.layer import Layer


class CanvasScene(QGraphicsScene):

    pixel_hovered = Signal(int, int)
    pixel_left = Signal()
    pixel_pressed = Signal(int, int, int)
    pixel_moved = Signal(int, int, int)
    pixel_released = Signal(int, int, int)

    def __init__(self, display_config: DisplayConfig, parent=None):
        super().__init__(parent)
        self._config = display_config
        self._layers: list[Layer] = []
        self._pixel_size = display_config.zoom

        scene_w = display_config.width * self._pixel_size
        scene_h = display_config.height * self._pixel_size
        self.setSceneRect(0, 0, scene_w, scene_h)

        self._bg_color = QColor(20, 20, 20)
        self._grid_pen = QPen(QColor(50, 50, 50), 0.5)
        self._grid_pen.setCosmetic(True)

    @property
    def display_config(self) -> DisplayConfig:
        return self._config

    @property
    def pixel_size(self) -> int:
        return self._pixel_size

    def set_layers(self, layers: list[Layer]):
        self._layers = layers
        self.invalidate(self.sceneRect(), QGraphicsScene.SceneLayer.BackgroundLayer)

    def refresh(self):
        self.invalidate(self.sceneRect(), QGraphicsScene.SceneLayer.BackgroundLayer)

    def _pixel_coords(self, scene_pos) -> tuple[int, int]:
        x = int(scene_pos.x() // self._pixel_size)
        y = int(scene_pos.y() // self._pixel_size)
        return x, y

    def _in_bounds(self, x: int, y: int) -> bool:
        return 0 <= x < self._config.width and 0 <= y < self._config.height

    def drawBackground(self, painter: QPainter, rect: QRectF):
        painter.fillRect(rect, QColor(80, 80, 80))

        ps = self._pixel_size
        cfg = self._config
        canvas_rect = QRectF(0, 0, cfg.width * ps, cfg.height * ps)
        painter.fillRect(canvas_rect, self._bg_color)

        for y in range(cfg.height):
            color_str = cfg.color_for_row(y)
            active_color = QColor(color_str)
            for x in range(cfg.width):
                rx = x * ps
                ry = y * ps
                pixel_on = False
                for layer in self._layers:
                    if layer.visible and layer.get_pixel(x, y):
                        pixel_on = True
                        break

                if pixel_on:
                    painter.fillRect(rx, ry, ps, ps, active_color)

        painter.setPen(self._grid_pen)
        w = cfg.width * ps
        h = cfg.height * ps
        for x in range(cfg.width + 1):
            px = x * ps
            painter.drawLine(px, 0, px, h)
        for y in range(cfg.height + 1):
            py = y * ps
            painter.drawLine(0, py, w, py)

        if cfg.is_bicolor and cfg.zone1 and cfg.zone2:
            sep_pen = QPen(QColor(255, 255, 255, 60), 1.5)
            sep_pen.setCosmetic(True)
            painter.setPen(sep_pen)
            boundary_y = (cfg.zone1.end_row + 1) * ps
            painter.drawLine(0, boundary_y, w, boundary_y)

    def mousePressEvent(self, event: QGraphicsSceneMouseEvent):
        x, y = self._pixel_coords(event.scenePos())
        if self._in_bounds(x, y):
            btn = 1 if event.button() == Qt.MouseButton.LeftButton else 2
            self.pixel_pressed.emit(x, y, btn)
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QGraphicsSceneMouseEvent):
        x, y = self._pixel_coords(event.scenePos())
        if self._in_bounds(x, y):
            self.pixel_hovered.emit(x, y)
            buttons = event.buttons()
            if buttons & Qt.MouseButton.LeftButton:
                self.pixel_moved.emit(x, y, 1)
            elif buttons & Qt.MouseButton.RightButton:
                self.pixel_moved.emit(x, y, 2)
        else:
            self.pixel_left.emit()
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QGraphicsSceneMouseEvent):
        x, y = self._pixel_coords(event.scenePos())
        x = max(0, min(x, self._config.width - 1))
        y = max(0, min(y, self._config.height - 1))
        btn = 1 if event.button() == Qt.MouseButton.LeftButton else 2
        self.pixel_released.emit(x, y, btn)
        super().mouseReleaseEvent(event)
