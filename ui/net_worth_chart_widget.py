"""
Net Worth & Wealth Trajectory Chart Widget.
Backtraces cumulative Net Worth and Liquid Cash over historical months
to display an executive wealth compounding area chart using pure QPainter.
"""
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel
from PyQt6.QtGui import QPainter, QColor, QPen, QFont, QPolygonF
from PyQt6.QtCore import Qt, QPointF
from db import queries
from utils.formatting import format_inr


class NetWorthChartWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.layout.setSpacing(6)

        hdr = QHBoxLayout()
        hdr.addWidget(QLabel("<b style='font-size:13px; color:#FFFFFF;'>Wealth & Net Worth Trajectory</b>"))
        hdr.addStretch()
        hdr.addWidget(QLabel("<span style='color:#10B981; font-size:11px; font-weight:bold;'>● Net Worth</span> &nbsp;|&nbsp; <span style='color:#38BDF8; font-size:11px; font-weight:bold;'>● Liquid Cash</span>"))
        self.layout.addLayout(hdr)

        self.chart = _NetWorthNativeCanvas()
        self.layout.addWidget(self.chart)

    def refresh(self):
        self.chart.refresh_data()


class _NetWorthNativeCanvas(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(220)
        self._months = []
        self._nw_data = []
        self._cash_data = []
        self.refresh_data()

    def refresh_data(self):
        monthly = queries.get_monthly_cashflow()[-6:] # Last 6 months
        if not monthly:
            self._months = []
            self._nw_data = []
            self._cash_data = []
            self.update()
            return

        portfolio = queries.get_portfolio_summary()
        total_cash = portfolio["total_cash"]
        available_cash = portfolio["available_cash"]
        total_assets = portfolio.get("total_assets_current", 0.0)
        current_nw = total_cash + total_assets

        months = []
        nw_vals = []
        cash_vals = []

        curr_nw = current_nw
        curr_cash = available_cash

        for m in reversed(monthly):
            months.insert(0, m["month"])
            nw_vals.insert(0, round(curr_nw, 2))
            cash_vals.insert(0, round(curr_cash, 2))
            net_flow = m["income"] - m["expense"]
            curr_nw -= net_flow
            curr_cash -= net_flow

        self._months = months
        self._nw_data = nw_vals
        self._cash_data = cash_vals
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        rect = self.rect()
        width, height = rect.width(), rect.height()
        painter.fillRect(rect, QColor("#121815"))

        if not self._nw_data:
            painter.setPen(QColor("#888888"))
            painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, "No wealth history logged yet.")
            return

        padding_left, padding_right = 70, 30
        padding_top, padding_bottom = 25, 35
        chart_w = width - padding_left - padding_right
        chart_h = height - padding_top - padding_bottom

        all_vals = self._nw_data + self._cash_data
        max_val = max(all_vals, default=1.0)
        min_val = min(all_vals, default=0.0)
        
        # If all positive, start chart from 0
        if min_val > 0:
            min_val = 0.0
            
        if max_val == min_val:
            max_val = min_val + 1.0
            
        value_range = max_val - min_val

        # Draw Grids
        painter.setPen(QPen(QColor("#1B2620"), 1, Qt.PenStyle.DashLine))
        for i in range(4):
            y = padding_top + (chart_h / 3) * i
            painter.drawLine(int(padding_left), int(y), int(width - padding_right), int(y))
            val = max_val - (i / 3) * value_range
            painter.setPen(QColor("#888888"))
            painter.setFont(QFont("Segoe UI", 7))
            painter.drawText(5, int(y + 3), format_inr(val, include_symbol=False))
            painter.setPen(QPen(QColor("#1B2620"), 1, Qt.PenStyle.DashLine))

        num_months = len(self._months)
        col_w = chart_w / max(1, (num_months - 1))
        
        # Net Worth Area
        from PyQt6.QtGui import QLinearGradient, QBrush
        
        grad_nw = QLinearGradient(0, padding_top, 0, padding_top + chart_h)
        grad_nw.setColorAt(0, QColor(16, 185, 129, 80))
        grad_nw.setColorAt(1, QColor(16, 185, 129, 5))
        
        poly_nw = QPolygonF()
        poly_nw.append(QPointF(padding_left, padding_top + chart_h))
        nw_points = []
        for idx, val in enumerate(self._nw_data):
            x = padding_left + col_w * idx
            y = padding_top + chart_h - ((val - min_val) / value_range) * chart_h
            poly_nw.append(QPointF(x, y))
            nw_points.append(QPointF(x, y))
            painter.setPen(QColor("#AAAAAA"))
            painter.setFont(QFont("Segoe UI", 8))
            painter.drawText(int(x - 20), int(height - 10), 40, 15, Qt.AlignmentFlag.AlignCenter, self._months[idx])
        poly_nw.append(QPointF(padding_left + chart_w, padding_top + chart_h))
        
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(grad_nw))
        painter.drawPolygon(poly_nw)

        # Cash Area
        grad_cash = QLinearGradient(0, padding_top, 0, padding_top + chart_h)
        grad_cash.setColorAt(0, QColor(56, 189, 248, 80))
        grad_cash.setColorAt(1, QColor(56, 189, 248, 5))
        
        poly_cash = QPolygonF()
        poly_cash.append(QPointF(padding_left, padding_top + chart_h))
        cash_points = []
        for idx, val in enumerate(self._cash_data):
            x = padding_left + col_w * idx
            y = padding_top + chart_h - ((val - min_val) / value_range) * chart_h
            poly_cash.append(QPointF(x, y))
            cash_points.append(QPointF(x, y))
        poly_cash.append(QPointF(padding_left + chart_w, padding_top + chart_h))
        
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(grad_cash))
        painter.drawPolygon(poly_cash)
        
        # Draw Lines & Points on Top
        painter.setPen(QPen(QColor("#10B981"), 2.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        painter.setBrush(QColor("#121815"))
        for i in range(len(nw_points) - 1):
            painter.drawLine(nw_points[i], nw_points[i+1])
        for idx, pt in enumerate(nw_points):
            painter.drawEllipse(pt, 3, 3)
            val_text = format_inr(self._nw_data[idx], include_symbol=False)
            painter.setFont(QFont("Segoe UI", 8))
            painter.drawText(int(pt.x() - 15), int(pt.y() - 10), val_text)
            
        painter.setPen(QPen(QColor("#38BDF8"), 2.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        for i in range(len(cash_points) - 1):
            painter.drawLine(cash_points[i], cash_points[i+1])
        for idx, pt in enumerate(cash_points):
            painter.drawEllipse(pt, 3, 3)
            val_text = format_inr(self._cash_data[idx], include_symbol=False)
            painter.setFont(QFont("Segoe UI", 8))
            painter.drawText(int(pt.x() - 15), int(pt.y() - 10), val_text)
