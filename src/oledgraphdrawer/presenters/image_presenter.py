"""Image presenter — coordinates tools, canvas and layer model."""

from __future__ import annotations

from PySide6.QtCore import QObject, Signal

from oledgraphdrawer.components.tool_manager import ToolManager
from oledgraphdrawer.components.tools import (
    PencilTool,
    EraserTool,
    LineTool,
    RectangleTool,
    EllipseTool,
    FillTool,
    TextTool,
)
from oledgraphdrawer.models.display_config import DisplayConfig
from oledgraphdrawer.models.layer import Layer
from oledgraphdrawer.utils.history import HistoryManager


class ImagePresenter(QObject):

    canvas_updated = Signal()
    layers_changed = Signal()
    layers_replaced = Signal()
    modification_changed = Signal(bool)
    stroke_completed = Signal()

    def __init__(
        self,
        display_config: DisplayConfig,
        layers: list[Layer],
        parent=None,
        use_history: bool = True,
    ):
        super().__init__(parent)
        self._config = display_config
        self._layers = layers
        self._active_layer_index = 0
        self._stroke_active = False
        self._use_history = use_history

        self._tool_manager = ToolManager(self)
        self._tool_manager.register(PencilTool())
        self._tool_manager.register(EraserTool())
        self._tool_manager.register(LineTool())
        self._tool_manager.register(RectangleTool())
        self._tool_manager.register(EllipseTool())
        self._tool_manager.register(FillTool())
        self._tool_manager.register(TextTool())
        self._tool_manager.set_active("pencil")

        if use_history:
            self._history = HistoryManager(self)
            self._history.init(
                display_config.width, display_config.height,
                self._layers, self._active_layer_index
            )
        else:
            self._history = None

    @property
    def tool_manager(self) -> ToolManager:
        return self._tool_manager

    @property
    def history(self) -> HistoryManager:
        return self._history

    @property
    def layers(self) -> list[Layer]:
        return self._layers

    @layers.setter
    def layers(self, value: list[Layer]):
        self._layers = value

    @property
    def display_config(self) -> DisplayConfig:
        return self._config

    @property
    def active_layer(self) -> Layer | None:
        if 0 <= self._active_layer_index < len(self._layers):
            return self._layers[self._active_layer_index]
        return None

    @property
    def active_layer_index(self) -> int:
        return self._active_layer_index

    @active_layer_index.setter
    def active_layer_index(self, idx: int):
        if 0 <= idx < len(self._layers):
            self._active_layer_index = idx

    def set_tool(self, name: str):
        self._tool_manager.set_active(name)

    # ── Drawing ───────────────────────────────────────────────────

    def on_pixel_pressed(self, x: int, y: int, button: int):
        tool = self._tool_manager.active
        layer = self.active_layer
        if not tool or not layer or layer.locked or not layer.visible:
            return
        self._stroke_active = True
        if button == 2:
            changes = [(x, y, 0)]
        else:
            changes = tool.on_press(x, y, layer.bitmap)
        self._apply_changes(layer, changes)

    def on_pixel_moved(self, x: int, y: int, button: int):
        tool = self._tool_manager.active
        layer = self.active_layer
        if not tool or not layer or layer.locked or not layer.visible:
            return
        if button == 2:
            changes = [(x, y, 0)]
        else:
            changes = tool.on_move(x, y, layer.bitmap)
        self._apply_changes(layer, changes)

    def on_pixel_released(self, x: int, y: int, button: int):
        tool = self._tool_manager.active
        layer = self.active_layer
        if not tool or not layer or layer.locked or not layer.visible:
            return
        if button == 2:
            self._commit_stroke()
            return
        changes = tool.on_release(x, y, layer.bitmap)
        self._apply_changes(layer, changes)
        self._commit_stroke()

    def _apply_changes(self, layer: Layer, changes: list[tuple[int, int, int]]):
        if not changes:
            return
        any_changed = False
        for x, y, val in changes:
            if layer.set_pixel(x, y, val):
                any_changed = True
        if any_changed:
            self.canvas_updated.emit()

    def _commit_stroke(self):
        if self._stroke_active:
            self._stroke_active = False
            self._push_history()

    def _push_history(self):
        if self._use_history:
            self._history.push(self._layers, self._active_layer_index)
            self.modification_changed.emit(self._history.is_modified)
        else:
            self.stroke_completed.emit()

    def import_pixels(self, changes: list[tuple[int, int, int]]):
        layer = self.active_layer
        if not layer or layer.locked or not layer.visible:
            return
        self._apply_changes(layer, changes)
        self._push_history()

    # ── Undo/Redo ─────────────────────────────────────────────────

    def undo(self):
        if not self._use_history:
            return
        result = self._history.undo()
        if result:
            self._layers, self._active_layer_index = result
            self.layers_replaced.emit()
            self.layers_changed.emit()
            self.canvas_updated.emit()
            self.modification_changed.emit(self._history.is_modified)

    def redo(self):
        if not self._use_history:
            return
        result = self._history.redo()
        if result:
            self._layers, self._active_layer_index = result
            self.layers_replaced.emit()
            self.layers_changed.emit()
            self.canvas_updated.emit()
            self.modification_changed.emit(self._history.is_modified)

    def mark_saved(self):
        if not self._use_history:
            return
        self._history.mark_saved()
        self.modification_changed.emit(False)

    # ── Layer management ──────────────────────────────────────────

    def add_layer(self, name: str | None = None) -> Layer:
        idx = len(self._layers) + 1
        layer = Layer(
            self._config.width, self._config.height, name or f"Layer {idx}"
        )
        self._layers.append(layer)
        self._active_layer_index = len(self._layers) - 1
        self._push_history()
        self.layers_changed.emit()
        self.canvas_updated.emit()
        return layer

    def remove_layer(self, index: int):
        if not (0 <= index < len(self._layers)):
            return
        if len(self._layers) <= 1:
            return
        self._layers.pop(index)
        if self._active_layer_index >= len(self._layers):
            self._active_layer_index = len(self._layers) - 1
        self._push_history()
        self.layers_changed.emit()
        self.canvas_updated.emit()

    def move_layer(self, from_idx: int, to_idx: int):
        if from_idx == to_idx:
            return
        if not (0 <= from_idx < len(self._layers)):
            return
        layer = self._layers.pop(from_idx)
        to_idx = max(0, min(to_idx, len(self._layers)))
        self._layers.insert(to_idx, layer)
        self._active_layer_index = to_idx
        self._push_history()
        self.layers_changed.emit()
        self.canvas_updated.emit()

    def rename_layer(self, index: int, name: str):
        if 0 <= index < len(self._layers) and name.strip():
            self._layers[index].name = name.strip()
            self._push_history()
            self.layers_changed.emit()

    def toggle_visibility(self, index: int):
        if 0 <= index < len(self._layers):
            self._layers[index].visible = not self._layers[index].visible
            self._push_history()
            self.layers_changed.emit()
            self.canvas_updated.emit()

    def toggle_lock(self, index: int):
        if 0 <= index < len(self._layers):
            self._layers[index].locked = not self._layers[index].locked
            self._push_history()
            self.layers_changed.emit()
