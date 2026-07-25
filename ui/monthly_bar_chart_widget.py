"""
Monthly Budget vs Actual Spending Bar Chart Widget.
Renders side-by-side grouped bars for Income, Expense, and Net Savings
across historical months.
"""
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton
from PyQt6.QtGui import QPainter, QColor, QPen, QFont
from PyQt6.QtCore import Qt
from db import queries
from utils.formatting import format_inr

try:
    from PyQt6.QtWebEngineWidgets import QWebEngineView
    HAS_WEBENGINE = True
except ImportError:
    HAS_WEBENGINE = False


class MonthlyBarNativeWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(220)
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

            # Expense bar
            painter.setBrush(QColor(239, 68, 68))
            painter.drawRoundedRect(int(x + bar_w + 4), int(padding_top + chart_h - exp_h), int(bar_w), int(exp_h), 3, 3)

            painter.setPen(QColor("#AAAAAA"))
            painter.setFont(QFont("Segoe UI", 8))
            painter.drawText(int(x), int(height - 10), m["month"])


class MonthlyBarChartWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        hdr = QHBoxLayout()
        hdr.addWidget(QLabel("<b style='font-size:13px; color:#FFFFFF;'>Monthly Budget vs Actual Comparison</b>"))
        hdr.addStretch()
        hdr.addWidget(QLabel("<span style='color:#10B981; font-size:11px; font-weight:bold;'>■ Income</span> &nbsp;|&nbsp; <span style='color:#EF4444; font-size:11px; font-weight:bold;'>■ Expense</span> &nbsp;|&nbsp; <span style='color:#F59E0B; font-size:11px; font-weight:bold;'>■ Net Savings</span>"))
        layout.addLayout(hdr)

        if HAS_WEBENGINE:
            self.web_view = QWebEngineView()
            self.web_view.setMinimumHeight(240)
            layout.addWidget(self.web_view)
        else:
            self.native_chart = MonthlyBarNativeWidget()
            layout.addWidget(self.native_chart)

        self.refresh()

    def refresh(self):
        if HAS_WEBENGINE:
            self._render_echarts()
        else:
            self.native_chart.refresh_data()

    def _render_echarts(self):
        monthly = queries.get_monthly_cashflow()[-8:]
        months = [m["month"] for m in monthly]
        incomes = [m["income"] for m in monthly]
        expenses = [m["expense"] for m in monthly]
        savings = [round(m["income"] - m["expense"], 2) for m in monthly]

        if not months:
            months = ["No Data"]
            incomes = [0]
            expenses = [0]
            savings = [0]

        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8">
            <script src="https://cdn.jsdelivr.net/npm/echarts@5.4.3/dist/echarts.min.js"></script>
            <style>
                body {{ background-color: #121815; margin: 0; color: #FFF; font-family: sans-serif; overflow: hidden; }}
                #main {{ width: 100%; height: 240px; }}
            </style>
        </head>
        <body>
            <div id="main"></div>
            <script>
                var chart = echarts.init(document.getElementById('main'), 'dark');
                var option = {{
                    backgroundColor: '#121815',
                    tooltip: {{
                        trigger: 'axis',
                        axisPointer: {{ type: 'shadow', shadowStyle: {{ color: 'rgba(255,255,255,0.05)' }} }},
                        formatter: function(params) {{
                            var res = '<b>' + params[0].name + '</b><br/>';
                            for (var i = 0; i < params.length; i++) {{
                                var color = params[i].color;
                                res += '<span style="color:' + color + ';">■</span> ' + params[i].seriesName + ': <b>₹' + params[i].value.toLocaleString() + '</b><br/>';
                            }}
                            return res;
                        }}
                    }},
                    legend: {{ show: false }},
                    grid: {{ left: '4%', right: '4%', bottom: '12%', top: '12%', containLabel: true }},
                    xAxis: {{
                        type: 'category',
                        data: {months},
                        axisLine: {{ lineStyle: {{ color: '#23342B' }} }},
                        axisLabel: {{ color: '#9CA3AF', fontSize: 11, fontWeight: 'bold' }}
                    }},
                    yAxis: {{
                        type: 'value',
                        axisLine: {{ lineStyle: {{ color: '#23342B' }} }},
                        splitLine: {{ lineStyle: {{ color: '#1C2621', type: 'dashed' }} }},
                        axisLabel: {{
                            color: '#9CA3AF',
                            fontSize: 11,
                            formatter: function (value) {{
                                if (value >= 10000000) return '₹' + (value / 10000000).toFixed(1) + 'Cr';
                                if (value >= 100000) return '₹' + (value / 100000).toFixed(1) + 'L';
                                if (value >= 1000) return '₹' + (value / 1000).toFixed(0) + 'k';
                                return '₹' + value;
                            }}
                        }}
                    }},
                    series: [
                        {{
                            name: 'Income',
                            type: 'bar',
                            barGap: '20%',
                            barMaxWidth: 24,
                            data: {incomes},
                            itemStyle: {{
                                color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
                                    {{ offset: 0, color: '#34D399' }},
                                    {{ offset: 1, color: '#059669' }}
                                ]),
                                borderRadius: [4, 4, 0, 0]
                            }}
                        }},
                        {{
                            name: 'Expense',
                            type: 'bar',
                            barMaxWidth: 24,
                            data: {expenses},
                            itemStyle: {{
                                color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
                                    {{ offset: 0, color: '#F87171' }},
                                    {{ offset: 1, color: '#DC2626' }}
                                ]),
                                borderRadius: [4, 4, 0, 0]
                            }}
                        }},
                        {{
                            name: 'Net Savings',
                            type: 'bar',
                            barMaxWidth: 24,
                            data: {savings},
                            itemStyle: {{
                                color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
                                    {{ offset: 0, color: '#FBBF24' }},
                                    {{ offset: 1, color: '#D97706' }}
                                ]),
                                borderRadius: [4, 4, 0, 0]
                            }}
                        }}
                    ]
                }};
                chart.setOption(option);
                window.onresize = function() {{ chart.resize(); }};
            </script>
        </body>
        </html>
        """
        self.web_view.setHtml(html)
