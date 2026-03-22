"""Animation editor widget — canvas + frame strip + playback/onion controls."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSlider,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from oledgraphdrawer.components.frame_strip import FrameStrip
from oledgraphdrawer.ui.canvas_view import CanvasView


class AnimationEditor(QWidget):
    """Central widget for animation mode.

    Combines CanvasView (top), playback/onion controls (middle),
    and FrameStrip (bottom).
    """

    play_clicked = Signal()
    pause_clicked = Signal()
    stop_clicked = Signal()
    fps_changed = Signal(int)
    loop_toggled = Signal(bool)
    onion_toggled = Signal(bool)
    onion_opacity_changed = Signal(float)

    def __init__(
        self,
        canvas_view: CanvasView,
        frame_strip: FrameStrip,
        initial_fps: int = 10,
        parent: QWidget | None = None,
    ):
        super().__init__(parent)
        self._canvas_view = canvas_view
        self._frame_strip = frame_strip

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        layout.addWidget(self._canvas_view, stretch=1)

        controls = QWidget()
        controls.setFixedHeight(36)
        ctrl_layout = QHBoxLayout(controls)
        ctrl_layout.setContentsMargins(8, 2, 8, 2)
        ctrl_layout.setSpacing(8)

        self._btn_play = QPushButton("▶ Play")
        self._btn_play.setFixedWidth(70)
        self._btn_play.clicked.connect(self.play_clicked)
        ctrl_layout.addWidget(self._btn_play)

        self._btn_pause = QPushButton("⏸ Pause")
        self._btn_pause.setFixedWidth(75)
        self._btn_pause.setEnabled(False)
        self._btn_pause.clicked.connect(self.pause_clicked)
        ctrl_layout.addWidget(self._btn_pause)

        self._btn_stop = QPushButton("⏹ Stop")
        self._btn_stop.setFixedWidth(70)
        self._btn_stop.setEnabled(False)
        self._btn_stop.clicked.connect(self.stop_clicked)
        ctrl_layout.addWidget(self._btn_stop)

        ctrl_layout.addWidget(QLabel("FPS:"))
        self._fps_spin = QSpinBox()
        self._fps_spin.setRange(1, 60)
        self._fps_spin.setValue(initial_fps)
        self._fps_spin.setFixedWidth(55)
        self._fps_spin.valueChanged.connect(self.fps_changed)
        ctrl_layout.addWidget(self._fps_spin)

        self._chk_loop = QCheckBox("Loop")
        self._chk_loop.setChecked(True)
        self._chk_loop.toggled.connect(self.loop_toggled)
        ctrl_layout.addWidget(self._chk_loop)

        ctrl_layout.addStretch()

        self._chk_onion = QCheckBox("Onion Skin")
        self._chk_onion.toggled.connect(self.onion_toggled)
        ctrl_layout.addWidget(self._chk_onion)

        ctrl_layout.addWidget(QLabel("Opacidad:"))
        self._opacity_slider = QSlider(Qt.Orientation.Horizontal)
        self._opacity_slider.setRange(5, 100)
        self._opacity_slider.setValue(30)
        self._opacity_slider.setFixedWidth(80)
        self._opacity_slider.valueChanged.connect(
            lambda v: self.onion_opacity_changed.emit(v / 100.0)
        )
        ctrl_layout.addWidget(self._opacity_slider)

        layout.addWidget(controls)
        layout.addWidget(self._frame_strip)

    @property
    def canvas_view(self) -> CanvasView:
        return self._canvas_view

    @property
    def frame_strip(self) -> FrameStrip:
        return self._frame_strip

    def set_playing(self, playing: bool):
        self._btn_play.setEnabled(not playing)
        self._btn_pause.setEnabled(playing)
        self._btn_stop.setEnabled(playing)
        self._fps_spin.setEnabled(not playing)
