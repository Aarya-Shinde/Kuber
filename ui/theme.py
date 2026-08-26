"""
Kuber Modern Dark Luxury Theme Engine.
Precision QSS with Left Vertical Sidebar Navigation styling.
"""
from PyQt6.QtWidgets import QApplication


EMERALD_STYLESHEET = """
QMainWindow, QDialog, QWidget {
    background-color: #0A0D0B;
    color: #F3F4F6;
    font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
    font-size: 12px;
}

/* Tab Widget & Left Vertical Sidebar Integration */
QTabWidget::pane {
    border: 1px solid #1C2621;
    background-color: #0A0D0B;
    border-radius: 6px;
}

QTabBar {
    background-color: transparent;
    qproperty-drawBase: 0;
}

QTabBar::tab {
    background-color: transparent;
    color: #9CA3AF;
    padding: 8px 18px;
    margin-right: 4px;
    border-radius: 6px;
    font-weight: bold;
    font-size: 13px;
}

QTabBar::tab:selected {
    background-color: #141A17;
    color: #10B981;
    border: 1px solid #1C2621;
}

QTabBar::tab:hover:!selected {
    background-color: #141A17;
    color: #F3F4F6;
}

/* Left Vertical Sidebar Tabs */
QTabBar::tab:west {
    background-color: transparent;
    color: #9CA3AF;
    padding: 10px 16px;
    margin-bottom: 4px;
    border-radius: 6px;
    font-weight: bold;
    font-size: 13px;
    min-width: 125px;
    text-align: left;
}

QTabBar::tab:west:selected {
    background-color: #141A17;
    color: #10B981;
    border: 1px solid #1C2621;
    border-radius: 8px;
}

QTabBar::tab:west:hover:!selected {
    background-color: #141A17;
    color: #F3F4F6;
}

/* Explicit Card & Section Panels */
QFrame#CardPanel, QFrame#SectionPanel {
    background-color: #121714;
    border: 1px solid #1C2621;
    border-radius: 8px;
}

QFrame#BannerPanel {
    background-color: #0E1310;
    border: none;
    border-bottom: 1px solid #1A241E;
    border-radius: 0px;
}

QLabel {
    color: #F3F4F6;
    background: transparent;
}

/* ==========================================================================
   EXECUTIVE TYPOGRAPHY SYSTEM
   ========================================================================== */
QLabel#PageTitle {
    font-size: 22px;
    font-weight: bold;
    color: #FFFFFF;
    letter-spacing: 0.5px;
    background: transparent;
    border: none;
}

QLabel#SectionTitle {
    font-size: 15px;
    font-weight: bold;
    color: #10B981;
    background: transparent;
    border: none;
}

QLabel#SectionTitleWhite {
    font-size: 15px;
    font-weight: bold;
    color: #FFFFFF;
    background: transparent;
    border: none;
}

QLabel#CardTitle {
    font-size: 12px;
    font-weight: bold;
    color: #8892B0;
    background: transparent;
    border: none;
}

QLabel#StatValue {
    font-size: 22px;
    font-weight: bold;
    color: #FFFFFF;
    background: transparent;
    border: none;
}

QLabel#StatValueGreen {
    font-size: 22px;
    font-weight: bold;
    color: #10B981;
    background: transparent;
    border: none;
}

QLabel#StatValueGold {
    font-size: 22px;
    font-weight: bold;
    color: #F59E0B;
    background: transparent;
    border: none;
}

QLabel#SubTitle {
    font-size: 12px;
    font-weight: 500;
    color: #8892B0;
    background: transparent;
    border: none;
}

/* Buttons - Standard Tier 2 (Utility & Navigation Actions) */
QPushButton {
    background-color: #141A17;
    color: #E5E7EB;
    border: 1px solid #23342B;
    border-radius: 6px;
    padding: 7px 14px;
    font-weight: bold;
    font-size: 12px;
}

QPushButton:hover {
    background-color: #1A2620;
    color: #FFFFFF;
    border: 1px solid #10B981;
}

QPushButton:pressed {
    background-color: #121815;
}

/* Buttons - Tier 1 (Primary Call-to-Action) */
QPushButton#PrimaryButton {
    background-color: #10B981;
    color: #040605;
    border: none;
    font-weight: bold;
}

QPushButton#PrimaryButton:hover {
    background-color: #34D399;
    color: #000000;
}

QPushButton#PrimaryButton:pressed {
    background-color: #059669;
}

/* Buttons - Luxury Gold Tier (Special Action & Wealth Highlights) */
QPushButton#GoldButton {
    background-color: #F59E0B;
    color: #0A0D0B;
    border: none;
    font-weight: 800;
    padding: 8px 16px;
    border-radius: 6px;
}

QPushButton#GoldButton:hover {
    background-color: #FBBF24;
    color: #000000;
}

QPushButton#GoldButton:pressed {
    background-color: #D97706;
}

/* Buttons - Tier 3 (Destructive Actions) */
QPushButton#DangerButton {
    background-color: #181212;
    color: #EF4444;
    border: 1px solid #3B1818;
    font-weight: bold;
}

QPushButton#DangerButton:hover {
    background-color: #7F1D1D;
    color: #FFFFFF;
    border-color: #EF4444;
}

/* Buttons - Tier 3 (Quiet / Dismiss / Cancel Actions) */
QPushButton#QuietButton {
    background-color: transparent;
    color: #8892B0;
    border: 1px solid transparent;
}

QPushButton#QuietButton:hover {
    background-color: #141A17;
    color: #E5E7EB;
    border-color: #23342B;
}

/* Form Inputs */
QLineEdit, QComboBox, QDateEdit, QSpinBox {
    background-color: #0A0D0B;
    color: #FFFFFF;
    border: 1px solid #1C2621;
    border-radius: 6px;
    padding: 6px 10px;
    font-size: 12px;
    selection-background-color: #10B981;
    selection-color: #0A0D0B;
}

QLineEdit:focus, QComboBox:focus, QDateEdit:focus {
    border: 1px solid #10B981;
}

QComboBox::drop-down {
    border: none;
    width: 20px;
}

QComboBox QAbstractItemView {
    background-color: #141A17;
    color: #FFFFFF;
    selection-background-color: #059669;
    border: 1px solid #1C2621;
}

/* Tables & Grids */
QTableWidget, QTableView {
    background-color: #0A0D0B;
    color: #F3F4F6;
    gridline-color: #1C2621;
    border: 1px solid #1C2621;
    border-radius: 6px;
    selection-background-color: #141A17;
    selection-color: #10B981;
    font-size: 12px;
}

QHeaderView::section {
    background-color: #141A17;
    color: #10B981;
    padding: 6px 10px;
    font-weight: bold;
    font-size: 11px;
    border: 1px solid #1C2621;
    text-transform: uppercase;
}

QListWidget {
    background-color: #0A0D0B;
    color: #F3F4F6;
    border: 1px solid #1C2621;
    border-radius: 6px;
    outline: none;
}

QListWidget::item {
    padding: 8px 12px;
    border-bottom: 1px solid #1C2621;
    outline: none;
}

QListWidget::item:focus, QListWidget::item:selected {
    background-color: #141A17;
    color: #10B981;
    font-weight: bold;
    outline: none;
    border: none;
    border-bottom: 1px solid #1C2621;
}

/* Progress Bars */
QProgressBar {
    border: 1px solid #1C2621;
    border-radius: 4px;
    background-color: #141A17;
    text-align: center;
    color: #FFFFFF;
    font-size: 10px;
    font-weight: bold;
    min-height: 14px;
    max-height: 14px;
}

QProgressBar::chunk {
    background-color: #10B981;
    border-radius: 3px;
}

/* Scrollbars - Comprehensive Styling for Vertical & Horizontal */
QScrollBar:vertical {
    background-color: #0A0F0D;
    width: 10px;
    margin: 0px;
    border: none;
}
QScrollBar::handle:vertical {
    background-color: #1A241E;
    min-height: 30px;
    border-radius: 5px;
    margin: 2px;
}
QScrollBar::handle:vertical:hover {
    background-color: #10B981;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
    background: none;
}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
    background: none;
}

QScrollBar:horizontal {
    background-color: #0A0F0D;
    height: 10px;
    margin: 0px;
    border: none;
}
QScrollBar::handle:horizontal {
    background-color: #1A241E;
    min-width: 30px;
    border-radius: 5px;
    margin: 2px;
}
QScrollBar::handle:horizontal:hover {
    background-color: #10B981;
}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    width: 0px;
    background: none;
}
QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {
    background: none;
}
"""


def apply_emerald_theme(app: QApplication):
    app.setStyleSheet(EMERALD_STYLESHEET)
