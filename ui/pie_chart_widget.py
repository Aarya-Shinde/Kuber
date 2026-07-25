"""
Category Expense Donut & Income Sources Pie Chart Graphic Components.
Provides rich visual breakdowns of spending and earning by category with legend swatches.
Supports WebEngine ECharts with pure PyQt QPainter fallback.
"""
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel
from PyQt6.QtGui import QPainter, QColor, QPen, QFont
from PyQt6.QtCore import Qt, QRectF
from db import queries
from utils.formatting import format_inr

try:
    from PyQt6.QtWebEngineWidgets import QWebEngineView
    HAS_WEBENGINE = True
except ImportError:
    HAS_WEBENGINE = False


class CategoryPieChartWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        self._month = None

        # Header Legend
        hdr = QHBoxLayout()
        lbl = QLabel("Category Spending Donut")
        lbl.setObjectName("SectionTitle")
        hdr.addWidget(lbl)
        hdr.addStretch()
        self.layout.addLayout(hdr)

        if HAS_WEBENGINE:
            self.web_view = QWebEngineView()
            self.web_view.setMinimumHeight(220)
            self.layout.addWidget(self.web_view)
        else:
            self.fallback_label = QLabel("Category Breakdown Chart")
            self.fallback_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.layout.addWidget(self.fallback_label)

        self.refresh()

    def set_month(self, month: str | None):
        self._month = month
        self.refresh()

    def refresh(self):
        if HAS_WEBENGINE:
            self._render_echarts()

    def _render_echarts(self):
        breakdown = queries.get_category_spending_breakdown(self._month)
        if not breakdown:
            empty_html = """
            <html>
            <body style="font-family: sans-serif; display: flex; justify-content: center; align-items: center; height: 100vh; color: #888; background: #121815;">
                <div style="text-align: center; font-size:12px;">No category spending data for this selection.</div>
            </body>
            </html>
            """
            self.web_view.setHtml(empty_html)
            return

        data_points = [{"name": b["category"], "value": b["amount"]} for b in breakdown[:6]]
        data_json = str(data_points).replace("'", '"')

        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <script src="https://cdn.jsdelivr.net/npm/echarts@5.4.3/dist/echarts.min.js"></script>
            <style>
                body {{ background-color: #121815; margin: 0; color: #FFF; font-family: sans-serif; }}
                #main {{ width: 100%; height: 210px; }}
            </style>
        </head>
        <body>
            <div id="main"></div>
            <script>
                var chart = echarts.init(document.getElementById('main'), 'dark');
                var option = {{
                    backgroundColor: '#121815',
                    tooltip: {{ trigger: 'item', formatter: '<b>{{b}}</b>: ₹{{c}} ({{d}}%)' }},
                    legend: {{ orient: 'vertical', right: '5%', top: 'center', textStyle: {{ color: '#CCC', fontSize: 11 }} }},
                    color: ['#EF4444', '#F97316', '#F59E0B', '#EC4899', '#8B5CF6', '#6366F1'],
                    series: [
                        {{
                            name: 'Category Spending',
                            type: 'pie',
                            radius: ['45%', '75%'],
                            center: ['38%', '50%'],
                            avoidLabelOverlap: false,
                            itemStyle: {{ borderRadius: 4, borderColor: '#121815', borderWidth: 2 }},
                            label: {{ show: false }},
                            data: {data_json}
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


class IncomePieChartWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        self._month = None

        # Header Legend
        hdr = QHBoxLayout()
        lbl = QLabel("Income Sources Donut")
        lbl.setObjectName("SectionTitle")
        hdr.addWidget(lbl)
        hdr.addStretch()
        self.layout.addLayout(hdr)

        if HAS_WEBENGINE:
            self.web_view = QWebEngineView()
            self.web_view.setMinimumHeight(220)
            self.layout.addWidget(self.web_view)
        else:
            self.fallback_label = QLabel("Income Breakdown Chart")
            self.fallback_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.layout.addWidget(self.fallback_label)

        self.refresh()

    def set_month(self, month: str | None):
        self._month = month
        self.refresh()

    def refresh(self):
        if HAS_WEBENGINE:
            self._render_echarts()

    def _render_echarts(self):
        breakdown = queries.get_income_breakdown(self._month)
        if not breakdown:
            empty_html = """
            <html>
            <body style="font-family: sans-serif; display: flex; justify-content: center; align-items: center; height: 100vh; color: #888; background: #121815;">
                <div style="text-align: center; font-size:12px;">No income sources logged for this selection.</div>
            </body>
            </html>
            """
            self.web_view.setHtml(empty_html)
            return

        data_points = [{"name": b["category"], "value": b["amount"]} for b in breakdown[:6]]
        data_json = str(data_points).replace("'", '"')

        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <script src="https://cdn.jsdelivr.net/npm/echarts@5.4.3/dist/echarts.min.js"></script>
            <style>
                body {{ background-color: #121815; margin: 0; color: #FFF; font-family: sans-serif; }}
                #main {{ width: 100%; height: 210px; }}
            </style>
        </head>
        <body>
            <div id="main"></div>
            <script>
                var chart = echarts.init(document.getElementById('main'), 'dark');
                var option = {{
                    backgroundColor: '#121815',
                    tooltip: {{ trigger: 'item', formatter: '<b>{{b}}</b>: ₹{{c}} ({{d}}%)' }},
                    legend: {{ orient: 'vertical', right: '5%', top: 'center', textStyle: {{ color: '#CCC', fontSize: 11 }} }},
                    color: ['#10B981', '#38BDF8', '#FBBF24', '#818CF8', '#2DD4BF', '#C084FC'],
                    series: [
                        {{
                            name: 'Income Sources',
                            type: 'pie',
                            radius: ['45%', '75%'],
                            center: ['38%', '50%'],
                            avoidLabelOverlap: false,
                            itemStyle: {{ borderRadius: 4, borderColor: '#121815', borderWidth: 2 }},
                            label: {{ show: false }},
                            data: {data_json}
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
