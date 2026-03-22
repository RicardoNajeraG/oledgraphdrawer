"""Undo/redo system using command pattern with snapshot-based approach."""

from __future__ import annotations

import copy
from dataclasses import dataclass

import numpy as np
from PySide6.QtCore import QObject, Signal

from oledgraphdrawer.models.layer import Layer

MAX_HISTORY = 50


@dataclass
class Snapshot:
    """Full snapshot of layers state for undo/redo."""
    layer_data: list[dict]
    active_index: int

    @staticmethod
    def capture(layers: list[Layer], active_index: int) -> Snapshot:
        data = []
        for layer in layers:
            data.append({
                "id": layer.id,
                "name": layer.name,
                "visible": layer.visible,
                "locked": layer.locked,
                "bitmap": layer.bitmap.copy(),
            })
        return Snapshot(layer_data=data, active_index=active_index)

    def restore(self, width: int, height: int) -> tuple[list[Layer], int]:
        layers = []
        for d in self.layer_data:
            layer = Layer(width, height, d["name"], d["id"])
            layer.visible = d["visible"]
            layer.locked = d["locked"]
            layer.bitmap = d["bitmap"].copy()
            layers.append(layer)
        return layers, self.active_index


class HistoryManager(QObject):

    can_undo_changed = Signal(bool)
    can_redo_changed = Signal(bool)
    state_restored = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._undo_stack: list[Snapshot] = []
        self._redo_stack: list[Snapshot] = []
        self._width = 0
        self._height = 0
        self._saved_index = 0

    def init(self, width: int, height: int, layers: list[Layer], active_index: int):
        self._width = width
        self._height = height
        self._undo_stack.clear()
        self._redo_stack.clear()
        self._undo_stack.append(Snapshot.capture(layers, active_index))
        self._emit_state()

    def push(self, layers: list[Layer], active_index: int):
        snapshot = Snapshot.capture(layers, active_index)
        self._undo_stack.append(snapshot)
        if len(self._undo_stack) > MAX_HISTORY + 1:
            self._undo_stack.pop(0)
            self._saved_index -= 1
            if self._saved_index < 0:
                self._saved_index = -1
        self._redo_stack.clear()
        self._emit_state()

    def undo(self) -> tuple[list[Layer], int] | None:
        if len(self._undo_stack) <= 1:
            return None
        current = self._undo_stack.pop()
        self._redo_stack.append(current)
        prev = self._undo_stack[-1]
        self._emit_state()
        return prev.restore(self._width, self._height)

    def redo(self) -> tuple[list[Layer], int] | None:
        if not self._redo_stack:
            return None
        snapshot = self._redo_stack.pop()
        self._undo_stack.append(snapshot)
        self._emit_state()
        return snapshot.restore(self._width, self._height)

    @property
    def can_undo(self) -> bool:
        return len(self._undo_stack) > 1

    @property
    def can_redo(self) -> bool:
        return len(self._redo_stack) > 0

    @property
    def is_at_saved_state(self) -> bool:
        return self._saved_index == len(self._undo_stack) - 1

    def mark_saved(self):
        self._saved_index = len(self._undo_stack) - 1

    @property
    def is_modified(self) -> bool:
        return self._saved_index != len(self._undo_stack) - 1

    def _emit_state(self):
        self.can_undo_changed.emit(self.can_undo)
        self.can_redo_changed.emit(self.can_redo)
