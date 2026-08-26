"""
Kuber Vector Icon Generator.
Renders crisp vector QIcons for tabs, buttons, and drawers.
"""
import os
import sys
from PyQt6.QtGui import QIcon, QPixmap, QPainter, QColor, QPen, QBrush, QPolygonF
from PyQt6.QtCore import Qt, QPointF, QRectF


def _create_canvas(size: int = 24) -> tuple[QPixmap, QPainter]:
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    return pixmap, painter


def get_dashboard_icon(color: str = "#00D876") -> QIcon:
    pixmap, painter = _create_canvas()
    painter.setBrush(QBrush(QColor(color)))
    painter.setPen(Qt.PenStyle.NoPen)
    # 4 Bar Chart Grid
    painter.drawRoundedRect(QRectF(3, 14, 4, 7), 1, 1)
    painter.drawRoundedRect(QRectF(8, 9, 4, 12), 1, 1)
    painter.drawRoundedRect(QRectF(13, 5, 4, 16), 1, 1)
    painter.drawRoundedRect(QRectF(18, 11, 4, 10), 1, 1)
    painter.end()
    return QIcon(pixmap)


def get_ledger_icon(color: str = "#00D876") -> QIcon:
    pixmap, painter = _create_canvas()
    painter.setPen(QPen(QColor(color), 1.8))
    painter.setBrush(Qt.BrushStyle.NoBrush)
    # Document Page Lines
    painter.drawRoundedRect(QRectF(4, 3, 16, 18), 2, 2)
    painter.drawLine(8, 8, 16, 8)
    painter.drawLine(8, 12, 16, 12)
    painter.drawLine(8, 16, 13, 16)
    painter.end()
    return QIcon(pixmap)


def get_calendar_icon(color: str = "#00D876") -> QIcon:
    pixmap, painter = _create_canvas()
    painter.setPen(QPen(QColor(color), 1.8))
    painter.setBrush(Qt.BrushStyle.NoBrush)
    # Calendar Grid
    painter.drawRoundedRect(QRectF(3, 5, 18, 15), 2, 2)
    painter.drawLine(3, 9, 21, 9)
    # Binder rings
    painter.drawLine(7, 3, 7, 6)
    painter.drawLine(17, 3, 17, 6)
    # Day dots
    painter.setBrush(QBrush(QColor(color)))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawEllipse(QPointF(8, 13), 1.2, 1.2)
    painter.drawEllipse(QPointF(12, 13), 1.2, 1.2)
    painter.drawEllipse(QPointF(16, 13), 1.2, 1.2)
    painter.drawEllipse(QPointF(8, 17), 1.2, 1.2)
    painter.drawEllipse(QPointF(12, 17), 1.2, 1.2)
    painter.end()
    return QIcon(pixmap)


def get_accounts_icon(color: str = "#00D876") -> QIcon:
    pixmap, painter = _create_canvas()
    painter.setPen(QPen(QColor(color), 1.8))
    painter.setBrush(Qt.BrushStyle.NoBrush)
    # Bank Vault / Credit Card
    painter.drawRoundedRect(QRectF(3, 6, 18, 12), 2, 2)
    painter.drawLine(3, 10, 21, 10)
    painter.setBrush(QBrush(QColor(color)))
    painter.drawRect(QRectF(6, 13, 4, 3))
    painter.end()
    return QIcon(pixmap)


def get_categories_icon(color: str = "#00D876") -> QIcon:
    pixmap, painter = _create_canvas()
    painter.setPen(QPen(QColor(color), 1.8))
    painter.setBrush(Qt.BrushStyle.NoBrush)
    # Tag Shape
    tag = QPolygonF([
        QPointF(4, 5), QPointF(12, 5), QPointF(20, 13),
        QPointF(13, 20), QPointF(4, 11)
    ])
    painter.drawPolygon(tag)
    painter.setBrush(QBrush(QColor(color)))
    painter.drawEllipse(QPointF(8, 9), 1.5, 1.5)
    painter.end()
    return QIcon(pixmap)


def get_assets_icon(color: str = "#00D876") -> QIcon:
    pixmap, painter = _create_canvas()
    painter.setPen(QPen(QColor(color), 1.8))
    painter.setBrush(Qt.BrushStyle.NoBrush)
    # Portfolio Briefcase
    painter.drawRoundedRect(QRectF(3, 8, 18, 12), 2, 2)
    painter.drawRoundedRect(QRectF(8, 4, 8, 4), 1, 1)
    painter.drawLine(3, 13, 21, 13)
    painter.end()
    return QIcon(pixmap)


def get_plus_icon(color: str = "#FFFFFF") -> QIcon:
    pixmap, painter = _create_canvas()
    painter.setPen(QPen(QColor(color), 2.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    painter.drawLine(12, 5, 12, 19)
    painter.drawLine(5, 12, 19, 12)
    painter.end()
    return QIcon(pixmap)


def get_refresh_icon(color: str = "#00D876") -> QIcon:
    pixmap, painter = _create_canvas()
    painter.setPen(QPen(QColor(color), 1.8))
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.drawArc(QRectF(4, 4, 16, 16), 40 * 16, 280 * 16)
    # Arrow head
    painter.setBrush(QBrush(QColor(color)))
    painter.setPen(Qt.PenStyle.NoPen)
    arrow = QPolygonF([QPointF(17, 3), QPointF(22, 6), QPointF(17, 9)])
    painter.drawPolygon(arrow)
    painter.end()
    return QIcon(pixmap)


def get_security_icon(color: str = "#00D876") -> QIcon:
    pixmap, painter = _create_canvas()
    painter.setPen(QPen(QColor(color), 1.8))
    painter.setBrush(Qt.BrushStyle.NoBrush)
    # Padlock Body
    painter.drawRoundedRect(QRectF(5, 11, 14, 10), 2, 2)
    # Padlock Shackle
    painter.drawArc(QRectF(7, 4, 10, 10), 0 * 16, 180 * 16)
    painter.drawLine(7, 9, 7, 11)
    painter.drawLine(17, 9, 17, 11)
    # Keyhole dot
    painter.setBrush(QBrush(QColor(color)))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawEllipse(QPointF(12, 16), 1.5, 1.5)
    painter.end()
    return QIcon(pixmap)


def get_privacy_icon(color: str = "#8892B0") -> QIcon:
    pixmap, painter = _create_canvas()
    painter.setPen(QPen(QColor(color), 1.8))
    painter.setBrush(Qt.BrushStyle.NoBrush)
    # Eye contour
    from PyQt6.QtGui import QPainterPath
    path = QPainterPath()
    path.moveTo(3, 12)
    path.quadTo(12, 4, 21, 12)
    path.quadTo(12, 20, 3, 12)
    painter.drawPath(path)
    # Pupil
    painter.setBrush(QBrush(QColor(color)))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawEllipse(QPointF(12, 12), 2.5, 2.5)
    painter.end()
    return QIcon(pixmap)


def get_app_icon() -> QIcon:
    """Returns the Kuber application icon from images/icon.png or icon.ico."""
    base_dir = getattr(sys, '_MEIPASS', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    for icon_name in ("icon.png", "icon.ico"):
        icon_path = os.path.join(base_dir, "images", icon_name)
        if os.path.exists(icon_path):
            return QIcon(icon_path)
    return QIcon()

