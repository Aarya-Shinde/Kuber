from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame, QScrollArea, QPushButton,
    QProgressBar, QComboBox, QGridLayout, QMenu
)
from PyQt6.QtCore import Qt, QPoint
from db import queries
from ui.sankey_widget import SankeyWidget
from ui.stock_chart_widget import StockChartWidget
from ui.pie_chart_widget import CategoryPieChartWidget, IncomePieChartWidget
from ui.net_worth_chart_widget import NetWorthChartWidget
from ui.monthly_bar_chart_widget import MonthlyBarChartWidget
from ui.savings_investment_chart_widget import SavingsInvestmentChartWidget
from ui.recurring_dialog import AddRecurringBillDialog
from utils.formatting import format_inr
from utils import icons


class DashboardTab(QWidget):
    def __init__(self, on_filter_category=None, on_filter_month=None):
        super().__init__()
        self.on_filter_category = on_filter_category
        self.on_filter_month = on_filter_month

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(16, 16, 16, 16)
        main_layout.setSpacing(16)

        # Header Row
        header = QHBoxLayout()
        title_lbl = QLabel("Dashboard")
        title_lbl.setObjectName("PageTitle")
        header.addWidget(title_lbl)
        header.addStretch()

        header.addWidget(QLabel("Filter Month:"))
        self.month_combo = QComboBox()
        self.month_combo.addItem("All Time", None)
        self.month_combo.currentIndexChanged.connect(self._on_month_selected)
        header.addWidget(self.month_combo)

        add_bill_btn = QPushButton("Subscription")
        add_bill_btn.setObjectName("PrimaryButton")
        add_bill_btn.setIcon(icons.get_plus_icon("#FFFFFF"))
        add_bill_btn.clicked.connect(self._open_add_bill)
        header.addWidget(add_bill_btn)

        refresh_btn = QPushButton("Refresh")
        refresh_btn.setIcon(icons.get_refresh_icon("#10B981"))
        refresh_btn.clicked.connect(self.refresh)
        header.addWidget(refresh_btn)
        main_layout.addLayout(header)

        # Scrollable Content Area
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea { border: none; background-color: #0A0D0B; }")
        content_widget = QWidget()
        self.content_layout = QVBoxLayout(content_widget)
        self.content_layout.setSpacing(16)

        # Empty State Coaching Notice
        self.coaching_banner = QFrame()
        self.coaching_banner.setObjectName("BannerPanel")
        coaching_box = QVBoxLayout(self.coaching_banner)
        coaching_box.setContentsMargins(12, 10, 12, 10)
        coach_lbl = QLabel(
            "<b>Welcome to Kuber</b><br>"
            "Your financial dashboard, flow streams, stock charts, and intelligence radar will populate as soon as you log your first transaction.<br>"
            "Press <b>Ctrl+N</b> or click <b>Quick Add</b> above to record your first expense or income."
        )
        coach_lbl.setStyleSheet("color: #CCCCCC; font-size: 12px;")
        coaching_box.addWidget(coach_lbl)
        self.content_layout.addWidget(self.coaching_banner)

        # Row 1: Minimalist High-End Net Worth Headline Banner
        self.nw_summary_banner = QFrame()
        self.nw_summary_banner.setObjectName("BannerPanel")
        nw_layout = QHBoxLayout(self.nw_summary_banner)
        nw_layout.setContentsMargins(16, 12, 16, 12)
        
        self.nw_val_label = QLabel("<b>NET WORTH:</b> <span style='color:#10B981; font-size:16px;'>₹0.00</span>")
        self.cash_val_label = QLabel("Liquid Cash: ₹0.00")
        self.cash_val_label.setStyleSheet("color: #34D399; font-size: 13px; font-weight: bold;")
        self.asset_val_label = QLabel("Asset Portfolio: ₹0.00")
        self.asset_val_label.setStyleSheet("color: #E5E7EB; font-size: 13px; font-weight: bold;")

        nw_layout.addWidget(self.nw_val_label)
        nw_layout.addStretch()
        nw_layout.addWidget(self.cash_val_label)
        nw_layout.addSpacing(24)
        nw_layout.addWidget(self.asset_val_label)
        self.content_layout.addWidget(self.nw_summary_banner)

        # Row 2: Recent Transactions & Subscriptions Radar
        row2_layout = QHBoxLayout()

        self.recent_tx_group = QFrame()
        self.recent_tx_group.setObjectName("CardPanel")
        self.recent_tx_group.setMaximumHeight(200)
        self.recent_tx_layout = QVBoxLayout(self.recent_tx_group)
        self.recent_tx_layout.setContentsMargins(14, 12, 14, 12)
        row2_layout.addWidget(self.recent_tx_group, stretch=1)

        self.radar_group = QFrame()
        self.radar_group.setObjectName("CardPanel")
        self.radar_group.setMaximumHeight(200)
        self.radar_layout = QVBoxLayout(self.radar_group)
        self.radar_layout.setContentsMargins(14, 12, 14, 12)
        row2_layout.addWidget(self.radar_group, stretch=1)

        self.content_layout.addLayout(row2_layout)

        # Row 3: Wealth Trajectory & Cash Flow Volume Charts (Side by Side)
        row3_layout = QHBoxLayout()

        self.nw_chart_group = QFrame()
        self.nw_chart_group.setObjectName("CardPanel")
        nw_box = QVBoxLayout(self.nw_chart_group)
        nw_box.setContentsMargins(14, 10, 14, 10)
        self.nw_chart_widget = NetWorthChartWidget()
        nw_box.addWidget(self.nw_chart_widget)
        row3_layout.addWidget(self.nw_chart_group, stretch=1)

        self.stock_chart_group = QFrame()
        self.stock_chart_group.setObjectName("CardPanel")
        stock_box = QVBoxLayout(self.stock_chart_group)
        stock_box.setContentsMargins(14, 10, 14, 10)
        self.stock_chart_widget = StockChartWidget()
        stock_box.addWidget(self.stock_chart_widget)
        row3_layout.addWidget(self.stock_chart_group, stretch=1)

        self.content_layout.addLayout(row3_layout)

        # Row 4: Breakdown (Expense on left, Income on right)
        row4_layout = QHBoxLayout()

        self.cat_group = QFrame()
        self.cat_group.setObjectName("CardPanel")
        self.cat_layout = QVBoxLayout(self.cat_group)
        self.cat_layout.setContentsMargins(14, 12, 14, 12)
        
        # Donut Chart inside Category Breakdown Group
        self.pie_chart_widget = CategoryPieChartWidget()
        self.cat_layout.addWidget(self.pie_chart_widget)

        row4_layout.addWidget(self.cat_group, stretch=1)

        # Income Breakdown Group
        self.income_group = QFrame()
        self.income_group.setObjectName("CardPanel")
        self.income_layout = QVBoxLayout(self.income_group)
        self.income_layout.setContentsMargins(14, 12, 14, 12)
        
        self.income_pie_widget = IncomePieChartWidget()
        self.income_layout.addWidget(self.income_pie_widget)

        row4_layout.addWidget(self.income_group, stretch=1)

        self.content_layout.addLayout(row4_layout)

            # Row 5: Monthly Investments and Current Asset Distribution
        self.savings_investment_group = QFrame()
        self.savings_investment_group.setObjectName("CardPanel")
        savings_investment_box = QVBoxLayout(self.savings_investment_group)
        savings_investment_box.setContentsMargins(14, 12, 14, 12)
        self.savings_investment_widget = SavingsInvestmentChartWidget()
        savings_investment_box.addWidget(self.savings_investment_widget)
        self.content_layout.addWidget(self.savings_investment_group)

        # Row 6: Monthly Budget vs Actual Spending Comparison Bar Chart
        self.monthly_bar_group = QFrame()
        self.monthly_bar_group.setObjectName("CardPanel")
        bar_box = QVBoxLayout(self.monthly_bar_group)
        bar_box.setContentsMargins(14, 12, 14, 12)
        self.monthly_bar_widget = MonthlyBarChartWidget()
        bar_box.addWidget(self.monthly_bar_widget)
        self.content_layout.addWidget(self.monthly_bar_group)

        # Row 7: Sankey Cash Flow Diagram (Follow The Money)
        self.sankey_group = QFrame()
        self.sankey_group.setObjectName("CardPanel")
        sankey_box = QVBoxLayout(self.sankey_group)
        sankey_box.setContentsMargins(14, 12, 14, 12)
        self.sankey_widget = SankeyWidget()
        self.sankey_widget.setMinimumHeight(350)
        sankey_box.addWidget(self.sankey_widget)
        self.content_layout.addWidget(self.sankey_group)

        # Row 8: Monthly Cash Flow History
        self.cashflow_group = QFrame()
        self.cashflow_group.setObjectName("CardPanel")
        self.cashflow_layout = QVBoxLayout(self.cashflow_group)
        self.cashflow_layout.setContentsMargins(14, 12, 14, 12)
        self.content_layout.addWidget(self.cashflow_group)

        scroll.setWidget(content_widget)
        main_layout.addWidget(scroll)

        self._populate_months()
        self.refresh()

    def _clear_layout(self, layout):
        if layout is not None:
            while layout.count():
                item = layout.takeAt(0)
                widget = item.widget()
                if widget is not None:
                    widget.deleteLater()
                else:
                    self._clear_layout(item.layout())

    def _open_add_bill(self):
        dialog = AddRecurringBillDialog(self)
        if dialog.exec():
            self.refresh()

    def _populate_months(self):
        self.month_combo.clear()
        self.month_combo.addItem("All Time", None)
        cashflows = queries.get_monthly_cashflow()
        for cf in reversed(cashflows):
            self.month_combo.addItem(cf["month"], cf["month"])

    def _on_month_selected(self, index: int):
        selected_month = self.month_combo.currentData()
        self.sankey_widget.set_month(selected_month)
        self.pie_chart_widget.set_month(selected_month)
        self.income_pie_widget.set_month(selected_month)
        self._refresh_categories(selected_month)
        self._refresh_income(selected_month)

    def refresh(self):
        events = queries.list_events()
        self.coaching_banner.setVisible(len(events) == 0)

        # 1. Minimalist Net Worth Banner
        summary = queries.get_portfolio_summary()
        self.nw_val_label.setText(f"<b>NET WORTH:</b> <span style='color:#F59E0B; font-size:17px;'>{format_inr(summary['net_worth'])}</span>")
        self.cash_val_label.setText(f"Liquid Cash: <b>{format_inr(summary['available_cash'])}</b>")
        asset_sign = "+" if summary["asset_gain"] >= 0 else ""
        gain_str = f" &nbsp;<span style='font-size:11px; color:#10B981;'>{asset_sign}{format_inr(summary['asset_gain'])} gain</span>" if summary["asset_gain"] != 0 else ""
        self.asset_val_label.setText(f"Asset Portfolio: <b>{format_inr(summary['total_assets_current'])}</b>{gain_str}")

        # 2. Charts & Subscriptions & Recent Tx
        self.nw_chart_widget.refresh()
        self.stock_chart_widget.refresh()
        self.pie_chart_widget.refresh()
        self.income_pie_widget.refresh()
        self.savings_investment_widget.refresh()
        self.monthly_bar_widget.refresh()
        self._refresh_radar()
        self._refresh_recent_tx()

        # 3. Sankey Flow
        selected_month = self.month_combo.currentData()
        self.sankey_widget.set_month(selected_month)

        # 4. Categories & Cashflow & Income
        self._refresh_categories(selected_month)
        self._refresh_income(selected_month)
        self._refresh_monthly_cashflow()

    def _refresh_radar(self):
        self._clear_layout(self.radar_layout)

        lbl = QLabel("Subscriptions & Bills")
        lbl.setObjectName("SectionTitle")
        self.radar_layout.addWidget(lbl)

        radar_bills = queries.get_upcoming_bills_radar()

        if not radar_bills:
            self.radar_layout.addWidget(QLabel("<i style='color:#888;'>No subscriptions or recurring bills added yet. Click '+ Subscription' above to track monthly commitments.</i>"))
            return

        for b in radar_bills:
            row = QHBoxLayout()
            days = b["days_diff"]

            if days < 0:
                status_str = f"<span style='color:#E03131; font-weight:bold;'>Overdue by {abs(days)} days!</span>"
            elif days == 0:
                status_str = "<span style='color:#10B981; font-weight:bold;'>Due Today!</span>"
            else:
                status_str = f"<span style='color:#CCCCCC;'>Due in {days} days ({b['due_date']})</span>"

            info_lbl = QLabel(f"<b>{b['name']}</b> &nbsp;—&nbsp; <b style='color:#10B981;'>{format_inr(b['amount'])}</b> &nbsp;|&nbsp; {status_str}")
            info_lbl.setTextFormat(Qt.TextFormat.RichText)

            pay_btn = QPushButton("Confirm Paid")
            pay_btn.setFixedWidth(100)
            pay_btn.setObjectName("PrimaryButton")
            pay_btn.clicked.connect(lambda _, bill_id=b["id"]: self._on_confirm_pay(bill_id))

            # ⋮ overflow menu — Edit / Delete
            overflow_btn = QPushButton("⋮")
            overflow_btn.setFixedSize(28, 28)
            overflow_btn.setToolTip("More options")
            overflow_btn.setStyleSheet(
                "QPushButton { background-color: #141A17; color: #8892B0; border: 1px solid #23342B;"
                " border-radius: 6px; font-size: 16px; font-weight: bold; padding: 0; }"
                "QPushButton:hover { background-color: #1A2620; color: #FFFFFF; border-color: #10B981; }"
            )

            def _open_overflow(checked=False, _bid=b["id"], _btn=overflow_btn):
                menu = QMenu(self)
                menu.setStyleSheet("""
                    QMenu {
                        background-color: #141A17;
                        border: 1px solid #23342B;
                        border-radius: 6px;
                        padding: 4px 0;
                        color: #E5E7EB;
                        font-size: 13px;
                    }
                    QMenu::item { padding: 8px 18px; }
                    QMenu::item:selected { background-color: #1A2620; color: #FFFFFF; }
                """)
                edit_action = menu.addAction("Edit details")
                menu.addSeparator()
                del_action = menu.addAction("Delete subscription")
                del_action.setEnabled(True)
                # Red tint for destructive action
                font = del_action.font()
                del_action.setData("danger")

                pos = _btn.mapToGlobal(QPoint(0, _btn.height()))
                chosen = menu.exec(pos)
                if chosen == edit_action:
                    self._on_edit_bill(_bid)
                elif chosen == del_action:
                    self._on_delete_bill(_bid)

            overflow_btn.clicked.connect(_open_overflow)

            row.addWidget(info_lbl)
            row.addStretch()
            row.addWidget(pay_btn)
            row.addWidget(overflow_btn)
            self.radar_layout.addLayout(row)

    def _on_confirm_pay(self, bill_id: int):
        queries.confirm_pay_bill(bill_id)
        self.refresh()

    def _on_edit_bill(self, bill_id: int):
        dialog = AddRecurringBillDialog(self, bill_id=bill_id)
        if dialog.exec():
            self.refresh()

    def _on_delete_bill(self, bill_id: int):
        queries.delete_recurring_bill(bill_id)
        self.refresh()

    def _refresh_recent_tx(self):
        self._clear_layout(self.recent_tx_layout)

        lbl = QLabel("Recent Transactions")
        lbl.setObjectName("SectionTitle")
        self.recent_tx_layout.addWidget(lbl)

        events = queries.list_events(limit=5)
        if not events:
            self.recent_tx_layout.addWidget(QLabel("<i style='color:#888;'>No recent transactions.</i>"))
            self.recent_tx_layout.addStretch()
            return

        for e in events:
            row = QHBoxLayout()
            date_str = e["date"].strftime("%d %b") if hasattr(e["date"], "strftime") else str(e["date"])
            
            # Use color based on event type
            if e["type"] == "Income":
                amt_str = f"<span style='color:#10B981;'>+{format_inr(e['amount'])}</span>"
            elif e["type"] == "Expense":
                amt_str = f"<span style='color:#E03131;'>-{format_inr(e['amount'])}</span>"
            else:
                amt_str = f"<span style='color:#CCCCCC;'>{format_inr(e['amount'])}</span>"

            info_lbl = QLabel(f"<b>{e['merchant'] or 'Transfer'}</b> <span style='color:#888; font-size:11px;'>({date_str})</span>")
            amt_lbl = QLabel(amt_str)

            row.addWidget(info_lbl)
            row.addStretch()
            row.addWidget(amt_lbl)
            self.recent_tx_layout.addLayout(row)
        
        self.recent_tx_layout.addStretch()

    def _refresh_categories(self, month: str | None = None):
        while self.cat_layout.count() > 1:  # Keep CategoryPieChartWidget (item 0)
            item = self.cat_layout.takeAt(1)
            widget = item.widget()
            if widget:
                widget.deleteLater()
            else:
                self._clear_layout(item.layout())

        hdr_row = QHBoxLayout()
        lbl = QLabel("Category Spending Breakdown")
        lbl.setObjectName("SectionTitle")
        hdr_row.addWidget(lbl)
        hdr_row.addStretch()
        hdr_row.addWidget(QLabel("<span style='color:#888; font-size:11px;'>Share %</span>"))
        self.cat_layout.addLayout(hdr_row)

        categories = queries.get_category_spending_breakdown(month)
        if not categories:
            self.cat_layout.addWidget(QLabel("<i style='color:#888;'>No expenses logged for this selection.</i>"))
        else:
            total_exp = sum(c["amount"] for c in categories) or 1.0
            grid = QGridLayout()
            grid.setContentsMargins(0, 4, 0, 4)
            grid.setSpacing(8)

            for idx, c in enumerate(categories[:5]):
                cat_lbl = QLabel(f"<b>{c['category']}</b>")
                amt_lbl = QLabel(format_inr(c['amount']))
                amt_lbl.setStyleSheet("color: #10B981; font-weight: bold;")

                bar = QProgressBar()
                bar.setMaximum(100)
                pct = int((c["amount"] / total_exp) * 100)
                bar.setValue(pct)
                bar.setTextVisible(True)
                bar.setFormat(f"{pct}%")

                filter_btn = QPushButton("Filter")
                filter_btn.setFixedWidth(60)
                filter_btn.setStyleSheet("font-size: 11px; padding: 3px 6px;")
                filter_btn.clicked.connect(lambda _, cat=c["category"]: self._on_filter_cat_clicked(cat))

                grid.addWidget(cat_lbl, idx, 0)
                grid.addWidget(amt_lbl, idx, 1)
                grid.addWidget(bar, idx, 2)
                grid.addWidget(filter_btn, idx, 3)

            grid.setColumnStretch(0, 2)
            grid.setColumnStretch(1, 2)
            grid.setColumnStretch(2, 3)
            self.cat_layout.addLayout(grid)

    def _refresh_monthly_cashflow(self):
        self._clear_layout(self.cashflow_layout)

        hdr_row = QHBoxLayout()
        lbl = QLabel("Monthly Cash Flow")
        lbl.setObjectName("SectionTitleWhite")
        hdr_row.addWidget(lbl)
        hdr_row.addStretch()
        legend_lbl = QLabel("<span style='color:#10B981; font-weight:bold;'>Income</span> &nbsp;|&nbsp; <span style='color:#E03131; font-weight:bold;'>Expense</span>")
        hdr_row.addWidget(legend_lbl)
        self.cashflow_layout.addLayout(hdr_row)

        monthly = queries.get_monthly_cashflow()
        if not monthly:
            self.cashflow_layout.addWidget(QLabel("<i style='color:#888;'>No financial events logged yet.</i>"))
        else:
            for m in monthly[-6:]:
                row = QHBoxLayout()
                lbl = QLabel(f"<b>{m['month']}</b>")
                lbl.setMinimumWidth(80)

                inc_lbl = QLabel(f"Income: <span style='color:#10B981;'>+{format_inr(m['income'])}</span>")
                exp_lbl = QLabel(f"Expense: <span style='color:#E03131;'>-{format_inr(m['expense'])}</span>")

                filter_btn = QPushButton("View")
                filter_btn.setFixedWidth(85)
                filter_btn.clicked.connect(lambda _, month=m["month"]: self._on_filter_month_clicked(month))

                row.addWidget(lbl)
                row.addWidget(inc_lbl)
                row.addWidget(exp_lbl)
                row.addStretch()
                row.addWidget(filter_btn)
                self.cashflow_layout.addLayout(row)

    def _on_filter_cat_clicked(self, category: str):
        if self.on_filter_category:
            self.on_filter_category(category)

    def _on_filter_month_clicked(self, month: str):
        if self.on_filter_month:
            self.on_filter_month(month)

    def _refresh_income(self, month: str | None = None):
        while self.income_layout.count() > 1:  # Keep IncomePieChartWidget (item 0)
            item = self.income_layout.takeAt(1)
            widget = item.widget()
            if widget:
                widget.deleteLater()
            else:
                self._clear_layout(item.layout())
        
        hdr_row = QHBoxLayout()
        lbl = QLabel("Income Sources")
        lbl.setObjectName("SectionTitle")
        hdr_row.addWidget(lbl)
        hdr_row.addStretch()
        hdr_row.addWidget(QLabel("<span style='color:#888; font-size:11px;'>Share %</span>"))
        self.income_layout.addLayout(hdr_row)

        income_cats = queries.get_income_breakdown(month)
        if not income_cats:
            self.income_layout.addWidget(QLabel("<i style='color:#888;'>No income logged for this selection.</i>"))
            self.income_layout.addStretch()
        else:
            total_inc = sum(c["amount"] for c in income_cats) or 1.0
            grid = QGridLayout()
            grid.setContentsMargins(0, 4, 0, 4)
            grid.setSpacing(8)

            for idx, c in enumerate(income_cats[:5]):
                cat_lbl = QLabel(f"<b>{c['category']}</b>")
                amt_lbl = QLabel(f"+{format_inr(c['amount'])}")
                amt_lbl.setStyleSheet("color: #10B981; font-weight: bold;")

                bar = QProgressBar()
                bar.setMaximum(100)
                pct = int((c["amount"] / total_inc) * 100)
                bar.setValue(pct)
                bar.setTextVisible(True)
                bar.setFormat(f"{pct}%")
                
                filter_btn = QPushButton("Filter")
                filter_btn.setFixedWidth(60)
                filter_btn.setStyleSheet("font-size: 11px; padding: 3px 6px;")
                filter_btn.clicked.connect(lambda _, cat=c["category"]: self._on_filter_cat_clicked(cat))

                grid.addWidget(cat_lbl, idx, 0)
                grid.addWidget(amt_lbl, idx, 1)
                grid.addWidget(bar, idx, 2)
                grid.addWidget(filter_btn, idx, 3)

            grid.setColumnStretch(0, 2)
            grid.setColumnStretch(1, 2)
            grid.setColumnStretch(2, 3)
            self.income_layout.addLayout(grid)
            self.income_layout.addStretch()
