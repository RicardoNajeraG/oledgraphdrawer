"""Code preview dialog for generated C/C++ headers."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QHBoxLayout,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
)


class CodePreviewDialog(QDialog):

    def __init__(self, code: str, default_filename: str = "output.h", parent=None):
        super().__init__(parent)
        self.setWindowTitle("Vista previa — Código C/C++")
        self.setMinimumSize(700, 500)
        self.resize(800, 600)
        self.setModal(True)

        self._code = code
        self._default_filename = default_filename

        layout = QVBoxLayout(self)

        self._editor = QPlainTextEdit()
        self._editor.setReadOnly(True)
        self._editor.setPlainText(code)
        self._editor.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        font = QFont("Monospace", 10)
        font.setStyleHint(QFont.StyleHint.Monospace)
        self._editor.setFont(font)
        layout.addWidget(self._editor)

        btn_row = QHBoxLayout()

        btn_copy = QPushButton("Copiar al portapapeles")
        btn_copy.clicked.connect(self._copy_to_clipboard)
        btn_row.addWidget(btn_copy)

        btn_save = QPushButton("Guardar .h...")
        btn_save.clicked.connect(self._save_file)
        btn_row.addWidget(btn_save)

        btn_row.addStretch()

        btn_close = QPushButton("Cerrar")
        btn_close.clicked.connect(self.close)
        btn_row.addWidget(btn_close)

        layout.addLayout(btn_row)

    def _copy_to_clipboard(self):
        clipboard = QApplication.clipboard()
        if clipboard:
            clipboard.setText(self._code)

    def _save_file(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "Guardar header", self._default_filename, "C Header (*.h)"
        )
        if path:
            if not path.endswith(".h"):
                path += ".h"
            try:
                with open(path, "w", encoding="utf-8") as f:
                    f.write(self._code)
            except OSError as e:
                from PySide6.QtWidgets import QMessageBox
                QMessageBox.critical(self, "Error al guardar", str(e))
