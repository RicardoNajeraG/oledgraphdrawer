"""Animation presenter — coordinates frames, drawing, layers and history."""

from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import QObject, Signal

from oledgraphdrawer.models.display_config import DisplayConfig
from oledgraphdrawer.models.frame import Frame
from oledgraphdrawer.models.layer import Layer
from oledgraphdrawer.presenters.image_presenter import ImagePresenter

MAX_ANIM_HISTORY = 50


@dataclass
class AnimSnapshot:
    """Full snapshot of all frames for animation-level undo/redo."""
    frames_data: list[dict]
    active_frame: int
    active_layer: int

    @staticmethod
    def capture(
        frames: list[Frame], active_frame: int, active_layer: int
    ) -> AnimSnapshot:
        data = []
        for frame in frames:
            fd = {"id": frame.id, "name": frame.name, "layers": []}
            for layer in frame.layers:
                fd["layers"].append({
                    "id": layer.id,
                    "name": layer.name,
                    "visible": layer.visible,
                    "locked": layer.locked,
                    "bitmap": layer.bitmap.copy(),
                })
            data.append(fd)
        return AnimSnapshot(data, active_frame, active_layer)

    def restore(self, width: int, height: int) -> tuple[list[Frame], int, int]:
        frames = []
        for fd in self.frames_data:
            frame = Frame.__new__(Frame)
            frame.id = fd["id"]
            frame.name = fd["name"]
            frame.layers = []
            for ld in fd["layers"]:
                layer = Layer(width, height, ld["name"], ld["id"])
                layer.visible = ld["visible"]
                layer.locked = ld["locked"]
                layer.bitmap = ld["bitmap"].copy()
                frame.layers.append(layer)
            if not frame.layers:
                frame.layers = [Layer(width, height)]
            frames.append(frame)
        return frames, self.active_frame, self.active_layer


