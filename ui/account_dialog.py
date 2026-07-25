from PyQt6.QtWidgets import (
    QWidget, QFormLayout, QLineEdit, QComboBox, QPushButton, QHBoxLayout,
    QMessageBox, QLabel, QDialog, QVBoxLayout
)
from PyQt6.QtCore import pyqtSignal
from db import queries
from models import AccountType


class AddAccountFormWidget(QWidget):
    saved = pyqtSignal()
    cancelled = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)

        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("e.g. HDFC Salary, Cash Wallet, ICICI Credit Card")

        self.type_combo = QComboBox()
        self.type_combo.addItems([t.value for t in AccountType])
        self.type_combo.currentTextChanged.connect(self._on_type_changed)

        self.balance_edit = QLineEdit("0.00")

        self.helper_label = QLabel("")
        self.helper_label.setStyleSheet("color: #10B981; font-size: 12px;")
        self.helper_label.setWordWrap(True)

        form = QFormLayout()
        form.setContentsMargins(0, 0, 0, 0)
        form.setSpacing(10)
        form.addRow("Name", self.name_edit)
        form.addRow("Type", self.type_combo)
        form.addRow("Initial (₹)", self.balance_edit)
        form.addRow("", self.helper_label)

        btn_box = QHBoxLayout()
        self.save_btn = QPushButton("Save Account")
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

        self._on_type_changed(self.type_combo.currentText())

    def _on_type_changed(self, type_text: str):
        if type_text == AccountType.CREDIT_CARD.value:
            self.helper_label.setText("💡 Credit Card: Enter existing debt as negative (e.g. -5000).")
        else:
            self.helper_label.setText("💡 Savings/Bank: Enter current available balance.")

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


class AddAccountDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Add Account")
        self.resize(340, 260)
        layout = QVBoxLayout(self)
        self.form = AddAccountFormWidget(self)
        self.form.saved.connect(self.accept)
        self.form.cancelled.connect(self.reject)
        layout.addWidget(self.form)
