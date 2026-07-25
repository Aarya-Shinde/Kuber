"""
Categories tab. Supports hierarchy nesting via drag-and-drop, archiving, single-word recommendations, and right drawer panel entry.
"""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QTreeWidget, QTreeWidgetItem,
    QCheckBox, QMenu, QFrame, QGridLayout, QMessageBox, QAbstractItemView
)
from PyQt6.QtCore import Qt, QPoint

from db import queries
from ui.category_dialog import AddCategoryFormWidget
from ui.right_panel import RightDrawerPanel


class CategoryTreeWidget(QTreeWidget):
    def __init__(self, on_move_callback=None, parent=None):
        super().__init__(parent)
        self.on_move_callback = on_move_callback
        self.setHeaderHidden(True)
        self.setDragEnabled(True)
        self.setAcceptDrops(True)
        self.setDropIndicatorShown(True)
        self.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setAnimated(True)
        self.setIndentation(24)

    def dropEvent(self, event):
        dragged_item = self.currentItem()
        if not dragged_item:
            super().dropEvent(event)
            return

        super().dropEvent(event)

        parent_item = dragged_item.parent()
        new_parent_id = parent_item.data(0, Qt.ItemDataRole.UserRole) if parent_item else None
        cat_id = dragged_item.data(0, Qt.ItemDataRole.UserRole)

        if cat_id and self.on_move_callback:
            self.on_move_callback(cat_id, new_parent_id)


