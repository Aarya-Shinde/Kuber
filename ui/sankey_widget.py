import json
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel, QTextBrowser
from PyQt6.QtCore import pyqtSignal, QUrl
from db import queries

try:
    from PyQt6.QtWebEngineWidgets import QWebEngineView
    HAS_WEBENGINE = True
except ImportError:
    HAS_WEBENGINE = False


class SankeyWidget(QWidget):
    node_clicked = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)

        if HAS_WEBENGINE:
            self.web_view = QWebEngineView()
            self.web_view.setMinimumHeight(320)
            self.layout.addWidget(self.web_view)
        else:
            self.text_browser = QTextBrowser()
            self.text_browser.setOpenExternalLinks(False)
            self.text_browser.setStyleSheet("background-color: #121815; border: none; color: #CCCCCC;")
            self.layout.addWidget(self.text_browser)

        self._current_month = None
        self.refresh()

    def set_month(self, month: str | None):
        self._current_month = month
        self.refresh()

    def refresh(self):
        sankey_data = queries.get_sankey_data(self._current_month)
        nodes = sankey_data["nodes"]
        links = sankey_data["links"]

        if not links:
            empty_html = """
            <html>
            <body style="font-family: system-ui, sans-serif; display: flex; justify-content: center; align-items: center; height: 100vh; color: #888; background: #121815;">
                <div style="text-align: center;">
                    <h3 style="color:#10B981;">No Cash Flow Data Available</h3>
                    <p style="font-size:12px;">Log transactions using Quick Add (Ctrl+N) to see your money flow streams!</p>
                </div>
            </body>
            </html>
            """
            if HAS_WEBENGINE:
                self.web_view.setHtml(empty_html)
            else:
                self.text_browser.setHtml(empty_html)
            return

        if HAS_WEBENGINE:
            self._render_echarts(nodes, links)
        else:
            self._render_svg_fallback(nodes, links)

    def _render_echarts(self, nodes, links):
        nodes_json = json.dumps(nodes)
        links_json = json.dumps(links)

        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8">
            <script src="https://cdn.jsdelivr.net/npm/echarts@5.4.3/dist/echarts.min.js"></script>
            <style>
                html, body, #main {{
                    width: 100%;
                    height: 100%;
                    margin: 0;
                    padding: 0;
                    background-color: #121815;
                    overflow: hidden;
                }}
            </style>
        </head>
        <body>
            <div id="main"></div>
            <script>
                var chartDom = document.getElementById('main');
                var myChart = echarts.init(chartDom, 'dark');

                var option = {{
                    backgroundColor: '#121815',
                    title: {{
                        text: 'Cash Flow Streams (Follow The Money)',
                        left: 'center',
                        top: 6,
                        textStyle: {{
                            color: '#10B981',
                            fontSize: 13,
                            fontWeight: 'bold'
                        }}
                    }},
                    tooltip: {{
                        trigger: 'item',
                        triggerOn: 'mousemove',
                        formatter: function (params) {{
                            if (params.dataType === 'node') {{
                                return '<b>' + params.name + '</b><br/>Total Flow: ₹' + params.value.toLocaleString();
                            }} else {{
                                return params.data.source + ' ➔ ' + params.data.target + '<br/><b>Amount: ₹' + params.data.value.toLocaleString() + '</b>';
                            }}
                        }}
                    }},
                    color: [
                        '#10B981', '#3B82F6', '#8B5CF6', '#EC4899', '#F59E0B',
                        '#14B8A6', '#06B6D4', '#84CC16', '#F97316', '#D946EF',
                        '#6366F1', '#A855F7', '#22C55E', '#0EA5E9', '#E11D48'
                    ],
                    series: [{{
                        type: 'sankey',
                        left: '4%',
                        right: '4%',
                        top: '16%',
                        bottom: '8%',
                        nodeWidth: 22,
                        nodeGap: 18,
                        nodeAlign: 'left',
                        layoutIterations: 64,
                        draggable: true,
                        data: {nodes_json},
                        links: {links_json},
                        emphasis: {{
                            focus: 'adjacency'
                        }},
                        lineStyle: {{
                            color: 'gradient',
                            curveness: 0.65,
                            opacity: 0.45
                        }},
                        label: {{
                            color: '#F9FAFB',
                            fontSize: 12,
                            fontFamily: 'Segoe UI, Outfit, sans-serif',
                            fontWeight: 'bold',
                            formatter: function (params) {{
                                var val = params.value;
                                var valStr = val >= 10000000 ? '₹' + (val / 10000000).toFixed(2) + 'Cr' :
                                             (val >= 100000 ? '₹' + (val / 100000).toFixed(2) + 'L' :
                                             (val >= 1000 ? '₹' + (val / 1000).toFixed(1) + 'k' : '₹' + Math.round(val)));
                                return params.name + ' (' + valStr + ')';
                            }}
                        }},
                        itemStyle: {{
                            borderWidth: 1,
                            borderColor: '#2E453A',
                            borderRadius: 4,
                            shadowBlur: 10,
                            shadowColor: 'rgba(16, 185, 129, 0.2)'
                        }}
                    }}]
                }};

                myChart.setOption(option);
                window.onresize = function() {{
                    myChart.resize();
                }};
            </script>
        </body>
        </html>
        """
        self.web_view.setHtml(html_content)

    def _render_svg_fallback(self, nodes, links):
        html_lines = ["<h3>Cash Flow Breakdown</h3><ul>"]
        for link in links:
            html_lines.append(f"<li><b>{link['source']}</b> ➔ <b>{link['target']}</b>: ₹{link['value']:,.2f}</li>")
        html_lines.append("</ul>")
        self.text_browser.setHtml("".join(html_lines))
