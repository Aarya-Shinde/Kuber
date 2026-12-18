from PyQt6.QtWidgets import (
    QDialog, QComboBox, QLineEdit, QLabel, QFrame, QVBoxLayout
)
from db import queries
from ui.dialog_components import FormComponent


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

        self.form_component = FormComponent(
            self,
            action_mode="close",
        )
        self.form_component.cancelled.connect(self.reject)
        form = self.form_component.form
        layout = QVBoxLayout(self)
        layout.addWidget(self.form_component)

        form.addRow("Select Account", self.account_combo)
        form.addRow("Actual Statement Balance", self.actual_edit)
        form.addRow("Discrepancy Analysis", self.card)

        self.account_combo.currentIndexChanged.connect(self._recalculate)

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
            self.card.setStyleSheet("background-color: #121815; border: 1px solid #1B2620; padding: 10px; border-radius: 5px;")
            return

        try:
            actual = float(actual_text)
        except ValueError:
            self.delta_label.setText("Delta: Invalid number")
            self.status_label.setText("Please enter a valid numerical balance.")
            self.card.setStyleSheet("background-color: #2A0E13; border: 1px solid #4A1B23; padding: 10px; border-radius: 5px;")
            return

        res = queries.balance_check(acc_id, actual)
        delta = res["delta"]

        if abs(delta) < 0.01:
            self.delta_label.setText("Delta: <b style='color:#10B981;'>₹0.00</b> (Perfect Match!)")
            self.status_label.setText("<span style='color:#E5E7EB;'>Ledger matches your bank statement perfectly.</span>")
            self.card.setStyleSheet("background-color: #0C2318; border: 1px solid #1B3B2B; padding: 10px; border-radius: 5px;")
        elif delta > 0:
            self.delta_label.setText(f"Delta: <b style='color:#38BDF8;'>+₹{delta:,.2f} Surplus</b>")
            self.status_label.setText("<span style='color:#E5E7EB;'>Statement has more funds than logged in Kuber (possible unlogged income or missing transaction).</span>")
            self.card.setStyleSheet("background-color: #0A1C2E; border: 1px solid #16324D; padding: 10px; border-radius: 5px;")
        else:
            self.delta_label.setText(f"Delta: <b style='color:#EF4444;'>-₹{abs(delta):,.2f} Discrepancy</b>")
            self.status_label.setText("<span style='color:#E5E7EB;'>Statement has less funds than logged in Kuber (possible missing expense or double-entry).</span>")
            self.card.setStyleSheet("background-color: #2A0E13; border: 1px solid #4A1B23; padding: 10px; border-radius: 5px;")
