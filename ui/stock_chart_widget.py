"""
Stock Market Style Smooth Area Cash Flow Trend Chart.
Renders Income (Green) and Expenses (Red) as smooth curves with gradients
using pure QPainter, eliminating all external browser dependencies.
"""
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel
from PyQt6.QtGui import QPainter, QColor, QPen, QFont, QPolygonF, QBrush
from PyQt6.QtCore import Qt, QPointF
from db import queries
from utils.formatting import format_inr


class StockChartWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.layout.setSpacing(4)

        # Compact Header Legend
        hdr = QHBoxLayout()
        hdr.addWidget(QLabel("<b style='font-size:12px;'>Cash Flow Trend</b>"))
        hdr.addStretch()
        hdr.addWidget(QLabel("<span style='color:#10B981; font-size:11px;'>● Income</span> &nbsp;|&nbsp; <span style='color:#EF4444; font-size:11px;'>● Expense</span>"))
        self.layout.addLayout(hdr)

        self.chart = _StockChartNativeCanvas()
        self.layout.addWidget(self.chart)

    def refresh(self):
        self.chart.refresh_data()


class _StockChartNativeCanvas(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(180)
        self.setMaximumHeight(210)
        self._data = []
        self.refresh_data()

    def refresh_data(self):
        cashflows = queries.get_monthly_cashflow()
        self._data = cashflows[-12:]  # Last 12 months
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        rect = self.rect()
        width = rect.width()
        height = rect.height()

        # Background
        painter.fillRect(rect, QColor("#121815"))

        if not self._data:
            painter.setPen(QColor("#888888"))
            painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, "No financial flow data logged yet.")
            return

        # Chart margins
        padding_left = 65
        padding_right = 30
        padding_top = 25
        padding_bottom = 35

        chart_w = width - padding_left - padding_right
        chart_h = height - padding_top - padding_bottom

        # Find max value for scaling
        max_val = max(max(m["income"], m["expense"]) for m in self._data) or 1.0

        # Draw Grid Lines
        painter.setPen(QPen(QColor("#1B2620"), 1, Qt.PenStyle.DashLine))
        grid_steps = 3
        for i in range(grid_steps + 1):
            y = padding_top + (chart_h / grid_steps) * i
            painter.drawLine(int(padding_left), int(y), int(width - padding_right), int(y))
            val = max_val * (1 - i / grid_steps)
            painter.setPen(QColor("#888888"))
            painter.setFont(QFont("Segoe UI", 7))
            painter.drawText(5, int(y + 3), format_inr(val, include_symbol=False))
            painter.setPen(QPen(QColor("#1B2620"), 1, Qt.PenStyle.DashLine))

        # Render Area Polygons
        num_months = len(self._data)
        col_w = chart_w / max(1, (num_months - 1))
        
        inc_poly = QPolygonF()
        exp_poly = QPolygonF()
        
        inc_poly.append(QPointF(padding_left, padding_top + chart_h))
        exp_poly.append(QPointF(padding_left, padding_top + chart_h))
        
        inc_points = []
        exp_points = []

        for idx, m in enumerate(self._data):
            x = padding_left + col_w * idx
            
            inc_y = padding_top + chart_h - (m["income"] / max_val) * chart_h
            exp_y = padding_top + chart_h - (m["expense"] / max_val) * chart_h
            
            inc_points.append(QPointF(x, inc_y))
            exp_points.append(QPointF(x, exp_y))
            
            inc_poly.append(QPointF(x, inc_y))
            exp_poly.append(QPointF(x, exp_y))
            
            # X-Axis Month Label
            painter.setPen(QColor("#AAAAAA"))
            painter.setFont(QFont("Segoe UI", 8))
            painter.drawText(
                int(x - 25), int(height - 12), 50, 16,
                Qt.AlignmentFlag.AlignCenter, m["month"]
            )

        last_x = padding_left + col_w * (num_months - 1)
        inc_poly.append(QPointF(last_x, padding_top + chart_h))
        exp_poly.append(QPointF(last_x, padding_top + chart_h))

        from PyQt6.QtGui import QLinearGradient
        
        # Expense Area Fill
        grad_exp = QLinearGradient(0, padding_top, 0, padding_top + chart_h)
        grad_exp.setColorAt(0, QColor(239, 68, 68, 80))
        grad_exp.setColorAt(1, QColor(239, 68, 68, 5))
        painter.setBrush(QBrush(grad_exp))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawPolygon(exp_poly)
        
        # Income Area Fill
        grad_inc = QLinearGradient(0, padding_top, 0, padding_top + chart_h)
        grad_inc.setColorAt(0, QColor(16, 185, 129, 80))
        grad_inc.setColorAt(1, QColor(16, 185, 129, 5))
        painter.setBrush(QBrush(grad_inc))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawPolygon(inc_poly)

        # Draw Lines & Points on Top
        painter.setBrush(QColor("#121815"))
        
        # Expense Line & Points
        painter.setPen(QPen(QColor("#EF4444"), 2.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        for i in range(len(exp_points) - 1):
            painter.drawLine(exp_points[i], exp_points[i+1])
        for pt in exp_points:
            painter.drawEllipse(pt, 3, 3)

        # Income Line & Points
        painter.setPen(QPen(QColor("#10B981"), 2.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        for i in range(len(inc_points) - 1):
            painter.drawLine(inc_points[i], inc_points[i+1])
        for pt in inc_points:
            painter.drawEllipse(pt, 3, 3)

        # Permanent Data Labels
        painter.setFont(QFont("Segoe UI", 7, QFont.Weight.Bold))
        for idx, pt in enumerate(inc_points):
            val = self._data[idx]["income"]
            if val > 0:
                painter.setPen(QColor("#10B981"))
                painter.drawText(int(pt.x() - 20), int(pt.y() - 8), 40, 12, Qt.AlignmentFlag.AlignCenter, format_inr(val, include_symbol=False))

        for idx, pt in enumerate(exp_points):
            val = self._data[idx]["expense"]
            if val > 0:
                painter.setPen(QColor("#EF4444"))
                painter.drawText(int(pt.x() - 20), int(pt.y() + 8), 40, 12, Qt.AlignmentFlag.AlignCenter, format_inr(val, include_symbol=False))
