from datetime import date as date_cls
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QTableWidget,
    QTableWidgetItem, QHeaderView, QFrame, QSplitter, QScrollArea, QAbstractItemView,
    QMenu, QMessageBox
)
from PyQt6.QtCore import Qt, QDate, QPoint
from PyQt6.QtGui import QFont, QColor

from db import queries
from ui.calendar_widget import ActivityCalendarWidget, CalendarHeaderWidget
from ui.entry_dialog import TransactionEntryDialog
from utils.formatting import format_inr


class CalendarTab(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(16, 16, 16, 16)
        main_layout.setSpacing(16)

        # Header Row (No emojis)
        header = QHBoxLayout()
        title_lbl = QLabel("Monthly Activity Calendar")
        title_lbl.setObjectName("PageTitle")
        header.addWidget(title_lbl)
        header.addStretch()

        # Legend Badges (Clean text without emojis)
        legend_layout = QHBoxLayout()
        legend_layout.setSpacing(8)
        
        for text, color_hex, border_hex in [
            ("Income", "#10B981", "#059669"),
            ("Heavy (>₹1k)", "#EF4444", "#DC2626"),
            ("Bills", "#F59E0B", "#D97706"),
            ("Transfers", "#3B82F6", "#2563EB")
        ]:
            badge = QLabel(text)
            badge.setStyleSheet(f"""
                background-color: #121815;
                color: #E5E7EB;
                border: 1px solid {border_hex};
                border-radius: 12px;
                padding: 4px 12px;
                font-size: 12px;
                font-weight: 700;
            """)
            legend_layout.addWidget(badge)
            
        header.addLayout(legend_layout)

        refresh_btn = QPushButton("Refresh")
        refresh_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        refresh_btn.clicked.connect(self.refresh)
        header.addWidget(refresh_btn)
        main_layout.addLayout(header)

        # Scroll Area for Calendar + Day Inspector
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea { border: none; background-color: transparent; }")
        scroll_content = QWidget()
        scroll_content.setStyleSheet("background-color: transparent;")
        content_layout = QVBoxLayout(scroll_content)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(16)

        # Splitter Layout
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setStyleSheet("QSplitter::handle { background-color: #1A241E; width: 2px; }")

        # Left Widget: Spacious Calendar with Custom Navigation Header
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(0, 0, 10, 0)
        left_layout.setSpacing(10)

        self.calendar = ActivityCalendarWidget()
        self.calendar_header = CalendarHeaderWidget(self.calendar)
        self.calendar.selectionChanged.connect(self._on_date_selected)
        self.calendar.currentPageChanged.connect(self._on_month_changed)
        
        left_layout.addWidget(self.calendar_header)
        left_layout.addWidget(self.calendar)
        splitter.addWidget(left_widget)

        # Right Widget: Glassmorphic Day Inspector Panel
        right_container = QFrame()
        right_container.setObjectName("right_panel_container")
        right_container.setStyleSheet("""
            QFrame#right_panel_container {
                background-color: transparent;
                border: none;
            }
        """)
        right_layout = QVBoxLayout(right_container)
        right_layout.setContentsMargins(16, 16, 16, 16)
        right_layout.setSpacing(16)

        day_header_layout = QHBoxLayout()
        self.day_title = QLabel("Selected Day")
        self.day_title.setStyleSheet("font-size: 18px; font-weight: bold; color: #FFFFFF;")
        day_header_layout.addWidget(self.day_title)
        day_header_layout.addStretch()

        self.add_date_btn_top = QPushButton("+ Add Entry")
        self.add_date_btn_top.setObjectName("GoldButton")
        self.add_date_btn_top.setCursor(Qt.CursorShape.PointingHandCursor)
        self.add_date_btn_top.clicked.connect(self._open_add_for_date)
        day_header_layout.addWidget(self.add_date_btn_top)
        right_layout.addLayout(day_header_layout)

        separator = QFrame()
        separator.setFrameShape(QFrame.Shape.HLine)
        separator.setStyleSheet("background-color: #1A241E; max-height: 1px; border: none;")
        right_layout.addWidget(separator)

        # Mini Stat Cards for Day Summary (Centered with generous padding)
        summary_layout = QHBoxLayout()
        summary_layout.setSpacing(12)
        
        self.income_card = QFrame()
        self.income_card.setStyleSheet("background-color: rgba(16, 185, 129, 0.1); border: 1px solid #10B981; border-radius: 12px;")
        inc_layout = QVBoxLayout(self.income_card)
        inc_layout.setContentsMargins(16, 14, 16, 14)
        inc_layout.setSpacing(6)
        inc_title = QLabel("INCOME")
        inc_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        inc_title.setStyleSheet("font-size: 11px; font-weight: 700; color: #34D399; letter-spacing: 1.5px; border: none; background: transparent;")
        self.day_income_lbl = QLabel("+₹0.00")
        self.day_income_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.day_income_lbl.setStyleSheet("font-size: 17px; font-weight: 800; color: #10B981; border: none; background: transparent;")
        inc_layout.addWidget(inc_title)
        inc_layout.addWidget(self.day_income_lbl)

        self.expense_card = QFrame()
        self.expense_card.setStyleSheet("background-color: rgba(239, 68, 68, 0.1); border: 1px solid #EF4444; border-radius: 12px;")
        exp_layout = QVBoxLayout(self.expense_card)
        exp_layout.setContentsMargins(16, 14, 16, 14)
        exp_layout.setSpacing(6)
        exp_title = QLabel("OUTFLOW")
        exp_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        exp_title.setStyleSheet("font-size: 11px; font-weight: 700; color: #F87171; letter-spacing: 1.5px; border: none; background: transparent;")
        self.day_expense_lbl = QLabel("-₹0.00")
        self.day_expense_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.day_expense_lbl.setStyleSheet("font-size: 17px; font-weight: 800; color: #EF4444; border: none; background: transparent;")
        exp_layout.addWidget(exp_title)
        exp_layout.addWidget(self.day_expense_lbl)

        summary_layout.addWidget(self.income_card)
        summary_layout.addWidget(self.expense_card)
        right_layout.addLayout(summary_layout)

        # Events Table for Selected Day (6 columns: Type, Amount, Account, Target, Merchant, Options)
        self.events_table = QTableWidget()
        self.events_table.setColumnCount(6)
        self.events_table.setHorizontalHeaderLabels(["Type", "Amount", "Account", "Target", "Merchant", ""])
        self.events_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.events_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.events_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.events_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        self.events_table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.Stretch)
        self.events_table.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeMode.Fixed)
        self.events_table.setColumnWidth(5, 42)
        
        self.events_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.events_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.events_table.setShowGrid(False)
        self.events_table.verticalHeader().setVisible(False)
        self.events_table.setFocusPolicy(Qt.FocusPolicy.NoFocus)  # Removes white dotted focus outline
        self.events_table.cellDoubleClicked.connect(self._on_row_double_click)
        self.events_table.setStyleSheet("""
            QTableWidget {
                background-color: #0A0F0D;
                color: #E5E7EB;
                border: 1px solid #1A241E;
                border-radius: 8px;
                gridline-color: transparent;
                selection-background-color: #1B2620;
                selection-color: #FFFFFF;
                font-size: 13px;
                outline: none;
            }
            QTableWidget::item {
                padding: 10px 6px;
                border-bottom: 1px solid #141C18;
                outline: none;
            }
            QTableWidget::item:focus, QTableWidget::item:selected {
                outline: none;
                border: none;
                border-bottom: 1px solid #141C18;
            }
            QHeaderView::section {
                background-color: #121815;
                color: #8892B0;
                font-size: 12px;
                font-weight: bold;
                text-transform: uppercase;
                letter-spacing: 1px;
                padding: 8px 6px;
                border: none;
                border-bottom: 1px solid #1E2B23;
            }
        """)
        right_layout.addWidget(self.events_table)

        # Quick Add Button for Selected Date (No emojis)
        self.add_date_btn = QPushButton("+ Add Entry for Selected Date")
        self.add_date_btn.setObjectName("GoldButton")
        self.add_date_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.add_date_btn.clicked.connect(self._open_add_for_date)
        right_layout.addWidget(self.add_date_btn)

        splitter.addWidget(right_container)
        splitter.setSizes([550, 450])
        content_layout.addWidget(splitter)
        content_layout.addStretch()

        scroll.setWidget(scroll_content)
        main_layout.addWidget(scroll)

        self.refresh()

    def refresh(self):
        curr_date = self.calendar.selectedDate()
        self._on_month_changed(curr_date.year(), curr_date.month())
        self._on_date_selected()

    def _on_month_changed(self, year: int, month: int):
        activity = queries.get_calendar_month_activity(year, month)
        self.calendar.set_activity_map(activity)

    def _on_date_selected(self):
        qdate = self.calendar.selectedDate()
        date_str = qdate.toString("yyyy-MM-dd")
        display_str = qdate.toString("dddd, dd MMMM yyyy")

        self.day_title.setText(display_str)
        self.add_date_btn.setText(f"+ Add Entry for {qdate.toString('dd MMM')}")
        self.add_date_btn_top.setText(f"+ Add Entry ({qdate.toString('dd MMM')})")

        events = queries.get_events_for_date(date_str)
        self.events_table.setRowCount(len(events))

        # Dynamically expand table height based on number of expenses on that day
        calc_h = max(220, min(800, 50 + len(events) * 44))
        self.events_table.setMinimumHeight(calc_h)

        total_inc = sum(e["amount"] for e in events if e["type"] == "Income")
        total_exp = sum(e["amount"] for e in events if e["type"] in ("Expense", "Transfer", "Investment"))

        self.day_income_lbl.setText(f"+{format_inr(total_inc)}")
        self.day_expense_lbl.setText(f"-{format_inr(total_exp)}")

        for row, ev in enumerate(events):
            dest = ev["category"] or ev["to_account"] or ev["asset"] or ""
            amount_str = format_inr(ev['amount'])

            type_item = QTableWidgetItem(ev["type"])
            type_item.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
            self.events_table.setItem(row, 0, type_item)

            amount_item = QTableWidgetItem(amount_str)
            amount_item.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
            if ev["type"] == "Expense":
                amount_item.setForeground(QColor("#EF4444"))
            elif ev["type"] == "Income":
                amount_item.setForeground(QColor("#10B981"))
            elif ev["type"] == "Transfer":
                amount_item.setForeground(QColor("#3B82F6"))
            self.events_table.setItem(row, 1, amount_item)

            self.events_table.setItem(row, 2, QTableWidgetItem(ev["account"] or ""))
            self.events_table.setItem(row, 3, QTableWidgetItem(dest))
            self.events_table.setItem(row, 4, QTableWidgetItem(ev["merchant"]))

            # Column 5: Left-Click Options Menu Button
            opt_btn = QPushButton("⋮")
            opt_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            opt_btn.setFixedSize(30, 26)
            opt_btn.setStyleSheet("""
                QPushButton {
                    background-color: transparent;
                    color: #A7F3D0;
                    border: 1px solid transparent;
                    border-radius: 4px;
                    font-size: 16px;
                    font-weight: bold;
                }
                QPushButton:hover {
                    background-color: #1A241E;
                    color: #FFFFFF;
                    border: 1px solid #23342B;
                }
            """)
            opt_btn.clicked.connect(lambda checked=False, eid=ev["id"], pos_btn=opt_btn: self._show_event_options(eid, pos_btn))
            self.events_table.setCellWidget(row, 5, opt_btn)

    def _show_event_options(self, event_id: int, btn: QPushButton):
        menu = QMenu(self)
        menu.setStyleSheet("""
            QMenu {
                background-color: #121815;
                color: #E5E7EB;
                border: 1px solid #23342B;
                border-radius: 6px;
                padding: 4px;
            }
            QMenu::item {
                padding: 6px 20px;
                border-radius: 4px;
            }
            QMenu::item:selected {
                background-color: #1B2620;
                color: #10B981;
            }
        """)
        edit_act = menu.addAction("Edit Transaction")
        del_act = menu.addAction("Delete Transaction")
        
        chosen = menu.exec(btn.mapToGlobal(QPoint(0, btn.height())))
        if chosen == edit_act:
            self._edit_event(event_id)
        elif chosen == del_act:
            self._delete_event(event_id)

    def _on_row_double_click(self, row, col):
        qdate = self.calendar.selectedDate()
        events = queries.get_events_for_date(qdate.toString("yyyy-MM-dd"))
        if 0 <= row < len(events):
            self._edit_event(events[row]["id"])

    def _edit_event(self, event_id: int):
        dialog = TransactionEntryDialog(self, event_id=event_id)
        if dialog.exec():
            main_w = self.window()
            if hasattr(main_w, 'refresh_all_tabs'):
                main_w.refresh_all_tabs()
            else:
                self.refresh()
                if hasattr(main_w, 'dashboard_tab'):
                    main_w.dashboard_tab.refresh()
                if hasattr(main_w, 'accounts_tab'):
                    main_w.accounts_tab.refresh()
                if hasattr(main_w, 'ledger_tab'):
                    main_w.ledger_tab.refresh()
                if hasattr(main_w, 'assets_tab'):
                    main_w.assets_tab.refresh()

    def _delete_event(self, event_id: int):
        reply = QMessageBox.question(
            self, "Confirm Delete",
            "Are you sure you want to delete this transaction?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            queries.delete_event(event_id)
            main_w = self.window()
            if hasattr(main_w, 'refresh_all_tabs'):
                main_w.refresh_all_tabs()
            else:
                self.refresh()
                if hasattr(main_w, 'dashboard_tab'):
                    main_w.dashboard_tab.refresh()
                if hasattr(main_w, 'accounts_tab'):
                    main_w.accounts_tab.refresh()
                if hasattr(main_w, 'ledger_tab'):
                    main_w.ledger_tab.refresh()
                if hasattr(main_w, 'assets_tab'):
                    main_w.assets_tab.refresh()

    def _open_add_for_date(self):
        dialog = TransactionEntryDialog(self)
        qdate = self.calendar.selectedDate()
        dialog.n_date_edit.setDate(qdate)
        dialog.d_date_edit.setDate(qdate)
        if dialog.exec():
            self.refresh()
