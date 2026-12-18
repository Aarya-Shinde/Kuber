from datetime import date as date_cls, datetime
from PyQt6.QtWidgets import (
    QDialog, QTabWidget, QWidget, QVBoxLayout, QHBoxLayout,
    QComboBox, QLineEdit, QDateEdit, QDialogButtonBox, QPushButton, QLabel,
    QTableWidget, QTableWidgetItem, QHeaderView, QMessageBox, QGridLayout,
    QCompleter, QSizePolicy
)
from PyQt6.QtCore import QDate, Qt

from db import queries
from models import EventType
from ui.dialog_components import FormComponent
from ui.shortcut_dialog import AddShortcutPresetDialog


class TransactionEntryDialog(QDialog):
    _LAST_ACCOUNT_ID = None
    _LAST_CATEGORY_ID = None

    def __init__(self, parent=None, event_id=None):
        super().__init__(parent)
        self.event_id = event_id
        self.setWindowTitle("Edit Transaction — Kuber" if event_id else "Transaction Entry — Kuber")
        self.resize(580, 540)
        self.setStyleSheet("""
            QDialog {
                background-color: #0E1310;
                color: #E5E7EB;
            }
            QTabWidget::pane {
                border: 1px solid #1C2621;
                background-color: #121815;
                border-radius: 8px;
                margin-top: -1px;
            }
            QTabBar::tab {
                background: #0A0F0D;
                color: #8892B0;
                padding: 10px 18px;
                border: 1px solid #1C2621;
                border-bottom: none;
                border-top-left-radius: 8px;
                border-top-right-radius: 8px;
                margin-right: 4px;
                font-weight: 600;
                font-size: 13px;
            }
            QTabBar::tab:selected {
                background: #121815;
                color: #10B981;
                font-weight: 800;
            }
            QTabBar::tab:hover:!selected {
                background: #16201A;
                color: #FFFFFF;
            }
            QLineEdit, QComboBox, QDateEdit, QSpinBox {
                background-color: #16201A;
                border: 1px solid #23342B;
                border-radius: 6px;
                padding: 6px 10px;
                color: #FFFFFF;
                font-size: 13px;
            }
            QLineEdit:focus, QComboBox:focus, QDateEdit:focus, QSpinBox:focus {
                border: 1px solid #10B981;
                background-color: #1A2620;
            }
            QComboBox::drop-down {
                border: none;
                width: 20px;
            }
            QComboBox QAbstractItemView {
                background-color: #16201A;
                color: #FFFFFF;
                selection-background-color: #10B981;
                selection-color: #000000;
                border: 1px solid #23342B;
            }
            QLabel {
                color: #E5E7EB;
                font-size: 13px;
                font-weight: 500;
            }
            QPushButton {
                background-color: #16201A;
                border: 1px solid #23342B;
                border-radius: 6px;
                padding: 8px 14px;
                color: #E5E7EB;
                font-weight: 600;
            }
            QPushButton:hover {
                background-color: #1A2620;
                color: #FFFFFF;
                border-color: #10B981;
            }
            QPushButton#PrimaryButton {
                background-color: #10B981;
                color: #040605;
                font-weight: bold;
                border: none;
            }
            QPushButton#PrimaryButton:hover {
                background-color: #34D399;
            }
            QTableWidget {
                background-color: #16201A;
                border: 1px solid #23342B;
                border-radius: 6px;
                gridline-color: #23342B;
                color: #FFFFFF;
            }
            QHeaderView::section {
                background-color: #0A0F0D;
                color: #8892B0;
                padding: 6px;
                border: 1px solid #1C2621;
                font-weight: bold;
            }
        """)

        self.tabs = QTabWidget()
        self.tabs.addTab(self._build_mode1_quick_tab(), "Shortcuts & Predictions")
        self.tabs.addTab(self._build_mode2_normal_tab(), "Standard Entry")
        self.tabs.addTab(self._build_mode3_detailed_tab(), "Split & Detailed Entry")

        main_layout = QVBoxLayout(self)
        main_layout.addWidget(self.tabs)

        self.refresh_shortcuts()

        if self.event_id:
            self._load_event_for_edit()
        else:
            self._apply_last_selections()

        # Set default focus on amount input for immediate typing
        if self.tabs.currentIndex() == 0:
            self.quick_amount_edit.setFocus()
        elif self.tabs.currentIndex() == 1:
            self.n_amount_edit.setFocus()

    def _apply_last_selections(self):
        if TransactionEntryDialog._LAST_ACCOUNT_ID:
            idx = self.n_account_combo.findData(TransactionEntryDialog._LAST_ACCOUNT_ID)
            if idx >= 0:
                self.n_account_combo.setCurrentIndex(idx)
            idx_d = self.d_account_combo.findData(TransactionEntryDialog._LAST_ACCOUNT_ID)
            if idx_d >= 0:
                self.d_account_combo.setCurrentIndex(idx_d)

        if TransactionEntryDialog._LAST_CATEGORY_ID:
            idx = self.n_category_combo.findData(TransactionEntryDialog._LAST_CATEGORY_ID)
            if idx >= 0:
                self.n_category_combo.setCurrentIndex(idx)

    def _load_event_for_edit(self):
        if not self.event_id:
            return

        event_data = queries.get_event_by_id(self.event_id)
        if not event_data:
            return

        allocs = event_data.get("allocations", [])
        is_split = len(allocs) > 1

        if is_split:
            self.tabs.setCurrentIndex(2)  # Mode 3: Detailed & Split
            d_parts = [int(x) for x in str(event_data["date"]).split("-")]
            self.d_date_edit.setDate(QDate(d_parts[0], d_parts[1], d_parts[2]))
            self.d_total_amount_edit.setText(str(event_data["amount"]))

            idx = self.d_account_combo.findData(event_data.get("account_id"))
            if idx >= 0:
                self.d_account_combo.setCurrentIndex(idx)

            self.d_merchant_edit.setText(event_data.get("merchant_name", ""))
            self.d_tags_edit.setText(event_data.get("tags", ""))
            self.d_notes_edit.setText(event_data.get("notes", ""))

            self.splits_table.setRowCount(0)
            for alloc in allocs:
                self._add_split_row()
                row = self.splits_table.rowCount() - 1
                combo = self.splits_table.cellWidget(row, 0)
                amt_edit = self.splits_table.cellWidget(row, 1)

                if combo and alloc.get("category_id"):
                    c_idx = combo.findData(alloc["category_id"])
                    if c_idx >= 0:
                        combo.setCurrentIndex(c_idx)
                if amt_edit:
                    amt_edit.setText(str(alloc.get("amount", 0.0)))
        else:
            self.tabs.setCurrentIndex(1)  # Mode 2: Normal Entry
            ev_type = event_data.get("event_type", "Expense")
            idx = self.n_type_combo.findText(ev_type)
            if idx >= 0:
                self.n_type_combo.setCurrentIndex(idx)

            d_parts = [int(x) for x in str(event_data["date"]).split("-")]
            self.n_date_edit.setDate(QDate(d_parts[0], d_parts[1], d_parts[2]))
            self.n_amount_edit.setText(str(event_data["amount"]))

            idx = self.n_account_combo.findData(event_data.get("account_id"))
            if idx >= 0:
                self.n_account_combo.setCurrentIndex(idx)

            if ev_type == EventType.TRANSFER.value and event_data.get("to_account_id"):
                idx = self.n_to_account_combo.findData(event_data["to_account_id"])
                if idx >= 0:
                    self.n_to_account_combo.setCurrentIndex(idx)
            elif ev_type == EventType.INVESTMENT.value and event_data.get("asset_id"):
                idx = self.n_asset_combo.findData(event_data["asset_id"])
                if idx >= 0:
                    self.n_asset_combo.setCurrentIndex(idx)
            elif event_data.get("category_id"):
                idx = self.n_category_combo.findData(event_data["category_id"])
                if idx >= 0:
                    self.n_category_combo.setCurrentIndex(idx)

            self.n_merchant_edit.setText(event_data.get("merchant_name", ""))
            self.n_notes_edit.setText(event_data.get("notes", ""))

    # ==========================================
    # MODE 1: Shortcuts & Smart Predictions
    # ==========================================
    def _build_mode1_quick_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)

        now = datetime.now()
        hour = now.hour
        is_weekend = now.weekday() in (5, 6)

        if is_weekend:
            greeting = "<b>Weekend Mode</b> (Frequent weekend shortcuts)"
        elif 5 <= hour < 12:
            greeting = "<b>Good Morning!</b> (Your usual morning shortcuts)"
        elif 12 <= hour < 17:
            greeting = "<b>Good Afternoon!</b> (Daytime shortcuts)"
        else:
            greeting = "<b>Good Evening!</b> (Evening & grocery shortcuts)"

        self.greeting_label = QLabel(greeting)
        self.greeting_label.setStyleSheet("color: #10B981; font-size: 13px; font-weight: bold; margin-bottom: 5px;")
        layout.addWidget(self.greeting_label)

        header = QHBoxLayout()
        header.addWidget(QLabel("<b>Instant Capture</b> (One-click logging)"))
        header.addStretch()
        add_preset_btn = QPushButton("+ New Shortcut")
        add_preset_btn.setObjectName("PrimaryButton")
        add_preset_btn.clicked.connect(self._open_add_shortcut)
        header.addWidget(add_preset_btn)
        layout.addLayout(header)

        amt_box = QHBoxLayout()
        amt_box.addWidget(QLabel("<b>Amount: ₹</b>"))
        self.quick_amount_edit = QLineEdit()
        self.quick_amount_edit.setPlaceholderText("Enter amount (optional if default/predicted)")
        self.quick_amount_edit.setStyleSheet("font-size: 15px; padding: 6px; font-weight: bold;")
        amt_box.addWidget(self.quick_amount_edit)
        layout.addLayout(amt_box)

        self.shortcuts_container = QWidget()
        self.shortcuts_grid = QGridLayout(self.shortcuts_container)
        self.shortcuts_grid.setSpacing(10)
        layout.addWidget(self.shortcuts_container)
        layout.addStretch()

        return tab

    def refresh_shortcuts(self):
        while self.shortcuts_grid.count():
            item = self.shortcuts_grid.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        presets = queries.list_shortcut_presets()
        predictions = self._get_learned_predictions()

        row_idx = 0
        cols = 2

        # Section 1: Custom User Shortcuts
        if presets:
            lbl = QLabel("<b>Custom Shortcuts (User Created)</b>")
            lbl.setStyleSheet("color: #8892B0; font-size: 12px; margin-top: 4px;")
            self.shortcuts_grid.addWidget(lbl, row_idx, 0, 1, 2)
            row_idx += 1

            for idx, p in enumerate(presets):
                r, c = divmod(idx, cols)
                def_amt_str = f" (₹{p['default_amount']:g})" if p['default_amount'] else ""
                tag_str = f"[{p['icon']}] " if p.get('icon') else ""
                btn = QPushButton(f"{tag_str}{p['name']}{def_amt_str}")
                btn.setStyleSheet("font-size: 13px; padding: 12px; font-weight: bold; background-color: #16201A; text-align: left; border: 1px solid #23342B; color: #FFFFFF;")
                btn.clicked.connect(lambda _, preset=p, b=btn: self._trigger_quick_shortcut(preset, b))
                
                btn.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
                btn.customContextMenuRequested.connect(lambda pos, preset=p, b=btn: self._show_shortcut_context_menu(pos, preset, b))
                
                self.shortcuts_grid.addWidget(btn, row_idx + r, c)
            row_idx += (len(presets) + 1) // 2
        else:
            no_lbl = QLabel("<i style='color:#8892B0;'>No custom shortcuts created yet. Click '+ New Shortcut' above to add one.</i>")
            no_lbl.setWordWrap(True)
            self.shortcuts_grid.addWidget(no_lbl, row_idx, 0, 1, 2)
            row_idx += 1

        # Section 2: Learned Habits & Probable Predictions
        if predictions:
            lbl_pred = QLabel("<b>Smart Suggestions (Learned from Ledger History)</b>")
            lbl_pred.setStyleSheet("color: #10B981; font-size: 12px; margin-top: 12px;")
            self.shortcuts_grid.addWidget(lbl_pred, row_idx, 0, 1, 2)
            row_idx += 1

            for idx, pred in enumerate(predictions):
                r, c = divmod(idx, cols)
                title_str = pred["merchant"] or pred.get("category_name", "General")
                btn = QPushButton(f"{title_str} (~₹{pred['avg_amount']:,.0f})")
                btn.setStyleSheet("font-size: 13px; padding: 12px; font-weight: bold; background-color: #121815; text-align: left; border: 1px dashed #10B981; color: #E5E7EB;")
                btn.clicked.connect(lambda _, p_item=pred, b=btn: self._trigger_prediction(p_item, b))
                self.shortcuts_grid.addWidget(btn, row_idx + r, c)

    def _get_learned_predictions(self) -> list[dict]:
        events = queries.list_events(limit=250)
        if not events:
            return []

        groups = {}
        for ev in events:
            ev_type = ev.get("type", "Expense")
            if ev_type in ("Transfer", "Investment"):
                continue
            merchant = ev.get("merchant_name", "").strip()
            cat_id = ev.get("category_id")
            acc_id = ev.get("account_id")
            if not merchant and not cat_id:
                continue

            key = (merchant.lower(), cat_id, acc_id, ev_type)
            if key not in groups:
                groups[key] = {
                    "merchant": merchant,
                    "category_id": cat_id,
                    "account_id": acc_id,
                    "type": ev_type,
                    "count": 0,
                    "total_amt": 0.0,
                    "last_amt": float(ev.get("amount", 0.0))
                }
            groups[key]["count"] += 1
            groups[key]["total_amt"] += float(ev.get("amount", 0.0))

        ranked = sorted(groups.values(), key=lambda x: (x["count"], x["total_amt"]), reverse=True)
        results = []
        cats = getattr(self, "n_categories", None) or queries.list_categories_tree()
        for item in ranked[:6]:
            avg_amt = item["total_amt"] / item["count"] if item["count"] > 0 else item["last_amt"]
            cat_name = "General"
            if item["category_id"]:
                for c in cats:
                    if c["id"] == item["category_id"]:
                        cat_name = c["name"]
                        break
            item["category_name"] = cat_name
            item["avg_amount"] = avg_amt
            results.append(item)
        return results

    def _open_add_shortcut(self):
        dialog = AddShortcutPresetDialog(self)
        if dialog.exec():
            self.refresh_shortcuts()

    def _show_shortcut_context_menu(self, pos, preset: dict, btn: QPushButton):
        from PyQt6.QtWidgets import QMenu
        menu = QMenu(self)
        menu.setStyleSheet("QMenu { background-color: #16201A; color: #FFFFFF; border: 1px solid #23342B; } QMenu::item:selected { background-color: #10B981; color: #040605; }")
        edit_action = menu.addAction("Edit Shortcut")
        delete_action = menu.addAction("Delete Shortcut")
        
        action = menu.exec(btn.mapToGlobal(pos))
        
        if action == edit_action:
            dialog = AddShortcutPresetDialog(self, preset=preset)
            if dialog.exec():
                self.refresh_shortcuts()
        elif action == delete_action:
            reply = QMessageBox.question(
                self, "Delete Shortcut",
                f"Are you sure you want to delete '{preset['name']}'?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if reply == QMessageBox.StandardButton.Yes:
                queries.delete_shortcut_preset(preset["id"])
                self.refresh_shortcuts()

    def _trigger_quick_shortcut(self, preset: dict, clicked_btn: QPushButton):
        amt_text = self.quick_amount_edit.text().strip()
        if amt_text:
            try:
                amount = float(amt_text)
            except ValueError:
                QMessageBox.warning(self, "Invalid amount", "Enter a valid numeric amount.")
                return
        elif preset.get("default_amount"):
            amount = float(preset["default_amount"])
        else:
            QMessageBox.warning(self, "Amount required", "Enter an amount above or set a default amount on the shortcut.")
            return

        clicked_btn.setEnabled(False)

        TransactionEntryDialog._LAST_ACCOUNT_ID = preset["account_id"]
        TransactionEntryDialog._LAST_CATEGORY_ID = preset["category_id"]

        queries.add_quick_event(
            event_date=date_cls.today(),
            event_type=EventType.EXPENSE,
            amount=amount,
            account_id=preset["account_id"],
            category_id=preset["category_id"],
            merchant_name=preset["name"]
        )
        self.accept()

    def _trigger_prediction(self, pred: dict, clicked_btn: QPushButton):
        amt_text = self.quick_amount_edit.text().strip()
        if amt_text:
            try:
                amount = float(amt_text)
            except ValueError:
                QMessageBox.warning(self, "Invalid amount", "Enter a valid numeric amount.")
                return
        else:
            amount = round(pred["avg_amount"], 2)

        if not pred.get("account_id"):
            QMessageBox.warning(self, "Account required", "This prediction has no linked account. Please use Standard Entry.")
            return

        clicked_btn.setEnabled(False)
        ev_type = EventType.EXPENSE if pred["type"] == "Expense" else EventType.INCOME
        queries.add_quick_event(
            event_date=date_cls.today(),
            event_type=ev_type,
            amount=amount,
            account_id=pred["account_id"],
            category_id=pred.get("category_id"),
            merchant_name=pred["merchant"] or pred.get("category_name"),
            notes="Logged via Smart Suggestion (Learned Behavior)"
        )
        self.accept()

    # ==========================================
    # MODE 2: Normal Entry + Behavior Intelligence
    # ==========================================
    def _build_mode2_normal_tab(self) -> QWidget:
        tab = QWidget()
        self.n_form_component = FormComponent(tab, save_label="Save")
        self.n_form_component.submit_requested.connect(self._on_save_normal)
        self.n_form_component.cancelled.connect(self.reject)
        form = self.n_form_component.form
        layout = QVBoxLayout(tab)
        layout.addWidget(self.n_form_component)

        self.n_accounts = queries.list_accounts()
        self.n_categories = queries.list_categories_tree()
        self.n_assets = queries.list_assets()

        self.n_type_combo = QComboBox()
        self.n_type_combo.addItems([t.value for t in EventType])
        self.n_type_combo.currentTextChanged.connect(self._on_n_type_changed)

        self.n_date_edit = QDateEdit(QDate.currentDate())
        self.n_date_edit.setCalendarPopup(True)

        self.n_amount_edit = QLineEdit()
        self.n_amount_edit.setPlaceholderText("0.00")
        self.n_amount_edit.returnPressed.connect(self._on_save_normal)

        self.n_account_combo = QComboBox()
        for acc in self.n_accounts:
            self.n_account_combo.addItem(acc.name, acc.id)

        self.n_to_account_combo = QComboBox()
        for acc in self.n_accounts:
            self.n_to_account_combo.addItem(acc.name, acc.id)

        self.n_category_combo = QComboBox()
        self.n_category_combo.addItem("(none)", None)
        for cat in self.n_categories:
            indent = "  " * cat["depth"]
            self.n_category_combo.addItem(f"{indent}{cat['name']}", cat["id"])

        self.n_asset_combo = QComboBox()
        self.n_asset_combo.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        for asset in self.n_assets:
            self.n_asset_combo.addItem(f"{asset.name} ({asset.type})", asset.id)

        self.n_add_asset_btn = QPushButton("+ New")
        self.n_add_asset_btn.setObjectName("PrimaryButton")
        self.n_add_asset_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.n_add_asset_btn.clicked.connect(self._open_new_asset_dialog)

        self.n_asset_box = QWidget()
        asset_box_layout = QHBoxLayout(self.n_asset_box)
        asset_box_layout.setContentsMargins(0, 0, 0, 0)
        asset_box_layout.setSpacing(6)
        asset_box_layout.addWidget(self.n_asset_combo, stretch=1)
        asset_box_layout.addWidget(self.n_add_asset_btn)

        self.n_merchant_edit = QLineEdit()
        self.n_merchant_edit.textChanged.connect(self._on_merchant_text_changed)
        self.n_merchant_edit.returnPressed.connect(self._on_save_normal)

        merchants = queries.list_historical_merchants()
        completer = QCompleter(merchants, self)
        completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self.n_merchant_edit.setCompleter(completer)

        self.intel_hint_label = QLabel("")
        self.intel_hint_label.setStyleSheet("color: #2F9E44; font-size: 11px; font-weight: bold;")
        self.intel_hint_label.setVisible(False)

        self.n_notes_edit = QLineEdit()
        self.n_notes_edit.returnPressed.connect(self._on_save_normal)

        form.addRow("Type", self.n_type_combo)
        form.addRow("Date", self.n_date_edit)
        form.addRow("Amount (₹)", self.n_amount_edit)
        form.addRow("Account", self.n_account_combo)

        self.n_to_account_label = "To Account"
        form.addRow(self.n_to_account_label, self.n_to_account_combo)

        self.n_category_label = "Category"
        form.addRow(self.n_category_label, self.n_category_combo)

        self.n_asset_label = "Asset"
        form.addRow(self.n_asset_label, self.n_asset_box)

        self.n_merchant_label = "Merchant / Person"
        form.addRow(self.n_merchant_label, self.n_merchant_edit)
        form.addRow("", self.intel_hint_label)
        form.addRow("Notes", self.n_notes_edit)
        self._n_form = form

        self._n_optionals = {
            self.n_to_account_label: self.n_to_account_combo,
            self.n_category_label: self.n_category_combo,
            self.n_asset_label: self.n_asset_box,
        }

        self.n_buttons = self.n_form_component.button_box

        self._on_n_type_changed(self.n_type_combo.currentText())
        return tab

    def _open_new_asset_dialog(self):
        from ui.asset_dialog import AddAssetDialog
        dialog = AddAssetDialog(self, show_funding_source=False)
        if dialog.exec():
            self.n_assets = queries.list_assets()
            self.n_asset_combo.clear()
            newest_idx = -1
            for idx, asset in enumerate(self.n_assets):
                self.n_asset_combo.addItem(f"{asset.name} ({asset.type})", asset.id)
                newest_idx = idx
            if newest_idx >= 0:
                self.n_asset_combo.setCurrentIndex(newest_idx)
                main_w = self.window()
                if hasattr(main_w, 'refresh_all_tabs'):
                    main_w.refresh_all_tabs()

    def _on_merchant_text_changed(self, text: str):
        if self.event_id:
            return  # Skip intelligence pre-fill when editing existing event

        if not text or len(text.strip()) < 2:
            self.intel_hint_label.setVisible(False)
            return

        intel = queries.get_merchant_intelligence(text.strip())
        if not intel:
            self.intel_hint_label.setVisible(False)
            return

        if intel.get("category_id"):
            idx = self.n_category_combo.findData(intel["category_id"])
            if idx >= 0:
                self.n_category_combo.setCurrentIndex(idx)

        if intel.get("account_id"):
            idx = self.n_account_combo.findData(intel["account_id"])
            if idx >= 0:
                self.n_account_combo.setCurrentIndex(idx)

        if intel.get("average_amount") and not self.n_amount_edit.text().strip():
            self.n_amount_edit.setPlaceholderText(f"Avg: ₹{intel['average_amount']:,.2f} (editable)")

        cat_name = intel.get("category_name") or "Category"
        count = intel.get("count", 0)
        source = intel.get("source")

        if source == "history":
            self.intel_hint_label.setText(f"Smart Fill: {cat_name} (based on {count} past entries)")
        else:
            self.intel_hint_label.setText(f"Auto-detected Category: {cat_name}")

        self.intel_hint_label.setVisible(True)

    def _set_n_row_visible(self, label: str, visible: bool):
        field = self._n_optionals[label]
        widget = self._n_form.labelForField(field)
        if widget:
            widget.setVisible(visible)
        field.setVisible(visible)

    def _on_n_type_changed(self, type_text: str):
        is_transfer = type_text == EventType.TRANSFER.value
        is_investment = type_text == EventType.INVESTMENT.value
        is_income = type_text == EventType.INCOME.value

        self._set_n_row_visible(self.n_to_account_label, is_transfer)
        self._set_n_row_visible(self.n_category_label, not is_transfer and not is_investment)
        self._set_n_row_visible(self.n_asset_label, is_investment)

        m_widget = self._n_form.labelForField(self.n_merchant_edit)
        if is_income:
            if m_widget:
                m_widget.setText("From (Person / Source)")
            self.n_merchant_edit.setPlaceholderText("e.g. Dad, Company Name")
        elif is_transfer:
            if m_widget:
                m_widget.setText("Initiated By / Context")
            self.n_merchant_edit.setPlaceholderText("e.g. Self")
        elif is_investment:
            if m_widget:
                m_widget.setText("Platform / Broker")
            self.n_merchant_edit.setPlaceholderText("e.g. Zerodha, Groww")
        else:
            if m_widget:
                m_widget.setText("To (Merchant / Person)")
            self.n_merchant_edit.setPlaceholderText("e.g. Swiggy, Uber, Sister")

    def _on_save_normal(self):
        try:
            amount = float(self.n_amount_edit.text())
            if amount <= 0:
                raise ValueError
        except ValueError:
            QMessageBox.warning(self, "Invalid amount", "Enter a positive number.")
            return

        if self.n_account_combo.count() == 0:
            QMessageBox.warning(self, "No accounts", "Create an account first.")
            return

        # Disable save button immediately to guard against duplicate submissions
        self.n_buttons.button(QDialogButtonBox.StandardButton.Save).setEnabled(False)

        event_type = EventType(self.n_type_combo.currentText())
        account_id = self.n_account_combo.currentData()
        qdate = self.n_date_edit.date()
        event_date = date_cls(qdate.year(), qdate.month(), qdate.day())

        to_account_id = self.n_to_account_combo.currentData() if event_type == EventType.TRANSFER else None
        category_id = None
        asset_id = None

        if event_type == EventType.INVESTMENT:
            if self.n_asset_combo.count() == 0:
                QMessageBox.warning(self, "No assets", "Add an asset first (Assets tab).")
                self.n_buttons.button(QDialogButtonBox.StandardButton.Save).setEnabled(True)
                return
            asset_id = self.n_asset_combo.currentData()
        elif event_type != EventType.TRANSFER:
            category_id = self.n_category_combo.currentData()

        merchant_name = self.n_merchant_edit.text().strip() or None
        notes = self.n_notes_edit.text().strip() or None

        # Remember selections for next dialog open
        TransactionEntryDialog._LAST_ACCOUNT_ID = account_id
        if category_id:
            TransactionEntryDialog._LAST_CATEGORY_ID = category_id

        if self.event_id:
            queries.update_detailed_event(
                event_id=self.event_id,
                event_date=event_date,
                event_type=event_type,
                total_amount=amount,
                account_id=account_id,
                allocations_list=[{
                    "category_id": category_id,
                    "to_account_id": to_account_id,
                    "asset_id": asset_id,
                    "amount": amount
                }],
                merchant_name=merchant_name,
                notes=notes
            )
        else:
            queries.add_quick_event(
                event_date=event_date, event_type=event_type, amount=amount,
                account_id=account_id, category_id=category_id, to_account_id=to_account_id,
                asset_id=asset_id, merchant_name=merchant_name, notes=notes
            )
        self.accept()

    # ==========================================
    # MODE 3: Detailed & Split Entry
    # ==========================================
    def _build_mode3_detailed_tab(self) -> QWidget:
        tab = QWidget()
        self.d_form_component = FormComponent(tab, save_label="Save")
        self.d_form_component.submit_requested.connect(self._on_save_detailed)
        self.d_form_component.cancelled.connect(self.reject)
        form = self.d_form_component.form
        layout = QVBoxLayout(tab)
        layout.addWidget(self.d_form_component)
        self.d_date_edit = QDateEdit(QDate.currentDate())
        self.d_date_edit.setCalendarPopup(True)

        self.d_total_amount_edit = QLineEdit()
        self.d_total_amount_edit.setPlaceholderText("Total Bill Amount (e.g. 1500)")
        self.d_total_amount_edit.returnPressed.connect(self._on_save_detailed)

        self.d_account_combo = QComboBox()
        for acc in self.n_accounts:
            self.d_account_combo.addItem(acc.name, acc.id)

        self.d_merchant_edit = QLineEdit()
        self.d_merchant_edit.setPlaceholderText("e.g. DMart, Mall, Uber")
        self.d_merchant_edit.returnPressed.connect(self._on_save_detailed)

        self.d_tags_edit = QLineEdit()
        self.d_tags_edit.setPlaceholderText("e.g. #vacation, #work, #reimbursable")

        self.d_notes_edit = QLineEdit()
        self.d_notes_edit.returnPressed.connect(self._on_save_detailed)

        form.addRow("Date", self.d_date_edit)
        form.addRow("Total Amount (₹)", self.d_total_amount_edit)
        form.addRow("Account", self.d_account_combo)
        form.addRow("Merchant / Store", self.d_merchant_edit)
        form.addRow("Tags", self.d_tags_edit)
        form.addRow("Notes", self.d_notes_edit)

        self.d_form_component.add_content_widget(
            QLabel("<b>Split Allocations</b> (Divide total amount into multiple categories):")
        )

        self.splits_table = QTableWidget()
        self.splits_table.setColumnCount(2)
        self.splits_table.setHorizontalHeaderLabels(["Category", "Allocation Amount (₹)"])
        self.splits_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.d_form_component.add_content_widget(self.splits_table, stretch=1)

        table_btns = QHBoxLayout()
        add_split_btn = QPushButton("+ Add Split Row")
        add_split_btn.setObjectName("PrimaryButton")
        add_split_btn.clicked.connect(self._add_split_row)
        remove_split_btn = QPushButton("- Remove Row")
        remove_split_btn.setObjectName("DangerButton")
        remove_split_btn.clicked.connect(self._remove_split_row)
        table_btns.addWidget(add_split_btn)
        table_btns.addWidget(remove_split_btn)
        table_btns.addStretch()
        self.d_form_component.add_content_layout(table_btns)
        self.d_buttons = self.d_form_component.button_box

        if not self.event_id:
            self._add_split_row()
        return tab

    def _add_split_row(self):
        row = self.splits_table.rowCount()
        self.splits_table.insertRow(row)

        combo = QComboBox()
        for cat in self.n_categories:
            indent = "  " * cat["depth"]
            combo.addItem(f"{indent}{cat['name']}", cat["id"])

        amt_item = QLineEdit()
        amt_item.setPlaceholderText("0.00")
        amt_item.returnPressed.connect(self._on_save_detailed)

        self.splits_table.setCellWidget(row, 0, combo)
        self.splits_table.setCellWidget(row, 1, amt_item)

    def _remove_split_row(self):
        row = self.splits_table.currentRow()
        if row >= 0:
            self.splits_table.removeRow(row)

    def _on_save_detailed(self):
        try:
            total_amount = float(self.d_total_amount_edit.text())
            if total_amount <= 0:
                raise ValueError
        except ValueError:
            QMessageBox.warning(self, "Invalid total", "Enter a positive total amount.")
            return

        if self.d_account_combo.count() == 0:
            QMessageBox.warning(self, "No accounts", "Create an account first.")
            return

        allocations = []
        sum_splits = 0.0

        for r in range(self.splits_table.rowCount()):
            combo = self.splits_table.cellWidget(r, 0)
            amt_edit = self.splits_table.cellWidget(r, 1)
            cat_id = combo.currentData() if combo else None
            try:
                amt = float(amt_edit.text()) if amt_edit else 0.0
            except ValueError:
                QMessageBox.warning(self, "Invalid split amount", f"Check line {r+1} split amount.")
                return

            sum_splits += amt
            allocations.append({"category_id": cat_id, "amount": amt})

        if not allocations:
            QMessageBox.warning(self, "Splits required", "Add at least one split category row.")
            return

        if abs(total_amount - sum_splits) > 0.01:
            QMessageBox.warning(
                self, "Split total mismatch",
                f"Sum of splits (₹{sum_splits:,.2f}) does not match Total Bill Amount (₹{total_amount:,.2f})."
            )
            return

        # Disable save button immediately to guard against duplicate submissions
        self.d_buttons.button(QDialogButtonBox.StandardButton.Save).setEnabled(False)

        qdate = self.d_date_edit.date()
        event_date = date_cls(qdate.year(), qdate.month(), qdate.day())
        account_id = self.d_account_combo.currentData()
        merchant = self.d_merchant_edit.text().strip() or None
        notes = self.d_notes_edit.text().strip() or None
        tags = self.d_tags_edit.text().strip() or None

        TransactionEntryDialog._LAST_ACCOUNT_ID = account_id
        if allocations and allocations[0].get("category_id"):
            TransactionEntryDialog._LAST_CATEGORY_ID = allocations[0]["category_id"]

        if self.event_id:
            queries.update_detailed_event(
                event_id=self.event_id,
                event_date=event_date,
                event_type=EventType.EXPENSE,
                total_amount=total_amount,
                account_id=account_id,
                allocations_list=allocations,
                merchant_name=merchant,
                notes=notes,
                tags=tags
            )
        else:
            queries.add_detailed_event(
                event_date=event_date,
                event_type=EventType.EXPENSE,
                total_amount=total_amount,
                account_id=account_id,
                allocations_list=allocations,
                merchant_name=merchant,
                notes=notes,
                tags=tags
            )
        self.accept()
