from datetime import date as date_cls
from PyQt6.QtWidgets import (
    QWidget, QFormLayout, QLineEdit, QComboBox, QDateEdit, QCheckBox, QPushButton,
    QHBoxLayout, QMessageBox, QDialog, QVBoxLayout
)
from PyQt6.QtCore import QDate, pyqtSignal
from db import queries
from models import EventType
from utils.asset_calculations import is_interest_bearing_asset, is_stock_asset

ASSET_TYPES = [
    "Fixed Deposit (FD)",
    "Recurring Deposit (RD)",
    "Mutual Funds",
    "Stocks / Equity",
    "Gold (Physical / SGB / ETF)",
    "Public Provident Fund (PPF)",
    "Employees' Provident Fund (EPF)",
    "National Pension System (NPS)",
    "Real Estate / Property",
    "Bonds / Debentures",
    "Small Savings / NSC / KVP",
    "Crypto / Digital Assets",
    "Other / Custom"
]


class AddAssetFormWidget(QWidget):
    saved = pyqtSignal()
    cancelled = pyqtSignal()

    def __init__(self, parent=None, show_funding_source=True):
        super().__init__(parent)
        self.show_funding_source = show_funding_source

        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("e.g. Gold coins, Axis Bluechip Fund")

        self.type_combo = QComboBox()
        self.type_combo.addItems(ASSET_TYPES)
        self.type_combo.currentTextChanged.connect(self._on_asset_type_changed)

        self.purchase_value_edit = QLineEdit()
        self.purchase_value_edit.setPlaceholderText("What you paid")

        self.quantity_edit = QLineEdit()
        self.quantity_edit.setPlaceholderText("Number of shares or units")

        self.interest_rate_edit = QLineEdit()
        self.interest_rate_edit.setPlaceholderText("Annual interest rate (e.g. 7.25)")
        self.compound_interest_check = QCheckBox("Use quarterly compounding")

        self.purchase_date_edit = QDateEdit(QDate.currentDate())
        self.purchase_date_edit.setCalendarPopup(True)

        self.current_value_edit = QLineEdit()
        self.current_value_edit.setPlaceholderText("Blank = match purchase value")

        self.accounts = queries.list_accounts()
        self.funding_combo = QComboBox()
        self.funding_combo.addItems([
            "Historical / Existing Asset (No Bank Deduction)",
            "Paid Today from Bank Account (Deduct from Bank Balance)"
        ])
        self.funding_combo.currentIndexChanged.connect(self._on_funding_changed)

        self.account_combo = QComboBox()
        for acc in self.accounts:
            self.account_combo.addItem(f"{acc.name} (₹{queries.get_account_balance(acc.id):,.2f})", acc.id)

        self.form = QFormLayout()
        self.form.setContentsMargins(0, 0, 0, 0)
        self.form.setSpacing(8)
        self.form.addRow("Name", self.name_edit)
        self.form.addRow("Type", self.type_combo)
        self.form.addRow("Quantity (shares)", self.quantity_edit)
        self.form.addRow("Purchase (₹)", self.purchase_value_edit)
        self.form.addRow("Date", self.purchase_date_edit)
        self.form.addRow("Current (₹)", self.current_value_edit)
        self.form.addRow("Annual Interest (%)", self.interest_rate_edit)
        self.form.addRow("Interest Calculation", self.compound_interest_check)
        self._on_asset_type_changed(self.type_combo.currentText())

        if self.show_funding_source:
            self.form.addRow("Funding:", self.funding_combo)
            self.account_row_label = "From Account:"
            self.form.addRow(self.account_row_label, self.account_combo)
            self._set_account_row_visible(False)

        btn_box = QHBoxLayout()
        self.save_btn = QPushButton("Save Asset")
        self.save_btn.setObjectName("PrimaryButton")
        self.save_btn.clicked.connect(self._on_save)

        cancel_btn = QPushButton("Cancel")
        cancel_btn.setObjectName("QuietButton")
        cancel_btn.clicked.connect(lambda: self.cancelled.emit())

        btn_box.addWidget(cancel_btn)
        btn_box.addWidget(self.save_btn)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addLayout(self.form)
        layout.addSpacing(10)
        layout.addLayout(btn_box)

    def _set_field_visible(self, field, visible: bool):
        label = self.form.labelForField(field)
        if label:
            label.setVisible(visible)
        field.setVisible(visible)

    def _on_asset_type_changed(self, asset_type: str):
        self._set_field_visible(self.quantity_edit, is_stock_asset(asset_type))
        show_interest = is_interest_bearing_asset(asset_type)
        self._set_field_visible(self.interest_rate_edit, show_interest)
        self._set_field_visible(self.compound_interest_check, show_interest)

    def _on_funding_changed(self, index: int):
        self._set_account_row_visible(index == 1)

    def _set_account_row_visible(self, visible: bool):
        if not hasattr(self, 'account_row_label'):
            return
        widget = self.form.labelForField(self.account_combo)
        if widget:
            widget.setVisible(visible)
        self.account_combo.setVisible(visible)

    def reset_fields(self):
        self.name_edit.clear()
        self.purchase_value_edit.clear()
        self.quantity_edit.clear()
        self.interest_rate_edit.clear()
        self.compound_interest_check.setChecked(False)
        self.current_value_edit.clear()
        self.purchase_date_edit.setDate(QDate.currentDate())
        if self.show_funding_source:
            self.funding_combo.setCurrentIndex(0)
            self._set_account_row_visible(False)
        self.save_btn.setEnabled(True)

    def _on_save(self):
        name = self.name_edit.text().strip()
        if not name:
            QMessageBox.warning(self, "Name required", "Give the asset a name.")
            return

        try:
            purchase_value = float(self.purchase_value_edit.text())
            if purchase_value <= 0:
                raise ValueError
        except ValueError:
            QMessageBox.warning(self, "Invalid purchase value", "Enter a positive numeric purchase value (> 0).")
            return

        current_value_text = self.current_value_edit.text().strip()
        if current_value_text:
            try:
                current_value = float(current_value_text)
            except ValueError:
                QMessageBox.warning(self, "Invalid current value", "Enter a numeric current value.")
                return
        else:
            current_value = purchase_value

        quantity = None
        if is_stock_asset(self.type_combo.currentText()):
            quantity_text = self.quantity_edit.text().strip()
            if quantity_text:
                try:
                    quantity = float(quantity_text)
                    if quantity <= 0:
                        raise ValueError
                except ValueError:
                    QMessageBox.warning(self, "Invalid quantity", "Enter a positive number of shares or units.")
                    return

        interest_rate = None
        compound_interest = False
        if is_interest_bearing_asset(self.type_combo.currentText()):
            interest_rate_text = self.interest_rate_edit.text().strip()
            try:
                interest_rate = float(interest_rate_text)
                if interest_rate < 0:
                    raise ValueError
            except ValueError:
                QMessageBox.warning(self, "Invalid interest rate", "Enter a non-negative annual interest rate.")
                return
            compound_interest = self.compound_interest_check.isChecked()

        p_date = self.purchase_date_edit.date().toPyDate()

        funding_index = 0
        account_id = None
        if self.show_funding_source:
            funding_index = self.funding_combo.currentIndex()
            if funding_index == 1:
                if self.account_combo.count() == 0:
                    QMessageBox.warning(self, "No Accounts", "You must create a Bank/Wallet account first in the Accounts tab.")
                    return
                account_id = self.account_combo.currentData()

        self.save_btn.setEnabled(False)
        try:
            if funding_index == 1 and account_id is not None:
                # To prevent double counting when add_event runs, we create the asset with purchase_value=0
                # and current_value=(current_value - purchase_value). When add_event runs with asset_id,
                # it will add purchase_value to both purchase_value and current_value!
                initial_pv = 0.0
                initial_cv = current_value - purchase_value
                asset_id = queries.add_asset(
                    name=name,
                    asset_type=self.type_combo.currentText(),
                    purchase_value=initial_pv,
                    purchase_date=p_date,
                    current_value=initial_cv,
                    quantity=quantity,
                    interest_rate=interest_rate,
                    compound_interest=compound_interest,
                )
                queries.add_detailed_event(
                    account_id=account_id,
                    event_date=p_date,
                    event_type=EventType.INVESTMENT,
                    total_amount=purchase_value,
                    merchant_name=f"Investment: {name}",
                    notes=f"Paid from bank account for asset '{name}'",
                    allocations_list=[{
                        "account_id": account_id,
                        "asset_id": asset_id,
                        "amount": purchase_value
                    }]
                )
            else:
                queries.add_asset(
                    name=name,
                    asset_type=self.type_combo.currentText(),
                    purchase_value=purchase_value,
                    purchase_date=p_date,
                    current_value=current_value,
                    quantity=quantity,
                    interest_rate=interest_rate,
                    compound_interest=compound_interest,
                )
            self.saved.emit()
        except Exception as err:
            QMessageBox.warning(self, "Error Saving Asset", str(err))
            self.save_btn.setEnabled(True)


class AddAssetDialog(QDialog):
    def __init__(self, parent=None, show_funding_source=True):
        super().__init__(parent)
        self.setWindowTitle("Add Asset")
        self.resize(360, 320)
        layout = QVBoxLayout(self)
        self.form = AddAssetFormWidget(self, show_funding_source=show_funding_source)
        self.form.saved.connect(self.accept)
        self.form.cancelled.connect(self.reject)
        layout.addWidget(self.form)

