"""
Assets & Portfolio tab. Executive UI with stat cards, grouped tree view, valuation updates, and zero white outlines.
"""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QTreeWidget, QTreeWidgetItem,
    QFrame, QHeaderView, QMenu, QMessageBox, QSizePolicy
)
from PyQt6.QtGui import QFont
from PyQt6.QtCore import Qt, QPoint

from db import queries
from ui.asset_dialog import AddAssetFormWidget
from ui.update_asset_value_dialog import UpdateAssetValueDialog, SellAssetDialog, EditAssetDialog
from ui.asset_history_dialog import AssetHistoryDialog
from ui.right_panel import RightDrawerPanel
from utils.asset_calculations import is_stock_asset
from utils.formatting import format_inr


class AssetsTab(QWidget):
    def __init__(self):
        super().__init__()

        main_v_layout = QVBoxLayout(self)
        main_v_layout.setContentsMargins(16, 16, 16, 16)
        main_v_layout.setSpacing(16)

        # 1. Header Section
        header = QHBoxLayout()
        header_text_layout = QVBoxLayout()
        header_text_layout.setSpacing(2)
        
        title_lbl = QLabel("Assets")
        title_lbl.setObjectName("PageTitle")
        header_text_layout.addWidget(title_lbl)
        header.addLayout(header_text_layout)
        header.addStretch()

        add_btn = QPushButton("+ Add Asset")
        add_btn.setObjectName("PrimaryButton")
        add_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        add_btn.clicked.connect(self._toggle_add_drawer)
        header.addWidget(add_btn)
        main_v_layout.addLayout(header)

        # 2. Executive Portfolio Summary Banner (3 Stat Cards)
        stats_layout = QHBoxLayout()
        stats_layout.setSpacing(14)

        # Card 1: Valuation
        val_card = self._create_stat_card("Total Value")
        self.val_label = val_card.findChild(QLabel, "StatValue")
        stats_layout.addWidget(val_card, stretch=1)

        # Card 2: Invested
        inv_card = self._create_stat_card("Invested")
        self.inv_label = inv_card.findChild(QLabel, "StatValue")
        stats_layout.addWidget(inv_card, stretch=1)

        # Card 3: Net Return
        gain_card = self._create_stat_card("Gain / Loss")
        self.gain_label = gain_card.findChild(QLabel, "StatValue")
        stats_layout.addWidget(gain_card, stretch=1)

        main_v_layout.addLayout(stats_layout)

        # 3. Body Layout (Left: Grouped Tree Table | Right: Drawer Panel)
        body_layout = QHBoxLayout()
        body_layout.setSpacing(16)

        table_container = QFrame()
        table_container.setObjectName("table_container")
        table_container.setStyleSheet("""
            QFrame#table_container {
                background-color: transparent;
                border: none;
            }
        """)
        table_v_layout = QVBoxLayout(table_container)
        table_v_layout.setContentsMargins(12, 12, 12, 12)
        table_v_layout.setSpacing(8)

        table_header_layout = QHBoxLayout()
        table_title_lbl = QLabel("All Assets")
        table_title_lbl.setObjectName("SectionTitleWhite")
        table_header_layout.addWidget(table_title_lbl)
        table_header_layout.addStretch()

        self.show_liquidated_btn = QPushButton("Past Assets")
        self.show_liquidated_btn.setCheckable(True)
        self.show_liquidated_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.show_liquidated_btn.setStyleSheet("""
            QPushButton {
                background-color: #121815;
                color: #8892B0;
                border: 1px solid #23342B;
                border-radius: 4px;
                padding: 4px 10px;
                font-size: 11px;
            }
            QPushButton:checked {
                background-color: #1F2E25;
                color: #10B981;
                border-color: #10B981;
                font-weight: bold;
            }
        """)
        self.show_liquidated_btn.toggled.connect(lambda _: self.refresh())
        table_header_layout.addWidget(self.show_liquidated_btn)

        table_v_layout.addLayout(table_header_layout)

        self.empty_label = QLabel("No assets yet. Click '+ Add Asset' above to start tracking!")
        self.empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.empty_label.setStyleSheet("color: #8892B0; font-size: 14px; padding: 40px; background: transparent; border: none;")
        table_v_layout.addWidget(self.empty_label)

        self.tree_widget = QTreeWidget()
        self.tree_widget.setColumnCount(7)
        self.tree_widget.setHeaderLabels(["Name", "Type", "Quantity", "Invested", "Current Value", "Gain / Loss", ""])
        self.tree_widget.setRootIsDecorated(True)
        self.tree_widget.setIndentation(20)
        self.tree_widget.setAnimated(True)
        self.tree_widget.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.tree_widget.itemDoubleClicked.connect(self._on_item_double_clicked)

        # Style Header and Table
        self.tree_widget.header().setDefaultAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self.tree_widget.header().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.tree_widget.header().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.tree_widget.header().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.tree_widget.header().setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        self.tree_widget.header().setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        self.tree_widget.header().setSectionResizeMode(5, QHeaderView.ResizeMode.ResizeToContents)
        self.tree_widget.header().setSectionResizeMode(6, QHeaderView.ResizeMode.Fixed)
        self.tree_widget.setColumnWidth(6, 45)

        self.tree_widget.setStyleSheet("""
            QTreeWidget {
                background-color: transparent;
                color: #E5E7EB;
                border: none;
                outline: none;
                font-size: 13px;
            }
            QHeaderView::section {
                background-color: #121815;
                color: #8892B0;
                font-weight: 800;
                font-size: 11px;
                text-transform: uppercase;
                padding: 10px 8px;
                border: none;
                border-bottom: 1px solid #1C2621;
            }
            QTreeWidget::item {
                padding: 10px 8px;
                border-bottom: 1px solid #16201A;
                outline: none;
            }
            QTreeWidget::item:hover {
                background-color: #1A241E;
                color: #FFFFFF;
            }
            QTreeWidget::item:selected, QTreeWidget::item:focus {
                background-color: #16261E;
                color: #10B981;
                font-weight: bold;
                outline: none;
            }
            QTreeWidget::branch:has-children:!has-siblings:closed,
            QTreeWidget::branch:closed:has-children:has-siblings {
                color: #8892B0;
            }
            QTreeWidget::branch:open:has-children:!has-siblings,
            QTreeWidget::branch:open:has-children:has-siblings  {
                color: #10B981;
            }
        """)
        table_v_layout.addWidget(self.tree_widget)
        body_layout.addWidget(table_container, stretch=1)

        # 4. Right Drawer Panel
        self.right_drawer = RightDrawerPanel("Add Asset", self)
        self.add_form = AddAssetFormWidget(self)
        self.add_form.saved.connect(self._on_form_saved)
        self.add_form.cancelled.connect(lambda: self.right_drawer.close_panel())
        self.right_drawer.set_content_widget(self.add_form)
        self.right_drawer.setVisible(False)
        body_layout.addWidget(self.right_drawer)

        main_v_layout.addLayout(body_layout, stretch=1)
        self.refresh()

    def _create_stat_card(self, title: str) -> QFrame:
        card = QFrame()
        card.setStyleSheet("""
            QFrame {
                background-color: transparent;
                border: none;
            }
        """)
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(4)

        t_lbl = QLabel(title)
        t_lbl.setObjectName("CardTitle")
        
        v_lbl = QLabel("₹0.00")
        v_lbl.setObjectName("StatValue")
        v_lbl.setProperty("stat_val", True)

        layout.addWidget(t_lbl)
        layout.addWidget(v_lbl)
        return card

    def _toggle_add_drawer(self):
        if self.right_drawer.isVisible():
            self.right_drawer.close_panel()
        else:
            self.add_form.reset_fields()
            self.right_drawer.setVisible(True)
            self.add_form.name_edit.setFocus()

    def _on_form_saved(self):
        self.right_drawer.close_panel()
        self.refresh()

    def refresh(self):
        summary = queries.get_portfolio_summary()
        self.val_label.setText(format_inr(summary["total_assets_current"]))
        self.val_label.setStyleSheet("font-size: 24px; font-weight: 800; color: #F59E0B; border: none; background: transparent;")
        self.inv_label.setText(format_inr(summary["total_assets_purchase"]))
        self.inv_label.setStyleSheet("font-size: 22px; font-weight: bold; color: #FFFFFF; border: none; background: transparent;")

        gain = summary["asset_gain"]
        pct = (gain / summary["total_assets_purchase"] * 100) if summary["total_assets_purchase"] > 0 else 0.0
        gain_sign = "+" if gain >= 0 else ""
        gain_color = "#10B981" if gain >= 0 else "#EF4444"
        self.gain_label.setText(f"{gain_sign}{format_inr(gain)} ({gain_sign}{pct:.1f}%)")
        self.gain_label.setStyleSheet(f"font-size: 22px; font-weight: bold; color: {gain_color}; border: none; background: transparent;")

        show_liq = hasattr(self, 'show_liquidated_btn') and self.show_liquidated_btn.isChecked()
        assets = queries.list_assets(include_liquidated=show_liq)
        self.tree_widget.clear()

        if not assets:
            self.empty_label.setVisible(True)
            self.tree_widget.setVisible(False)
            return

        self.empty_label.setVisible(False)
        self.tree_widget.setVisible(True)

        # Group assets by type
        by_type = {}
        for a in assets:
            by_type.setdefault(a.type, []).append(a)

        for asset_type, type_assets in sorted(by_type.items()):
            type_inv = sum(a.purchase_value for a in type_assets)
            type_cur = sum(a.current_value for a in type_assets)
            type_gain = type_cur - type_inv
            type_pct = (type_gain / type_inv * 100) if type_inv > 0 else 0.0
            type_sign = "+" if type_gain >= 0 else ""

            group_item = QTreeWidgetItem([
                f"{asset_type.upper()} ({len(type_assets)})",
                "",
                "",
                format_inr(type_inv),
                format_inr(type_cur),
                f"{type_sign}{format_inr(type_gain)} ({type_sign}{type_pct:.1f}%)",
                ""
            ])
            group_item.setFlags(Qt.ItemFlag.ItemIsEnabled)
            for col in (3, 4, 5):
                group_item.setTextAlignment(col, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            
            font = QFont("Segoe UI", 11, QFont.Weight.Bold)
            for col in range(7):
                group_item.setFont(col, font)
                group_item.setBackground(col, Qt.GlobalColor.transparent)
            group_item.setForeground(0, Qt.GlobalColor.white)
            group_item.setForeground(5, Qt.GlobalColor.green if type_gain >= 0 else Qt.GlobalColor.red)

            self.tree_widget.addTopLevelItem(group_item)

            for asset in sorted(type_assets, key=lambda x: x.name):
                a_gain = asset.current_value - asset.purchase_value
                a_pct = (a_gain / asset.purchase_value * 100) if asset.purchase_value > 0 else 0.0
                a_sign = "+" if a_gain >= 0 else ""

                disp_name = asset.name
                if getattr(asset, 'is_liquidated', False):
                    disp_name = f"{asset.name} (Liquidated)"

                quantity_text = ""
                if is_stock_asset(asset.type) and asset.quantity is not None:
                    quantity_text = f"{asset.quantity:,.4f}".rstrip("0").rstrip(".")

                item = QTreeWidgetItem([
                    disp_name,
                    asset.type,
                    quantity_text,
                    format_inr(asset.purchase_value),
                    format_inr(asset.current_value),
                    f"{a_sign}{format_inr(a_gain)} ({a_sign}{a_pct:.1f}%)",
                    ""
                ])
                item.setData(0, Qt.ItemDataRole.UserRole, asset.id)
                for col in (2, 3, 4, 5):
                    item.setTextAlignment(col, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

                if getattr(asset, 'is_liquidated', False):
                    item.setForeground(0, Qt.GlobalColor.gray)
                    item.setForeground(5, Qt.GlobalColor.gray)
                elif a_gain >= 0:
                    item.setForeground(5, Qt.GlobalColor.green)
                else:
                    item.setForeground(5, Qt.GlobalColor.red)

                group_item.addChild(item)

                # Add interactive options menu button in the final column
                opt_btn = QPushButton("⋮")
                opt_btn.setCursor(Qt.CursorShape.PointingHandCursor)
                opt_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
                opt_btn.setStyleSheet("""
                    QPushButton {
                        background-color: transparent;
                        color: #8892B0;
                        font-size: 16px;
                        font-weight: bold;
                        border: none;
                        padding: 2px 6px;
                    }
                    QPushButton:hover {
                        color: #FFFFFF;
                        background-color: #1F2E25;
                        border-radius: 4px;
                    }
                """)
                opt_btn.clicked.connect(lambda checked=False, aid=asset.id, b=opt_btn: self._show_asset_options(aid, b))
                self.tree_widget.setItemWidget(item, 6, opt_btn)

        self.tree_widget.expandAll()

    def _on_item_double_clicked(self, item, column):
        asset_id = item.data(0, Qt.ItemDataRole.UserRole)
        if asset_id:
            self._open_valuation_dialog(asset_id)

    def _open_edit_dialog(self, asset_id: int):
        asset = None
        for a in queries.list_assets(include_liquidated=True):
            if a.id == asset_id:
                asset = a
                break
        if asset:
            dialog = EditAssetDialog(asset, self)
            if dialog.exec():
                main_w = self.window()
                if hasattr(main_w, 'refresh_all_tabs'):
                    main_w.refresh_all_tabs()
                else:
                    self.refresh()

    def _open_valuation_dialog(self, asset_id: int):
        asset = None
        for a in queries.list_assets(include_liquidated=True):
            if a.id == asset_id:
                asset = a
                break
        if asset:
            dialog = UpdateAssetValueDialog(asset, self)
            if dialog.exec():
                self.refresh()

    def _open_sell_dialog(self, asset_id: int):
        asset = None
        for a in queries.list_assets(include_liquidated=True):
            if a.id == asset_id:
                asset = a
                break
        if asset:
            dialog = SellAssetDialog(asset, self)
            if dialog.exec():
                main_w = self.window()
                if hasattr(main_w, 'refresh_all_tabs'):
                    main_w.refresh_all_tabs()
                else:
                    self.refresh()

    def _show_asset_options(self, asset_id: int, btn: QPushButton):
        menu = QMenu(self)
        menu.setStyleSheet("""
            QMenu {
                background-color: #121815;
                color: #E5E7EB;
                border: 1px solid #23342B;
                border-radius: 6px;
                padding: 4px;
            }
            QMenu::item {
                padding: 6px 20px;
                border-radius: 4px;
            }
            QMenu::item:selected {
                background-color: #1B2620;
                color: #10B981;
            }
        """)

        hist_act = menu.addAction("View Transaction History")
        edit_act = menu.addAction("Edit Asset Details")
        upd_act = menu.addAction("Update Valuation")
        sell_act = menu.addAction("Sell / Redeem / Mature Asset")
        del_act = menu.addAction("Delete Asset (Typo / Cleanup)")

        chosen = menu.exec(btn.mapToGlobal(QPoint(0, btn.height())))
        if chosen == hist_act:
            self._open_history_dialog(asset_id)
        elif chosen == edit_act:
            self._open_edit_dialog(asset_id)
        elif chosen == upd_act:
            self._open_valuation_dialog(asset_id)
        elif chosen == sell_act:
            self._open_sell_dialog(asset_id)
        elif chosen == del_act:
            res = QMessageBox.question(
                self, "Delete Asset Entry",
                "Are you sure you want to delete this asset entry?\n\nNote: If you are selling or redeeming this asset for money, use 'Sell / Redeem / Mature Asset' instead so the proceeds are deposited into your bank account.",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No
            )
            if res == QMessageBox.StandardButton.Yes:
                queries.delete_asset(asset_id)
                main_w = self.window()
                if hasattr(main_w, 'refresh_all_tabs'):
                    main_w.refresh_all_tabs()
                else:
                    self.refresh()

    def _open_history_dialog(self, asset_id: int):
        asset = None
        for a in queries.list_assets(include_liquidated=True):
            if a.id == asset_id:
                asset = a
                break
        if asset:
            dialog = AssetHistoryDialog(asset_id, asset.name, self)
            dialog.exec()

