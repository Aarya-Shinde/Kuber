"""
Kuber main window with Left Sidebar navigation & Top Header.
Top Header Bar: [Kuber Logo] .................................... [Quick Add (Ctrl+N)]
Left Sidebar:   [Dashboard | Ledger | Calendar | Accounts | Categories | Assets] (Horizontal text)
"""
from PyQt6.QtWidgets import (
    QMainWindow, QStackedWidget, QListWidget, QListWidgetItem, QWidget,
    QVBoxLayout, QLabel, QPushButton, QHBoxLayout, QFrame, QSizePolicy
)
from PyQt6.QtGui import QKeySequence, QShortcut, QPixmap
from PyQt6.QtCore import Qt, QSize

from ui.accounts_tab import AccountsTab
from ui.categories_tab import CategoriesTab
from ui.assets_tab import AssetsTab
from ui.calendar_tab import CalendarTab
from ui.ledger_table import LedgerTableView
from ui.entry_dialog import TransactionEntryDialog
from ui.dashboard_tab import DashboardTab
from ui.security_tab import SecurityTab
from ui.lock_screen import LockScreenDialog
import utils.security as security
from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import QApplication
from db import queries
from utils import icons
from utils.updater import UpdateCheckerWorker, UpdateInstaller



class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Kuber")
        self.setWindowIcon(icons.get_app_icon())
        
        # Responsive sizing for laptops and desktops
        screen = QApplication.primaryScreen().availableGeometry()
        w = min(1240, int(screen.width() * 0.90))
        h = min(780, int(screen.height() * 0.88))
        self.resize(w, h)
        self.move(int((screen.width() - w) / 2), int((screen.height() - h) / 2))

        central_widget = QWidget()
        main_v_layout = QVBoxLayout(central_widget)
        main_v_layout.setContentsMargins(0, 0, 0, 0)
        main_v_layout.setSpacing(0)

        # 1. Top Header Bar (Kuber Logo on Left, Quick Add on Right)
        top_header = QFrame()
        top_header.setObjectName("BannerPanel")
        header_layout = QHBoxLayout(top_header)
        header_layout.setContentsMargins(20, 12, 20, 12)

        title_lbl = QLabel("KUBER")
        title_lbl.setStyleSheet("font-family: 'Segoe UI', system-ui, -apple-system, sans-serif; font-size: 24px; font-weight: bold; letter-spacing: 3px; color: #10B981; border: none; background: transparent;")
        header_layout.addWidget(title_lbl)
        header_layout.addStretch()

        self.is_privacy_mode = security.is_privacy_mode_active()
        
        self.update_btn = QPushButton(" Update Available")
        self.update_btn.setObjectName("GoldButton")
        self.update_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.update_btn.setVisible(False)
        self.update_btn.clicked.connect(self._on_update_clicked)
        header_layout.addWidget(self.update_btn)

        self.privacy_btn = QPushButton()
        self.privacy_btn.setFixedSize(36, 36)
        self.privacy_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.privacy_btn.setIconSize(QSize(20, 20))
        self.privacy_btn.setToolTip("Privacy Mode — masks all balances. Click to toggle.")
        self._update_privacy_btn_style()
        self.privacy_btn.clicked.connect(self._toggle_privacy_mode)
        header_layout.addWidget(self.privacy_btn)

        self.global_quick_add_btn = QPushButton("Quick Add")
        self.global_quick_add_btn.setObjectName("PrimaryButton")
        self.global_quick_add_btn.setIcon(icons.get_plus_icon("#FFFFFF"))
        self.global_quick_add_btn.clicked.connect(self._open_quick_add)
        header_layout.addWidget(self.global_quick_add_btn)

        main_v_layout.addWidget(top_header)

        # 2. Main Content View: Left Sidebar + Right Stacked View
        content_h_layout = QHBoxLayout()
        content_h_layout.setContentsMargins(0, 0, 0, 0)
        content_h_layout.setSpacing(0)

        # ── Sidebar Container (list + bottom brand icon) ──────────────
        sidebar_container = QWidget()
        sidebar_container.setFixedWidth(200)
        sidebar_container.setObjectName("SidebarContainer")
        sidebar_container.setStyleSheet("""
            QWidget#SidebarContainer {
                background-color: #0E1310;
                border-right: 1px solid #1A241E;
            }
        """)
        sidebar_vbox = QVBoxLayout(sidebar_container)
        sidebar_vbox.setContentsMargins(0, 0, 0, 0)
        sidebar_vbox.setSpacing(0)

        # Left Sidebar (QListWidget with normal horizontal text)
        self.sidebar_list = QListWidget()
        self.sidebar_list.setIconSize(QSize(20, 20))
        self.sidebar_list.setObjectName("SidebarList")
        self.sidebar_list.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.sidebar_list.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.sidebar_list.setStyleSheet("""
            QListWidget#SidebarList {
                background-color: transparent;
                border: none;
                border-radius: 0px;
                padding: 12px 8px;
                outline: none;
            }
            QListWidget#SidebarList::item {
                padding: 12px 16px;
                margin-bottom: 6px;
                border-radius: 8px;
                color: #8892B0;
                font-weight: 500;
                font-size: 14px;
                border: none;
                outline: none;
            }
            QListWidget#SidebarList::item:hover {
                background-color: #16201A;
                color: #FFFFFF;
            }
            QListWidget#SidebarList::item:selected, QListWidget#SidebarList::item:focus {
                background-color: #1A2620;
                color: #10B981;
                font-weight: bold;
                border: none;
                outline: none;
            }
        """)
        sidebar_vbox.addWidget(self.sidebar_list)

        # Bottom brand icon
        sidebar_footer = QWidget()
        sidebar_footer.setObjectName("SidebarFooter")
        sidebar_footer.setStyleSheet("""
            QWidget#SidebarFooter {
                background-color: transparent;
                border-top: 1px solid #1A241E;
            }
        """)
        footer_layout = QVBoxLayout(sidebar_footer)
        footer_layout.setContentsMargins(0, 12, 0, 12)
        footer_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        app_icon_lbl = QLabel()
        app_icon = icons.get_app_icon()
        if not app_icon.isNull():
            app_icon_lbl.setPixmap(app_icon.pixmap(QSize(44, 44)))
        else:
            # Fallback: draw the emerald "K" monogram
            pix = QPixmap(44, 44)
            pix.fill(Qt.GlobalColor.transparent)
            app_icon_lbl.setPixmap(pix)
            app_icon_lbl.setText("K")
            app_icon_lbl.setStyleSheet("font-size: 24px; font-weight: bold; color: #10B981;")
        app_icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        footer_layout.addWidget(app_icon_lbl)

        sidebar_vbox.addWidget(sidebar_footer)

        # Stacked Views Container
        self.stacked_widget = QStackedWidget()

        # 1. Dashboard
        self.dashboard_tab = DashboardTab(
            on_filter_category=self._filter_ledger_by_category,
            on_filter_month=self._filter_ledger_by_month,
        )
        self.stacked_widget.addWidget(self.dashboard_tab)
        self._add_sidebar_item("Dashboard", icons.get_dashboard_icon())

        # 2. Ledger
        self._ledger_tab_index = 1
        self.ledger_view_container = self._build_ledger_tab()
        self.stacked_widget.addWidget(self.ledger_view_container)
        self._add_sidebar_item("Ledger", icons.get_ledger_icon())

        # 3. Calendar
        self.calendar_tab = CalendarTab()
        self.stacked_widget.addWidget(self.calendar_tab)
        self._add_sidebar_item("Calendar", icons.get_calendar_icon())

        # 4. Accounts
        self.accounts_tab = AccountsTab(on_change=self._on_accounts_changed)
        self.stacked_widget.addWidget(self.accounts_tab)
        self._add_sidebar_item("Accounts", icons.get_accounts_icon())

        # 5. Categories
        self.categories_tab = CategoriesTab(on_change=self._on_categories_changed)
        self.stacked_widget.addWidget(self.categories_tab)
        self._add_sidebar_item("Categories", icons.get_categories_icon())

        # 6. Assets
        self.assets_tab = AssetsTab()
        self.stacked_widget.addWidget(self.assets_tab)
        self._add_sidebar_item("Assets", icons.get_assets_icon())

        # 7. Security & Privacy
        self.security_tab = SecurityTab()
        self.security_tab.security_updated.connect(self._on_security_updated)
        self.security_tab.privacy_mode_toggled.connect(self.set_privacy_mode)
        self.stacked_widget.addWidget(self.security_tab)
        self._add_sidebar_item("Security", icons.get_security_icon())

        self.sidebar_list.currentRowChanged.connect(self._on_sidebar_changed)
        self.sidebar_list.setCurrentRow(0)

        content_h_layout.addWidget(sidebar_container)
        content_h_layout.addWidget(self.stacked_widget, stretch=1)

        main_v_layout.addLayout(content_h_layout)
        self.setCentralWidget(central_widget)

        # Global Hotkey Ctrl+N for instant entry
        self.shortcut_add = QShortcut(QKeySequence("Ctrl+N"), self)
        self.shortcut_add.activated.connect(self._open_quick_add)

        self.is_locked = False
        self.inactivity_timer = QTimer(self)
        self.inactivity_timer.timeout.connect(self._on_inactivity_timeout)
        self._reset_inactivity_timer()
        QApplication.instance().installEventFilter(self)

        # Check for Startup Lock Screen & Run Integrity Check
        QTimer.singleShot(100, self._startup_security_check)

    def _add_sidebar_item(self, label: str, icon):
        item = QListWidgetItem(icon, f"  {label}")
        self.sidebar_list.addItem(item)

    def _build_ledger_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(16)

        header = QHBoxLayout()
        title_lbl = QLabel("Ledger")
        title_lbl.setObjectName("PageTitle")
        header.addWidget(title_lbl)
        header.addStretch()
        self.filter_label = QLabel("")
        self.filter_label.setStyleSheet("color: #10B981;")
        header.addWidget(self.filter_label)
        self.clear_filter_btn = QPushButton("Clear filter")
        self.clear_filter_btn.setObjectName("QuietButton")
        self.clear_filter_btn.setVisible(False)
        self.clear_filter_btn.clicked.connect(self._clear_ledger_filter)
        header.addWidget(self.clear_filter_btn)
        layout.addLayout(header)

        self.ledger_view = LedgerTableView()
        layout.addWidget(self.ledger_view)

        return tab

    def _open_quick_add(self):
        if not queries.list_accounts():
            self.sidebar_list.setCurrentRow(3)  # Switch to Accounts tab index
            return
        dialog = TransactionEntryDialog(self)
        if dialog.exec():
            self.refresh_all_tabs()

    def refresh_all_tabs(self):
        if hasattr(self, 'ledger_view'):
            self.ledger_view.refresh()
        if hasattr(self, 'accounts_tab'):
            self.accounts_tab.refresh()
        if hasattr(self, 'calendar_tab'):
            self.calendar_tab.refresh()
        if hasattr(self, 'dashboard_tab'):
            self.dashboard_tab.refresh()
        if hasattr(self, 'assets_tab'):
            self.assets_tab.refresh()
        if hasattr(self, 'categories_tab'):
            self.categories_tab.refresh()
        if hasattr(self, 'security_tab'):
            self.security_tab.refresh()

    def _on_accounts_changed(self):
        pass

    def _on_categories_changed(self):
        pass

    def _on_sidebar_changed(self, index: int):
        self.stacked_widget.setCurrentIndex(index)
        widget = self.stacked_widget.currentWidget()
        if hasattr(widget, 'refresh'):
            widget.refresh()
        elif widget is getattr(self, 'ledger_view_container', None) and hasattr(self, 'ledger_view'):
            self.ledger_view.refresh()

    def _filter_ledger_by_category(self, category: str):
        self.ledger_view.set_filter(category=category)
        self.filter_label.setText(f"Category: {category}")
        self.clear_filter_btn.setVisible(True)
        self.sidebar_list.setCurrentRow(self._ledger_tab_index)

    def _filter_ledger_by_month(self, month: str):
        self.ledger_view.set_filter(month=month)
        self.filter_label.setText(f"Month: {month}")
        self.clear_filter_btn.setVisible(True)
        self.sidebar_list.setCurrentRow(self._ledger_tab_index)

    def _clear_ledger_filter(self):
        self.ledger_view.clear_filter()
        self.filter_label.setText("")
        self.clear_filter_btn.setVisible(False)

    def _startup_security_check(self):
        security.run_integrity_check()
        if security.is_pin_configured():
            self.lock_app()
        if self.is_privacy_mode:
            self.refresh_all_tabs()
        
        # Start background check for application updates
        self.update_worker = UpdateCheckerWorker()
        self.update_worker.update_available.connect(self._on_update_available)
        self.update_worker.start()

    def lock_app(self):
        if self.is_locked:
            return
        self.is_locked = True
        self.hide()
        dlg = LockScreenDialog(self, is_setup_mode=False)
        if dlg.exec():
            self.is_locked = False
            self.show()
            self._reset_inactivity_timer()
        else:
            self.close()

    def _reset_inactivity_timer(self):
        cfg = security.get_security_config()
        mins = cfg.get("auto_lock_minutes", 10)
        if mins > 0 and security.is_pin_configured():
            self.inactivity_timer.start(mins * 60 * 1000)
        else:
            self.inactivity_timer.stop()

    def _on_inactivity_timeout(self):
        if security.is_pin_configured() and not self.is_locked:
            self.lock_app()

    def eventFilter(self, obj, event):
        if event.type() in (event.Type.KeyPress, event.Type.MouseButtonPress, event.Type.MouseMove):
            if hasattr(self, 'inactivity_timer') and self.inactivity_timer.isActive():
                self._reset_inactivity_timer()
        return super().eventFilter(obj, event)

    def _update_privacy_btn_style(self):
        if self.is_privacy_mode:
            self.privacy_btn.setIcon(icons.get_privacy_icon("#000000"))
            self.privacy_btn.setStyleSheet(
                "background-color: #F59E0B; border: none; border-radius: 6px;"
            )
            self.privacy_btn.setToolTip("Privacy Mode ON — balances are masked. Click to disable.")
        else:
            self.privacy_btn.setIcon(icons.get_privacy_icon("#8892B0"))
            self.privacy_btn.setStyleSheet(
                "background-color: #141A17; color: #8892B0; "
                "border: 1px solid #23342B; border-radius: 6px;"
            )
            self.privacy_btn.setToolTip("Privacy Mode OFF — click to mask all balances.")

    def _toggle_privacy_mode(self):
        self.set_privacy_mode(not self.is_privacy_mode)

    def set_privacy_mode(self, enabled: bool):
        self.is_privacy_mode = enabled
        security.set_session_privacy_mode(enabled)
        self._update_privacy_btn_style()
        self.refresh_all_tabs()

    def _on_security_updated(self):
        self._reset_inactivity_timer()

    def closeEvent(self, event):
        if security.get_security_config().get("encrypt_backups", True):
            security.create_backup(encrypt=True)
        event.accept()

    def _on_update_available(self, update_info: dict):
        self._pending_update_info = update_info
        ver = update_info.get("version", "")
        self.update_btn.setText(f"Update to v{ver}")
        self.update_btn.setToolTip(update_info.get("changelog", "Click to install update"))
        self.update_btn.setVisible(True)

    def _on_update_clicked(self):
        if hasattr(self, '_pending_update_info') and self._pending_update_info:
            installer = UpdateInstaller(self)
            installer.start_update_flow(self._pending_update_info)
