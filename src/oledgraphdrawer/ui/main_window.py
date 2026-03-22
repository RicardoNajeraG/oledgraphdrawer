"""Main application window."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QDockWidget,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QStatusBar,
    QWidget,
)

from oledgraphdrawer.models.display_config import DisplayConfig
from oledgraphdrawer.models.image_document import ImageDocument
from oledgraphdrawer.models.layer import Layer
from oledgraphdrawer.ui.canvas_scene import CanvasScene
from oledgraphdrawer.ui.canvas_view import CanvasView
from oledgraphdrawer.ui.dialogs.display_config import DisplayConfigDialog
from oledgraphdrawer.components.toolbar import DrawingToolbar
from oledgraphdrawer.components.layer_panel import LayerPanel
from oledgraphdrawer.presenters.image_presenter import ImagePresenter
from oledgraphdrawer.utils import recent_files


IMAGE_FILTER = "OGDImage (*.OGDImage)"
ANIMATION_FILTER = "OGDAnimation (*.OGDAnimation)"
ALL_FILTER = "Archivos OGD (*.OGDImage *.OGDAnimation)"


class MainWindow(QMainWindow):

    def __init__(self):
        super().__init__()
        self.setWindowTitle("OledGraphDrawer")
        self.setMinimumSize(900, 600)
        self.resize(1200, 800)

        self._display_config: DisplayConfig | None = None
        self._canvas_scene: CanvasScene | None = None
        self._canvas_view: CanvasView | None = None
        self._presenter = None
        self._drawing_toolbar: DrawingToolbar | None = None
        self._layer_panel: LayerPanel | None = None
        self._layer_dock: QDockWidget | None = None
        self._frame_strip = None
        self._animation_editor = None
        self._playback = None
        self._onion_manager = None
        self._is_animation = False
        self._file_path: str | None = None
        self._modified = False
        self._frame_shortcuts: list[QShortcut] = []
        self._pre_play_frame: int = 0

        self._setup_central_placeholder()
        self._setup_menus()
        self._setup_status_bar()

    # ── Central area ──────────────────────────────────────────────

    def _setup_central_placeholder(self):
        self._central_widget = QWidget()
        self._central_layout = QHBoxLayout(self._central_widget)
        self._central_layout.setContentsMargins(0, 0, 0, 0)

        self._placeholder_label = QLabel("Usa Archivo → Nuevo para comenzar")
        self._placeholder_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._placeholder_label.setStyleSheet("color: #808080; font-size: 16px;")
        self._central_layout.addWidget(self._placeholder_label)

        self.setCentralWidget(self._central_widget)

    def _cleanup_editor(self):
        for sc in self._frame_shortcuts:
            sc.setEnabled(False)
            sc.deleteLater()
        self._frame_shortcuts.clear()

        if self._playback is not None:
            self._playback.cleanup()
            self._playback.deleteLater()
            self._playback = None

        if self._onion_manager is not None:
            self._onion_manager.cleanup()
            self._onion_manager = None

        if self._presenter is not None:
            for sig_name in (
                "canvas_updated", "layers_changed", "layers_replaced",
                "modification_changed",
            ):
                try:
                    getattr(self._presenter, sig_name).disconnect()
                except (RuntimeError, AttributeError):
                    pass
            for sig_name in (
                "can_undo_changed", "can_redo_changed",
                "frames_updated", "frame_changed", "active_thumbnail_changed",
            ):
                try:
                    getattr(self._presenter, sig_name).disconnect()
                except (RuntimeError, AttributeError):
                    pass
            if hasattr(self._presenter, "history") and self._presenter.history:
                try:
                    self._presenter.history.can_undo_changed.disconnect()
                except RuntimeError:
                    pass
                try:
                    self._presenter.history.can_redo_changed.disconnect()
                except RuntimeError:
                    pass
            self._presenter.deleteLater()
            self._presenter = None

        if self._canvas_scene is not None:
            for sig_name in (
                "pixel_hovered", "pixel_left", "pixel_pressed",
                "pixel_moved", "pixel_released",
            ):
                try:
                    getattr(self._canvas_scene, sig_name).disconnect()
                except RuntimeError:
                    pass
            self._canvas_scene = None

        self._canvas_view = None
        self._frame_strip = None
        self._animation_editor = None

        old_central = self.centralWidget()
        if old_central is not None:
            old_central.deleteLater()

        if self._layer_dock is not None:
            self.removeDockWidget(self._layer_dock)
            self._layer_dock.deleteLater()
            self._layer_dock = None
            self._layer_panel = None

        if self._drawing_toolbar is not None:
            self.removeToolBar(self._drawing_toolbar)
            self._drawing_toolbar.deleteLater()
            self._drawing_toolbar = None

    # ── Image editor setup ─────────────────────────────────────────

    def _setup_editor_with_layers(self, config: DisplayConfig, layers: list[Layer]):
        self._display_config = config
        self._cleanup_editor()

        self._canvas_scene = CanvasScene(self._display_config)
        self._presenter = ImagePresenter(self._display_config, layers, self)
        self._canvas_scene.set_layers(self._presenter.layers)

        self._presenter.canvas_updated.connect(self._on_canvas_updated)
        self._presenter.layers_changed.connect(self._refresh_layer_panel)
        self._presenter.layers_replaced.connect(self._on_layers_replaced)
        self._presenter.modification_changed.connect(self._on_modification_changed)
        self._presenter.history.can_undo_changed.connect(self._action_undo.setEnabled)
        self._presenter.history.can_redo_changed.connect(self._action_redo.setEnabled)

        self._connect_canvas_signals()

        self._canvas_view = CanvasView(self._canvas_scene)

        new_central = QWidget()
        layout = QHBoxLayout(new_central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self._canvas_view)
        self.setCentralWidget(new_central)

        self._setup_toolbar_and_panels()
        self._action_import_gif.setEnabled(False)
        self._action_export_gif.setEnabled(False)

    # ── Animation editor setup ─────────────────────────────────────

    def _setup_animation_editor(
        self,
        config: DisplayConfig,
        frames: list,
        fps: int = 10,
    ):
        from oledgraphdrawer.components.frame_strip import FrameStrip
        from oledgraphdrawer.components.onion_skin import OnionSkinManager
        from oledgraphdrawer.components.playback_controller import PlaybackController
        from oledgraphdrawer.presenters.animation_presenter import AnimationPresenter
        from oledgraphdrawer.ui.animation_editor import AnimationEditor

        self._display_config = config
        self._cleanup_editor()

        self._canvas_scene = CanvasScene(config)
        self._presenter = AnimationPresenter(config, frames, fps, self)
        self._canvas_scene.set_layers(self._presenter.layers)

        self._presenter.canvas_updated.connect(self._on_canvas_updated)
        self._presenter.layers_changed.connect(self._refresh_layer_panel)
        self._presenter.layers_replaced.connect(self._on_layers_replaced)
        self._presenter.modification_changed.connect(self._on_modification_changed)
        self._presenter.can_undo_changed.connect(self._action_undo.setEnabled)
        self._presenter.can_redo_changed.connect(self._action_redo.setEnabled)
        self._presenter.frames_updated.connect(self._refresh_frame_strip)
        self._presenter.frame_changed.connect(self._on_frame_changed)
        self._presenter.active_thumbnail_changed.connect(self._on_active_thumbnail_changed)

        self._connect_canvas_signals()

        self._canvas_view = CanvasView(self._canvas_scene)

        self._frame_strip = FrameStrip(config, self)
        self._frame_strip.frame_selected.connect(self._presenter.set_active_frame)
        self._frame_strip.frame_added.connect(self._presenter.add_frame)
        self._frame_strip.frame_duplicated.connect(self._presenter.duplicate_frame)
        self._frame_strip.frame_removed.connect(self._presenter.remove_frame)
        self._frame_strip.frame_moved.connect(self._presenter.move_frame)

        self._animation_editor = AnimationEditor(
            self._canvas_view, self._frame_strip, fps, self
        )
        self.setCentralWidget(self._animation_editor)

        self._playback = PlaybackController(self)
        self._playback.fps = fps
        self._playback.set_frame_count(len(frames))
        self._playback.frame_tick.connect(self._on_playback_tick)
        self._playback.playback_started.connect(self._on_playback_started)
        self._playback.playback_stopped.connect(self._on_playback_stopped)

        self._animation_editor.play_clicked.connect(self._on_play)
        self._animation_editor.pause_clicked.connect(self._on_pause)
        self._animation_editor.stop_clicked.connect(self._on_stop)
        self._animation_editor.fps_changed.connect(self._on_fps_changed)
        self._animation_editor.loop_toggled.connect(self._on_loop_toggled)
        self._animation_editor.onion_toggled.connect(self._on_onion_toggled)
        self._animation_editor.onion_opacity_changed.connect(self._on_onion_opacity)

        self._onion_manager = OnionSkinManager(
            self._canvas_scene, self._canvas_scene.pixel_size
        )

        self._setup_toolbar_and_panels()

        self._refresh_frame_strip()

        self._action_import_gif.setEnabled(True)
        self._action_export_gif.setEnabled(True)

        sc_prev = QShortcut(QKeySequence("["), self)
        sc_prev.activated.connect(self._frame_strip.navigate_prev)
        sc_next = QShortcut(QKeySequence("]"), self)
        sc_next.activated.connect(self._frame_strip.navigate_next)
        self._frame_shortcuts = [sc_prev, sc_next]

    # ── Shared editor setup helpers ────────────────────────────────

    def _connect_canvas_signals(self):
        self._canvas_scene.pixel_hovered.connect(self.update_pixel_coords)
        self._canvas_scene.pixel_left.connect(self.clear_pixel_coords)
        self._canvas_scene.pixel_pressed.connect(self._presenter.on_pixel_pressed)
        self._canvas_scene.pixel_moved.connect(self._presenter.on_pixel_moved)
        self._canvas_scene.pixel_released.connect(self._presenter.on_pixel_released)

    def _setup_toolbar_and_panels(self):
        self._drawing_toolbar = DrawingToolbar(self)
        self._drawing_toolbar.tool_selected.connect(self._on_tool_selected)
        self.addToolBar(Qt.ToolBarArea.LeftToolBarArea, self._drawing_toolbar)

        self._setup_layer_panel()

        self._action_zoom_in.setEnabled(True)
        self._action_zoom_out.setEnabled(True)
        self._action_save.setEnabled(True)
        self._action_save_as.setEnabled(True)
        self._action_export.setEnabled(True)
        self._action_import_image.setEnabled(True)

        try:
            self._action_zoom_in.triggered.disconnect()
        except RuntimeError:
            pass
        try:
            self._action_zoom_out.triggered.disconnect()
        except RuntimeError:
            pass
        self._action_zoom_in.triggered.connect(self._canvas_view.zoom_in_action)
        self._action_zoom_out.triggered.connect(self._canvas_view.zoom_out_action)

        self._display_info_label.setText(
            f"{self._display_config.width}×{self._display_config.height} "
            f"{'Bicromático' if self._display_config.is_bicolor else 'Monocromático'}"
            f"{' [Animación]' if self._is_animation else ''}"
        )

    def _on_canvas_updated(self):
        if self._canvas_scene:
            self._canvas_scene.refresh()

    def _on_layers_replaced(self):
        if self._canvas_scene and self._presenter:
            self._canvas_scene.set_layers(self._presenter.layers)

    def _on_modification_changed(self, modified: bool):
        self._modified = modified
        self._update_title()

    # ── Frame strip callbacks ──────────────────────────────────────

    def _refresh_frame_strip(self):
        if self._frame_strip and self._presenter and hasattr(self._presenter, "frames"):
            self._frame_strip.update_frames(
                self._presenter.frames, self._presenter.active_frame_index
            )
            if self._playback:
                self._playback.set_frame_count(len(self._presenter.frames))
            self._update_onion_skin()

    def _on_frame_changed(self):
        if self._frame_strip and self._presenter and hasattr(self._presenter, "active_frame_index"):
            self._frame_strip.select_frame(self._presenter.active_frame_index)
            self._update_onion_skin()

    def _on_active_thumbnail_changed(self, index: int):
        if self._frame_strip and self._presenter and hasattr(self._presenter, "frames"):
            frames = self._presenter.frames
            if 0 <= index < len(frames):
                self._frame_strip.update_thumbnail(index, frames[index])

    # ── Playback ──────────────────────────────────────────────────

    def _on_play(self):
        if not self._playback or not self._presenter:
            return
        self._pre_play_frame = self._presenter.active_frame_index
        self._playback.set_frame_count(len(self._presenter.frames))
        self._playback.play(self._presenter.active_frame_index)

    def _on_pause(self):
        if self._playback:
            self._playback.pause()

    def _on_stop(self):
        if self._playback:
            self._playback.stop()
        if self._presenter and hasattr(self._presenter, "set_active_frame_for_playback"):
            self._presenter.is_playing = False
            self._presenter.set_active_frame_for_playback(self._pre_play_frame)
            self._refresh_layer_panel()

    def _on_playback_tick(self, frame_index: int):
        if self._presenter and hasattr(self._presenter, "set_active_frame_for_playback"):
            self._presenter.set_active_frame_for_playback(frame_index)

    def _on_playback_started(self):
        if self._presenter:
            self._presenter.is_playing = True
        if self._animation_editor:
            self._animation_editor.set_playing(True)

    def _on_playback_stopped(self):
        if self._presenter:
            self._presenter.is_playing = False
        if self._animation_editor:
            self._animation_editor.set_playing(False)
        self._refresh_layer_panel()

    def _on_fps_changed(self, fps: int):
        if self._playback:
            self._playback.fps = fps
        if self._presenter and hasattr(self._presenter, "fps"):
            self._presenter.fps = fps

    def _on_loop_toggled(self, loop: bool):
        if self._playback:
            self._playback.loop = loop

    # ── Onion skin ────────────────────────────────────────────────

    def _on_onion_toggled(self, enabled: bool):
        if self._onion_manager:
            self._onion_manager.set_enabled(enabled)
            self._update_onion_skin()

    def _on_onion_opacity(self, value: float):
        if self._onion_manager:
            self._onion_manager.set_opacity(value)

    def _update_onion_skin(self):
        if not self._onion_manager or not self._onion_manager.enabled:
            return
        if not self._presenter or not hasattr(self._presenter, "frames"):
            return
        self._onion_manager.update(
            self._presenter.frames,
            self._presenter.active_frame_index,
            self._display_config.width,
            self._display_config.height,
        )

    # ── Layer panel ───────────────────────────────────────────────

    def _setup_layer_panel(self):
        self._layer_panel = LayerPanel()
        self._layer_dock = QDockWidget("Capas", self)
        self._layer_dock.setWidget(self._layer_panel)
        self._layer_dock.setAllowedAreas(
            Qt.DockWidgetArea.LeftDockWidgetArea | Qt.DockWidgetArea.RightDockWidgetArea
        )
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self._layer_dock)

        self._layer_panel.layer_selected.connect(self._on_layer_selected)
        self._layer_panel.layer_add_requested.connect(self._on_layer_add)
        self._layer_panel.layer_remove_requested.connect(self._presenter.remove_layer)
        self._layer_panel.layer_rename_requested.connect(self._presenter.rename_layer)
        self._layer_panel.layer_move_requested.connect(self._presenter.move_layer)
        self._layer_panel.layer_visibility_toggled.connect(
            self._presenter.toggle_visibility
        )
        self._layer_panel.layer_lock_toggled.connect(self._presenter.toggle_lock)

        self._refresh_layer_panel()

    def _refresh_layer_panel(self):
        if self._layer_panel and self._presenter:
            self._layer_panel.update_layers(
                self._presenter.layers, self._presenter.active_layer_index
            )

    def _on_layer_selected(self, index: int):
        if self._presenter:
            self._presenter.active_layer_index = index

    def _on_layer_add(self):
        if self._presenter:
            self._presenter.add_layer()

    # ── Menus ─────────────────────────────────────────────────────

    def _setup_menus(self):
        menubar = self.menuBar()

        file_menu = menubar.addMenu("&Archivo")

        self._action_new = QAction("&Nuevo imagen", self)
        self._action_new.setShortcut(QKeySequence.StandardKey.New)
        self._action_new.triggered.connect(self._on_new_image)
        file_menu.addAction(self._action_new)

        self._action_new_anim = QAction("Nueva &animación", self)
        self._action_new_anim.setShortcut(QKeySequence("Ctrl+Shift+N"))
        self._action_new_anim.triggered.connect(self._on_new_animation)
        file_menu.addAction(self._action_new_anim)

        file_menu.addSeparator()

        self._action_open = QAction("&Abrir...", self)
        self._action_open.setShortcut(QKeySequence.StandardKey.Open)
        self._action_open.triggered.connect(self._on_open)
        file_menu.addAction(self._action_open)

        file_menu.addSeparator()

        self._action_save = QAction("&Guardar", self)
        self._action_save.setShortcut(QKeySequence.StandardKey.Save)
        self._action_save.setEnabled(False)
        self._action_save.triggered.connect(self._on_save)
        file_menu.addAction(self._action_save)

        self._action_save_as = QAction("Guardar &como...", self)
        self._action_save_as.setShortcut(QKeySequence("Ctrl+Shift+S"))
        self._action_save_as.setEnabled(False)
        self._action_save_as.triggered.connect(self._on_save_as)
        file_menu.addAction(self._action_save_as)

        file_menu.addSeparator()

        self._recent_menu = file_menu.addMenu("Archivos &recientes")
        self._update_recent_menu()

        file_menu.addSeparator()

        self._action_import_image = QAction("&Importar imagen...", self)
        self._action_import_image.setShortcut(QKeySequence("Ctrl+I"))
        self._action_import_image.setEnabled(False)
        self._action_import_image.triggered.connect(self._on_import_image)
        file_menu.addAction(self._action_import_image)

        self._action_import_gif = QAction("Importar &GIF...", self)
        self._action_import_gif.setEnabled(False)
        self._action_import_gif.triggered.connect(self._on_import_gif)
        file_menu.addAction(self._action_import_gif)

        file_menu.addSeparator()

        self._action_export = QAction("&Exportar C/C++ Header...", self)
        self._action_export.setShortcut(QKeySequence("Ctrl+E"))
        self._action_export.setEnabled(False)
        self._action_export.triggered.connect(self._on_export_header)
        file_menu.addAction(self._action_export)

        self._action_export_gif = QAction("Exportar G&IF...", self)
        self._action_export_gif.setEnabled(False)
        self._action_export_gif.triggered.connect(self._on_export_gif)
        file_menu.addAction(self._action_export_gif)

        file_menu.addSeparator()

        action_exit = QAction("&Salir", self)
        action_exit.setShortcut(QKeySequence.StandardKey.Quit)
        action_exit.triggered.connect(self.close)
        file_menu.addAction(action_exit)

        edit_menu = menubar.addMenu("&Editar")

        self._action_undo = QAction("&Deshacer", self)
        self._action_undo.setShortcut(QKeySequence.StandardKey.Undo)
        self._action_undo.setEnabled(False)
        self._action_undo.triggered.connect(self._on_undo)
        edit_menu.addAction(self._action_undo)

        self._action_redo = QAction("&Rehacer", self)
        self._action_redo.setShortcut(QKeySequence.StandardKey.Redo)
        self._action_redo.setEnabled(False)
        self._action_redo.triggered.connect(self._on_redo)
        edit_menu.addAction(self._action_redo)

        view_menu = menubar.addMenu("&Ver")

        self._action_zoom_in = QAction("Acercar", self)
        self._action_zoom_in.setShortcut(QKeySequence("Ctrl++"))
        self._action_zoom_in.setEnabled(False)
        view_menu.addAction(self._action_zoom_in)

        self._action_zoom_out = QAction("Alejar", self)
        self._action_zoom_out.setShortcut(QKeySequence("Ctrl+-"))
        self._action_zoom_out.setEnabled(False)
        view_menu.addAction(self._action_zoom_out)

        self._tools_menu = menubar.addMenu("&Herramientas")

        help_menu = menubar.addMenu("A&yuda")

        action_about = QAction("&Acerca de", self)
        action_about.triggered.connect(self._on_about)
        help_menu.addAction(action_about)

    # ── Recent files ──────────────────────────────────────────────

    def _update_recent_menu(self):
        self._recent_menu.clear()
        files = recent_files.get_recent_files()
        self._recent_menu.setEnabled(bool(files))
        for path in files:
            action = self._recent_menu.addAction(Path(path).name)
            action.setData(path)
            action.triggered.connect(lambda checked, p=path: self._open_file(p))

    # ── Status bar ────────────────────────────────────────────────

    def _setup_status_bar(self):
        self._status_bar = QStatusBar()
        self.setStatusBar(self._status_bar)

        self._pixel_coord_label = QLabel("X: — Y: —")
        self._pixel_coord_label.setMinimumWidth(120)
        self._status_bar.addPermanentWidget(self._pixel_coord_label)

        self._display_info_label = QLabel("")
        self._status_bar.addWidget(self._display_info_label)

    def update_pixel_coords(self, x: int, y: int):
        self._pixel_coord_label.setText(f"X: {x}  Y: {y}")

    def clear_pixel_coords(self):
        self._pixel_coord_label.setText("X: —  Y: —")

    # ── Actions ───────────────────────────────────────────────────

    def _on_new_image(self):
        if not self._confirm_discard():
            return
        dialog = DisplayConfigDialog(self)
        if dialog.exec():
            raw = dialog.get_config()
            config = DisplayConfig.from_dialog_dict(raw)
            self._is_animation = False
            self._file_path = None
            self._modified = False
            layers = [Layer(config.width, config.height, "Layer 1")]
            self._setup_editor_with_layers(config, layers)
            self._update_title()

    def _on_new_animation(self):
        if not self._confirm_discard():
            return
        dialog = DisplayConfigDialog(self)
        if dialog.exec():
            raw = dialog.get_config()
            config = DisplayConfig.from_dialog_dict(raw)
            self._is_animation = True
            self._file_path = None
            self._modified = False
            from oledgraphdrawer.models.frame import Frame
            frames = [Frame(config.width, config.height, "Frame 1")]
            self._setup_animation_editor(config, frames)
            self._update_title()

    def _on_open(self):
        if not self._confirm_discard():
            return
        path, _ = QFileDialog.getOpenFileName(
            self, "Abrir archivo", "", f"{ALL_FILTER};;{IMAGE_FILTER};;{ANIMATION_FILTER}"
        )
        if path:
            self._open_file(path)

    def _open_file(self, path: str):
        try:
            if path.endswith(".OGDAnimation"):
                from oledgraphdrawer.models.animation_document import AnimationDocument
                doc = AnimationDocument.load(path)
                self._is_animation = True
                self._file_path = path
                self._modified = False
                self._setup_animation_editor(doc.display_config, doc.frames, doc.fps)
                self._presenter.mark_saved()
                self._update_title()
                recent_files.add_recent_file(path)
                self._update_recent_menu()
            else:
                self._is_animation = False
                doc = ImageDocument.load(path)
                config = doc.display_config
                layers = doc.layers

                self._file_path = path
                self._modified = False
                self._setup_editor_with_layers(config, layers)
                self._presenter.mark_saved()
                self._update_title()
                recent_files.add_recent_file(path)
                self._update_recent_menu()
        except Exception as e:
            QMessageBox.critical(self, "Error al abrir", str(e))

    def _on_save(self):
        if self._file_path:
            self._save_to(self._file_path)
        else:
            self._on_save_as()

    def _on_save_as(self):
        if self._is_animation:
            ext_filter = ANIMATION_FILTER
            default_ext = ".OGDAnimation"
        else:
            ext_filter = IMAGE_FILTER
            default_ext = ".OGDImage"

        path, _ = QFileDialog.getSaveFileName(
            self, "Guardar como", "", ext_filter
        )
        if path:
            if not path.endswith(default_ext):
                path += default_ext
            self._save_to(path)

    def _save_to(self, path: str):
        if not self._presenter:
            return
        try:
            if self._is_animation:
                from oledgraphdrawer.models.animation_document import AnimationDocument
                doc = AnimationDocument(
                    self._presenter.display_config,
                    self._presenter.frames,
                    self._presenter.fps,
                )
                doc.save(path)
            else:
                doc = ImageDocument(
                    self._presenter.display_config, self._presenter.layers
                )
                doc.save(path)

            self._file_path = path
            self._modified = False
            self._presenter.mark_saved()
            self._update_title()
            recent_files.add_recent_file(path)
            self._update_recent_menu()
        except Exception as e:
            QMessageBox.critical(self, "Error al guardar", str(e))

    def _on_undo(self):
        if self._presenter:
            self._presenter.undo()

    def _on_redo(self):
        if self._presenter:
            self._presenter.redo()

    def _confirm_discard(self) -> bool:
        if not self._modified:
            return True
        reply = QMessageBox.question(
            self,
            "Cambios sin guardar",
            "Hay cambios sin guardar. ¿Desea descartarlos?",
            QMessageBox.StandardButton.Save
            | QMessageBox.StandardButton.Discard
            | QMessageBox.StandardButton.Cancel,
        )
        if reply == QMessageBox.StandardButton.Save:
            self._on_save()
            return not self._modified
        return reply == QMessageBox.StandardButton.Discard

    def closeEvent(self, event):
        if self._playback:
            self._playback.cleanup()
        if self._confirm_discard():
            event.accept()
        else:
            event.ignore()

    def _update_title(self):
        name = Path(self._file_path).stem if self._file_path else "Sin título"
        suffix = " [Animación]" if self._is_animation else ""
        mod = " *" if self._modified else ""
        self.setWindowTitle(f"OledGraphDrawer — {name}{suffix}{mod}")

    # ── Tool selection ────────────────────────────────────────────

    def _on_tool_selected(self, tool_name: str):
        if tool_name == "text":
            self._configure_text_tool()
        elif self._presenter:
            self._presenter.set_tool(tool_name)

    # ── Text tool config ───────────────────────────────────────────

    def _configure_text_tool(self):
        if not self._presenter:
            return
        from oledgraphdrawer.utils.u8g2_fonts import get_font_names
        from PySide6.QtWidgets import QInputDialog

        tool = self._presenter.tool_manager.get_tool("text")
        if tool is None:
            return

        text, ok = QInputDialog.getText(self, "Texto", "Texto a insertar:", text=tool.text)
        if not ok:
            prev = self._presenter.tool_manager.active
            if prev and self._drawing_toolbar:
                self._drawing_toolbar.blockSignals(True)
                self._drawing_toolbar.select_tool(prev.name)
                self._drawing_toolbar.blockSignals(False)
            return
        tool.text = text

        fonts = get_font_names()
        current = fonts.index(tool.font_name) if tool.font_name in fonts else 0
        font, ok2 = QInputDialog.getItem(
            self, "Fuente", "Seleccionar fuente u8g2:", fonts, current, False
        )
        if ok2:
            tool.font_name = font

        self._presenter.set_tool("text")

    # ── Import image ──────────────────────────────────────────────

    def _on_import_image(self):
        if not self._presenter or not self._display_config:
            return
        from oledgraphdrawer.ui.dialogs.image_import import ImageImportDialog

        layer = self._presenter.active_layer
        if not layer or layer.locked or not layer.visible:
            QMessageBox.warning(
                self, "Capa no disponible",
                "Selecciona una capa visible y desbloqueada."
            )
            return

        dialog = ImageImportDialog(
            self._display_config.width, self._display_config.height, self
        )
        if dialog.exec():
            result = dialog.get_result()
            if result is None:
                return
            bitmap, off_x, off_y = result
            bh, bw = bitmap.shape
            changes = []
            for y in range(bh):
                for x in range(bw):
                    if bitmap[y, x]:
                        px, py = off_x + x, off_y + y
                        if 0 <= px < self._display_config.width and 0 <= py < self._display_config.height:
                            changes.append((px, py, 1))
            if changes:
                self._presenter.import_pixels(changes)

    # ── Import GIF ────────────────────────────────────────────────

    def _on_import_gif(self):
        if not self._is_animation or not self._presenter or not self._display_config:
            return
        from oledgraphdrawer.ui.dialogs.gif_import import GifImportDialog
        from oledgraphdrawer.models.frame import Frame

        dialog = GifImportDialog(
            self._display_config.width, self._display_config.height, self
        )
        if not dialog.exec():
            return
        bitmaps = dialog.get_result()
        if not bitmaps:
            return

        w, h = self._display_config.width, self._display_config.height
        new_frames = []
        for i, bm in enumerate(bitmaps):
            frame = Frame(w, h, f"GIF Frame {i + 1}")
            bm_h, bm_w = bm.shape
            frame.layers[0].bitmap[:min(bm_h, h), :min(bm_w, w)] = bm[:min(bm_h, h), :min(bm_w, w)]
            new_frames.append(frame)

        self._file_path = None
        self._modified = True
        self._setup_animation_editor(
            self._display_config, new_frames, self._presenter.fps
        )
        self._update_title()

    # ── Export C/C++ ──────────────────────────────────────────────

    def _on_export_header(self):
        if not self._presenter or not self._display_config:
            return
        from oledgraphdrawer.ui.dialogs.code_preview import CodePreviewDialog

        name = Path(self._file_path).stem if self._file_path else "screen"

        if self._is_animation and hasattr(self._presenter, "frames"):
            from oledgraphdrawer.models.exporter import (
                composite_layers,
                generate_animation_header,
            )
            frame_bitmaps = [
                composite_layers(
                    f.layers, self._display_config.width, self._display_config.height
                )
                for f in self._presenter.frames
            ]
            code = generate_animation_header(
                name, self._display_config, frame_bitmaps, self._presenter.fps
            )
        else:
            from oledgraphdrawer.models.exporter import generate_image_header
            code = generate_image_header(
                name, self._display_config, self._presenter.layers
            )

        default_fn = f"{name}.h"
        dialog = CodePreviewDialog(code, default_fn, self)
        dialog.exec()

    # ── Export GIF ────────────────────────────────────────────────

    def _on_export_gif(self):
        if not self._is_animation or not self._presenter or not self._display_config:
            return

        path, _ = QFileDialog.getSaveFileName(
            self, "Exportar GIF", "", "GIF animado (*.gif)"
        )
        if not path:
            return
        if not path.endswith(".gif"):
            path += ".gif"

        try:
            from oledgraphdrawer.utils.gif_exporter import export_gif
            export_gif(
                self._presenter.frames,
                self._display_config.width,
                self._display_config.height,
                self._presenter.fps,
                path,
            )
            QMessageBox.information(self, "GIF exportado", f"Guardado en:\n{path}")
        except (OSError, ValueError) as e:
            QMessageBox.critical(self, "Error al exportar GIF", str(e))

    def _on_about(self):
        QMessageBox.about(
            self,
            "Acerca de OledGraphDrawer",
            "OledGraphDrawer v0.1.0\n\n"
            "Editor visual para pantallas OLED con\n"
            "generación de código C/C++ para u8g2 / ESP-IDF.\n\n"
            "Soporta pantallas monocromáticas y bicromáticas.",
        )
