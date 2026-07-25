from PyQt6.QtWidgets import QCalendarWidget, QFrame, QHBoxLayout, QVBoxLayout, QLabel, QPushButton
from PyQt6.QtCore import Qt, QRectF, QDate
from PyQt6.QtGui import QColor, QPainter, QBrush, QPen, QFont, QLinearGradient


class CalendarHeaderWidget(QFrame):
    """Custom executive navigation header for the Calendar Widget."""
    def __init__(self, calendar: QCalendarWidget, parent=None):
        super().__init__(parent)
        self.calendar = calendar
        self.calendar.setNavigationBarVisible(False)  # Remove default Qt navigation bar
        
        self.setStyleSheet("""
            QFrame {
                background-color: #121815;
                border: 1px solid #1C2621;
                border-radius: 12px;
            }
            QLabel {
                font-size: 18px;
                font-weight: bold;
                color: #FFFFFF;
                border: none;
                background: transparent;
                letter-spacing: 0.5px;
            }
            QPushButton {
                background-color: #1A241E;
                color: #34D399;
                border: 1px solid #283A2F;
                border-radius: 8px;
                font-weight: 700;
                font-size: 13px;
                padding: 6px 12px;
            }
            QPushButton:hover {
                background-color: #23342B;
                color: #FFFFFF;
                border: 1px solid #3A5545;
            }
            QPushButton#today_btn {
                background-color: #10B981;
                color: #000000;
                font-weight: 800;
                border: none;
                padding: 6px 16px;
            }
            QPushButton#today_btn:hover {
                background-color: #34D399;
                color: #000000;
            }
        """)
        
        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(16)
        
        self.title_lbl = QLabel()
        layout.addWidget(self.title_lbl)
        layout.addStretch()
        
        # Nav Buttons Layout
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(6)
        
        self.prev_yr_btn = QPushButton("<<")
        self.prev_yr_btn.setToolTip("Previous Year")
        self.prev_yr_btn.clicked.connect(self.calendar.showPreviousYear)
        
        self.prev_mo_btn = QPushButton("<")
        self.prev_mo_btn.setToolTip("Previous Month")
        self.prev_mo_btn.clicked.connect(self.calendar.showPreviousMonth)
        
        self.today_btn = QPushButton("Today")
        self.today_btn.setObjectName("today_btn")
        self.today_btn.setToolTip("Jump to Today")
        self.today_btn.clicked.connect(self._jump_to_today)
        
        self.next_mo_btn = QPushButton(">")
        self.next_mo_btn.setToolTip("Next Month")
        self.next_mo_btn.clicked.connect(self.calendar.showNextMonth)
        
        self.next_yr_btn = QPushButton(">>")
        self.next_yr_btn.setToolTip("Next Year")
        self.next_yr_btn.clicked.connect(self.calendar.showNextYear)
        
        for btn in [self.prev_yr_btn, self.prev_mo_btn, self.today_btn, self.next_mo_btn, self.next_yr_btn]:
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_layout.addWidget(btn)
            
        layout.addLayout(btn_layout)
        
        self.calendar.currentPageChanged.connect(self.update_title)
        self.update_title(self.calendar.yearShown(), self.calendar.monthShown())
        
    def _jump_to_today(self):
        today = QDate.currentDate()
        self.calendar.setSelectedDate(today)
        self.calendar.showToday()
        
    def update_title(self, year: int, month: int):
        qdate = QDate(year, month, 1)
        self.title_lbl.setText(qdate.toString("MMMM yyyy"))


