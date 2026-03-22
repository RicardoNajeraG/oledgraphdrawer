"""Display configuration dialog."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QButtonGroup,
    QColorDialog,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QRadioButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)


RESOLUTION_PRESETS = {
    "128×64": (128, 64),
    "128×32": (128, 32),
    "64×48": (64, 48),
    "Personalizada": None,
}

DEFAULT_BICOLOR_ZONES = {
    "zone1": {"color": "#FFFF00", "start_row": 0, "end_row": 15},
    "zone2": {"color": "#0000FF", "start_row": 16, "end_row": 63},
}


class ColorButton(QPushButton):
    """Button that shows and lets the user pick a color."""

    def __init__(self, color: str = "#FFFFFF", parent: QWidget | None = None):
        super().__init__(parent)
        self._color = color
        self._update_style()
        self.setFixedSize(40, 24)
        self.clicked.connect(self._pick_color)

    @property
    def color(self) -> str:
        return self._color

    @color.setter
    def color(self, value: str):
        self._color = value
        self._update_style()

    def _update_style(self):
        self.setStyleSheet(
            f"background-color: {self._color}; border: 1px solid #808080; border-radius: 2px;"
        )

    def _pick_color(self):
        from PySide6.QtGui import QColor as QC

        c = QColorDialog.getColor(QC(self._color), self, "Seleccionar color")
        if c.isValid():
            self._color = c.name()
            self._update_style()


class DisplayConfigDialog(QDialog):

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Configuración del Display")
        self.setMinimumWidth(380)
        self.setModal(True)

        layout = QVBoxLayout(self)

        # --- Resolution ---
        res_group = QGroupBox("Resolución")
        res_layout = QFormLayout(res_group)

        self._preset_combo = QComboBox()
        self._preset_combo.addItems(RESOLUTION_PRESETS.keys())
        self._preset_combo.currentTextChanged.connect(self._on_preset_changed)
        res_layout.addRow("Preset:", self._preset_combo)

        size_row = QHBoxLayout()
        self._width_spin = QSpinBox()
        self._width_spin.setRange(8, 512)
        self._width_spin.setValue(128)
        self._width_spin.setEnabled(False)
        size_row.addWidget(self._width_spin)
        size_row.addWidget(QLabel("×"))
        self._height_spin = QSpinBox()
        self._height_spin.setRange(8, 512)
        self._height_spin.setValue(64)
        self._height_spin.setEnabled(False)
        size_row.addWidget(self._height_spin)
        res_layout.addRow("Tamaño:", size_row)

        layout.addWidget(res_group)

        # --- Display type ---
        type_group = QGroupBox("Tipo de display")
        type_layout = QVBoxLayout(type_group)

        self._type_group = QButtonGroup(self)
        self._radio_mono = QRadioButton("Monocromático")
        self._radio_bicolor = QRadioButton("Bicromático")
        self._radio_mono.setChecked(True)
        self._type_group.addButton(self._radio_mono, 0)
        self._type_group.addButton(self._radio_bicolor, 1)
        self._type_group.idToggled.connect(self._on_type_changed)

        type_layout.addWidget(self._radio_mono)
        type_layout.addWidget(self._radio_bicolor)

        layout.addWidget(type_group)

        # --- Bicolor zones ---
        self._zones_group = QGroupBox("Zonas de color (bicromático)")
        zones_layout = QFormLayout(self._zones_group)

        z1_row = QHBoxLayout()
        self._z1_color = ColorButton(DEFAULT_BICOLOR_ZONES["zone1"]["color"])
        self._z1_start = QSpinBox()
        self._z1_start.setRange(0, 511)
        self._z1_start.setValue(DEFAULT_BICOLOR_ZONES["zone1"]["start_row"])
        self._z1_end = QSpinBox()
        self._z1_end.setRange(0, 511)
        self._z1_end.setValue(DEFAULT_BICOLOR_ZONES["zone1"]["end_row"])
        z1_row.addWidget(self._z1_color)
        z1_row.addWidget(QLabel("Filas:"))
        z1_row.addWidget(self._z1_start)
        z1_row.addWidget(QLabel("–"))
        z1_row.addWidget(self._z1_end)
        zones_layout.addRow("Zona 1:", z1_row)

        z2_row = QHBoxLayout()
        self._z2_color = ColorButton(DEFAULT_BICOLOR_ZONES["zone2"]["color"])
        self._z2_start = QSpinBox()
        self._z2_start.setRange(0, 511)
        self._z2_start.setValue(DEFAULT_BICOLOR_ZONES["zone2"]["start_row"])
        self._z2_end = QSpinBox()
        self._z2_end.setRange(0, 511)
        self._z2_end.setValue(DEFAULT_BICOLOR_ZONES["zone2"]["end_row"])
        z2_row.addWidget(self._z2_color)
        z2_row.addWidget(QLabel("Filas:"))
        z2_row.addWidget(self._z2_start)
        z2_row.addWidget(QLabel("–"))
        z2_row.addWidget(self._z2_end)
        zones_layout.addRow("Zona 2:", z2_row)

        self._zones_group.setEnabled(False)
        layout.addWidget(self._zones_group)

        # --- Zoom ---
        zoom_group = QGroupBox("Canvas")
        zoom_layout = QFormLayout(zoom_group)

        self._zoom_combo = QComboBox()
        self._zoom_combo.addItems(["2x", "4x", "6x", "8x"])
        self._zoom_combo.setCurrentText("6x")
        zoom_layout.addRow("Factor de zoom:", self._zoom_combo)

        layout.addWidget(zoom_group)

        self._height_spin.valueChanged.connect(self._on_height_changed)

        # --- Buttons ---
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._validate_and_accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _on_height_changed(self, h: int):
        max_row = h - 1
        self._z1_start.setMaximum(max_row)
        self._z1_end.setMaximum(max_row)
        self._z2_start.setMaximum(max_row)
        self._z2_end.setMaximum(max_row)
        if self._z2_end.value() > max_row:
            self._z2_end.setValue(max_row)

    def _validate_and_accept(self):
        if self._radio_bicolor.isChecked():
            z1s, z1e = self._z1_start.value(), self._z1_end.value()
            z2s, z2e = self._z2_start.value(), self._z2_end.value()
            h = self._height_spin.value()
            errors = []
            if z1s > z1e:
                errors.append("Zona 1: la fila inicial es mayor que la final.")
            if z2s > z2e:
                errors.append("Zona 2: la fila inicial es mayor que la final.")
            if z1e >= h or z2e >= h:
                errors.append("Las filas de zona exceden el alto del display.")
            if z1s <= z2e and z2s <= z1e:
                errors.append("Las zonas se solapan.")
            if errors:
                QMessageBox.warning(
                    self, "Configuración inválida", "\n".join(errors)
                )
                return
        self.accept()

    def _on_preset_changed(self, text: str):
        preset = RESOLUTION_PRESETS.get(text)
        if preset is None:
            self._width_spin.setEnabled(True)
            self._height_spin.setEnabled(True)
        else:
            self._width_spin.setEnabled(False)
            self._height_spin.setEnabled(False)
            self._width_spin.setValue(preset[0])
            self._height_spin.setValue(preset[1])

    def _on_type_changed(self, button_id: int, checked: bool):
        if not checked:
            return
        is_bicolor = button_id == 1
        self._zones_group.setEnabled(is_bicolor)
        if is_bicolor:
            h = self._height_spin.value()
            self._z2_end.setValue(h - 1)

    def get_config(self) -> dict:
        zoom_text = self._zoom_combo.currentText()
        zoom = int(zoom_text.replace("x", ""))

        config = {
            "width": self._width_spin.value(),
            "height": self._height_spin.value(),
            "type": "bicolor" if self._radio_bicolor.isChecked() else "mono",
            "zoom": zoom,
        }

        if config["type"] == "bicolor":
            config["zone1"] = {
                "color": self._z1_color.color,
                "rows": [self._z1_start.value(), self._z1_end.value()],
            }
            config["zone2"] = {
                "color": self._z2_color.color,
                "rows": [self._z2_start.value(), self._z2_end.value()],
            }

        return config
