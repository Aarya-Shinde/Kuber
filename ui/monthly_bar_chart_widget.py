"""
Monthly Budget vs Actual Spending Bar Chart Widget.
Renders side-by-side grouped bars for Income, Expense, and Net Savings
across historical months using pure PyQt QPainter.
"""
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel
from PyQt6.QtGui import QPainter, QColor, QPen, QFont
from PyQt6.QtCore import Qt
from db import queries
from utils.formatting import format_inr


class MonthlyBarChartWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(240)
        
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.layout.setSpacing(6)

        hdr = QHBoxLayout()
        hdr.addWidget(QLabel("<b style='font-size:13px; color:#FFFFFF;'>Monthly Budget vs Actual Comparison</b>"))
        hdr.addStretch()
        hdr.addWidget(QLabel("<span style='color:#10B981; font-size:11px; font-weight:bold;'>■ Income</span> &nbsp;|&nbsp; <span style='color:#EF4444; font-size:11px; font-weight:bold;'>■ Expense</span> &nbsp;|&nbsp; <span style='color:#F59E0B; font-size:11px; font-weight:bold;'>■ Net Savings</span>"))
        self.layout.addLayout(hdr)
        
        self.chart = _MonthlyBarNativeCanvas()
        self.layout.addWidget(self.chart)

    def refresh(self):
        self.chart.refresh_data()


class _MonthlyBarNativeCanvas(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._data = []
        self.refresh_data()

    def refresh_data(self):
        self._data = queries.get_monthly_cashflow()[-6:]
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = self.rect()
        width, height = rect.width(), rect.height()
        painter.fillRect(rect, QColor("#121815"))

        if not self._data:
            painter.setPen(QColor("#888888"))
            painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, "No monthly activity logged yet.")
            return

        padding_left, padding_right = 65, 30
        padding_top, padding_bottom = 25, 35
        chart_w = width - padding_left - padding_right
        chart_h = height - padding_top - padding_bottom

        max_val = max(max(m["income"], m["expense"]) for m in self._data) or 1.0

        painter.setPen(QPen(QColor("#1B2620"), 1, Qt.PenStyle.DashLine))
        for i in range(4):
            y = padding_top + (chart_h / 3) * i
            painter.drawLine(int(padding_left), int(y), int(width - padding_right), int(y))
            val = max_val * (1 - i / 3)
            painter.setPen(QColor("#888888"))
            painter.setFont(QFont("Segoe UI", 7))
            painter.drawText(5, int(y + 3), format_inr(val, include_symbol=False))
            painter.setPen(QPen(QColor("#1B2620"), 1, Qt.PenStyle.DashLine))

        num_months = len(self._data)
        group_w = chart_w / max(1, num_months)
        bar_w = min(18, (group_w - 15) / 2)

        for idx, m in enumerate(self._data):
            x = padding_left + group_w * idx + (group_w - bar_w * 2 - 4) / 2
            inc_h = (m["income"] / max_val) * chart_h
            exp_h = (m["expense"] / max_val) * chart_h

            # Income bar
            painter.setBrush(QColor(16, 185, 129))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawRoundedRect(int(x), int(padding_top + chart_h - inc_h), int(bar_w), int(inc_h), 3, 3)
            
            val_text_inc = format_inr(m["income"], include_symbol=False)
            painter.setPen(QColor("#AAAAAA"))
            painter.setFont(QFont("Segoe UI", 7))
            painter.drawText(int(x - 5), int(padding_top + chart_h - inc_h - 5), val_text_inc)

            # Expense bar
            painter.setBrush(QColor(239, 68, 68))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawRoundedRect(int(x + bar_w + 4), int(padding_top + chart_h - exp_h), int(bar_w), int(exp_h), 3, 3)
            
            val_text_exp = format_inr(m["expense"], include_symbol=False)
            painter.setPen(QColor("#AAAAAA"))
            painter.setFont(QFont("Segoe UI", 7))
            painter.drawText(int(x + bar_w + 4 - 5), int(padding_top + chart_h - exp_h - 5), val_text_exp)

            painter.setPen(QColor("#AAAAAA"))
            painter.setFont(QFont("Segoe UI", 8))
            painter.drawText(int(x), int(height - 10), m["month"])
