"""Playback controller for animation preview."""

from __future__ import annotations

from PySide6.QtCore import QObject, QTimer, Signal


class PlaybackController(QObject):

    frame_tick = Signal(int)
    playback_started = Signal()
    playback_stopped = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._on_tick)
        self._fps = 10
        self._loop = True
        self._playing = False
        self._current_frame = 0
        self._frame_count = 1

    @property
    def is_playing(self) -> bool:
        return self._playing

    @property
    def fps(self) -> int:
        return self._fps

    @fps.setter
    def fps(self, value: int):
        self._fps = max(1, min(value, 60))
        if self._playing:
            self._timer.setInterval(1000 // self._fps)

    @property
    def loop(self) -> bool:
        return self._loop

    @loop.setter
    def loop(self, value: bool):
        self._loop = value

    def set_frame_count(self, count: int):
        self._frame_count = max(1, count)

    def play(self, start_frame: int = 0):
        if self._frame_count <= 1:
            return
        self._current_frame = start_frame
        self._playing = True
        self._timer.start(1000 // self._fps)
        self.playback_started.emit()

    def pause(self):
        self._timer.stop()
        self._playing = False
        self.playback_stopped.emit()

    def stop(self):
        self._timer.stop()
        self._playing = False
        self._current_frame = 0
        self.playback_stopped.emit()

    def cleanup(self):
        self._timer.stop()
        self._playing = False

    def _on_tick(self):
        self._current_frame += 1
        if self._current_frame >= self._frame_count:
            if self._loop:
                self._current_frame = 0
            else:
                self.stop()
                return
        self.frame_tick.emit(self._current_frame)