class ActivityCalendarWidget(QCalendarWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._activity_map = {}
        self.setGridVisible(False)
        self.setMinimumHeight(420)
        self.setMinimumWidth(480)
        
        # CRITICAL FIX: Eliminate the unwanted week number column (27, 28, 29...) on the left!
        self.setVerticalHeaderFormat(QCalendarWidget.VerticalHeaderFormat.NoVerticalHeader)
        
        # Modern Fluent Design / Acrylic Dark Stylesheet
        self.setStyleSheet("""
            QCalendarWidget QAbstractItemView {
                background-color: #0D120F;
                color: #E5E7EB;
                selection-background-color: transparent;
                selection-color: #FFFFFF;
                font-size: 14px;
                border: none;
                outline: none;
            }
            QCalendarWidget QTableView QHeaderView::section {
                background-color: #0D120F;
                color: #8892B0;
                font-size: 12px;
                font-weight: 700;
                text-transform: uppercase;
                letter-spacing: 1px;
                padding: 10px 4px;
                border: none;
                border-bottom: 1px solid #1C2621;
            }
        """)

    def set_activity_map(self, activity_map: dict):
        self._activity_map = activity_map or {}
        self.update()

    def paintCell(self, painter: QPainter, rect: QRectF, date: QDate):
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        is_selected = (date == self.selectedDate())
        is_today = (date == QDate.currentDate())
        is_in_month = (date.month() == self.monthShown())
        
        # Add a margin so day cells look like independent floating cards
        card_rect = rect.adjusted(3, 3, -3, -3)
        
        # 1. Paint Cell Card Background & Border
        if is_selected:
            # Fluent acrylic emerald gradient
            grad = QLinearGradient(card_rect.x(), card_rect.y(), card_rect.right(), card_rect.bottom())
            grad.setColorAt(0.0, QColor("#10B981"))
            grad.setColorAt(1.0, QColor("#059669"))
            painter.setBrush(QBrush(grad))
            painter.setPen(QPen(QColor("#34D399"), 1.5))
            painter.drawRoundedRect(card_rect, 8.0, 8.0)
        elif is_today:
            # Today acrylic highlight
            painter.setBrush(QBrush(QColor(16, 185, 129, 30)))  # Soft translucent emerald
            painter.setPen(QPen(QColor("#10B981"), 1.5))
            painter.drawRoundedRect(card_rect, 8.0, 8.0)
        elif is_in_month:
            # Normal in-month floating card
            painter.setBrush(QBrush(QColor("#121815")))
            painter.setPen(QPen(QColor("#19221C"), 1.0))
            painter.drawRoundedRect(card_rect, 8.0, 8.0)
        else:
            # Out of month day
            painter.setBrush(QBrush(QColor("#0A0D0B")))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawRoundedRect(card_rect, 8.0, 8.0)

        # 2. Paint Date Number (Harmonious 12px Typography)
        font = QFont("Segoe UI", 12)
        if is_selected or is_today:
            font.setWeight(QFont.Weight.Bold)
        else:
            font.setWeight(QFont.Weight.Medium)
        painter.setFont(font)

        if is_selected:
            text_color = QColor("#FFFFFF")
        elif is_today:
            text_color = QColor("#34D399")
        elif is_in_month:
            text_color = QColor("#E5E7EB")
        else:
            text_color = QColor("#374151")
        
        painter.setPen(QPen(text_color))
        
        # Position date number near top-center of the card
        text_rect = QRectF(card_rect.x(), card_rect.y() + 6, card_rect.width(), 22)
        painter.drawText(text_rect, Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop, str(date.day()))

        # 3. Paint Activity Indicators (Glowing Pill Bars)
        date_str = date.toString("yyyy-MM-dd")
        if date_str in self._activity_map and is_in_month:
            act = self._activity_map[date_str]
            colors = []

            if act.get("has_income"):
                colors.append(QColor("#10B981"))  # Emerald Green (Income)
            if act.get("has_heavy"):
                colors.append(QColor("#EF4444"))  # Rose Red (Heavy Expense)
            if act.get("has_bill"):
                colors.append(QColor("#F59E0B"))  # Amber Yellow (Bills)
            if act.get("has_transfer"):
                colors.append(QColor("#3B82F6"))  # Blue (Transfers)

            if colors:
                bar_height = 5.0
                bar_width = card_rect.width() * 0.75
                segment_width = bar_width / len(colors)
                start_x = card_rect.x() + (card_rect.width() - bar_width) / 2.0
                cy = card_rect.bottom() - 12.0

                for idx, color in enumerate(colors):
                    cx = start_x + (idx * segment_width)
                    
                    pill_color = QColor(color)
                    if is_selected and pill_color.name().lower() == "#10b981":
                        pill_color = QColor("#FFFFFF")  # White pill on emerald background

                    # Base Pill
                    painter.setBrush(QBrush(pill_color))
                    painter.setPen(Qt.PenStyle.NoPen)
                    gap = 3.0 if len(colors) > 1 else 0.0
                    seg_rect = QRectF(cx, cy, segment_width - gap, bar_height)
                    painter.drawRoundedRect(seg_rect, 2.5, 2.5)

                    # Glow Effect
                    glow_color = QColor(pill_color)
                    glow_color.setAlpha(90 if is_selected or is_today else 60)
                    painter.setPen(QPen(glow_color, 1.5))
                    painter.setBrush(Qt.BrushStyle.NoBrush)
                    painter.drawRoundedRect(seg_rect.adjusted(-1, -1, 1, 1), 3.5, 3.5)

        painter.restore()
