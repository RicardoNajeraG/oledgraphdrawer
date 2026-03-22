"""Application setup with dark theme."""

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication


def create_application(argv: list[str]) -> QApplication:
    app = QApplication(argv)
    app.setApplicationName("OledGraphDrawer")
    app.setOrganizationName("OledGraphDrawer")
    app.setApplicationVersion("0.1.0")
    app.setStyle("Fusion")
    _apply_dark_palette(app)
    return app


def _apply_dark_palette(app: QApplication) -> None:
    palette = QPalette()

    base_dark = QColor(30, 30, 30)
    window_dark = QColor(45, 45, 45)
    mid_dark = QColor(60, 60, 60)
    text_light = QColor(212, 212, 212)
    highlight = QColor(42, 130, 218)
    disabled_text = QColor(128, 128, 128)
    bright_text = QColor(255, 100, 100)
    link_color = QColor(42, 130, 218)

    palette.setColor(QPalette.ColorRole.Window, window_dark)
    palette.setColor(QPalette.ColorRole.WindowText, text_light)
    palette.setColor(QPalette.ColorRole.Base, base_dark)
    palette.setColor(QPalette.ColorRole.AlternateBase, window_dark)
    palette.setColor(QPalette.ColorRole.ToolTipBase, QColor(50, 50, 50))
    palette.setColor(QPalette.ColorRole.ToolTipText, text_light)
    palette.setColor(QPalette.ColorRole.Text, text_light)
    palette.setColor(QPalette.ColorRole.Button, window_dark)
    palette.setColor(QPalette.ColorRole.ButtonText, text_light)
    palette.setColor(QPalette.ColorRole.BrightText, bright_text)
    palette.setColor(QPalette.ColorRole.Link, link_color)
    palette.setColor(QPalette.ColorRole.Highlight, highlight)
    palette.setColor(QPalette.ColorRole.HighlightedText, Qt.GlobalColor.black)
    palette.setColor(QPalette.ColorRole.Mid, mid_dark)

    palette.setColor(
        QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, disabled_text
    )
    palette.setColor(
        QPalette.ColorGroup.Disabled, QPalette.ColorRole.Text, disabled_text
    )
    palette.setColor(
        QPalette.ColorGroup.Disabled, QPalette.ColorRole.ButtonText, disabled_text
    )

    app.setPalette(palette)

    app.setStyleSheet(
        """
        QToolTip {
            color: #d4d4d4;
            background-color: #323232;
            border: 1px solid #505050;
            padding: 4px;
        }
        QMenuBar::item:selected {
            background-color: #2a82da;
        }
        QMenu::item:selected {
            background-color: #2a82da;
        }
        QToolBar {
            border: none;
            spacing: 2px;
            padding: 2px;
        }
        QStatusBar {
            border-top: 1px solid #505050;
        }
        QDockWidget::title {
            background-color: #3c3c3c;
            padding: 4px;
        }
        """
    )
