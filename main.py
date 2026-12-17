import sys
from PyQt6.QtWidgets import QApplication

from db.init_db import init_db
from ui.main_window import MainWindow
from ui.theme import apply_emerald_theme
from utils import icons


def main():
    init_db()  # no-op if tables already exist
    app = QApplication(sys.argv)
    app.setWindowIcon(icons.get_app_icon())
    apply_emerald_theme(app)  # Apply Custom Emerald Dark Theme

    window = MainWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