class AnimationPresenter(QObject):
    """Presenter for animation mode.

    Wraps an ImagePresenter (with history disabled) for drawing operations
    on the active frame. Manages its own animation-level undo/redo that
    captures all frames.
    """

    canvas_updated = Signal()
    layers_changed = Signal()
    layers_replaced = Signal()
    modification_changed = Signal(bool)
    can_undo_changed = Signal(bool)
    can_redo_changed = Signal(bool)
    frame_changed = Signal()
    frames_updated = Signal()
    active_thumbnail_changed = Signal(int)

    def __init__(
        self,
        display_config: DisplayConfig,
        frames: list[Frame],
        fps: int = 10,
        parent=None,
    ):
        super().__init__(parent)
        self._config = display_config
        self._frames = frames
        self._fps = fps
        self._active_frame_index = 0
        self._playing = False

        self._image_presenter = ImagePresenter(
            display_config,
            self._frames[0].layers,
            parent=self,
            use_history=False,
        )

        self._image_presenter.canvas_updated.connect(self.canvas_updated)
        self._image_presenter.layers_changed.connect(self.layers_changed)
        self._image_presenter.stroke_completed.connect(self._on_stroke_completed)

        self._undo_stack: list[AnimSnapshot] = []
        self._redo_stack: list[AnimSnapshot] = []
        self._saved_index = 0

        self._undo_stack.append(
            AnimSnapshot.capture(self._frames, 0, 0)
        )
        self._emit_history_state()

    # ── Properties (compatible with ImagePresenter API) ────────────

    @property
    def display_config(self) -> DisplayConfig:
        return self._config

    @property
    def tool_manager(self):
        return self._image_presenter.tool_manager

    @property
    def layers(self) -> list[Layer]:
        return self._image_presenter.layers

    @property
    def active_layer(self) -> Layer | None:
        return self._image_presenter.active_layer

    @property
    def active_layer_index(self) -> int:
        return self._image_presenter.active_layer_index

    @active_layer_index.setter
    def active_layer_index(self, idx: int):
        self._image_presenter.active_layer_index = idx

    @property
    def frames(self) -> list[Frame]:
        return self._frames

    @property
    def active_frame_index(self) -> int:
        return self._active_frame_index

    @property
    def active_frame(self) -> Frame | None:
        if 0 <= self._active_frame_index < len(self._frames):
            return self._frames[self._active_frame_index]
        return None

    @property
    def fps(self) -> int:
        return self._fps

    @fps.setter
    def fps(self, value: int):
        self._fps = max(1, min(value, 60))

    @property
    def is_playing(self) -> bool:
        return self._playing

    @is_playing.setter
    def is_playing(self, value: bool):
        self._playing = value

    # ── Drawing delegation (blocked during playback) ───────────────

    def set_tool(self, name: str):
        self._image_presenter.set_tool(name)

    def on_pixel_pressed(self, x: int, y: int, button: int):
        if self._playing:
            return
        self._image_presenter.on_pixel_pressed(x, y, button)

    def on_pixel_moved(self, x: int, y: int, button: int):
        if self._playing:
            return
        self._image_presenter.on_pixel_moved(x, y, button)

    def on_pixel_released(self, x: int, y: int, button: int):
        if self._playing:
            return
        self._image_presenter.on_pixel_released(x, y, button)

    def import_pixels(self, changes: list[tuple[int, int, int]]):
        if self._playing:
            return
        self._image_presenter.import_pixels(changes)

    # ── Layer management delegation ────────────────────────────────

    def add_layer(self, name: str | None = None) -> Layer:
        if self._playing:
            return None
        return self._image_presenter.add_layer(name)

    def remove_layer(self, index: int):
        if self._playing:
            return
        self._image_presenter.remove_layer(index)

    def move_layer(self, from_idx: int, to_idx: int):
        if self._playing:
            return
        self._image_presenter.move_layer(from_idx, to_idx)

    def rename_layer(self, index: int, name: str):
        if self._playing:
            return
        self._image_presenter.rename_layer(index, name)

    def toggle_visibility(self, index: int):
        if self._playing:
            return
        self._image_presenter.toggle_visibility(index)

    def toggle_lock(self, index: int):
        if self._playing:
            return
        self._image_presenter.toggle_lock(index)

    # ── Frame management ───────────────────────────────────────────

    def set_active_frame(self, index: int):
        if self._playing:
            return
        if index == self._active_frame_index:
            return
        if not (0 <= index < len(self._frames)):
            return
        self._active_frame_index = index
        frame = self._frames[index]
        self._image_presenter.layers = frame.layers
        self._image_presenter.active_layer_index = 0
        self.layers_replaced.emit()
        self.layers_changed.emit()
        self.canvas_updated.emit()
        self.frame_changed.emit()

    def set_active_frame_for_playback(self, index: int):
        """Switch frame during playback — no history push, no edit guards."""
        if not (0 <= index < len(self._frames)):
            return
        self._active_frame_index = index
        frame = self._frames[index]
        self._image_presenter.layers = frame.layers
        self.layers_replaced.emit()
        self.canvas_updated.emit()
        self.frame_changed.emit()

    def add_frame(self, name: str | None = None):
        if self._playing:
            return
        idx = len(self._frames) + 1
        frame = Frame(
            self._config.width, self._config.height,
            name or f"Frame {idx}",
        )
        self._frames.append(frame)
        self._active_frame_index = len(self._frames) - 1
        self._image_presenter.layers = frame.layers
        self._image_presenter.active_layer_index = 0
        self._push_history()
        self.layers_replaced.emit()
        self.layers_changed.emit()
        self.canvas_updated.emit()
        self.frames_updated.emit()
        self.frame_changed.emit()

    def duplicate_frame(self, index: int):
        if self._playing:
            return
        if not (0 <= index < len(self._frames)):
            return
        clone = self._frames[index].clone()
        insert_at = index + 1
        self._frames.insert(insert_at, clone)
        self._active_frame_index = insert_at
        self._image_presenter.layers = clone.layers
        self._image_presenter.active_layer_index = 0
        self._push_history()
        self.layers_replaced.emit()
        self.layers_changed.emit()
        self.canvas_updated.emit()
        self.frames_updated.emit()
        self.frame_changed.emit()

    def remove_frame(self, index: int):
        if self._playing:
            return
        if not (0 <= index < len(self._frames)):
            return
        if len(self._frames) <= 1:
            return
        self._frames.pop(index)
        if self._active_frame_index >= len(self._frames):
            self._active_frame_index = len(self._frames) - 1
        frame = self._frames[self._active_frame_index]
        self._image_presenter.layers = frame.layers
        self._image_presenter.active_layer_index = 0
        self._push_history()
        self.layers_replaced.emit()
        self.layers_changed.emit()
        self.canvas_updated.emit()
        self.frames_updated.emit()
        self.frame_changed.emit()

    def move_frame(self, from_idx: int, to_idx: int):
        if self._playing:
            return
        if from_idx == to_idx:
            return
        if not (0 <= from_idx < len(self._frames)):
            return
        frame = self._frames.pop(from_idx)
        to_idx = max(0, min(to_idx, len(self._frames)))
        self._frames.insert(to_idx, frame)
        self._active_frame_index = to_idx
        self._image_presenter.layers = frame.layers
        self._push_history()
        self.frames_updated.emit()
        self.frame_changed.emit()

    # ── Animation-level history ────────────────────────────────────

    def _on_stroke_completed(self):
        self._push_history()
        self.active_thumbnail_changed.emit(self._active_frame_index)

    def _push_history(self):
        snapshot = AnimSnapshot.capture(
            self._frames,
            self._active_frame_index,
            self._image_presenter.active_layer_index,
        )
        self._undo_stack.append(snapshot)
        if len(self._undo_stack) > MAX_ANIM_HISTORY + 1:
            self._undo_stack.pop(0)
            self._saved_index -= 1
            if self._saved_index < 0:
                self._saved_index = -1
        self._redo_stack.clear()
        self._emit_history_state()
        self.modification_changed.emit(self._is_modified)

    def undo(self):
        if self._playing:
            return
        if len(self._undo_stack) <= 1:
            return
        current = self._undo_stack.pop()
        self._redo_stack.append(current)
        prev = self._undo_stack[-1]
        self._restore_snapshot(prev)
        self._emit_history_state()
        self.modification_changed.emit(self._is_modified)

    def redo(self):
        if self._playing:
            return
        if not self._redo_stack:
            return
        snapshot = self._redo_stack.pop()
        self._undo_stack.append(snapshot)
        self._restore_snapshot(snapshot)
        self._emit_history_state()
        self.modification_changed.emit(self._is_modified)

    def mark_saved(self):
        self._saved_index = len(self._undo_stack) - 1
        self.modification_changed.emit(False)

    @property
    def _is_modified(self) -> bool:
        return self._saved_index != len(self._undo_stack) - 1

    def _restore_snapshot(self, snapshot: AnimSnapshot):
        w, h = self._config.width, self._config.height
        self._frames, self._active_frame_index, active_layer = snapshot.restore(w, h)
        frame = self._frames[self._active_frame_index]
        self._image_presenter.layers = frame.layers
        self._image_presenter.active_layer_index = active_layer
        self.layers_replaced.emit()
        self.layers_changed.emit()
        self.canvas_updated.emit()
        self.frames_updated.emit()
        self.frame_changed.emit()

    def _emit_history_state(self):
        self.can_undo_changed.emit(len(self._undo_stack) > 1)
        self.can_redo_changed.emit(len(self._redo_stack) > 0)
