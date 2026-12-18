from datetime import date
from PyQt6.QtWidgets import (
    QDialog, QFormLayout, QLineEdit, QDialogButtonBox, QMessageBox,
    QComboBox, QCheckBox, QLabel, QVBoxLayout, QHBoxLayout, QPushButton
)
from PyQt6.QtCore import Qt
from db import queries
from models import EventType, Allocation
from ui.asset_dialog import ASSET_TYPES
from utils.asset_calculations import (
    calculate_maturity_value,
    is_interest_bearing_asset,
    is_stock_asset,
)


class UpdateAssetValueDialog(QDialog):
    def __init__(self, asset, parent=None):
        super().__init__(parent)
        self.asset = asset
        self.setWindowTitle(f"Update Value — {asset.name}")
        self.setMinimumWidth(300)

        self.value_edit = QLineEdit(str(asset.current_value))

        form = QFormLayout(self)
        form.addRow("Current value", self.value_edit)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._on_save)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)

    def _on_save(self):
        try:
            new_value = float(self.value_edit.text())
        except ValueError:
            QMessageBox.warning(self, "Invalid amount", "Enter a numeric value.")
            return
        queries.update_asset_value(self.asset.id, new_value)
        self.accept()


class EditAssetDialog(QDialog):
    def __init__(self, asset, parent=None):
        super().__init__(parent)
        self.asset = asset
        self.setWindowTitle(f"Edit Asset — {asset.name}")
        self.setMinimumWidth(380)

        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        self.form = QFormLayout()
        self.form.setSpacing(10)

        self.name_edit = QLineEdit(asset.name)

        self.type_combo = QComboBox()
        types = list(ASSET_TYPES)
        for t in types:
            self.type_combo.addItem(t)
        if asset.type in types:
            self.type_combo.setCurrentText(asset.type)
        else:
            self.type_combo.addItem(asset.type)
            self.type_combo.setCurrentText(asset.type)

        self.purchase_edit = QLineEdit(str(asset.purchase_value))
        self.current_edit = QLineEdit(str(asset.current_value))
        self.quantity_edit = QLineEdit(
            "" if asset.quantity is None else f"{asset.quantity:g}"
        )
        self.quantity_edit.setPlaceholderText("Number of shares or units")
        self.interest_rate_edit = QLineEdit(
            "" if asset.interest_rate is None else f"{asset.interest_rate:g}"
        )
        self.interest_rate_edit.setPlaceholderText("Annual interest rate (%)")
        self.compound_interest_check = QCheckBox("Use quarterly compounding")
        self.compound_interest_check.setChecked(bool(asset.compound_interest))
        self.type_combo.currentTextChanged.connect(self._on_asset_type_changed)

        self.form.addRow("Asset Name:", self.name_edit)
        self.form.addRow("Asset Type:", self.type_combo)
        self.form.addRow("Quantity (shares):", self.quantity_edit)
        self.form.addRow("Invested Cost (₹):", self.purchase_edit)
        self.form.addRow("Current Value (₹):", self.current_edit)
        self.form.addRow("Annual Interest (%):", self.interest_rate_edit)
        self.form.addRow("Interest Calculation:", self.compound_interest_check)
        self._on_asset_type_changed(self.type_combo.currentText())

        layout.addLayout(self.form)

        btn_box = QHBoxLayout()
        cancel_btn = QPushButton("Cancel")
        cancel_btn.setObjectName("QuietButton")
        cancel_btn.clicked.connect(self.reject)

        save_btn = QPushButton("Save Changes")
        save_btn.setObjectName("PrimaryButton")
        save_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        save_btn.clicked.connect(self._on_save)

        btn_box.addStretch()
        btn_box.addWidget(cancel_btn)
        btn_box.addWidget(save_btn)
        layout.addLayout(btn_box)

    def _set_field_visible(self, form: QFormLayout, field, visible: bool):
        label = form.labelForField(field)
        if label:
            label.setVisible(visible)
        field.setVisible(visible)

    def _on_asset_type_changed(self, asset_type: str):
        self._set_field_visible(self.form, self.quantity_edit, is_stock_asset(asset_type))
        show_interest = is_interest_bearing_asset(asset_type)
        self._set_field_visible(self.form, self.interest_rate_edit, show_interest)
        self._set_field_visible(self.form, self.compound_interest_check, show_interest)

    def _on_save(self):
        name = self.name_edit.text().strip()
        if not name:
            QMessageBox.warning(self, "Invalid Name", "Asset name cannot be empty.")
            return

        try:
            purchase_val = float(self.purchase_edit.text().strip())
            current_val = float(self.current_edit.text().strip())
            if purchase_val < 0 or current_val < 0:
                raise ValueError
        except ValueError:
            QMessageBox.warning(self, "Invalid Amount", "Enter valid non-negative numeric amounts.")
            return

        asset_type = self.type_combo.currentText()
        quantity = self.asset.quantity
        if is_stock_asset(asset_type):
            quantity_text = self.quantity_edit.text().strip()
            if quantity_text:
                try:
                    quantity = float(quantity_text)
                    if quantity <= 0:
                        raise ValueError
                except ValueError:
                    QMessageBox.warning(self, "Invalid Quantity", "Enter a positive number of shares or units.")
                    return
            else:
                quantity = None

        interest_rate = self.asset.interest_rate
        compound_interest = bool(self.asset.compound_interest)
        if is_interest_bearing_asset(asset_type):
            interest_rate_text = self.interest_rate_edit.text().strip()
            if interest_rate_text:
                try:
                    interest_rate = float(interest_rate_text)
                    if interest_rate < 0:
                        raise ValueError
                except ValueError:
                    QMessageBox.warning(self, "Invalid Interest Rate", "Enter a non-negative annual interest rate.")
                    return
            else:
                interest_rate = None
            compound_interest = self.compound_interest_check.isChecked()

        queries.update_asset_details(
            self.asset.id,
            name,
            asset_type,
            purchase_val,
            current_val,
            quantity=quantity,
            interest_rate=interest_rate,
            compound_interest=compound_interest,
        )
        self.accept()


