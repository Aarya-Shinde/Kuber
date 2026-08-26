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
        self.setMinimumHeight(self.chart.minimumHeight() + 30)


class _SankeyNativeCanvas(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(300)
        self._data = {"nodes": [], "links": []}
        self._node_rects = {}
        self._dragging_node = None
        self._drag_offset = QPointF()
        self.setMouseTracking(True)

    def refresh_data(self, month):
        self._data = queries.get_sankey_data(month)
        
        # Recalculate layout
        links = self._data.get("links", [])
        if not links:
            self._node_rects = {}
            self.update()
            return
            
        sources = set(l["source"] for l in links)
        targets = set(l["target"] for l in links)
        all_names = sources.union(targets)
        
        left_nodes = [n for n in all_names if n not in targets]
        right_nodes = [n for n in all_names if n not in sources]
        mid_nodes = [n for n in all_names if n in sources and n in targets]

        columns = [left_nodes, mid_nodes, right_nodes]
        
        node_vals = {}
        for l in links:
            node_vals[l["source"]] = node_vals.get(l["source"], 0) + l["value"]
            node_vals[l["target"]] = node_vals.get(l["target"], 0) + l["value"]

        max_val = max(node_vals.values()) if node_vals else 1

        width = self.width() if self.width() > 100 else 800
        margin_x = 20
        margin_y = 50
        min_spacing = 25

        # Determine maximum required height across all columns
        max_required_height = 500
        for col in columns:
            if not col: continue
            total_nodes_h = sum(max(25, min(80, (node_vals.get(name, 0) / max_val) * 80)) for name in col)
            req_h = total_nodes_h + (len(col) + 1) * min_spacing + (margin_y * 2)
            if req_h > max_required_height:
                max_required_height = req_h

        self.setMinimumHeight(int(max_required_height))
        
        # Use max_required_height to ensure calculation fits even before layout resize event
        height = max(self.height(), int(max_required_height))
        
        col_w = width / 3
        
        new_rects = {}
        for c_idx, col in enumerate(columns):
            if not col: continue
            
            x_center = margin_x + (col_w * c_idx) + (col_w / 2)
            
            # Recalculate based on the potentially expanded height
            total_nodes_h = 0
            for name in col:
                val = node_vals.get(name, 0)
                box_h = max(25, min(80, (val / max_val) * 80))
                total_nodes_h += box_h
            
            available_h = height - (margin_y * 2)
            spacing = max(min_spacing, (available_h - total_nodes_h) / (len(col) + 1))
            
            current_y = margin_y + spacing
            
            for r_idx, name in enumerate(col):
                val = node_vals.get(name, 0)
                box_h = max(25, min(80, (val / max_val) * 80))
                box_w = 120
                
                # Check if node already exists to keep its position (if dragged)
                if name in self._node_rects:
                    nx = self._node_rects[name]["x"]
                    ny = self._node_rects[name]["y"]
                else:
                    nx = x_center - (box_w / 2)
                    ny = current_y
                
                new_rects[name] = {"x": nx, "y": ny, "w": box_w, "h": box_h, "val": val}
                current_y += box_h + spacing

        self._node_rects = new_rects
        self._max_val = max_val
        self.updateGeometry()
        self.update()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        # We might want to refresh layout on resize, but if they drag we want to keep it.
        # For simplicity, we just keep current positions on resize unless it's the first time
        if not self._node_rects:
            # Re-trigger initial layout
            pass

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            pos = event.position()
            for name, r in self._node_rects.items():
                if r["x"] <= pos.x() <= r["x"] + r["w"] and r["y"] <= pos.y() <= r["y"] + r["h"]:
                    self._dragging_node = name
                    self._drag_offset = QPointF(pos.x() - r["x"], pos.y() - r["y"])
                    self.setCursor(Qt.CursorShape.ClosedHandCursor)
                    break

    def mouseMoveEvent(self, event):
        if self._dragging_node:
            pos = event.position()
            self._node_rects[self._dragging_node]["x"] = pos.x() - self._drag_offset.x()
            self._node_rects[self._dragging_node]["y"] = pos.y() - self._drag_offset.y()
            self.update()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self._dragging_node:
            self._dragging_node = None
            self.setCursor(Qt.CursorShape.ArrowCursor)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        rect = self.rect()
        painter.fillRect(rect, QColor("#121815"))

        links = self._data.get("links", [])
        if not links:
            painter.setPen(QColor("#888888"))
            painter.setFont(QFont("Segoe UI", 10))
            painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, "No Cash Flow Data Available.\nLog transactions to see your money flow!")
            return

        # Draw Links
        for link in links:
            src = self._node_rects.get(link["source"])
            tgt = self._node_rects.get(link["target"])
            if not src or not tgt: continue
            
            val = link["value"]
            thickness = max(2, min(15, (val / self._max_val) * 15))
            
            path = QPainterPath()
            start_x = src["x"] + src["w"]
            start_y = src["y"] + (src["h"] / 2)
            end_x = tgt["x"]
            end_y = tgt["y"] + (tgt["h"] / 2)
            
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
        for name, r in self._node_rects.items():
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor("#1B2620"))
            painter.drawRoundedRect(int(r["x"]), int(r["y"]), int(r["w"]), int(r["h"]), 4, 4)
            
            # Left edge highlight
            painter.setBrush(QColor("#10B981"))
            painter.drawRoundedRect(int(r["x"]), int(r["y"]), 4, int(r["h"]), 2, 2)
            
            painter.setPen(QColor("#FFFFFF"))
            fm = painter.fontMetrics()
            elided_name = fm.elidedText(name, Qt.TextElideMode.ElideRight, int(r["w"] - 10))
            painter.drawText(int(r["x"] + 10), int(r["y"] + (r["h"] / 2) - 2), elided_name)
            
            painter.setPen(QColor("#9CA3AF"))
            painter.setFont(QFont("Segoe UI", 7))
            painter.drawText(int(r["x"] + 10), int(r["y"] + (r["h"] / 2) + 12), format_inr(r["val"], include_symbol=False))
            painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
