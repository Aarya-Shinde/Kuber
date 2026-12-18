from PyQt6.QtWidgets import (
    QDialog, QLineEdit, QComboBox, QVBoxLayout, QMessageBox
)
from db import queries
from ui.dialog_components import FormComponent


class AddShortcutPresetDialog(QDialog):
    def __init__(self, parent=None, preset: dict = None):
        super().__init__(parent)
        self.preset = preset
        self.setWindowTitle("Edit Shortcut" if preset else "Add Shortcut")
        self.setMinimumWidth(320)

        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("e.g. Coffee, Fuel, Auto")

        self.icon_edit = QLineEdit()
        self.icon_edit.setPlaceholderText("Optional tag e.g. CF, FL, TX")
        self.icon_edit.setMaxLength(3)

        self.amount_edit = QLineEdit()
        self.amount_edit.setPlaceholderText("Default amount (optional)")

        self.accounts = queries.list_accounts()
        self.account_combo = QComboBox()
        for acc in self.accounts:
            self.account_combo.addItem(acc.name, acc.id)

        self.categories = queries.list_categories_tree()
        self.category_combo = QComboBox()
        for cat in self.categories:
            indent = "  " * cat["depth"]
            self.category_combo.addItem(f"{indent}{cat['name']}", cat["id"])

        if self.preset:
            self.name_edit.setText(self.preset["name"])
            self.icon_edit.setText(self.preset.get("icon", ""))
            if self.preset.get("default_amount"):
                self.amount_edit.setText(str(self.preset["default_amount"]))
            
            idx = self.account_combo.findData(self.preset["account_id"])
            if idx >= 0:
                self.account_combo.setCurrentIndex(idx)
            
            idx = self.category_combo.findData(self.preset["category_id"])
            if idx >= 0:
                self.category_combo.setCurrentIndex(idx)

        self.form_component = FormComponent(
            self,
            save_label="Save",
            button_style="standard",
        )
        self.form_component.submit_requested.connect(self._on_save)
        self.form_component.cancelled.connect(self.reject)
        form = self.form_component.form
        layout = QVBoxLayout(self)
        layout.addWidget(self.form_component)

        form.addRow("Name", self.name_edit)
        form.addRow("Tag / Prefix", self.icon_edit)
        form.addRow("Default Amount", self.amount_edit)
        form.addRow("Account", self.account_combo)
        form.addRow("Category", self.category_combo)

    def _on_save(self):
        name = self.name_edit.text().strip()
        if not name:
            QMessageBox.warning(self, "Name required", "Enter a name for the shortcut.")
            return

        if self.account_combo.count() == 0 or self.category_combo.count() == 0:
            QMessageBox.warning(self, "Required", "Create an account and category first.")
            return

        icon = self.icon_edit.text().strip()
        acc_id = self.account_combo.currentData()
        cat_id = self.category_combo.currentData()

        default_amount = None
        if self.amount_edit.text().strip():
            try:
                default_amount = float(self.amount_edit.text())
            except ValueError:
                QMessageBox.warning(self, "Invalid amount", "Enter a numeric default amount.")
                return

        if self.preset:
            queries.update_shortcut_preset(self.preset["id"], name, icon, acc_id, cat_id, default_amount)
        else:
            queries.add_shortcut_preset(name, icon, acc_id, cat_id, default_amount)
        self.accept()
