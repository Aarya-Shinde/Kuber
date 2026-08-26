from PyQt6.QtWidgets import QDialog, QVBoxLayout, QTableWidget, QTableWidgetItem, QHeaderView, QLabel, QPushButton
from PyQt6.QtCore import Qt
from db import queries
from utils.formatting import format_inr

class AssetHistoryDialog(QDialog):
    def __init__(self, asset_id: int, asset_name: str, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"Asset History — {asset_name}")
        self.setMinimumWidth(600)
        self.setMinimumHeight(400)
        self.asset_id = asset_id

        layout = QVBoxLayout(self)
        
        title_lbl = QLabel(f"Transaction History: {asset_name}")
        title_lbl.setStyleSheet("font-size: 16px; font-weight: bold; color: #FFFFFF;")
        layout.addWidget(title_lbl)
        
        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["Date", "Type", "Amount", "Notes / Merchant"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.table.verticalHeader().setVisible(False)
        self.table.setStyleSheet("""
            QTableWidget {
                background-color: #121815;
                color: #E5E7EB;
                border: 1px solid #23342B;
                gridline-color: #1C2621;
            }
            QHeaderView::section {
                background-color: #16201A;
                color: #8892B0;
                font-weight: bold;
                border: none;
                border-bottom: 1px solid #1C2621;
                padding: 4px;
            }
        """)
        
        layout.addWidget(self.table)
        
        close_btn = QPushButton("Close")
        close_btn.setObjectName("QuietButton")
        close_btn.clicked.connect(self.accept)
        layout.addWidget(close_btn, alignment=Qt.AlignmentFlag.AlignRight)
        
        self._load_data()
        
    def _load_data(self):
        events = queries.list_events(asset_id=self.asset_id)
        self.table.setRowCount(len(events))
        
        for row, event in enumerate(events):
            date_item = QTableWidgetItem(event["date"])
            
            ev_type = event["type"]
            merchant = event["merchant"] or ""
            
            if "Redemption" in merchant or "Principal" in merchant:
                display_type = "Redemption (Principal)"
            elif "Yield" in merchant or "Profit" in merchant or "Return" in merchant:
                display_type = "Maturity Profit / Yield"
            elif ev_type.lower() == "investment":
                display_type = "Investment / SIP"
            else:
                display_type = ev_type
                
            type_item = QTableWidgetItem(display_type)
            
            amt_item = QTableWidgetItem(format_inr(event["amount"]))
            amt_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            
            if "Maturity Profit" in display_type or ev_type.lower() == "income":
                amt_item.setForeground(Qt.GlobalColor.yellow)
            elif "Investment" in display_type or ev_type.lower() == "investment":
                amt_item.setForeground(Qt.GlobalColor.green)
            elif "Redemption" in display_type or ev_type.lower() == "transfer":
                amt_item.setForeground(Qt.GlobalColor.cyan)

            notes_str = event["notes"]
            if merchant:
                notes_str = f"[{merchant}] {notes_str}"
            notes_item = QTableWidgetItem(notes_str)
            
            self.table.setItem(row, 0, date_item)
            self.table.setItem(row, 1, type_item)
            self.table.setItem(row, 2, amt_item)
            self.table.setItem(row, 3, notes_item)
