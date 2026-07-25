from PyQt6.QtWidgets import (
    QDialog, QFormLayout, QComboBox, QLineEdit, QLabel, QDialogButtonBox, QFrame, QVBoxLayout
)
from db import queries


class BalanceCheckDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Balance Check")
        self.setMinimumWidth(380)

        self.accounts = queries.list_accounts()

        self.account_combo = QComboBox()
        for acc in self.accounts:
            self.account_combo.addItem(f"{acc.name} ({acc.type})", acc.id)

        self.actual_edit = QLineEdit()
        self.actual_edit.setPlaceholderText("Enter actual statement / app balance")
        self.actual_edit.textChanged.connect(self._recalculate)

        # Analysis Card
        self.card = QFrame()
        self.card.setFrameShape(QFrame.Shape.StyledPanel)
        card_layout = QVBoxLayout(self.card)

        self.calc_label = QLabel("Calculated Ledger Balance: ₹0.00")
        self.delta_label = QLabel("Delta: ₹0.00")
        self.status_label = QLabel("Enter actual balance above to run check.")
        self.status_label.setWordWrap(True)

        card_layout.addWidget(self.calc_label)
        card_layout.addWidget(self.delta_label)
        card_layout.addWidget(self.status_label)

        form = QFormLayout(self)
        form.addRow("Select Account", self.account_combo)
        form.addRow("Actual Statement Balance", self.actual_edit)
        form.addRow("Discrepancy Analysis", self.card)

        self.account_combo.currentIndexChanged.connect(self._recalculate)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)

        if self.accounts:
            self._recalculate()

    def _recalculate(self):
        if not self.accounts:
            return
        acc_id = self.account_combo.currentData()
        actual_text = self.actual_edit.text().strip()

        calc_bal = queries.get_account_balance(acc_id)
        self.calc_label.setText(f"Calculated Ledger Balance: <b>₹{calc_bal:,.2f}</b>")

        if not actual_text:
            self.delta_label.setText("Delta: —")
            self.status_label.setText("Type in your bank/cash statement balance to compare.")
            self.card.setStyleSheet("background-color: #F8F9FA; padding: 10px; border-radius: 5px;")
            return

        try:
            actual = float(actual_text)
        except ValueError:
            self.delta_label.setText("Delta: Invalid number")
            self.status_label.setText("Please enter a valid numerical balance.")
            self.card.setStyleSheet("background-color: #FFF5F5; padding: 10px; border-radius: 5px;")
            return

        res = queries.balance_check(acc_id, actual)
        delta = res["delta"]

        if abs(delta) < 0.01:
            self.delta_label.setText("Delta: <b>₹0.00</b> (Perfect Match!)")
            self.status_label.setText("✅ Ledger matches your bank statement perfectly.")
            self.card.setStyleSheet("background-color: #E6FCF5; padding: 10px; border-radius: 5px;")
        elif delta > 0:
            self.delta_label.setText(f"Delta: <b style='color:#1971C2;'>+₹{delta:,.2f} Surplus</b>")
            self.status_label.setText("💡 Statement has more funds than logged in Kuber (possible unlogged income or missing transaction).")
            self.card.setStyleSheet("background-color: #E7F5FF; padding: 10px; border-radius: 5px;")
        else:
            self.delta_label.setText(f"Delta: <b style='color:#E03131;'>-₹{abs(delta):,.2f} Discrepancy</b>")
            self.status_label.setText("⚠️ Statement has less funds than logged in Kuber (possible missing expense or double-entry).")
            self.card.setStyleSheet("background-color: #FFF5F5; padding: 10px; border-radius: 5px;")
