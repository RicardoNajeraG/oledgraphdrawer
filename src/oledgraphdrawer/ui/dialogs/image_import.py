"""Dialog for importing PNG/JPG images with threshold conversion."""

from __future__ import annotations

import numpy as np
from PIL import Image
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSlider,
    QSpinBox,
    QVBoxLayout,
)


class ImageImportDialog(QDialog):

    def __init__(self, max_width: int, max_height: int, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Importar imagen")
        self.setMinimumWidth(500)
        self.setModal(True)

        self._max_w = max_width
        self._max_h = max_height
        self._source_image: Image.Image | None = None
        self._result_bitmap: np.ndarray | None = None

        layout = QVBoxLayout(self)

        btn_load = QPushButton("Seleccionar imagen...")
        btn_load.clicked.connect(self._load_image)
        layout.addWidget(btn_load)

        self._info_label = QLabel("No se ha cargado ninguna imagen")
        layout.addWidget(self._info_label)

        thresh_row = QHBoxLayout()
        thresh_row.addWidget(QLabel("Threshold:"))
        self._threshold_slider = QSlider(Qt.Orientation.Horizontal)
        self._threshold_slider.setRange(1, 254)
        self._threshold_slider.setValue(128)
        self._threshold_slider.valueChanged.connect(self._update_preview)
        thresh_row.addWidget(self._threshold_slider)
        self._threshold_value = QLabel("128")
        self._threshold_value.setMinimumWidth(30)
        thresh_row.addWidget(self._threshold_value)
        layout.addLayout(thresh_row)

        pos_row = QHBoxLayout()
        pos_row.addWidget(QLabel("Posición X:"))
        self._pos_x = QSpinBox()
        self._pos_x.setRange(0, max_width - 1)
        self._pos_x.setValue(0)
        pos_row.addWidget(self._pos_x)
        pos_row.addWidget(QLabel("Y:"))
        self._pos_y = QSpinBox()
        self._pos_y.setRange(0, max_height - 1)
        self._pos_y.setValue(0)
        pos_row.addWidget(self._pos_y)
        layout.addLayout(pos_row)

        self._preview_label = QLabel()
        self._preview_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._preview_label.setMinimumHeight(100)
        self._preview_label.setStyleSheet("background-color: #1e1e1e; border: 1px solid #505050;")
        layout.addWidget(self._preview_label)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        self._ok_btn = buttons.button(QDialogButtonBox.StandardButton.Ok)
        self._ok_btn.setEnabled(False)
        layout.addWidget(buttons)

    def _load_image(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Seleccionar imagen", "", "Imágenes (*.png *.jpg *.jpeg *.bmp)"
        )
        if not path:
            return

        self._source_image = Image.open(path).convert("L")
        iw, ih = self._source_image.size

        if iw > self._max_w or ih > self._max_h:
            self._info_label.setText(
                f"Imagen {iw}×{ih} recortada a {self._max_w}×{self._max_h}"
            )
            self._source_image = self._source_image.crop(
                (0, 0, min(iw, self._max_w), min(ih, self._max_h))
            )
        else:
            self._info_label.setText(f"Imagen cargada: {iw}×{ih}")

        self._ok_btn.setEnabled(True)
        self._update_preview()

    def _update_preview(self):
        if self._source_image is None:
            return
        threshold = self._threshold_slider.value()
        self._threshold_value.setText(str(threshold))

        arr = np.array(self._source_image)
        binary = (arr >= threshold).astype(np.uint8)
        self._result_bitmap = binary

        preview = (binary * 255).astype(np.uint8)
        h, w = preview.shape
        qimg = QImage(preview.data, w, h, w, QImage.Format.Format_Grayscale8)
        pixmap = QPixmap.fromImage(qimg)
        scale = min(400 / max(w, 1), 400 / max(h, 1), 4)
        scaled = pixmap.scaled(
            int(w * scale), int(h * scale),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.FastTransformation,
        )
        self._preview_label.setPixmap(scaled)

    def get_result(self) -> tuple[np.ndarray, int, int] | None:
        if self._result_bitmap is None:
            return None
        return self._result_bitmap, self._pos_x.value(), self._pos_y.value()
