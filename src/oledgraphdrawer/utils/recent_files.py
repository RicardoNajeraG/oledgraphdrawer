"""Recent files management with QSettings."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QSettings

MAX_RECENT = 10
SETTINGS_KEY = "recent_files"


def get_recent_files() -> list[str]:
    settings = QSettings()
    files = settings.value(SETTINGS_KEY, [])
    if isinstance(files, str):
        files = [files] if files else []
    return [f for f in files if Path(f).exists()]


def add_recent_file(path: str):
    files = get_recent_files()
    abs_path = str(Path(path).resolve())
    if abs_path in files:
        files.remove(abs_path)
    files.insert(0, abs_path)
    files = files[:MAX_RECENT]
    settings = QSettings()
    settings.setValue(SETTINGS_KEY, files)


def clear_recent_files():
    settings = QSettings()
    settings.setValue(SETTINGS_KEY, [])
