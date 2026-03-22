"""Tool management and base tool interface."""

from __future__ import annotations

from abc import ABC, abstractmethod

import numpy as np
from PySide6.QtCore import QObject, Signal


class BaseTool(ABC):
    """Interface for all drawing tools."""

    name: str = ""
    shortcut: str = ""

    @abstractmethod
    def on_press(self, x: int, y: int, bitmap: np.ndarray) -> list[tuple[int, int, int]]:
        """Handle mouse press. Returns list of (x, y, value) pixel changes."""
        ...

    @abstractmethod
    def on_move(self, x: int, y: int, bitmap: np.ndarray) -> list[tuple[int, int, int]]:
        """Handle mouse drag. Returns list of (x, y, value) pixel changes."""
        ...

    @abstractmethod
    def on_release(self, x: int, y: int, bitmap: np.ndarray) -> list[tuple[int, int, int]]:
        """Handle mouse release. Returns list of (x, y, value) pixel changes."""
        ...

    def reset(self):
        """Reset internal state between strokes."""
        pass


class ToolManager(QObject):

    tool_changed = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._tools: dict[str, BaseTool] = {}
        self._active_tool: BaseTool | None = None

    def register(self, tool: BaseTool):
        self._tools[tool.name] = tool

    def set_active(self, name: str):
        if name in self._tools:
            if self._active_tool:
                self._active_tool.reset()
            self._active_tool = self._tools[name]
            self.tool_changed.emit(name)

    @property
    def active(self) -> BaseTool | None:
        return self._active_tool

    @property
    def tool_names(self) -> list[str]:
        return list(self._tools.keys())

    def get_tool(self, name: str) -> BaseTool | None:
        return self._tools.get(name)
