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

        # 1. Create Income transaction in Ledger depositing proceeds into selected account
        queries.add_detailed_event(
            account_id=account_id,
            event_date=date.today(),
            event_type=EventType.INCOME,
            total_amount=sale_amount,
            merchant_name=f"Asset Liquidation ({self.asset.type})",
            notes=notes,
            allocations_list=[{
                "account_id": account_id,
                "amount": sale_amount
            }]
        )

        # 2. Liquidate / close the asset by deleting it from active portfolio
        queries.delete_asset(self.asset.id)

        QMessageBox.information(
            self, "Asset Sold & Liquidated",
            f"Successfully deposited ₹{sale_amount:,.2f} into your account and liquidated '{self.asset.name}' from active assets."
        )
        self.accept()