class SellAssetDialog(QDialog):
    def __init__(self, asset, parent=None):
        super().__init__(parent)
        self.asset = asset
        self.setWindowTitle(f"Sell / Redeem Asset — {asset.name}")
        self.setMinimumWidth(380)

        self.accounts = queries.list_accounts()

        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        info_lbl = QLabel(
            f"<b>Asset:</b> {asset.name} ({asset.type})<br>"
            f"<b>Invested Cost:</b> ₹{asset.purchase_value:,.2f}<br>"
            f"<b>Current Valuation:</b> ₹{asset.current_value:,.2f}"
        )
        info_lbl.setStyleSheet("color: #8892B0; font-size: 13px; background: #16201A; padding: 10px; border-radius: 6px;")
        layout.addWidget(info_lbl)

        form = QFormLayout()
        form.setSpacing(10)

        self.account_combo = QComboBox()
        for acc in self.accounts:
            self.account_combo.addItem(f"{acc.name} (₹{queries.get_account_balance(acc.id):,.2f})", acc.id)

        estimated_maturity_value = None
        if is_interest_bearing_asset(asset.type) and asset.interest_rate is not None:
            estimated_maturity_value = calculate_maturity_value(
                principal=asset.purchase_value,
                annual_interest_rate=asset.interest_rate,
                start_date=asset.purchase_date,
                end_date=date.today(),
                compound_interest=bool(asset.compound_interest),
            )
        initial_amount = (
            estimated_maturity_value
            if estimated_maturity_value is not None
            else asset.current_value
        )
        self.amount_edit = QLineEdit(f"{initial_amount:.2f}")
        self.amount_edit.setPlaceholderText("Final sale or maturity proceeds")

        self.notes_edit = QLineEdit(f"Sold / redeemed asset: {asset.name}")

        form.addRow("Deposit To Account:", self.account_combo)
        amount_label = (
            "Estimated Maturity Amount (₹):"
            if estimated_maturity_value is not None
            else "Sale / Maturity Amount (₹):"
        )
        form.addRow(amount_label, self.amount_edit)
        form.addRow("Notes:", self.notes_edit)
        layout.addLayout(form)

        btn_box = QHBoxLayout()
        cancel_btn = QPushButton("Cancel")
        cancel_btn.setObjectName("QuietButton")
        cancel_btn.clicked.connect(self.reject)

        self.confirm_btn = QPushButton("Confirm Sale & Deposit Proceeds")
        self.confirm_btn.setObjectName("PrimaryButton")
        self.confirm_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.confirm_btn.clicked.connect(self._on_confirm)

        btn_box.addStretch()
        btn_box.addWidget(cancel_btn)
        btn_box.addWidget(self.confirm_btn)
        layout.addLayout(btn_box)

    def _on_confirm(self):
        if self.account_combo.count() == 0:
            QMessageBox.warning(self, "No Accounts", "You must have a Bank/Wallet account to deposit sale proceeds into.")
            return

        try:
            sale_amount = float(self.amount_edit.text().strip())
            if sale_amount < 0:
                raise ValueError
        except ValueError:
            QMessageBox.warning(self, "Invalid Amount", "Enter a valid positive numeric sale amount.")
            return

        account_id = self.account_combo.currentData()
        notes = self.notes_edit.text().strip()

        # Execute smart liquidation separating principal return from net profit income
        res = queries.liquidate_asset(
            asset_id=self.asset.id,
            account_id=account_id,
            sale_amount=sale_amount,
            notes=notes
        )

        principal = res["principal_returned"]
        gain = res["net_gain"]

        gain_info = f"\n• Net Profit Earned (Income): ₹{gain:,.2f}" if gain > 0 else ""

        QMessageBox.information(
            self, "Asset Sold & Liquidated",
            f"Successfully liquidated '{self.asset.name}' and deposited ₹{sale_amount:,.2f} into your account.\n\n"
            f"Breakdown:\n"
            f"• Principal Returned (Transfer): ₹{principal:,.2f}{gain_info}"
        )
        self.accept()
