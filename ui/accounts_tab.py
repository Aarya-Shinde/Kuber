from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QCheckBox, QFrame, QScrollArea, QGridLayout, QMenu, QSizePolicy
from PyQt6.QtCore import Qt, QPoint, QRectF, QTimer
from PyQt6.QtGui import QPainter, QColor, QPen, QBrush

from db import queries
from ui.account_dialog import AddAccountFormWidget
from ui.balance_check_dialog import BalanceCheckDialog
from ui.right_panel import RightDrawerPanel
from utils.formatting import format_inr

class BucketStackWidget(QWidget):
    def __init__(self, calc_balance: float, initial_balance: float, account_name: str, parent=None):
        super().__init__(parent)
        self.calc_balance = calc_balance
        self.initial_balance = initial_balance
        self.account_name = account_name
        self.setMinimumHeight(180)
        
        self.current_lbl = QLabel(self)
        self.current_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.current_lbl.setStyleSheet("background-color: rgba(14, 20, 17, 0.85); border: 1px solid #1B2620; border-radius: 8px; padding: 6px; color: #FFF; font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;")
        
        self.initial_lbl = QLabel(self)
        self.initial_lbl.setText(f"<b>{format_inr(self.initial_balance)}</b><br><span style='font-size:8px; color:#666; letter-spacing:1px;'>INITIAL</span>")
        self.initial_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.initial_lbl.setStyleSheet("background-color: rgba(10, 14, 12, 0.7); border: 1px solid #111814; border-radius: 12px; padding: 4px; color: #888;")

        # Animation Setup
        self._target_balance = self.calc_balance
        self._current_anim_val = 0.0
        self._anim_steps = 35
        self._anim_step = 0
        self._anim_timer = QTimer(self)
        self._anim_timer.timeout.connect(self._on_anim_tick)
        self._anim_timer.start(16) # ~60fps
        self._on_anim_tick()

    def _on_anim_tick(self):
        self._anim_step += 1
        progress = self._anim_step / self._anim_steps
        ease_out = progress * (2 - progress) # Quad ease out
        self._current_anim_val = ease_out * self._target_balance

        if self._target_balance < 0:
            self.current_lbl.setText(f"<b>{format_inr(self._current_anim_val)}</b><br><span style='font-size:9px; color:#FA5252; letter-spacing:1px;'>CURRENT</span>")
        else:
            self.current_lbl.setText(f"<b>{format_inr(self._current_anim_val)}</b><br><span style='font-size:9px; color:#20C997; letter-spacing:1px;'>CURRENT</span>")
            
        if self._anim_step >= self._anim_steps:
            self._anim_timer.stop()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        cw, ch = 100, 46
        self.current_lbl.setGeometry(int(self.width() / 2 - cw / 2), int(self.height() / 2 - ch / 2 - 15), cw, ch)
        
        iw, ih = 80, 36
        self.initial_lbl.setGeometry(int(self.width() / 2 - iw / 2), int(self.height() - ih - 15), iw, ih)

    def paintEvent(self, event):
        from PyQt6.QtGui import QLinearGradient
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        w = self.width()
        h = self.height()
        
        # Pedestal Measurements
        pedestal_w = w - 60
        pedestal_h = 40
        pedestal_x = 30
        pedestal_y = h - pedestal_h - 15
        
        # 3D Pedestal Base (Bottom Shadowed Cylinder)
        base_grad = QLinearGradient(0, pedestal_y, 0, pedestal_y + pedestal_h)
        base_grad.setColorAt(0, QColor("#18201C"))
        base_grad.setColorAt(1, QColor("#080B09"))
        painter.setBrush(base_grad)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(QRectF(pedestal_x, pedestal_y, pedestal_w, pedestal_h), 20, 20)
        
        # 3D Pedestal Top (Platform)
        top_grad = QLinearGradient(0, pedestal_y - 8, 0, pedestal_y + 12)
        top_grad.setColorAt(0, QColor("#222E28"))
        top_grad.setColorAt(1, QColor("#121A16"))
        painter.setBrush(top_grad)
        painter.drawRoundedRect(QRectF(pedestal_x, pedestal_y - 8, pedestal_w, 20), 10, 10)
        
        is_debt = self.calc_balance < 0
        
        # Tiered scaling targets to keep blocks dynamic at all wealth levels
        val = abs(self.calc_balance)
        if val <= 100_000: target_ref = 100_000.0
        elif val <= 500_000: target_ref = 500_000.0
        elif val <= 10_00_000: target_ref = 10_00_000.0
        elif val <= 50_00_000: target_ref = 50_00_000.0
        else:
            import math
            mag = 10 ** int(math.log10(max(val, 1)))
            target_ref = float((val // mag + 1) * mag)

        ratio = val / target_ref
        total_blocks = min(15, max(0, int(ratio * 15))) # Max 15 blocks total
        
        if self.calc_balance > 0 and total_blocks == 0:
            total_blocks = 1 
            
        stack_heights = [0, 0, 0]
        if total_blocks > 0:
            base = total_blocks // 3
            rem = total_blocks % 3
            stack_heights = [base, base, base]
            if rem == 1:
                stack_heights[1] += 1
            elif rem == 2:
                stack_heights[0] += 1
                stack_heights[2] += 1

        cols = 3
        # Make blocks sit perfectly flush with each other
        col_w = (pedestal_w * 0.7) / cols
        start_x = pedestal_x + (pedestal_w - (col_w * cols)) / 2

        is_gold = (not is_debt) and (self.calc_balance >= 100000)

        for c in range(cols):
            cx = start_x + c * col_w
            num_blocks = stack_heights[c]
            
            for b in range(num_blocks):
                by = pedestal_y - 12 - (b * 15)
                
                # Front Face with Shiny Gradient
                front_grad = QLinearGradient(cx, 0, cx + col_w, 0)
                if is_debt:
                    front_grad.setColorAt(0.0, QColor("#E03131"))
                    front_grad.setColorAt(0.5, QColor("#FF8787"))
                    front_grad.setColorAt(1.0, QColor("#C92A2A"))
                    top_color = QColor("#FFA8A8")
                elif is_gold:
                    front_grad.setColorAt(0.0, QColor("#B8860B")) # Dark Gold
                    front_grad.setColorAt(0.5, QColor("#FFD700")) # Bright Gold
                    front_grad.setColorAt(1.0, QColor("#DAA520")) # Goldenrod
                    top_color = QColor("#FFE55C")
                else:
                    front_grad.setColorAt(0.0, QColor("#0CA678")) # Left shadow
                    front_grad.setColorAt(0.5, QColor("#38D9A9")) # Center highlight
                    front_grad.setColorAt(1.0, QColor("#099268")) # Right shadow
                    top_color = QColor("#63E6BE")

                painter.setBrush(front_grad)
                painter.setPen(QPen(QColor("#040605"), 1)) # Deep outline to separate blocks
                front_rect = QRectF(cx, by, col_w, 18)
                painter.drawRoundedRect(front_rect, 3, 3)
                
                # Top Face (Flatter lighter color)
                painter.setBrush(top_color)
                painter.setPen(QPen(QColor("#040605"), 1))
                top_rect = QRectF(cx, by - 5, col_w, 10)
                painter.drawRoundedRect(top_rect, 3, 3)


class AccountBucketCard(QFrame):
    def __init__(self, account, calc_balance: float, on_archive_toggle=None, parent=None):
        super().__init__(parent)
        self.account = account
        self.on_archive_toggle = on_archive_toggle

        self.setFrameShape(QFrame.Shape.StyledPanel)
        
        # Deep rich background for the card
        bg_color = "#0A0F0C" if not account.is_archived else "#060907"
        hover_bg = "#0D1410" if not account.is_archived else "#080B09"

        self.setStyleSheet(f"""
            QFrame {{
                background-color: {bg_color};
                border: 1px solid #141D18;
                border-radius: 12px;
            }}
            QFrame:hover {{
                background-color: {hover_bg};
                border: 1px solid #23342B;
            }}
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(8)

        # Header (No Emojis)
        name_lbl = QLabel(f"<b>{account.name.upper()}</b>")
        name_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        name_lbl.setStyleSheet(f"color: #E5E7EB; font-size: 13px; letter-spacing: 1px; {'color: #777;' if account.is_archived else ''}")
        layout.addWidget(name_lbl)

        # 3D Stack Widget
        self.stack_widget = BucketStackWidget(calc_balance, account.initial_balance, account.name)
        layout.addWidget(self.stack_widget)
        
        # Options
        opt_btn = QPushButton("⋮" if not account.is_archived else "Restore")
        opt_btn.setFixedSize(32 if not account.is_archived else 80, 24)
        opt_btn.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                color: #888;
                border: 1px solid transparent;
                border-radius: 4px;
                font-size: 16px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #23342B;
                color: #FFF;
            }
        """)
        if account.is_archived:
            opt_btn.setStyleSheet("""
                QPushButton {
                    background-color: #1B2620;
                    color: #888;
                    border: 1px solid #23342B;
                    border-radius: 4px;
                    font-size: 10px;
                }
                QPushButton:hover {
                    background-color: #23342B;
                    color: #FFF;
                }
            """)
        opt_btn.clicked.connect(self._show_options)
        layout.addWidget(opt_btn, alignment=Qt.AlignmentFlag.AlignCenter)

    def _show_options(self):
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
                padding: 6px 24px 6px 12px;
                border-radius: 4px;
            }
            QMenu::item:selected {
                background-color: #1B2620;
            }
        """)
        
        action_reconcile = menu.addAction("⚖️ Reconcile Balance")
        action_edit = menu.addAction("✏️ Edit Details (Soon)")
        menu.addSeparator()
        
        if self.account.is_archived:
            action_archive = menu.addAction("📦 Unarchive Account")
        else:
            action_archive = menu.addAction("📦 Archive Account")
            
        chosen = menu.exec(self.mapToGlobal(QPoint(0, 24)))
        
        if chosen == action_archive and self.on_archive_toggle:
            self.on_archive_toggle(self.account.id, self.account.is_archived)
        elif chosen == action_reconcile:
            dlg = BalanceCheckDialog(self)
            idx = dlg.account_combo.findData(self.account.id)
            if idx >= 0:
                dlg.account_combo.setCurrentIndex(idx)
            dlg.exec()


class AccountsTab(QWidget):
    def __init__(self, on_change=None):
        super().__init__()
        self.on_change = on_change

        main_v_layout = QVBoxLayout(self)
        main_v_layout.setContentsMargins(16, 16, 16, 16)
        main_v_layout.setSpacing(16)

        header = QHBoxLayout()
        title_lbl = QLabel("Accounts")
        title_lbl.setObjectName("PageTitle")
        header.addWidget(title_lbl)
        header.addStretch()

        self.show_archived_cb = QCheckBox("Show Archived")
        self.show_archived_cb.toggled.connect(self.refresh)
        header.addWidget(self.show_archived_cb)

        check_btn = QPushButton("Balance Check")
        check_btn.clicked.connect(self._open_balance_check)
        header.addWidget(check_btn)

        add_btn = QPushButton("+ Add Account")
        add_btn.setObjectName("PrimaryButton")
        add_btn.clicked.connect(self._toggle_add_drawer)
        header.addWidget(add_btn)
        main_v_layout.addLayout(header)

        # Net Worth Summary Banner
        self.summary_banner = QFrame()
        self.summary_banner.setFrameShape(QFrame.Shape.StyledPanel)
        self.summary_banner.setStyleSheet("background-color: #121815; padding: 10px; border-radius: 6px;")
        banner_layout = QHBoxLayout(self.summary_banner)
        self.nw_label = QLabel("<b>NET WORTH:</b> <span style='color:#10B981; font-size:16px;'>₹0.00</span>")
        self.cash_label = QLabel("Liquid Cash: ₹0.00")
        self.cash_label.setStyleSheet("color: #34D399; font-size: 13px; font-weight: bold;")
        self.asset_label = QLabel("Assets: ₹0.00")
        self.asset_label.setStyleSheet("color: #E5E7EB; font-size: 13px; font-weight: bold;")
        banner_layout.addWidget(self.nw_label)
        banner_layout.addStretch()
        banner_layout.addWidget(self.cash_label)
        banner_layout.addSpacing(20)
        banner_layout.addWidget(self.asset_label)
        main_v_layout.addWidget(self.summary_banner)

        # Body Layout (Left: Grid of Buckets | Right: Drawer Panel)
        body_layout = QHBoxLayout()

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setStyleSheet("QScrollArea { border: none; background-color: #0A0D0B; }")
        
        self.grid_container = QWidget()
        self.grid_layout = QGridLayout(self.grid_container)
        self.grid_layout.setContentsMargins(0, 10, 0, 10)
        self.grid_layout.setSpacing(12)
        self.scroll.setWidget(self.grid_container)

        body_layout.addWidget(self.scroll, stretch=1)

        self.empty_label = QLabel("No account buckets added yet. Click '+ Add Account' above.")
        self.empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.empty_label.setStyleSheet("color: gray; padding: 40px;")
        body_layout.addWidget(self.empty_label, stretch=1)

        # Right Drawer Panel
        self.right_drawer = RightDrawerPanel("Add Account Bucket", self)
        self.add_form = AddAccountFormWidget(self)
        self.add_form.saved.connect(self._on_form_saved)
        self.add_form.cancelled.connect(lambda: self.right_drawer.close_panel())
        self.right_drawer.set_content_widget(self.add_form)
        self.right_drawer.setVisible(False)
        body_layout.addWidget(self.right_drawer)

        main_v_layout.addLayout(body_layout)
        self.refresh()

    def _toggle_add_drawer(self):
        is_vis = self.right_drawer.isVisible()
        if is_vis:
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

    def refresh(self):
        summary = queries.get_portfolio_summary()
        self.nw_label.setText(f"<b>NET WORTH:</b> <span style='color:#10B981; font-size:16px;'>{format_inr(summary['net_worth'])}</span>")
        self.cash_label.setText(f"Liquid Cash: <b>{format_inr(summary['total_cash'])}</b>")
        self.asset_label.setText(f"Assets: <b>{format_inr(summary['total_assets_current'])}</b>")

        show_archived = self.show_archived_cb.isChecked()
        accounts = queries.list_accounts(include_archived=show_archived)

        while self.grid_layout.count():
            item = self.grid_layout.takeAt(0)
            if item and item.widget():
                item.widget().deleteLater()

        if not accounts:
            self.empty_label.setVisible(True)
            self.scroll.setVisible(False)
            return

        self.empty_label.setVisible(False)
        self.scroll.setVisible(True)

        cols = 3
        for idx, acc in enumerate(accounts):
            calc_balance = queries.get_account_balance(acc.id)
            card = AccountBucketCard(acc, calc_balance, on_archive_toggle=self._on_archive_toggle, parent=self)
            row = idx // cols
            col = idx % cols
            self.grid_layout.addWidget(card, row, col)

    def _on_archive_toggle(self, account_id: int, is_archived: bool):
        if is_archived:
            queries.unarchive_account(account_id)
        else:
            queries.archive_account(account_id)
        self.refresh()
        if self.on_change:
            self.on_change()

    def _open_balance_check(self):
        dialog = BalanceCheckDialog(self)
        dialog.exec()
        self.refresh()
