from PyQt6.QtCore import Qt, QRectF
from PyQt6.QtGui import QColor, QFont, QPainter, QPen
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QWidget

from db import queries
from utils.formatting import format_inr


class SavingsInvestmentChartWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(285)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(18)

        monthly_panel = QVBoxLayout()
        monthly_panel.setSpacing(6)
        monthly_panel.addWidget(self._section_header(
            "Investments",
            "#8B5CF6",
            "Investment",
            "#10B981",
            "Liquidated income",
        ))
        self.monthly_chart = _MonthlyInvestmentCanvas()
        monthly_panel.addWidget(self.monthly_chart)
        layout.addLayout(monthly_panel, stretch=3)

        distribution_panel = QVBoxLayout()
        distribution_panel.setSpacing(6)
        distribution_panel.addWidget(self._section_header("Current Investments"))
        self.distribution_chart = _AssetDistributionCanvas()
        distribution_panel.addWidget(self.distribution_chart)
        layout.addLayout(distribution_panel, stretch=2)

    @staticmethod
    def _section_header(title, *legend_items):
        header = QHBoxLayout()
        label = QLabel(f"<b style='font-size:13px; color:#FFFFFF;'>{title}</b>")
        header.addWidget(label)
        header.addStretch()
        for index in range(0, len(legend_items), 2):
            color, legend = legend_items[index:index + 2]
            header.addWidget(QLabel(
                f"<span style='color:{color}; font-size:11px; font-weight:bold;'>"
                f"■ {legend}</span>"
            ))
        wrapper = QWidget()
        wrapper.setLayout(header)
        return wrapper

    def refresh(self):
        data = queries.get_investment_dashboard_data()
        self.monthly_chart.set_data(data["monthly"][-6:])
        self.distribution_chart.set_data(data["distribution"])


class _MonthlyInvestmentCanvas(QWidget):
    INVESTMENT_COLOR = QColor("#8B5CF6")
    LIQUIDATION_COLOR = QColor("#10B981")

    def __init__(self, parent=None):
        super().__init__(parent)
        self._data = []
        self.setMinimumHeight(235)

    def set_data(self, data):
        self._data = data
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = self.rect()
        painter.fillRect(rect, QColor("#121815"))

        max_value = max(
            (
                max(month["investment"], month["liquidation_income"], 0.0)
                for month in self._data
            ),
            default=0.0,
        )
        if not self._data or max_value <= 0:
            painter.setPen(QColor("#888888"))
            painter.drawText(
                rect,
                Qt.AlignmentFlag.AlignCenter,
                "No investment or liquidation income to display.",
            )
            return

        padding_left, padding_right = 65, 12
        padding_top, padding_bottom = 15, 30
        chart_width = rect.width() - padding_left - padding_right
        chart_height = rect.height() - padding_top - padding_bottom
        if chart_width <= 0 or chart_height <= 0:
            return

        painter.setFont(QFont("Segoe UI", 7))
        for step in range(4):
            ratio = step / 3
            y = padding_top + chart_height * ratio
            tick = max_value * (1 - ratio)
            painter.setPen(QPen(QColor("#26332C"), 1, Qt.PenStyle.DashLine))
            painter.drawLine(
                padding_left, int(y), rect.width() - padding_right, int(y)
            )
            painter.setPen(QColor("#9AA3A0"))
            painter.drawText(
                2,
                int(y + 3),
                format_inr(tick, include_symbol=False),
            )

        group_width = chart_width / len(self._data)
        bar_width = min(19.0, group_width * 0.32)
        gap = min(4.0, group_width * 0.06)
        for index, month in enumerate(self._data):
            center_x = padding_left + group_width * (index + 0.5)
            for offset, key, color in (
                (-bar_width / 2 - gap / 2, "investment", self.INVESTMENT_COLOR),
                (bar_width / 2 + gap / 2, "liquidation_income", self.LIQUIDATION_COLOR),
            ):
                value = max(0.0, month[key])
                bar_height = value / max_value * chart_height
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(color)
                painter.drawRoundedRect(
                    int(center_x + offset - bar_width / 2),
                    int(padding_top + chart_height - bar_height),
                    max(1, int(bar_width)),
                    max(1, int(bar_height)),
                    3,
                    3,
                )

            painter.setPen(QColor("#AAAAAA"))
            painter.drawText(
                int(center_x - group_width / 2),
                rect.height() - 9,
                int(group_width),
                14,
                Qt.AlignmentFlag.AlignCenter,
                month["month"],
            )


class _AssetDistributionCanvas(QWidget):
    COLORS = [
        "#8B5CF6", "#10B981", "#F59E0B", "#38BDF8", "#EF4444",
        "#EC4899", "#14B8A6", "#A3E635", "#F97316", "#818CF8",
    ]

    def __init__(self, parent=None):
        super().__init__(parent)
        self._data = []
        self.setMinimumHeight(235)

    def set_data(self, data):
        self._data = data
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = self.rect()
        painter.fillRect(rect, QColor("#121815"))

        total = sum(item["amount"] for item in self._data)
        if not self._data or total <= 0:
            painter.setPen(QColor("#888888"))
            painter.drawText(
                rect,
                Qt.AlignmentFlag.AlignCenter,
                "No current investments to display.",
            )
            return

        diameter = min(rect.height() * 0.78, rect.width() * 0.48)
        pie_rect = QRectF(
            rect.width() * 0.04,
            (rect.height() - diameter) / 2,
            diameter,
            diameter,
        )
        start_angle = 90 * 16
        for index, item in enumerate(self._data):
            span_angle = int(round(item["amount"] / total * 360 * 16))
            if span_angle <= 0:
                continue
            painter.setPen(QPen(QColor("#121815"), 1))
            painter.setBrush(QColor(self.COLORS[index % len(self.COLORS)]))
            painter.drawPie(pie_rect, start_angle, span_angle)
            start_angle += span_angle

        legend_x = int(rect.width() * 0.53)
        available_height = max(1, rect.height() - 16)
        row_height = min(25, available_height / len(self._data))
        font_size = 9 if row_height >= 20 else 7
        painter.setFont(QFont("Segoe UI", font_size))
        for index, item in enumerate(self._data):
            y = int(8 + row_height * (index + 0.5))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(self.COLORS[index % len(self.COLORS)]))
            painter.drawRoundedRect(legend_x, y - 6, 11, 11, 3, 3)

            percentage = item["amount"] / total * 100
            label = (
                f"{item['name']}: {format_inr(item['amount'])} "
                f"({percentage:.1f}%)"
            )
            painter.setPen(QColor("#CCCCCC"))
            painter.drawText(
                legend_x + 17,
                y + 4,
                painter.fontMetrics().elidedText(
                    label,
                    Qt.TextElideMode.ElideRight,
                    rect.width() - legend_x - 20,
                ),
            )
