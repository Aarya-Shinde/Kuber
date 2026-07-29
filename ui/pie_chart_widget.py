"""
Category Expense Donut & Income Sources Pie Chart Graphic Components.
Provides rich visual breakdowns of spending and earning by category using native QPainter.
Zero external dependencies.
"""
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel
from PyQt6.QtGui import QPainter, QColor, QPen, QFont, QBrush
from PyQt6.QtCore import Qt, QRectF
from db import queries
from utils.formatting import format_inr


class NativeDonutChart(QWidget):
    def __init__(self, title: str, colors: list[str]):
        super().__init__()
        self.setMinimumHeight(220)
        self.title = title
        self.colors = colors
        self.data_points = []
        self.total = 0.0

    def set_data(self, data: list[dict]):
        self.data_points = data
        self.total = sum(d["amount"] for d in data)
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Background
        painter.fillRect(self.rect(), QColor("#121815"))

        if not self.data_points or self.total <= 0:
            painter.setPen(QColor("#888888"))
            painter.setFont(QFont("Segoe UI", 10))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, f"No data for {self.title.lower()}")
            return

        # Layout metrics
        width = self.width()
        height = self.height()
        
        # Donut geometry
        center_x = width * 0.35
        center_y = height * 0.5
        outer_radius = min(width, height) * 0.4
        inner_radius = outer_radius * 0.6
        
        # Draw Arcs
        start_angle = 90 * 16
        for i, point in enumerate(self.data_points):
            span_angle = int(round((point["amount"] / self.total) * 360 * 16))
            if span_angle == 0:
                continue
                
            color = QColor(self.colors[i % len(self.colors)])
            
            # Draw pie slice (thick pen acts as donut arc)
            pen_width = outer_radius - inner_radius
            arc_radius = inner_radius + (pen_width / 2)
            arc_rect = QRectF(center_x - arc_radius, center_y - arc_radius, arc_radius * 2, arc_radius * 2)
            
            pen = QPen(color, pen_width)
            pen.setCapStyle(Qt.PenCapStyle.FlatCap)
            painter.setPen(pen)
            painter.drawArc(arc_rect, start_angle, -span_angle)
            
            start_angle -= span_angle

        # Draw Center Text
        painter.setPen(QColor("#FFFFFF"))
        font = QFont("Segoe UI", 14, QFont.Weight.Bold)
        painter.setFont(font)
        total_str = format_inr(self.total)
        
        fm = painter.fontMetrics()
        tw = fm.horizontalAdvance(total_str)
        th = fm.height()
        painter.drawText(int(center_x - tw/2), int(center_y + th/3), total_str)

        # Draw Legend
        legend_x = int(width * 0.65)
        legend_y_start = int(height * 0.2)
        
        painter.setFont(QFont("Segoe UI", 9))
        for i, point in enumerate(self.data_points):
            color = QColor(self.colors[i % len(self.colors)])
            y_pos = legend_y_start + (i * 25)
            
            # Swatch
            painter.setBrush(QBrush(color))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawRoundedRect(legend_x, y_pos - 10, 12, 12, 3, 3)
            
            # Text
            painter.setPen(QColor("#CCCCCC"))
            pct = (point["amount"] / self.total) * 100
            label = f"{point['name']}: ₹{point['amount']:,.0f} ({pct:.1f}%)"
            
            label = fm.elidedText(label, Qt.TextElideMode.ElideRight, width - legend_x - 20)
            painter.drawText(legend_x + 20, y_pos, label)


class CategoryPieChartWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        self._month = None

        hdr = QHBoxLayout()
        lbl = QLabel("Category Spending Donut")
        lbl.setObjectName("SectionTitle")
        hdr.addWidget(lbl)
        hdr.addStretch()
        self.layout.addLayout(hdr)

        colors = ['#EF4444', '#F97316', '#F59E0B', '#EC4899', '#8B5CF6', '#6366F1']
        self.chart = NativeDonutChart("Category Spending", colors)
        self.layout.addWidget(self.chart)

        self.refresh()

    def set_month(self, month: str | None):
        self._month = month
        self.refresh()

    def refresh(self):
        breakdown = queries.get_category_spending_breakdown(self._month)
        if not breakdown:
            self.chart.set_data([])
            return
            
        data = [{"name": b["category"], "amount": b["amount"]} for b in breakdown[:6]]
        self.chart.set_data(data)


class IncomePieChartWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        self._month = None

        hdr = QHBoxLayout()
        lbl = QLabel("Income Sources Donut")
        lbl.setObjectName("SectionTitle")
        hdr.addWidget(lbl)
        hdr.addStretch()
        self.layout.addLayout(hdr)

        colors = ['#10B981', '#38BDF8', '#FBBF24', '#818CF8', '#2DD4BF', '#C084FC']
        self.chart = NativeDonutChart("Income Sources", colors)
        self.layout.addWidget(self.chart)

        self.refresh()

    def set_month(self, month: str | None):
        self._month = month
        self.refresh()

    def refresh(self):
        breakdown = queries.get_income_breakdown(self._month)
        if not breakdown:
            self.chart.set_data([])
            return
            
        data = [{"name": b["category"], "amount": b["amount"]} for b in breakdown[:6]]
        self.chart.set_data(data)
