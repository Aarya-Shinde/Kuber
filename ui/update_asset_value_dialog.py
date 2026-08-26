from datetime import date
from PyQt6.QtWidgets import (
    QDialog, QFormLayout, QLineEdit, QDialogButtonBox, QMessageBox,
    QComboBox, QLabel, QVBoxLayout, QHBoxLayout, QPushButton
)
from PyQt6.QtCore import Qt
from db import queries
from models import EventType, Allocation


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

        form = QFormLayout()
        form.setSpacing(10)

        self.name_edit = QLineEdit(asset.name)

        self.type_combo = QComboBox()
        types = ["Mutual Fund", "Fixed Deposit", "Stocks / Equity", "Gold / Precious Metals", "Real Estate", "Crypto", "Other"]
        for t in types:
            self.type_combo.addItem(t)
        if asset.type in types:
            self.type_combo.setCurrentText(asset.type)
        else:
            self.type_combo.addItem(asset.type)
            self.type_combo.setCurrentText(asset.type)

        self.purchase_edit = QLineEdit(str(asset.purchase_value))
        self.current_edit = QLineEdit(str(asset.current_value))

        form.addRow("Asset Name:", self.name_edit)
        form.addRow("Asset Type:", self.type_combo)
        form.addRow("Invested Cost (₹):", self.purchase_edit)
        form.addRow("Current Value (₹):", self.current_edit)

        layout.addLayout(form)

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
        queries.update_asset_details(self.asset.id, name, asset_type, purchase_val, current_val)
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

        self.amount_edit = QLineEdit(str(asset.current_value))
        self.amount_edit.setPlaceholderText("Final sale or maturity proceeds")

        self.notes_edit = QLineEdit(f"Sold / redeemed asset: {asset.name}")

        form.addRow("Deposit To Account:", self.account_combo)
        form.addRow("Sale / Maturity Amount (₹):", self.amount_edit)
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
