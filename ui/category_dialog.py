from PyQt6.QtWidgets import (
    QLineEdit, QComboBox, QMessageBox
)
from db import queries
from ui.dialog_components import FormComponent, FormDialog


class AddCategoryFormWidget(FormComponent):
    def __init__(self, parent=None):
        super().__init__(parent, save_label="Save Category", button_style="custom")
        self.submit_requested.connect(self._on_save)

        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("e.g. Groceries")

        self.parent_combo = QComboBox()
        self.refresh_parent_combo()

        self.icon_edit = QLineEdit()
        self.icon_edit.setPlaceholderText("Optional tag/code (e.g. FD, TR)")
        self.icon_edit.setMaxLength(4)

        self.form.addRow("Name", self.name_edit)
        self.form.addRow("Parent", self.parent_combo)
        self.form.addRow("Icon", self.icon_edit)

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


class AddCategoryDialog(FormDialog):
    def __init__(self, parent=None):
        super().__init__(
            "Add Category",
            AddCategoryFormWidget,
            parent=parent,
            size=(320, 220),
        )
