from collections.abc import Callable

from PyQt6.QtCore import pyqtSignal, Qt
from PyQt6.QtWidgets import (
    QDialog, QDialogButtonBox, QFormLayout, QHBoxLayout, QLabel, QPushButton,
    QTableWidget, QHeaderView, QVBoxLayout, QWidget,
)


class FormComponent(QWidget):
    submit_requested = pyqtSignal()
    saved = pyqtSignal()
    cancelled = pyqtSignal()

    def __init__(
        self,
        parent=None,
        save_label: str = "Save",
        cancel_label: str = "Cancel",
        form_spacing: int = 10,
        button_style: str = "standard",
        action_mode: str = "save_cancel",
        right_align_buttons: bool = False,
    ):
        super().__init__(parent)

        self.form = QFormLayout()
        self.form.setContentsMargins(0, 0, 0, 0)
        self.form.setSpacing(form_spacing)

        self.content_layout = QVBoxLayout(self)
        self.content_layout.setContentsMargins(0, 0, 0, 0)
        self.content_layout.addLayout(self.form)
        self._has_actions = action_mode != "none"

        self.save_btn = None
        self.cancel_btn = None
        self.button_box = None
        if action_mode == "save_cancel":
            self._add_save_cancel_actions(
                save_label,
                cancel_label,
                button_style,
                right_align_buttons,
            )
        elif action_mode == "close":
            self.button_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Close, self)
            self.cancel_btn = self.button_box.button(QDialogButtonBox.StandardButton.Close)
            self.button_box.rejected.connect(self.cancelled.emit)
            self.content_layout.addWidget(self.button_box)
        elif action_mode != "none":
            raise ValueError(f"Unknown form action mode: {action_mode}")

    def _add_save_cancel_actions(
        self,
        save_label: str,
        cancel_label: str,
        button_style: str,
        right_align_buttons: bool,
    ):
        if button_style == "standard":
            self.button_box = QDialogButtonBox(
                QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel,
                self,
            )
            self.save_btn = self.button_box.button(QDialogButtonBox.StandardButton.Save)
            self.cancel_btn = self.button_box.button(QDialogButtonBox.StandardButton.Cancel)
            self.save_btn.setText(save_label)
            self.cancel_btn.setText(cancel_label)
            self.button_box.accepted.connect(self.submit_requested.emit)
            self.button_box.rejected.connect(self.cancelled.emit)
            self.content_layout.addWidget(self.button_box)
            return

        if button_style != "custom":
            raise ValueError(f"Unknown form button style: {button_style}")

        self.save_btn = QPushButton(save_label)
        self.save_btn.setObjectName("PrimaryButton")
        self.save_btn.clicked.connect(self.submit_requested.emit)

        self.cancel_btn = QPushButton(cancel_label)
        self.cancel_btn.setObjectName("QuietButton")
        self.cancel_btn.clicked.connect(self.cancelled.emit)

        buttons = QHBoxLayout()
        if right_align_buttons:
            buttons.addStretch()
        buttons.addWidget(self.cancel_btn)
        buttons.addWidget(self.save_btn)
        self.content_layout.addSpacing(10)
        self.content_layout.addLayout(buttons)

    def add_content_widget(self, widget: QWidget, stretch: int = 0):
        index = self.content_layout.count() - int(self._has_actions)
        self.content_layout.insertWidget(index, widget, stretch)

    def add_content_layout(self, layout):
        index = self.content_layout.count() - int(self._has_actions)
        self.content_layout.insertLayout(index, layout)


class FormDialog(QDialog):
    def __init__(
        self,
        title: str,
        form_factory: Callable[[QWidget], FormComponent],
        parent=None,
        size: tuple[int, int] | None = None,
    ):
        super().__init__(parent)
        self.setWindowTitle(title)
        if size:
            self.resize(*size)

        self.form_widget = form_factory(self)
        self.form_widget.saved.connect(self.accept)
        self.form_widget.cancelled.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addWidget(self.form_widget)


class ReadOnlyTableDialog(QDialog):
    def __init__(
        self,
        title: str,
        heading: str,
        column_headers: list[str],
        parent=None,
        minimum_size: tuple[int, int] = (600, 400),
        resize_to_contents_columns: tuple[int, ...] = (0,),
    ):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setMinimumSize(*minimum_size)

        layout = QVBoxLayout(self)

        heading_label = QLabel(heading)
        heading_label.setStyleSheet("font-size: 16px; font-weight: bold; color: #FFFFFF;")
        layout.addWidget(heading_label)

        self.table = QTableWidget()
        self.table.setColumnCount(len(column_headers))
        self.table.setHorizontalHeaderLabels(column_headers)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        for column in resize_to_contents_columns:
            header.setSectionResizeMode(column, QHeaderView.ResizeMode.ResizeToContents)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.table.verticalHeader().setVisible(False)
        self.table.setStyleSheet("""
            QTableWidget {
                background-color: #121815;
                color: #E5E7EB;
                border: 1px solid #23342B;
                gridline-color: #1C2621;
            }
            QHeaderView::section {
                background-color: #16201A;
                color: #8892B0;
                font-weight: bold;
                border: none;
                border-bottom: 1px solid #1C2621;
                padding: 4px;
            }
        """)
        layout.addWidget(self.table)

        close_button = QPushButton("Close")
        close_button.setObjectName("QuietButton")
        close_button.clicked.connect(self.accept)
        layout.addWidget(close_button, alignment=Qt.AlignmentFlag.AlignRight)
