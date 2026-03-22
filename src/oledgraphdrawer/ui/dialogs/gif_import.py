"""Dialog for importing animated GIF files."""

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
    QMessageBox,
    QPushButton,
    QSlider,
    QVBoxLayout,
)


class GifImportDialog(QDialog):

    def __init__(self, max_width: int, max_height: int, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Importar GIF")
        self.setMinimumWidth(500)
        self.setModal(True)

        self._max_w = max_width
        self._max_h = max_height
        self._raw_frames: list[np.ndarray] = []
        self._result_frames: list[np.ndarray] = []

        layout = QVBoxLayout(self)

        btn_load = QPushButton("Seleccionar GIF...")
        btn_load.clicked.connect(self._load_gif)
        layout.addWidget(btn_load)

        self._info_label = QLabel("No se ha cargado ningún GIF")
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

        self._preview_label = QLabel()
        self._preview_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._preview_label.setMinimumHeight(100)
        self._preview_label.setStyleSheet(
            "background-color: #1e1e1e; border: 1px solid #505050;"
        )
        layout.addWidget(self._preview_label)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        self._ok_btn = buttons.button(QDialogButtonBox.StandardButton.Ok)
        self._ok_btn.setEnabled(False)
        layout.addWidget(buttons)

    def _load_gif(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Seleccionar GIF", "", "GIF animado (*.gif)"
        )
        if not path:
            return

        try:
            img = Image.open(path)
        except (IOError, OSError) as e:
            QMessageBox.critical(self, "Error al abrir", str(e))
            return

        if not hasattr(img, "n_frames") or img.n_frames < 1:
            QMessageBox.warning(self, "GIF inválido", "El archivo no contiene frames.")
            return

        self._raw_frames.clear()
        for i in range(img.n_frames):
            img.seek(i)
            frame = img.convert("L")
            fw, fh = frame.size
            if fw > self._max_w or fh > self._max_h:
                frame = frame.crop((0, 0, min(fw, self._max_w), min(fh, self._max_h)))
                fw, fh = frame.size
            if fw < self._max_w or fh < self._max_h:
                padded = Image.new("L", (self._max_w, self._max_h), 0)
                padded.paste(frame, (0, 0))
                frame = padded
            self._raw_frames.append(np.array(frame))

        self._info_label.setText(
            f"GIF cargado: {img.n_frames} frames, adaptados a "
            f"{self._max_w}×{self._max_h}"
        )
        self._ok_btn.setEnabled(True)
        self._update_preview()

    def _update_preview(self):
        if not self._raw_frames:
            return
        threshold = self._threshold_slider.value()
        self._threshold_value.setText(str(threshold))

        self._result_frames = []
        for raw in self._raw_frames:
            binary = (raw >= threshold).astype(np.uint8)
            self._result_frames.append(binary)

        first = self._result_frames[0]
        preview = (first * 255).astype(np.uint8)
        h, w = preview.shape
        qimg = QImage(preview.tobytes(), w, h, w, QImage.Format.Format_Grayscale8)
        pixmap = QPixmap.fromImage(qimg.copy())
        scale = min(400 / max(w, 1), 400 / max(h, 1), 4)
        scaled = pixmap.scaled(
            int(w * scale), int(h * scale),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.FastTransformation,
        )
        self._preview_label.setPixmap(scaled)

    def get_result(self) -> list[np.ndarray] | None:
        """Return list of binary bitmaps (uint8 HxW, 0/1), one per frame."""
        if not self._result_frames:
            return None
        return self._result_frames
