"""Entry point for OledGraphDrawer."""

import sys

from oledgraphdrawer.app import create_application
from oledgraphdrawer.ui.main_window import MainWindow


def main():
    app = create_application(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
