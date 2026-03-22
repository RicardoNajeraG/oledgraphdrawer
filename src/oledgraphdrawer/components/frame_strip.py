"""Frame strip widget for animation editor."""

from __future__ import annotations

import numpy as np
from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QColor, QIcon, QImage, QPixmap
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from oledgraphdrawer.models.display_config import DisplayConfig
from oledgraphdrawer.models.frame import Frame

THUMB_MAX_H = 60


class FrameStrip(QWidget):

    frame_selected = Signal(int)
    frame_added = Signal()
    frame_duplicated = Signal(int)
    frame_removed = Signal(int)
    frame_moved = Signal(int, int)

    def __init__(self, display_config: DisplayConfig, parent: QWidget | None = None):
        super().__init__(parent)
        self._config = display_config
        self.setMaximumHeight(140)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 2, 4, 2)
        layout.setSpacing(4)

        header = QHBoxLayout()
        header.addWidget(QLabel("Frames"))
        header.addStretch()

        self._btn_add = QPushButton("+ Frame")
        self._btn_add.setFixedWidth(80)
        self._btn_add.clicked.connect(lambda: self.frame_added.emit())
        header.addWidget(self._btn_add)

        self._btn_dup = QPushButton("Duplicar")
        self._btn_dup.setFixedWidth(80)
        self._btn_dup.clicked.connect(self._on_duplicate)
        header.addWidget(self._btn_dup)

        self._btn_del = QPushButton("Eliminar")
        self._btn_del.setFixedWidth(80)
        self._btn_del.clicked.connect(self._on_remove)
        header.addWidget(self._btn_del)

        layout.addLayout(header)

        thumb_w = max(
            40, int(display_config.width * THUMB_MAX_H / max(display_config.height, 1))
        )
        self._icon_size = QSize(thumb_w, THUMB_MAX_H)

        self._list = QListWidget()
        self._list.setViewMode(QListWidget.ViewMode.IconMode)
        self._list.setFlow(QListWidget.Flow.LeftToRight)
        self._list.setWrapping(False)
        self._list.setResizeMode(QListWidget.ResizeMode.Adjust)
        self._list.setMovement(QListWidget.Movement.Free)
        self._list.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self._list.setDefaultDropAction(Qt.DropAction.MoveAction)
        self._list.setIconSize(self._icon_size)
        self._list.setGridSize(QSize(thumb_w + 16, THUMB_MAX_H + 24))
        self._list.setFixedHeight(THUMB_MAX_H + 32)
        self._list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOn)
        self._list.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._list.currentRowChanged.connect(self._on_row_changed)
        self._list.model().rowsMoved.connect(self._on_rows_moved)
        layout.addWidget(self._list)

    def update_frames(self, frames: list[Frame], active_index: int):
        self._list.blockSignals(True)
        self._list.clear()
        for i, frame in enumerate(frames):
            thumb = self._render_thumbnail(frame)
            item = QListWidgetItem(QIcon(thumb), frame.name)
            item.setData(Qt.ItemDataRole.UserRole, i)
            self._list.addItem(item)
        if 0 <= active_index < self._list.count():
            self._list.setCurrentRow(active_index)
        self._list.blockSignals(False)

    def update_thumbnail(self, index: int, frame: Frame):
        """Re-render only the thumbnail at the given index."""
        if 0 <= index < self._list.count():
            item = self._list.item(index)
            thumb = self._render_thumbnail(frame)
            item.setIcon(QIcon(thumb))

    def select_frame(self, index: int):
        if 0 <= index < self._list.count():
            self._list.blockSignals(True)
            self._list.setCurrentRow(index)
            self._list.blockSignals(False)

    def navigate_prev(self):
        row = self._list.currentRow()
        if row > 0:
            self._list.setCurrentRow(row - 1)

    def navigate_next(self):
        row = self._list.currentRow()
        if row < self._list.count() - 1:
            self._list.setCurrentRow(row + 1)

    def _render_thumbnail(self, frame: Frame) -> QPixmap:
        w = self._config.width
        h = self._config.height
        composite = np.zeros((h, w), dtype=np.uint8)
        for layer in frame.layers:
            if layer.visible:
                composite = np.maximum(composite, layer.bitmap)

        preview = (composite * 255).astype(np.uint8)
        qimg = QImage(preview.tobytes(), w, h, w, QImage.Format.Format_Grayscale8)
        pixmap = QPixmap.fromImage(qimg.copy())
        return pixmap.scaled(
            self._icon_size,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.FastTransformation,
        )

    def _on_row_changed(self, row: int):
        if row >= 0:
            self.frame_selected.emit(row)

    def _on_rows_moved(self, _parent, start, _end, _dest, row):
        from_idx = start
        to_idx = row if row < start else row - 1
        self.frame_moved.emit(from_idx, to_idx)

    def _on_duplicate(self):
        row = self._list.currentRow()
        if row >= 0:
            self.frame_duplicated.emit(row)

    def _on_remove(self):
        row = self._list.currentRow()
        if row >= 0:
            self.frame_removed.emit(row)
