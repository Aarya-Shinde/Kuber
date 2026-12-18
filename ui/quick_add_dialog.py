"""
Quick Add dialog. Fields shown/hidden based on event type:
  Expense/Income -> account + category
  Transfer       -> account (source) + to_account (destination)
  Investment     -> account (source) + asset (destination)
"""
from datetime import date as date_cls

from PyQt6.QtWidgets import (
    QDialog, QComboBox, QLineEdit, QDateEdit, QVBoxLayout, QMessageBox
)
from PyQt6.QtCore import QDate

from db import queries
from models import EventType
from ui.dialog_components import FormComponent


class QuickAddDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Quick Add")
        self.setMinimumWidth(360)

        self.accounts = queries.list_accounts()
        self.categories = queries.list_categories_tree()
        self.assets = queries.list_assets()

        self.type_combo = QComboBox()
        self.type_combo.addItems([t.value for t in EventType])
        self.type_combo.currentTextChanged.connect(self._on_type_changed)

        self.date_edit = QDateEdit(QDate.currentDate())
        self.date_edit.setCalendarPopup(True)

        self.amount_edit = QLineEdit()
        self.amount_edit.setPlaceholderText("0.00")

        self.account_combo = QComboBox()
        for acc in self.accounts:
            self.account_combo.addItem(acc.name, acc.id)

        self.to_account_combo = QComboBox()
        for acc in self.accounts:
            self.to_account_combo.addItem(acc.name, acc.id)

        self.category_combo = QComboBox()
        self.category_combo.addItem("(none)", None)
        for cat in self.categories:
            indent = "    " * cat["depth"]
            self.category_combo.addItem(f"{indent}{cat['name']}", cat["id"])

        self.asset_combo = QComboBox()
        for asset in self.assets:
            self.asset_combo.addItem(f"{asset.name} ({asset.type})", asset.id)

        self.merchant_row_label = "Merchant / Person"
        self.merchant_edit = QLineEdit()
        self.merchant_edit.setPlaceholderText("e.g. Swiggy, Dad, Company Name")

        self.notes_edit = QLineEdit()
        self.notes_edit.setPlaceholderText("Optional details")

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

        form.addRow("Type", self.type_combo)
        form.addRow("Date", self.date_edit)
        form.addRow("Amount", self.amount_edit)
        form.addRow("Account", self.account_combo)

        self.to_account_row_label = "To Account"
        form.addRow(self.to_account_row_label, self.to_account_combo)

        self.category_row_label = "Category"
        form.addRow(self.category_row_label, self.category_combo)

        self.asset_row_label = "Asset"
        form.addRow(self.asset_row_label, self.asset_combo)

        form.addRow(self.merchant_row_label, self.merchant_edit)
        form.addRow("Notes", self.notes_edit)
        self._form = form

        self._optional_fields = {
            self.to_account_row_label: self.to_account_combo,
            self.category_row_label: self.category_combo,
            self.asset_row_label: self.asset_combo,
        }

        self._on_type_changed(self.type_combo.currentText())

    def _set_row_visible(self, label: str, visible: bool):
        field = self._optional_fields[label]
        widget = self._form.labelForField(field)
        if widget:
            widget.setVisible(visible)
        field.setVisible(visible)

    def _on_type_changed(self, type_text: str):
        is_transfer = type_text == EventType.TRANSFER.value
        is_investment = type_text == EventType.INVESTMENT.value
        is_income = type_text == EventType.INCOME.value

        self._set_row_visible(self.to_account_row_label, is_transfer)
        self._set_row_visible(self.category_row_label, not is_transfer and not is_investment)
        self._set_row_visible(self.asset_row_label, is_investment)

        # Dynamic label & placeholder update for Person / Source / Merchant
        merchant_widget = self._form.labelForField(self.merchant_edit)
        if is_income:
            if merchant_widget:
                merchant_widget.setText("From (Person / Source)")
            self.merchant_edit.setPlaceholderText("e.g. Dad, Mom, Company Name")
        elif is_transfer:
            if merchant_widget:
                merchant_widget.setText("Initiated By / Details")
            self.merchant_edit.setPlaceholderText("e.g. Self, Parent transfer")
        elif is_investment:
            if merchant_widget:
                merchant_widget.setText("Platform / Broker")
            self.merchant_edit.setPlaceholderText("e.g. Zerodha, Groww, Direct")
        else:  # Expense
            if merchant_widget:
                merchant_widget.setText("To (Merchant / Person)")
            self.merchant_edit.setPlaceholderText("e.g. Swiggy, Sister, Landlord")

        if is_investment and self.asset_combo.count() == 0:
            QMessageBox.information(
                self, "No assets yet",
                "Add an asset first (Assets tab) before logging an Investment."
            )

    def _on_save(self):
        try:
            amount = float(self.amount_edit.text())
            if amount <= 0:
                raise ValueError
        except ValueError:
            QMessageBox.warning(self, "Invalid amount", "Enter a positive number.")
            return

        if self.account_combo.count() == 0:
            QMessageBox.warning(self, "No accounts", "Create an account first.")
            return

        event_type = EventType(self.type_combo.currentText())
        account_id = self.account_combo.currentData()
        qdate = self.date_edit.date()
        event_date = date_cls(qdate.year(), qdate.month(), qdate.day())

        to_account_id = self.to_account_combo.currentData() if event_type == EventType.TRANSFER else None
        category_id = None
        asset_id = None

        if event_type == EventType.INVESTMENT:
            if self.asset_combo.count() == 0:
                QMessageBox.warning(self, "No assets", "Add an asset first (Assets tab).")
                return
            asset_id = self.asset_combo.currentData()
        elif event_type != EventType.TRANSFER:
            category_id = self.category_combo.currentData()

        merchant_name = self.merchant_edit.text().strip() or None
        notes = self.notes_edit.text().strip() or None

        if event_type == EventType.TRANSFER and to_account_id == account_id:
            QMessageBox.warning(self, "Invalid transfer", "Source and destination must differ.")
            return

        queries.add_quick_event(
            event_date=event_date, event_type=event_type, amount=amount,
            account_id=account_id, category_id=category_id, to_account_id=to_account_id,
            asset_id=asset_id, merchant_name=merchant_name, notes=notes,
        )
        self.accept()
