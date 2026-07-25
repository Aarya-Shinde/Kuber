"""
Kuber Reusable Right-Side Form Drawer Panel.
Anchors onto the right side of tabs (Accounts, Categories, Assets, Ledger) for compact, in-place creation workflows.
"""
from PyQt6.QtWidgets import QFrame, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QWidget
from PyQt6.QtCore import Qt, pyqtSignal


class RightDrawerPanel(QFrame):
    closed = pyqtSignal()

    def __init__(self, title: str = "Add Item", parent=None):
        super().__init__(parent)
        self.setFrameShape(QFrame.Shape.StyledPanel)
        self.setFixedWidth(330)
        self.setStyleSheet("""
            QFrame {
                background-color: #121815;
                border: 1px solid #1B2620;
                border-radius: 6px;
                border-radius: 6px;
            }
        """)

        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(12, 12, 12, 12)
        self.main_layout.setSpacing(10)

        # Header with Title and [X] Close button
        header = QHBoxLayout()
        self.title_label = QLabel(title)
        self.title_label.setObjectName("SectionTitle")
        header.addWidget(self.title_label)
        header.addStretch()

        close_btn = QPushButton("✕")
        close_btn.setObjectName("QuietButton")
        close_btn.setFixedSize(24, 24)
        close_btn.clicked.connect(self.close_panel)
        header.addWidget(close_btn)
        self.main_layout.addLayout(header)

        # Container Widget for Form Content
        self.content_widget = QWidget()
        self.content_layout = QVBoxLayout(self.content_widget)
        self.content_layout.setContentsMargins(0, 0, 0, 0)
        self.main_layout.addWidget(self.content_widget)

    def set_title(self, title: str):
        self.title_label.setText(f"<b>{title}</b>")

    def set_content_widget(self, widget: QWidget):
        while self.content_layout.count():
            child = self.content_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()
        self.content_layout.addWidget(widget)

    def close_panel(self):
        self.setVisible(False)
        self.closed.emit()
