"""Drawing tools toolbar (left side)."""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtGui import QAction, QActionGroup, QKeySequence
from PySide6.QtWidgets import QToolBar, QWidget

TOOL_DEFS = [
    ("pencil", "Lápiz", "B"),
    ("eraser", "Borrador", "E"),
    ("line", "Línea", "L"),
    ("rectangle", "Rectángulo", "R"),
    ("ellipse", "Elipse", "O"),
    ("fill", "Relleno", "F"),
    ("text", "Texto", "T"),
]


class DrawingToolbar(QToolBar):

    tool_selected = Signal(str)

    def __init__(self, parent: QWidget | None = None):
        super().__init__("Herramientas", parent)
        self.setMovable(False)

        self._action_group = QActionGroup(self)
        self._action_group.setExclusive(True)
        self._actions: dict[str, QAction] = {}

        for tool_id, label, shortcut in TOOL_DEFS:
            action = QAction(f"{label} ({shortcut})", self)
            action.setCheckable(True)
            action.setShortcut(QKeySequence(shortcut))
            action.setData(tool_id)
            action.triggered.connect(lambda checked, tid=tool_id: self.tool_selected.emit(tid))
            self._action_group.addAction(action)
            self.addAction(action)
            self._actions[tool_id] = action

        if self._actions:
            first = next(iter(self._actions.values()))
            first.setChecked(True)

    def select_tool(self, name: str):
        action = self._actions.get(name)
        if action:
            action.setChecked(True)
            self.tool_selected.emit(name)
