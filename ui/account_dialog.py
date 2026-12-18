from PyQt6.QtWidgets import (
    QLineEdit, QComboBox, QMessageBox, QLabel
)
from db import queries
from ui.dialog_components import FormComponent, FormDialog
from models import AccountType


class AddAccountFormWidget(FormComponent):
    def __init__(self, parent=None):
        super().__init__(parent, save_label="Save Account", button_style="custom")
        self.submit_requested.connect(self._on_save)

        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("e.g. HDFC Salary, Cash Wallet, ICICI Credit Card")

        self.type_combo = QComboBox()
        self.type_combo.addItems([t.value for t in AccountType])
        self.type_combo.currentTextChanged.connect(self._on_type_changed)

        self.balance_edit = QLineEdit("0.00")

        self.helper_label = QLabel("")
        self.helper_label.setStyleSheet("color: #10B981; font-size: 12px;")
        self.helper_label.setWordWrap(True)

        self.form.addRow("Name", self.name_edit)
        self.form.addRow("Type", self.type_combo)
        self.form.addRow("Initial (₹)", self.balance_edit)
        self.form.addRow("", self.helper_label)

        self._on_type_changed(self.type_combo.currentText())

    def _on_type_changed(self, type_text: str):
        if type_text == AccountType.CREDIT_CARD.value:
            self.helper_label.setText("Credit Card: Enter existing debt as negative (e.g. -5000).")
        else:
            self.helper_label.setText("Savings/Bank: Enter current available balance.")

    def reset_fields(self):
        self.name_edit.clear()
        self.balance_edit.setText("0.00")
        self.save_btn.setEnabled(True)

    def _on_save(self):
        name = self.name_edit.text().strip()
        if not name:
            QMessageBox.warning(self, "Name required", "Please give the account a name.")
            return
        try:
            initial_balance = float(self.balance_edit.text())
        except ValueError:
            QMessageBox.warning(self, "Invalid amount", "Enter a numeric initial balance.")
            return

        self.save_btn.setEnabled(False)
        try:
            queries.add_account(name, self.type_combo.currentText(), initial_balance)
            self.saved.emit()
        except ValueError as err:
            QMessageBox.warning(self, "Duplicate Account", str(err))
            self.save_btn.setEnabled(True)


class AddAccountDialog(FormDialog):
    def __init__(self, parent=None):
        super().__init__(
            "Add Account",
            AddAccountFormWidget,
            parent=parent,
            size=(340, 260),
        )
