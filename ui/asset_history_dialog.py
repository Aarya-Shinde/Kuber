from PyQt6.QtWidgets import QTableWidgetItem
from PyQt6.QtCore import Qt
from db import queries
from ui.dialog_components import ReadOnlyTableDialog
from utils.formatting import format_inr


class AssetHistoryDialog(ReadOnlyTableDialog):
    def __init__(self, asset_id: int, asset_name: str, parent=None):
        super().__init__(
            title=f"Asset History — {asset_name}",
            heading=f"Transaction History: {asset_name}",
            column_headers=["Date", "Type", "Amount", "Notes / Merchant"],
            parent=parent,
            minimum_size=(600, 400),
            resize_to_contents_columns=(0, 1, 2),
        )
        self.asset_id = asset_id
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