class CategoriesTab(QWidget):
    def __init__(self, on_change=None):
        super().__init__()
        self.on_change = on_change
        self.rec_buttons = []  # Tracks recommendation button widgets

        main_v_layout = QVBoxLayout(self)
        main_v_layout.setContentsMargins(16, 16, 16, 16)
        main_v_layout.setSpacing(16)

        # 1. Header Section
        header = QHBoxLayout()
        header_text_layout = QVBoxLayout()
        header_text_layout.setSpacing(2)
        
        title_lbl = QLabel("Categories")
        title_lbl.setObjectName("PageTitle")
        header_text_layout.addWidget(title_lbl)
        header.addLayout(header_text_layout)
        header.addStretch()

        self.show_sug_cb = QCheckBox("Recommendations")
        self.show_sug_cb.setCursor(Qt.CursorShape.PointingHandCursor)
        self.show_sug_cb.setStyleSheet("""
            QCheckBox {
                color: #9CA3AF;
                font-size: 13px;
                font-weight: 600;
                padding-right: 12px;
            }
            QCheckBox::indicator {
                width: 16px;
                height: 16px;
                border: 1px solid #23342B;
                border-radius: 4px;
                background: #121815;
            }
            QCheckBox::indicator:checked {
                background: #10B981;
                border: 1px solid #10B981;
            }
        """)
        self.show_sug_cb.toggled.connect(self._on_sug_toggled)
        header.addWidget(self.show_sug_cb)

        self.show_archived_cb = QCheckBox("Archived")
        self.show_archived_cb.setCursor(Qt.CursorShape.PointingHandCursor)
        self.show_archived_cb.setStyleSheet("""
            QCheckBox {
                color: #9CA3AF;
                font-size: 13px;
                font-weight: 600;
                padding-right: 12px;
            }
            QCheckBox::indicator {
                width: 16px;
                height: 16px;
                border: 1px solid #23342B;
                border-radius: 4px;
                background: #121815;
            }
            QCheckBox::indicator:checked {
                background: #10B981;
                border: 1px solid #10B981;
            }
        """)
        self.show_archived_cb.toggled.connect(self.refresh)
        header.addWidget(self.show_archived_cb)

        add_btn = QPushButton("+ Add Category")
        add_btn.setObjectName("PrimaryButton")
        add_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        add_btn.clicked.connect(self._toggle_add_drawer)
        header.addWidget(add_btn)
        main_v_layout.addLayout(header)

        # 2. Curated Quick-Add Suggestions Section
        self.rec_container = QFrame()
        self.rec_container.setObjectName("rec_container")
        self.rec_container.setStyleSheet("""
            QFrame#rec_container {
                background-color: transparent;
                border: none;
            }
        """)
        rec_layout = QVBoxLayout(self.rec_container)
        rec_layout.setContentsMargins(16, 14, 16, 14)
        rec_layout.setSpacing(10)

        rec_header = QHBoxLayout()
        rec_title = QLabel("Recommended Categories")
        rec_title.setStyleSheet("font-size: 14px; font-weight: 800; color: #10B981; border: none; background: transparent;")
        rec_subtitle = QLabel("Click any recommendation below to instantly add it")
        rec_subtitle.setStyleSheet("font-size: 12px; color: #8892B0; border: none; background: transparent;")
        rec_header.addWidget(rec_title)
        rec_header.addStretch()
        rec_header.addWidget(rec_subtitle)

        dismiss_btn = QPushButton("Hide")
        dismiss_btn.setObjectName("QuietButton")
        dismiss_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        dismiss_btn.clicked.connect(lambda: self.show_sug_cb.setChecked(False))
        rec_header.addWidget(dismiss_btn)

        rec_layout.addLayout(rec_header)

        # 4-Column Grid for Recommendation Chips (Single Word, No Emojis)
        grid_layout = QGridLayout()
        grid_layout.setSpacing(10)
        
        curated_suggestions = [
            "Food",
            "Groceries",
            "Transport",
            "Fuel",
            "Rent",
            "Utilities",
            "Shopping",
            "Health",
            "Entertainment",
            "Salary",
            "Investment",
            "Travel",
            "Education",
            "Freelance",
            "Gifts",
            "Subscriptions"
        ]

        for idx, cat_name in enumerate(curated_suggestions):
            btn = QPushButton(f"+ {cat_name}")
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda checked=False, n=cat_name: self._add_recommended_category(n))
            grid_layout.addWidget(btn, idx // 4, idx % 4)
            self.rec_buttons.append((btn, cat_name))

        rec_layout.addLayout(grid_layout)
        main_v_layout.addWidget(self.rec_container)

        # 3. Body Layout (Left: Category Tree List | Right: Drawer Panel)
        body_layout = QHBoxLayout()
        body_layout.setSpacing(16)

        list_container = QFrame()
        list_container.setObjectName("list_container")
        list_container.setStyleSheet("""
            QFrame#list_container {
                background-color: transparent;
                border: none;
            }
        """)
        list_v_layout = QVBoxLayout(list_container)
        list_v_layout.setContentsMargins(12, 12, 12, 12)
        list_v_layout.setSpacing(8)

        list_title_lbl = QLabel("Hierarchy (Drag & Drop items to make subcategory)")
        list_title_lbl.setObjectName("SectionTitleWhite")
        list_v_layout.addWidget(list_title_lbl)

        self.empty_label = QLabel(
            "No categories found.\n"
            "Click any Recommended chip above, or create a custom one!"
        )
        self.empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty_label.setStyleSheet("color: #8892B0; font-size: 14px; padding: 40px; background: transparent; border: none;")
        list_v_layout.addWidget(self.empty_label)

        self.tree_widget = CategoryTreeWidget(on_move_callback=self._on_category_moved)
        self.tree_widget.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tree_widget.customContextMenuRequested.connect(self._show_context_menu)
        self.tree_widget.setStyleSheet("""
            QTreeWidget {
                background-color: transparent;
                color: #E5E7EB;
                border: none;
                outline: none;
                font-size: 14px;
            }
            QTreeWidget::item {
                padding: 10px 14px;
                margin-bottom: 4px;
                border: 1px solid #16201A;
                border-radius: 6px;
                background-color: #111714;
                color: #E5E7EB;
                font-weight: 600;
                outline: none;
            }
            QTreeWidget::item:hover {
                background-color: #1A241E;
                border: 1px solid #23342B;
                color: #FFFFFF;
            }
            QTreeWidget::item:selected, QTreeWidget::item:focus {
                background-color: #16261E;
                border: 1px solid #10B981;
                color: #10B981;
                font-weight: bold;
                outline: none;
            }
        """)
        list_v_layout.addWidget(self.tree_widget)
        body_layout.addWidget(list_container, stretch=1)

        # 4. Right Drawer Panel
        self.right_drawer = RightDrawerPanel("Add Category", self)
        self.add_form = AddCategoryFormWidget(self)
        self.add_form.saved.connect(self._on_form_saved)
        self.add_form.cancelled.connect(lambda: self.right_drawer.close_panel())
        self.right_drawer.set_content_widget(self.add_form)
        self.right_drawer.setVisible(False)
        body_layout.addWidget(self.right_drawer)

        main_v_layout.addLayout(body_layout, stretch=1)
        self.refresh()

    def _on_category_moved(self, category_id: int, new_parent_id: int | None):
        try:
            queries.update_category_parent(category_id, new_parent_id)
            self.refresh()
            if self.on_change:
                self.on_change()
        except ValueError as err:
            QMessageBox.warning(self, "Move Failed", str(err))
            self.refresh()

    def _add_recommended_category(self, name: str):
        try:
            queries.add_category(name)
            self.refresh()
            if self.on_change:
                self.on_change()
        except ValueError:
            pass  # Already exists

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
        if self.on_change:
            self.on_change()

    def _on_sug_toggled(self, checked: bool):
        self.rec_container.setVisible(checked)

    def refresh(self):
        show_archived = self.show_archived_cb.isChecked()
        cats = queries.list_categories_tree(include_archived=show_archived)
        self.tree_widget.clear()

        # Update Quick-Add Recommendations State
        existing_names = {c["name"].lower() for c in (cats or [])}
        visible_recs_count = 0
        for btn, cat_name in self.rec_buttons:
            if cat_name.lower() in existing_names:
                btn.setVisible(False)
            else:
                btn.setVisible(True)
                visible_recs_count += 1
                btn.setText(f"+ {cat_name}")
                btn.setEnabled(True)
                btn.setStyleSheet("""
                    QPushButton {
                        background-color: #121815;
                        color: #FFFFFF;
                        border: 1px dashed #23342B;
                        border-radius: 16px;
                        padding: 7px 14px;
                        font-size: 12px;
                        font-weight: bold;
                    }
                    QPushButton:hover {
                        background-color: #1A241E;
                        border: 1px solid #10B981;
                        color: #10B981;
                    }
                """)

        # Auto-hide recommendations box if all have been added or if user disabled suggestions
        if not hasattr(self, "_initial_sug_set"):
            self._initial_sug_set = True
            self.show_sug_cb.setChecked(True if len(cats or []) < 6 and visible_recs_count > 0 else False)

        if visible_recs_count == 0 or not self.show_sug_cb.isChecked():
            self.rec_container.setVisible(False)
        else:
            self.rec_container.setVisible(True)

        if not cats:
            self.empty_label.setVisible(True)
            self.tree_widget.setVisible(False)
            return

        self.empty_label.setVisible(False)
        self.tree_widget.setVisible(True)

        item_by_id = {}
        top_level_items = []

        for cat in cats:
            icon_str = f"[{cat['icon']}]  " if cat.get("icon") else ""
            arch_status = " [ARCHIVED]" if cat.get("is_archived") else ""
            item_text = f"{icon_str}{cat['name']}{arch_status}"
            
            item = QTreeWidgetItem([item_text])
            item.setData(0, Qt.ItemDataRole.UserRole, cat["id"])
            item.setData(0, Qt.ItemDataRole.UserRole + 1, cat.get("is_archived", False))
            item.setData(0, Qt.ItemDataRole.UserRole + 2, cat["name"])
            
            if cat.get("is_archived"):
                item.setForeground(0, Qt.GlobalColor.gray)

            item_by_id[cat["id"]] = item

            parent_id = cat.get("parent_id")
            if parent_id and parent_id in item_by_id:
                item_by_id[parent_id].addChild(item)
            else:
                top_level_items.append(item)

        self.tree_widget.addTopLevelItems(top_level_items)
        self.tree_widget.expandAll()

    def _show_context_menu(self, pos: QPoint):
        item = self.tree_widget.itemAt(pos)
        if not item:
            return

        category_id = item.data(0, Qt.ItemDataRole.UserRole)
        is_archived = item.data(0, Qt.ItemDataRole.UserRole + 1)
        cat_name = item.data(0, Qt.ItemDataRole.UserRole + 2)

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

        add_sub_act = menu.addAction(f"Add Subcategory under '{cat_name}'")
        menu.addSeparator()
        if is_archived:
            arch_act = menu.addAction("Unarchive Category")
        else:
            arch_act = menu.addAction("Archive Category")

        chosen = menu.exec(self.tree_widget.mapToGlobal(pos))
        if chosen == add_sub_act:
            self._open_add_subcategory(category_id)
        elif chosen == arch_act:
            if is_archived:
                queries.unarchive_category(category_id)
            else:
                queries.archive_category(category_id)
            self.refresh()
            if self.on_change:
                self.on_change()

    def _open_add_subcategory(self, parent_id: int):
        self._toggle_add_drawer()
        if hasattr(self.add_form, 'parent_combo'):
            idx = self.add_form.parent_combo.findData(parent_id)
            if idx >= 0:
                self.add_form.parent_combo.setCurrentIndex(idx)
