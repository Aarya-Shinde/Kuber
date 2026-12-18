from PyQt6.QtWidgets import (
    QDialog, QLineEdit, QComboBox, QSpinBox, QVBoxLayout, QMessageBox
)
from db import queries
from models import EventType
from ui.dialog_components import FormComponent


class AddRecurringBillDialog(QDialog):
    def __init__(self, parent=None, bill_id: int | None = None):
        super().__init__(parent)
        self.bill_id = bill_id
        title = "Edit Recurring Bill / Subscription" if bill_id else "Add Recurring Bill / Subscription"
        self.setWindowTitle(title)
        self.setMinimumWidth(340)

        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("e.g. Rent, Netflix, Wi-Fi, HDFC SIP")

        self.amount_edit = QLineEdit()
        self.amount_edit.setPlaceholderText("Monthly Amount (e.g. 15000)")

        self.due_day_spin = QSpinBox()
        self.due_day_spin.setRange(1, 31)
        self.due_day_spin.setValue(1)

        self.accounts = queries.list_accounts()
        self.account_combo = QComboBox()
        for acc in self.accounts:
            self.account_combo.addItem(acc.name, acc.id)

        self.categories = queries.list_categories_tree()
        self.category_combo = QComboBox()
        for cat in self.categories:
            indent = "  " * cat["depth"]
            self.category_combo.addItem(f"{indent}{cat['name']}", cat["id"])

        self.assets = queries.list_assets()
        self.asset_combo = QComboBox()
        for asset in self.assets:
            self.asset_combo.addItem(f"{asset.name} ({asset.type})", asset.id)

        self.type_combo = QComboBox()
        self.type_combo.addItem("Expense", EventType.EXPENSE)
        self.type_combo.addItem("Investment (SIP)", EventType.INVESTMENT)
        self.type_combo.currentIndexChanged.connect(self._on_type_changed)

        self.form_component = FormComponent(
            self,
            save_label="Save",
            button_style="standard",
        )
        self.form_component.submit_requested.connect(self._on_save)
        self.form_component.cancelled.connect(self.reject)
        self.form = self.form_component.form
        layout = QVBoxLayout(self)
        layout.addWidget(self.form_component)

        self.form.addRow("Bill / Commitment Name", self.name_edit)
        self.form.addRow("Monthly Amount (₹)", self.amount_edit)
        self.form.addRow("Due Day of Month", self.due_day_spin)
        self.form.addRow("Payment Account", self.account_combo)
        self.category_row_label = "Category"
        self.form.addRow(self.category_row_label, self.category_combo)
        self.asset_row_label = "Target Asset (SIP)"
        self.form.addRow(self.asset_row_label, self.asset_combo)
        self.form.addRow("Commitment Type", self.type_combo)

        # Pre-populate if editing
        if self.bill_id:
            bill = queries.get_recurring_bill_by_id(self.bill_id)
            if bill:
                self.name_edit.setText(bill["name"])
                self.amount_edit.setText(str(bill["amount"]))
                self.due_day_spin.setValue(bill["due_day"])
                
                idx = self.account_combo.findData(bill["account_id"])
                if idx >= 0: self.account_combo.setCurrentIndex(idx)
                
                if bill["category_id"]:
                    idx_cat = self.category_combo.findData(bill["category_id"])
                    if idx_cat >= 0: self.category_combo.setCurrentIndex(idx_cat)
                    
                if bill["asset_id"]:
                    idx_ast = self.asset_combo.findData(bill["asset_id"])
                    if idx_ast >= 0: self.asset_combo.setCurrentIndex(idx_ast)
                    
                ev_t = EventType.INVESTMENT if bill["event_type"] == "Investment" else EventType.EXPENSE
                idx_t = self.type_combo.findData(ev_t)
                if idx_t >= 0: self.type_combo.setCurrentIndex(idx_t)

        self._on_type_changed()

    def _on_type_changed(self):
        is_inv = (self.type_combo.currentData() == EventType.INVESTMENT)
        self._set_row_visible(self.category_combo, not is_inv)
        self._set_row_visible(self.asset_combo, is_inv)

    def _set_row_visible(self, field, visible: bool):
        widget = self.form.labelForField(field)
        if widget:
            widget.setVisible(visible)
        field.setVisible(visible)

    def _on_save(self):
        name = self.name_edit.text().strip()
        if not name:
            QMessageBox.warning(self, "Name required", "Enter a name for the subscription/bill.")
            return

        try:
            amount = float(self.amount_edit.text())
            if amount <= 0:
                raise ValueError
        except ValueError:
            QMessageBox.warning(self, "Invalid amount", "Enter a positive numerical amount.")
            return

        if self.account_combo.count() == 0:
            QMessageBox.warning(self, "Account required", "Create an account first.")
            return

        due_day = self.due_day_spin.value()
        acc_id = self.account_combo.currentData()
        event_type = self.type_combo.currentData()
        cat_id = None
        asset_id = None
        if event_type == EventType.INVESTMENT:
            asset_id = self.asset_combo.currentData() if self.asset_combo.count() > 0 else None
        else:
            cat_id = self.category_combo.currentData() if self.category_combo.count() > 0 else None

        if self.bill_id:
            queries.update_recurring_bill(
                bill_id=self.bill_id,
                name=name,
                amount=amount,
                due_day=due_day,
                account_id=acc_id,
                category_id=cat_id,
                asset_id=asset_id,
                event_type=event_type
            )
        else:
            queries.add_recurring_bill(
                name=name,
                amount=amount,
                due_day=due_day,
                account_id=acc_id,
                category_id=cat_id,
                asset_id=asset_id,
                event_type=event_type
            )
        self.accept()
