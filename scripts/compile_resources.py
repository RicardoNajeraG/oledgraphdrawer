#!/usr/bin/env python3
"""Compile Qt resource files (.qrc) to Python modules (*_rc.py).

Currently OledGraphDrawer does not use .qrc files. This script is a
placeholder that documents the compilation process for future use.

Usage:
    python scripts/compile_resources.py

If .qrc files are added later, use PySide6's rcc tool:
    pyside6-rcc resources.qrc -o resources_rc.py
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

QRC_DIR = Path("src/oledgraphdrawer/resources")


def main() -> int:
    qrc_files = list(QRC_DIR.glob("*.qrc"))
    if not qrc_files:
        print("No .qrc files found — nothing to compile.")
        return 0

    for qrc in qrc_files:
        out = qrc.with_suffix("").name + "_rc.py"
        out_path = QRC_DIR / out
        print(f"Compiling {qrc} → {out_path}")
        result = subprocess.run(
            ["pyside6-rcc", str(qrc), "-o", str(out_path)],
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            print(f"Error: {result.stderr}", file=sys.stderr)
            return result.returncode

    print("Done.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
