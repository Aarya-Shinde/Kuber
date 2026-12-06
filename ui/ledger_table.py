from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTableView, QLineEdit, QComboBox,
    QHeaderView, QMenu, QMessageBox, QPushButton, QFileDialog, QLabel, QSizePolicy
)
from PyQt6.QtCore import Qt, QPoint
from db import queries
from ui.ledger_model import LedgerTableModel, LedgerFilterProxyModel
from ui.entry_dialog import TransactionEntryDialog


class LedgerTableView(QWidget):
    def __init__(self):
        super().__init__()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        # Filter & Tools bar
        filter_bar = QHBoxLayout()
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("Search transactions (merchant, notes, account, amount, tags)...")
        self.search_edit.textChanged.connect(self._on_search_changed)
        filter_bar.addWidget(self.search_edit)

        self.category_combo = QComboBox()
        self.category_combo.addItem("All Categories", None)
        self.category_combo.currentIndexChanged.connect(self._on_category_changed)
        filter_bar.addWidget(self.category_combo)

        # Data Export & Backup Buttons
        export_btn = QPushButton("Export Data")
        export_btn.setToolTip("Export Ledger to CSV or JSON")
        export_btn.clicked.connect(self._export_data)
        filter_bar.addWidget(export_btn)

        import_btn = QPushButton("Import Data")
        import_btn.setToolTip("Import Ledger from CSV or JSON")
        import_btn.clicked.connect(self._import_data)
        filter_bar.addWidget(import_btn)

        backup_btn = QPushButton("Backup DB")
        backup_btn.setToolTip("Create instant timestamped database backup")
        backup_btn.clicked.connect(self._create_backup)
        filter_bar.addWidget(backup_btn)

        layout.addLayout(filter_bar)

        # Table View & Models
        self.source_model = LedgerTableModel()
        self.proxy_model = LedgerFilterProxyModel(self)
        self.proxy_model.setSourceModel(self.source_model)

        self.table_view = QTableView()
        self.table_view.setModel(self.proxy_model)
        self.table_view.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        self.table_view.setSelectionMode(QTableView.SelectionMode.SingleSelection)
        self.table_view.setSortingEnabled(True)
        self.table_view.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.table_view.customContextMenuRequested.connect(self._show_context_menu)
        self.table_view.doubleClicked.connect(self._on_double_click_row)

        header = self.table_view.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)

        layout.addWidget(self.table_view)

        self.empty_label = QLabel(
            "<b>No financial events logged yet!</b><br><br>"
            "Press <b>Ctrl+N</b> or click <b>+ Quick Add</b> to capture your first transaction."
        )
        self.empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.empty_label.setStyleSheet("color: #888888; font-size: 14px; padding: 50px;")
        layout.addWidget(self.empty_label)

        self._populate_category_combo()
        self.refresh()

    def _populate_category_combo(self):
        current_data = self.category_combo.currentData()
        self.category_combo.blockSignals(True)
        self.category_combo.clear()
        self.category_combo.addItem("All Categories", None)
        cats = queries.list_categories_tree()
        for c in cats:
            indent = "  " * c["depth"]
            icon = f"{c['icon']} " if c.get("icon") else ""
            self.category_combo.addItem(f"{indent}{icon}{c['name']}", c["name"])
        
        if current_data:
            idx = self.category_combo.findData(current_data)
            if idx >= 0:
                self.category_combo.setCurrentIndex(idx)
        self.category_combo.blockSignals(False)

    def _on_search_changed(self, text: str):
        self.proxy_model.set_search_text(text)

    def _on_category_changed(self, index: int):
        cat_name = self.category_combo.currentData()
        self.proxy_model.set_category_filter(cat_name)

    def set_filter(self, category=None, month=None):
        if category is not None:
            self.proxy_model.set_category_filter(category)
            idx = self.category_combo.findData(category)
            if idx >= 0:
                self.category_combo.setCurrentIndex(idx)
        if month is not None:
            self.proxy_model.set_month_filter(month)

    def clear_filter(self):
        self.search_edit.clear()
        self.category_combo.setCurrentIndex(0)
        self.proxy_model.set_category_filter(None)
        self.proxy_model.set_month_filter(None)
        self.proxy_model.set_search_text("")

    def refresh(self):
        events = queries.list_events()
        self.source_model.set_events(events)
        self._populate_category_combo()
        if not events:
            self.empty_label.setVisible(True)
            self.table_view.setVisible(False)
        else:
            self.empty_label.setVisible(False)
            self.table_view.setVisible(True)

    def _on_double_click_row(self, index):
        if not index.isValid():
            return
        source_index = self.proxy_model.mapToSource(index)
        event = self.source_model.get_event_at(source_index.row())
        if event:
            self._edit_event(event["id"])

    def _edit_event(self, event_id: int):
        dialog = TransactionEntryDialog(self, event_id=event_id)
        if dialog.exec():
            main_window = self.window()
            if hasattr(main_window, 'refresh_all_tabs'):
                main_window.refresh_all_tabs()
            else:
                self.refresh()
                if hasattr(main_window, 'dashboard_tab'):
                    main_window.dashboard_tab.refresh()
                if hasattr(main_window, 'accounts_tab'):
                    main_window.accounts_tab.refresh()
                if hasattr(main_window, 'calendar_tab'):
                    main_window.calendar_tab.refresh()
                if hasattr(main_window, 'assets_tab'):
                    main_window.assets_tab.refresh()

    def _show_context_menu(self, pos: QPoint):
        index = self.table_view.indexAt(pos)
        if not index.isValid():
            return

        source_index = self.proxy_model.mapToSource(index)
        event = self.source_model.get_event_at(source_index.row())
        if not event:
            return

        menu = QMenu(self)
        edit_action = menu.addAction("Edit Transaction")
        delete_action = menu.addAction("Delete Transaction")
        action = menu.exec(self.table_view.viewport().mapToGlobal(pos))

        if action == edit_action:
            self._edit_event(event["id"])
        elif action == delete_action:
            reply = QMessageBox.question(
                self, "Confirm Delete",
                f"Are you sure you want to delete transaction of ₹{event['amount']:,.2f}?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if reply == QMessageBox.StandardButton.Yes:
                queries.delete_event(event["id"])
                main_window = self.window()
                if hasattr(main_window, 'refresh_all_tabs'):
                    main_window.refresh_all_tabs()
                else:
                    self.refresh()
                    if hasattr(main_window, 'dashboard_tab'):
                        main_window.dashboard_tab.refresh()
                    if hasattr(main_window, 'accounts_tab'):
                        main_window.accounts_tab.refresh()
                    if hasattr(main_window, 'calendar_tab'):
                        main_window.calendar_tab.refresh()
                    if hasattr(main_window, 'assets_tab'):
                        main_window.assets_tab.refresh()

    def _export_data(self):
        filename, _ = QFileDialog.getSaveFileName(self, "Export Ledger", "kuber_ledger.csv", "Data Files (*.csv *.json)")
        if filename:
            success = queries.export_ledger_to_json(filename) if filename.endswith('.json') else queries.export_ledger_to_csv(filename)
            if success:
                QMessageBox.information(self, "Export Successful", f"Ledger exported to:\n{filename}")
            else:
                QMessageBox.warning(self, "Export Failed", "Failed to export ledger data.")

    def _create_backup(self):
        backup_path = queries.create_database_backup()
        if backup_path:
            QMessageBox.information(self, "Database Backup Created", f"Timestamped backup saved to:\n{backup_path}")
        else:
            QMessageBox.warning(self, "Backup Failed", "Could not locate kuber.db file.")

    def _import_data(self):
        filename, _ = QFileDialog.getOpenFileName(self, "Import Ledger", "", "Data Files (*.csv *.json)")
        if filename:
            try:
                imported, skipped = queries.import_ledger_from_json(filename) if filename.endswith('.json') else queries.import_ledger_from_csv(filename)
                msg = f"Successfully imported {imported} events."
                if skipped > 0:
                    msg += f"\nSkipped {skipped} events (invalid format or redacted)."
                QMessageBox.information(self, "Import Successful", msg)
                main_window = self.window()
                if hasattr(main_window, 'refresh_all_tabs'):
                    main_window.refresh_all_tabs()
            except Exception as e:
                QMessageBox.critical(self, "Import Failed", f"Failed to import data:\n{str(e)}")
