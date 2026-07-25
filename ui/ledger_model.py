from PyQt6.QtCore import QAbstractTableModel, QModelIndex, Qt, QSortFilterProxyModel
from PyQt6.QtGui import QColor, QFont
from utils.formatting import format_inr


class LedgerTableModel(QAbstractTableModel):
    HEADERS = ["Date", "Type", "Amount", "Account / From", "Destination", "Merchant", "Notes"]

    def __init__(self, events=None):
        super().__init__()
        self._events = events or []

    def rowCount(self, parent=QModelIndex()):
        return len(self._events)

    def columnCount(self, parent=QModelIndex()):
        return len(self.HEADERS)

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if orientation == Qt.Orientation.Horizontal and role == Qt.ItemDataRole.DisplayRole:
            return self.HEADERS[section]
        return None

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid() or not (0 <= index.row() < len(self._events)):
            return None

        ev = self._events[index.row()]
        col = index.column()

        if role == Qt.ItemDataRole.DisplayRole:
            if col == 0:
                return ev["date"]
            elif col == 1:
                return ev["type"]
            elif col == 2:
                return format_inr(ev['amount'])
            elif col == 3:
                return ev["account"] or ""
            elif col == 4:
                return ev["category"] or ev["to_account"] or ev["asset"] or ""
            elif col == 5:
                return ev["merchant"]
            elif col == 6:
                return ev["notes"]

        elif role == Qt.ItemDataRole.ForegroundRole:
            # Color coding for Type and Amount columns for high readability
            if col in (1, 2):
                ev_type = ev["type"]
                if ev_type == "Expense":
                    return QColor("#FF6B6B")  # Vibrant Red
                elif ev_type == "Income":
                    return QColor("#10B981")  # Emerald Green
                elif ev_type == "Transfer":
                    return QColor("#4DABF7")  # Bright Blue
                elif ev_type == "Investment":
                    return QColor("#CC5DE8")  # Vibrant Purple

        elif role == Qt.ItemDataRole.FontRole:
            if col in (1, 2):
                font = QFont()
                font.setBold(True)
                return font

        elif role == Qt.ItemDataRole.TextAlignmentRole:
            if col == 2:
                return Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
            elif col in (0, 1):
                return Qt.AlignmentFlag.AlignCenter | Qt.AlignmentFlag.AlignVCenter

        elif role == Qt.ItemDataRole.UserRole:
            return ev["id"]

        return None

    def set_events(self, events):
        self.beginResetModel()
        self._events = events
        self.endResetModel()

    def get_event_at(self, row):
        if 0 <= row < len(self._events):
            return self._events[row]
        return None


class LedgerFilterProxyModel(QSortFilterProxyModel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._search_text = ""
        self._category_filter = None
        self._month_filter = None

    def set_search_text(self, text: str):
        self._search_text = text.lower().strip()
        self.invalidateFilter()

    def set_category_filter(self, category: str | None):
        self._category_filter = category
        self.invalidateFilter()

    def set_month_filter(self, month: str | None):
        self._month_filter = month
        self.invalidateFilter()

    def filterAcceptsRow(self, source_row, source_parent):
        model = self.sourceModel()
        ev = model.get_event_at(source_row)
        if not ev:
            return False

        if self._category_filter:
            if ev.get("category") != self._category_filter:
                return False

        if self._month_filter:
            if not ev.get("date", "").startswith(self._month_filter):
                return False

        if self._search_text:
            combined = f"{ev['date']} {ev['type']} {ev['amount']} {ev['account']} {ev['category']} {ev['to_account']} {ev['asset']} {ev['merchant']} {ev['notes']} {ev.get('tags', '')}".lower()
            if self._search_text not in combined:
                return False

        return True

    def lessThan(self, left, right):
        model = self.sourceModel()
        left_ev = model.get_event_at(left.row())
        right_ev = model.get_event_at(right.row())
        if not left_ev or not right_ev:
            return super().lessThan(left, right)

        col = left.column()
        if col == 0:  # Date
            return left_ev["date"] < right_ev["date"]
        elif col == 2:  # Amount
            return float(left_ev["amount"]) < float(right_ev["amount"])
        elif col == 1:  # Type
            return left_ev["type"] < right_ev["type"]
        elif col == 3:  # Account
            return (left_ev["account"] or "") < (right_ev["account"] or "")
        elif col == 4:  # Destination
            d1 = left_ev["category"] or left_ev["to_account"] or left_ev["asset"] or ""
            d2 = right_ev["category"] or right_ev["to_account"] or right_ev["asset"] or ""
            return d1 < d2
        elif col == 5:  # Merchant
            return left_ev["merchant"] < right_ev["merchant"]
        return super().lessThan(left, right)
