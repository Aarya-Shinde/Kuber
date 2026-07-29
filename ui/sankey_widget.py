"""
Native Cash Flow Widget.
Replaces the HTML/ECharts Sankey diagram with a pure QPainter implementation.
Visualizes the flow of money from Income -> Accounts -> Expenses.
"""
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel
from PyQt6.QtGui import QPainter, QColor, QPen, QFont, QPainterPath
from PyQt6.QtCore import Qt, QPointF, pyqtSignal
from db import queries
from utils.formatting import format_inr


class SankeyWidget(QWidget):
    node_clicked = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.layout.setSpacing(0)

        hdr = QLabel("<b style='font-size:13px; color:#10B981;'>Cash Flow Streams (Follow The Money)</b>")
        hdr.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.layout.addWidget(hdr)

        self.chart = _SankeyNativeCanvas()
        self.layout.addWidget(self.chart)
        self._current_month = None

    def set_month(self, month: str | None):
        self._current_month = month
        self.refresh()

    def refresh(self):
        self.chart.refresh_data(self._current_month)


class _SankeyNativeCanvas(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(300)
        self._data = {"nodes": [], "links": []}

    def refresh_data(self, month):
        self._data = queries.get_sankey_data(month)
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        rect = self.rect()
        width = rect.width()
        height = rect.height()
        painter.fillRect(rect, QColor("#121815"))

        nodes = self._data.get("nodes", [])
        links = self._data.get("links", [])

        if not links:
            painter.setPen(QColor("#888888"))
            painter.setFont(QFont("Segoe UI", 10))
            painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, "No Cash Flow Data Available.\nLog transactions to see your money flow!")
            return

        # Super simple algorithm:
        # 1. Collect Sources (no incoming links) and Targets (no outgoing links), and Middle nodes.
        sources = set(l["source"] for l in links)
        targets = set(l["target"] for l in links)
        all_names = sources.union(targets)
        
        left_nodes = [n for n in all_names if n not in targets]
        right_nodes = [n for n in all_names if n not in sources]
        mid_nodes = [n for n in all_names if n in sources and n in targets]

        # Draw columns: Left (Income), Mid (Accounts), Right (Expenses)
        columns = [left_nodes, mid_nodes, right_nodes]
        
        # Calculate node values for sizing
        node_vals = {}
        for l in links:
            node_vals[l["source"]] = node_vals.get(l["source"], 0) + l["value"]
            node_vals[l["target"]] = node_vals.get(l["target"], 0) + l["value"]

        max_val = max(node_vals.values()) if node_vals else 1

        # Position nodes
        node_rects = {}
        col_w = width / 3
        margin_x = 20
        margin_y = 40
        
        for c_idx, col in enumerate(columns):
            if not col: continue
            
            x_center = margin_x + (col_w * c_idx) + (col_w / 2)
            y_step = (height - (margin_y * 2)) / len(col)
            
            for r_idx, name in enumerate(col):
                y_center = margin_y + (y_step * r_idx) + (y_step / 2)
                
                # Size based on value
                val = node_vals.get(name, 0)
                box_h = max(25, min(80, (val / max_val) * 80))
                box_w = 120
                
                nx = x_center - (box_w / 2)
                ny = y_center - (box_h / 2)
                node_rects[name] = {"x": nx, "y": ny, "w": box_w, "h": box_h, "cx": x_center, "cy": y_center}

        # Draw Links
        for link in links:
            src = node_rects.get(link["source"])
            tgt = node_rects.get(link["target"])
            if not src or not tgt: continue
            
            val = link["value"]
            thickness = max(2, min(15, (val / max_val) * 15))
            
            path = QPainterPath()
            start_x = src["x"] + src["w"]
            start_y = src["cy"]
            end_x = tgt["x"]
            end_y = tgt["cy"]
            
            path.moveTo(start_x, start_y)
            ctrl1_x = start_x + (end_x - start_x) / 2
            path.cubicTo(ctrl1_x, start_y, ctrl1_x, end_y, end_x, end_y)
            
            pen = QPen(QColor(16, 185, 129, 80), thickness)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            painter.setPen(pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawPath(path)

        # Draw Nodes
        painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        for name, r in node_rects.items():
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor("#1B2620"))
            painter.drawRoundedRect(int(r["x"]), int(r["y"]), int(r["w"]), int(r["h"]), 4, 4)
            
            # Left edge highlight
            painter.setBrush(QColor("#10B981"))
            painter.drawRoundedRect(int(r["x"]), int(r["y"]), 4, int(r["h"]), 2, 2)
            
            painter.setPen(QColor("#FFFFFF"))
            fm = painter.fontMetrics()
            elided_name = fm.elidedText(name, Qt.TextElideMode.ElideRight, int(r["w"] - 10))
            painter.drawText(int(r["x"] + 10), int(r["cy"] - 2), elided_name)
            
            val = node_vals.get(name, 0)
            painter.setPen(QColor("#9CA3AF"))
            painter.setFont(QFont("Segoe UI", 7))
            painter.drawText(int(r["x"] + 10), int(r["cy"] + 12), format_inr(val, include_symbol=False))
            painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
