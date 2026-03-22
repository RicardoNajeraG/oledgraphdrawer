"""Layer management panel (right dock)."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QInputDialog,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from oledgraphdrawer.models.layer import Layer


class LayerPanel(QWidget):

    layer_selected = Signal(int)
    layer_add_requested = Signal()
    layer_remove_requested = Signal(int)
    layer_rename_requested = Signal(int, str)
    layer_move_requested = Signal(int, int)
    layer_visibility_toggled = Signal(int)
    layer_lock_toggled = Signal(int)

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setMinimumWidth(180)
        self.setMaximumWidth(280)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)

        self._list = QListWidget()
        self._list.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self._list.setDefaultDropAction(Qt.DropAction.MoveAction)
        self._list.currentRowChanged.connect(self._on_row_changed)
        self._list.model().rowsMoved.connect(self._on_rows_moved)
        self._list.itemDoubleClicked.connect(self._on_double_click)
        layout.addWidget(self._list)

        btn_row = QHBoxLayout()

        self._btn_add = QPushButton("+")
        self._btn_add.setToolTip("Agregar capa")
        self._btn_add.setFixedWidth(32)
        self._btn_add.clicked.connect(self._on_add)
        btn_row.addWidget(self._btn_add)

        self._btn_remove = QPushButton("−")
        self._btn_remove.setToolTip("Eliminar capa")
        self._btn_remove.setFixedWidth(32)
        self._btn_remove.clicked.connect(self._on_remove)
        btn_row.addWidget(self._btn_remove)

        self._btn_visible = QPushButton("👁")
        self._btn_visible.setToolTip("Visibilidad")
        self._btn_visible.setFixedWidth(32)
        self._btn_visible.clicked.connect(self._on_toggle_visibility)
        btn_row.addWidget(self._btn_visible)

        self._btn_lock = QPushButton("🔒")
        self._btn_lock.setToolTip("Bloquear/desbloquear")
        self._btn_lock.setFixedWidth(32)
        self._btn_lock.clicked.connect(self._on_toggle_lock)
        btn_row.addWidget(self._btn_lock)

        btn_row.addStretch()
        layout.addLayout(btn_row)

    def update_layers(self, layers: list[Layer], active_index: int):
        self._list.blockSignals(True)
        self._list.clear()
        for i, layer in enumerate(layers):
            prefix = ""
            if not layer.visible:
                prefix += "[oculta] "
            if layer.locked:
                prefix += "[bloq] "
            item = QListWidgetItem(f"{prefix}{layer.name}")
            item.setData(Qt.ItemDataRole.UserRole, i)
            item.setData(Qt.ItemDataRole.UserRole + 1, layer.name)
            if not layer.visible:
                item.setForeground(Qt.GlobalColor.darkGray)
            if layer.locked:
                font = item.font()
                font.setItalic(True)
                item.setFont(font)
            self._list.addItem(item)
        if 0 <= active_index < self._list.count():
            self._list.setCurrentRow(active_index)
        self._list.blockSignals(False)

    def _on_row_changed(self, row: int):
        if row >= 0:
            self.layer_selected.emit(row)

    def _on_rows_moved(self, _parent, start, _end, _dest, row):
        from_idx = start
        to_idx = row if row < start else row - 1
        self.layer_move_requested.emit(from_idx, to_idx)

    def _on_add(self):
        self.layer_add_requested.emit()

    def _on_remove(self):
        row = self._list.currentRow()
        if row >= 0:
            self.layer_remove_requested.emit(row)

    def _on_toggle_visibility(self):
        row = self._list.currentRow()
        if row >= 0:
            self.layer_visibility_toggled.emit(row)

    def _on_toggle_lock(self):
        row = self._list.currentRow()
        if row >= 0:
            self.layer_lock_toggled.emit(row)

    def _on_double_click(self, item: QListWidgetItem):
        row = self._list.row(item)
        current_name = item.data(Qt.ItemDataRole.UserRole + 1) or item.text()

        new_name, ok = QInputDialog.getText(
            self, "Renombrar capa", "Nuevo nombre:", text=current_name
        )
        if ok and new_name.strip():
            self.layer_rename_requested.emit(row, new_name.strip())
