"""
Stock Market Style Smooth Area Cash Flow Trend Chart.
Renders Income (Green) and Expenses (Red) as smooth curves with gradients.
Supports WebEngine ECharts with pure PyQt QPainter fallback.
"""
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel
from PyQt6.QtGui import QPainter, QColor, QPen, QFont, QPolygonF, QBrush
from PyQt6.QtCore import Qt, QPointF
from db import queries
from utils.formatting import format_inr

try:
    from PyQt6.QtWebEngineWidgets import QWebEngineView
    HAS_WEBENGINE = True
except ImportError:
    HAS_WEBENGINE = False


class StockChartNativeWidget(QWidget):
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

        # Expense Fill & Line
        exp_brush = QBrush(QColor(239, 68, 68, 60))
        painter.setBrush(exp_brush)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawPolygon(exp_poly)
        painter.setPen(QPen(QColor("#EF4444"), 2))
        for i in range(len(exp_points) - 1):
            painter.drawLine(exp_points[i], exp_points[i+1])

        # Income Fill & Line
        inc_brush = QBrush(QColor(16, 185, 129, 60))
        painter.setBrush(inc_brush)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawPolygon(inc_poly)
        painter.setPen(QPen(QColor("#10B981"), 2))
        for i in range(len(inc_points) - 1):
            painter.drawLine(inc_points[i], inc_points[i+1])

        # Permanent Data Labels (No Hover Needed)
        painter.setFont(QFont("Segoe UI", 7, QFont.Weight.Bold))
        for idx, pt in enumerate(inc_points):
            val = self._data[idx]["income"]
            if val > 0:
                painter.setPen(QColor("#10B981"))
                painter.drawText(int(pt.x() - 20), int(pt.y() - 5), 40, 12, Qt.AlignmentFlag.AlignCenter, format_inr(val, include_symbol=False))

        for idx, pt in enumerate(exp_points):
            val = self._data[idx]["expense"]
            if val > 0:
                painter.setPen(QColor("#EF4444"))
                painter.drawText(int(pt.x() - 20), int(pt.y() + 15), 40, 12, Qt.AlignmentFlag.AlignCenter, format_inr(val, include_symbol=False))


class StockChartWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)

        # Compact Header Legend
        hdr = QHBoxLayout()
        hdr.addWidget(QLabel("<b style='font-size:12px;'>Cash Flow Trend</b>"))
        hdr.addStretch()
        hdr.addWidget(QLabel("<span style='color:#10B981; font-size:11px;'>● Income</span> &nbsp;|&nbsp; <span style='color:#EF4444; font-size:11px;'>● Expense</span>"))
        layout.addLayout(hdr)

        if HAS_WEBENGINE:
            self.web_view = QWebEngineView()
            self.web_view.setMinimumHeight(190)
            self.web_view.setMaximumHeight(210)
            layout.addWidget(self.web_view)
        else:
            self.native_chart = StockChartNativeWidget()
            layout.addWidget(self.native_chart)

        self.refresh()

    def refresh(self):
        if HAS_WEBENGINE:
            self._render_echarts()
        else:
            self.native_chart.refresh_data()

    def _render_echarts(self):
        monthly = queries.get_monthly_cashflow()
        months = [m["month"] for m in monthly[-12:]]
        incomes = [m["income"] for m in monthly[-12:]]
        expenses = [m["expense"] for m in monthly[-12:]]

        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <script src="https://cdn.jsdelivr.net/npm/echarts@5.4.3/dist/echarts.min.js"></script>
            <style>
                body {{ background-color: #121815; margin: 0; color: #FFF; font-family: sans-serif; }}
                #main {{ width: 100%; height: 190px; }}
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
                        axisPointer: {{ type: 'cross', label: {{ backgroundColor: '#1B2620' }} }} 
                    }},
                    legend: {{ show: false }},
                    grid: {{ left: '4%', right: '4%', bottom: '8%', top: '14%', containLabel: true }},
                    xAxis: {{
                        type: 'category',
                        boundaryGap: false,
                        data: {months},
                        axisLine: {{ lineStyle: {{ color: '#1B2620' }} }},
                        axisLabel: {{ color: '#888', fontSize: 10 }}
                    }},
                    yAxis: {{
                        type: 'value',
                        axisLine: {{ lineStyle: {{ color: '#1B2620' }} }},
                        splitLine: {{ lineStyle: {{ color: '#1B2620', type: 'dashed' }} }},
                        axisLabel: {{ color: '#888', fontSize: 10 }}
                    }},
                    series: [
                        {{
                            name: 'Income',
                            type: 'line',
                            smooth: true,
                            showSymbol: true,
                            symbolSize: 6,
                            data: {incomes},
                            itemStyle: {{ color: '#10B981' }},
                            lineStyle: {{ width: 3, color: '#10B981' }},
                            label: {{
                                show: true,
                                position: 'top',
                                color: '#10B981',
                                fontSize: 10,
                                fontWeight: 'bold',
                                formatter: function(params) {{
                                    var val = params.value;
                                    if (val === 0) return '';
                                    if (val >= 10000000) return '₹' + (val/10000000).toFixed(1) + 'Cr';
                                    if (val >= 100000) return '₹' + (val/100000).toFixed(1) + 'L';
                                    if (val >= 1000) return '₹' + (val/1000).toFixed(0) + 'k';
                                    return '₹' + val;
                                }}
                            }},
                            areaStyle: {{
                                color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
                                    {{ offset: 0, color: 'rgba(16,185,129,0.4)' }},
                                    {{ offset: 1, color: 'rgba(16,185,129,0.0)' }}
                                ])
                            }}
                        }},
                        {{
                            name: 'Expense',
                            type: 'line',
                            smooth: true,
                            showSymbol: true,
                            symbolSize: 6,
                            data: {expenses},
                            itemStyle: {{ color: '#EF4444' }},
                            lineStyle: {{ width: 3, color: '#EF4444' }},
                            label: {{
                                show: true,
                                position: 'bottom',
                                color: '#EF4444',
                                fontSize: 10,
                                fontWeight: 'bold',
                                formatter: function(params) {{
                                    var val = params.value;
                                    if (val === 0) return '';
                                    if (val >= 10000000) return '₹' + (val/10000000).toFixed(1) + 'Cr';
                                    if (val >= 100000) return '₹' + (val/100000).toFixed(1) + 'L';
                                    if (val >= 1000) return '₹' + (val/1000).toFixed(0) + 'k';
                                    return '₹' + val;
                                }}
                            }},
                            areaStyle: {{
                                color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
                                    {{ offset: 0, color: 'rgba(239,68,68,0.4)' }},
                                    {{ offset: 1, color: 'rgba(239,68,68,0.0)' }}
                                ])
                            }}
                        }}
                    ]
                }};
                chart.setOption(option);
            </script>
        </body>
        </html>
        """
        self.web_view.setHtml(html)

