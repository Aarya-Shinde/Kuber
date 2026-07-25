from PyQt6.QtWidgets import (
    QWidget, QFormLayout, QLineEdit, QComboBox, QPushButton, QHBoxLayout,
    QMessageBox, QDialog, QVBoxLayout
)
from PyQt6.QtCore import pyqtSignal
from db import queries


class AddCategoryFormWidget(QWidget):
    saved = pyqtSignal()
    cancelled = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)

        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("e.g. Groceries")

        self.parent_combo = QComboBox()
        self.refresh_parent_combo()

        self.icon_edit = QLineEdit()
        self.icon_edit.setPlaceholderText("Optional tag/code (e.g. FD, TR)")
        self.icon_edit.setMaxLength(4)

        form = QFormLayout()
        form.setContentsMargins(0, 0, 0, 0)
        form.setSpacing(10)
        form.addRow("Name", self.name_edit)
        form.addRow("Parent", self.parent_combo)
        form.addRow("Icon", self.icon_edit)

        btn_box = QHBoxLayout()
        self.save_btn = QPushButton("Save Category")
        self.save_btn.setObjectName("PrimaryButton")
        self.save_btn.clicked.connect(self._on_save)

        cancel_btn = QPushButton("Cancel")
        cancel_btn.setObjectName("QuietButton")
        cancel_btn.clicked.connect(lambda: self.cancelled.emit())

        btn_box.addWidget(cancel_btn)
        btn_box.addWidget(self.save_btn)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addLayout(form)
        layout.addSpacing(10)
        layout.addLayout(btn_box)

    def refresh_parent_combo(self):
        self.parent_combo.clear()
        self.parent_combo.addItem("(top-level)", None)
        for cat in queries.list_categories_tree():
            indent = "    " * cat["depth"]
            self.parent_combo.addItem(f"{indent}{cat['name']}", cat["id"])

    def reset_fields(self):
        self.name_edit.clear()
        self.icon_edit.clear()
        self.refresh_parent_combo()
        self.save_btn.setEnabled(True)

    def _on_save(self):
        name = self.name_edit.text().strip()
        if not name:
            QMessageBox.warning(self, "Name required", "Give the category a name.")
            return
        parent_id = self.parent_combo.currentData()
        icon = self.icon_edit.text().strip() or None

        self.save_btn.setEnabled(False)
        try:
            queries.add_category(name, parent_id, icon)
            self.saved.emit()
        except ValueError as err:
            QMessageBox.warning(self, "Duplicate Category", str(err))
            self.save_btn.setEnabled(True)


class AddCategoryDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Add Category")
        self.resize(320, 220)
        layout = QVBoxLayout(self)
        self.form = AddCategoryFormWidget(self)
        self.form.saved.connect(self.accept)
        self.form.cancelled.connect(self.reject)
        layout.addWidget(self.form)
