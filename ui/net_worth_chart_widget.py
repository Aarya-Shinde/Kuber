"""
Net Worth & Wealth Trajectory Chart Widget.
Backtraces cumulative Net Worth and Liquid Cash over historical months
to display an executive wealth compounding area chart.
"""
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel
from PyQt6.QtGui import QPainter, QColor, QPen, QFont, QPolygonF
from PyQt6.QtCore import Qt, QPointF
from db import queries
from utils.formatting import format_inr

try:
    from PyQt6.QtWebEngineWidgets import QWebEngineView
    HAS_WEBENGINE = True
except ImportError:
    HAS_WEBENGINE = False


class NetWorthNativeWidget(QWidget):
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

        # Current balances
        total_cash = sum(queries.get_account_balance(acc.id) for acc in queries.list_accounts())
        portfolio = queries.get_portfolio_summary()
        total_assets = portfolio.get("total_assets_current", 0.0)
        current_nw = total_cash + total_assets

        # Backtrace
        months = []
        nw_vals = []
        cash_vals = []

        curr_nw = current_nw
        curr_cash = total_cash

        # Reverse iterate from latest to earliest to backtrace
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

        max_val = max(max(self._nw_data, default=1.0), max(self._cash_data, default=1.0), 1.0)

        # Draw Grid
        painter.setPen(QPen(QColor("#1B2620"), 1, Qt.PenStyle.DashLine))
        for i in range(4):
            y = padding_top + (chart_h / 3) * i
            painter.drawLine(int(padding_left), int(y), int(width - padding_right), int(y))
            val = max_val * (1 - i / 3)
            painter.setPen(QColor("#888888"))
            painter.setFont(QFont("Segoe UI", 7))
            painter.drawText(5, int(y + 3), format_inr(val, include_symbol=False))
            painter.setPen(QPen(QColor("#1B2620"), 1, Qt.PenStyle.DashLine))

        # Render Area
        num_months = len(self._months)
        col_w = chart_w / max(1, (num_months - 1))
        poly = QPolygonF()
        poly.append(QPointF(padding_left, padding_top + chart_h))

        for idx, val in enumerate(self._nw_data):
            x = padding_left + col_w * idx
            y = padding_top + chart_h - (val / max_val) * chart_h
            poly.append(QPointF(x, y))
            painter.setPen(QColor("#AAAAAA"))
            painter.setFont(QFont("Segoe UI", 8))
            painter.drawText(int(x - 15), int(height - 10), self._months[idx])

        poly.append(QPointF(padding_left + chart_w, padding_top + chart_h))
        painter.setPen(QPen(QColor("#10B981"), 2))
        painter.setBrush(QColor(16, 185, 129, 60))
        painter.drawPolygon(poly)


class NetWorthChartWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        hdr = QHBoxLayout()
        hdr.addWidget(QLabel("<b style='font-size:13px; color:#FFFFFF;'>Wealth & Net Worth Trajectory</b>"))
        hdr.addStretch()
        hdr.addWidget(QLabel("<span style='color:#10B981; font-size:11px; font-weight:bold;'>● Net Worth</span> &nbsp;|&nbsp; <span style='color:#38BDF8; font-size:11px; font-weight:bold;'>● Liquid Cash</span>"))
        layout.addLayout(hdr)

        if HAS_WEBENGINE:
            self.web_view = QWebEngineView()
            self.web_view.setMinimumHeight(220)
            layout.addWidget(self.web_view)
        else:
            self.native_chart = NetWorthNativeWidget()
            layout.addWidget(self.native_chart)

        self.refresh()

    def refresh(self):
        if HAS_WEBENGINE:
            self._render_echarts()
        else:
            self.native_chart.refresh_data()

    def _render_echarts(self):
        monthly = queries.get_monthly_cashflow()[-8:]
        total_cash = sum(queries.get_account_balance(acc.id) for acc in queries.list_accounts())
        portfolio = queries.get_portfolio_summary()
        total_assets = portfolio.get("total_assets_current", 0.0)
        current_nw = total_cash + total_assets

        months = []
        nw_vals = []
        cash_vals = []

        curr_nw = current_nw
        curr_cash = total_cash

        for m in reversed(monthly):
            months.insert(0, m["month"])
            nw_vals.insert(0, round(curr_nw, 2))
            cash_vals.insert(0, round(curr_cash, 2))
            net_flow = m["income"] - m["expense"]
            curr_nw -= net_flow
            curr_cash -= net_flow

        if not months:
            months = ["Current"]
            nw_vals = [round(current_nw, 2)]
            cash_vals = [round(total_cash, 2)]

        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8">
            <script src="https://cdn.jsdelivr.net/npm/echarts@5.4.3/dist/echarts.min.js"></script>
            <style>
                body {{ background-color: #121815; margin: 0; color: #FFF; font-family: sans-serif; overflow: hidden; }}
                #main {{ width: 100%; height: 220px; }}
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
                        axisPointer: {{ type: 'cross', label: {{ backgroundColor: '#1B2620' }} }},
                        formatter: function(params) {{
                            var res = '<b>' + params[0].name + '</b><br/>';
                            for (var i = 0; i < params.length; i++) {{
                                var color = params[i].color;
                                res += '<span style="color:' + color + ';">●</span> ' + params[i].seriesName + ': <b>₹' + params[i].value.toLocaleString() + '</b><br/>';
                            }}
                            return res;
                        }}
                    }},
                    legend: {{ show: false }},
                    grid: {{ left: '4%', right: '4%', bottom: '12%', top: '12%', containLabel: true }},
                    xAxis: {{
                        type: 'category',
                        boundaryGap: false,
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
                            name: 'Net Worth',
                            type: 'line',
                            smooth: true,
                            showSymbol: true,
                            symbolSize: 6,
                            data: {nw_vals},
                            itemStyle: {{ color: '#10B981' }},
                            lineStyle: {{ width: 3, color: '#10B981' }},
                            areaStyle: {{
                                color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
                                    {{ offset: 0, color: 'rgba(16, 185, 129, 0.45)' }},
                                    {{ offset: 1, color: 'rgba(16, 185, 129, 0.02)' }}
                                ])
                            }}
                        }},
                        {{
                            name: 'Liquid Cash',
                            type: 'line',
                            smooth: true,
                            showSymbol: true,
                            symbolSize: 6,
                            data: {cash_vals},
                            itemStyle: {{ color: '#38BDF8' }},
                            lineStyle: {{ width: 2.5, color: '#38BDF8' }},
                            areaStyle: {{
                                color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
                                    {{ offset: 0, color: 'rgba(56, 189, 248, 0.3)' }},
                                    {{ offset: 1, color: 'rgba(56, 189, 248, 0.0)' }}
                                ])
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
