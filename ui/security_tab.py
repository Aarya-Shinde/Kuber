"""
Security & Privacy Command Center Tab for Kuber.
Designed with Executive Portfolio Summary cards and native Section Panels
consistent with the Assets, Accounts, and Categories tabs.
Allows configuring PIN lock, auto-lock timeouts, privacy masking defaults,
encrypted vault backups (.kbv), and database integrity diagnostics.
"""
import os
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFrame,
    QComboBox, QCheckBox, QMessageBox, QFileDialog, QScrollArea
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont, QColor
import utils.security as security
from utils.updater import UpdateCheckerWorker, UpdateInstaller
from ui.lock_screen import LockScreenDialog


class SecurityTab(QWidget):
    security_updated = pyqtSignal()
    privacy_mode_toggled = pyqtSignal(bool)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._init_ui()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(16, 16, 16, 16)
        main_layout.setSpacing(16)

        # Scroll area for responsive resizing
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }")

        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(16)

        # 1. Page Title Header
        header_layout = QHBoxLayout()
        title = QLabel("Security")
        title.setObjectName("PageTitle")
        header_layout.addWidget(title)
        header_layout.addStretch()
        content_layout.addLayout(header_layout)

        # 2. Executive Summary Banner (3 Stat Cards)
        stats_layout = QHBoxLayout()
        stats_layout.setSpacing(14)

        # Card 1: PIN Lock
        pin_card, self.stat_pin_val, self.stat_pin_sub = self._create_stat_card("PIN")
        stats_layout.addWidget(pin_card, stretch=1)

        # Card 2: Privacy Mode
        priv_card, self.stat_priv_val, self.stat_priv_sub = self._create_stat_card("Privacy")
        stats_layout.addWidget(priv_card, stretch=1)

        # Card 3: Vault Backups
        back_card, self.stat_back_val, self.stat_back_sub = self._create_stat_card("Backups")
        stats_layout.addWidget(back_card, stretch=1)

        content_layout.addLayout(stats_layout)

        # ---------------------------------------------------------
        # SECTION 1: Master Password & Application Lock Screen
        # ---------------------------------------------------------
        sec1 = self._create_section_card(
            "Password",
            "Protect your financial data from unauthorized desktop access. Includes 5-attempt lockout protection and Recovery Key reset."
        )
        sec1_layout = sec1.layout()

        # PIN Control Row
        pin_row = QHBoxLayout()
        pin_lbl = QLabel("Security PIN:")
        pin_lbl.setStyleSheet("font-size: 13px; color: #E5E7EB; font-weight: 600;")
        pin_row.addWidget(pin_lbl)
        pin_row.addStretch()

        self.set_pin_btn = QPushButton("Set Security PIN")
        self.set_pin_btn.setObjectName("GoldButton")
        self.set_pin_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.set_pin_btn.clicked.connect(self._on_configure_pin)
        pin_row.addWidget(self.set_pin_btn)

        self.remove_pin_btn = QPushButton("Disable PIN Lock")
        self.remove_pin_btn.setObjectName("DangerButton")
        self.remove_pin_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.remove_pin_btn.clicked.connect(self._on_disable_pin)
        pin_row.addWidget(self.remove_pin_btn)
        sec1_layout.addLayout(pin_row)

        # Auto-Lock Timeout Row
        timer_row = QHBoxLayout()
        timer_lbl = QLabel("Inactivity Auto-Lock Timeout:")
        timer_lbl.setStyleSheet("font-size: 13px; color: #E5E7EB; font-weight: 600;")
        timer_row.addWidget(timer_lbl)
        timer_row.addStretch()

        self.timeout_combo = QComboBox()
        self.timeout_combo.addItem("Never (Disabled)", 0)
        self.timeout_combo.addItem("5 Minutes", 5)
        self.timeout_combo.addItem("10 Minutes (Recommended)", 10)
        self.timeout_combo.addItem("15 Minutes", 15)
        self.timeout_combo.addItem("30 Minutes", 30)
        self.timeout_combo.setFixedWidth(220)
        self.timeout_combo.currentIndexChanged.connect(self._on_timeout_changed)
        timer_row.addWidget(self.timeout_combo)
        sec1_layout.addLayout(timer_row)

        content_layout.addWidget(sec1)

        # ---------------------------------------------------------
        # SECTION 2: Instant Privacy Mode & Document Redaction
        # ---------------------------------------------------------
        sec2 = self._create_section_card(
            "Instant Privacy Mode & Document Redaction",
            "Obfuscate exact net worth numbers and redact sensitive bank identifiers when sharing or exporting reports."
        )
        sec2_layout = sec2.layout()

        self.privacy_chk = QCheckBox("Enable Instant Privacy Mode by Default on Startup (Mask Balances as ₹ ••••••)")
        self.privacy_chk.setStyleSheet("font-size: 13px; color: #E5E7EB; font-weight: 500;")
        self.privacy_chk.toggled.connect(self._on_privacy_toggled)
        sec2_layout.addWidget(self.privacy_chk)

        self.redact_chk = QCheckBox("Redact Sensitive Data on Document/CSV Export (Strips Bank A/C Numbers, Notes & Identifiers)")
        self.redact_chk.setStyleSheet("font-size: 13px; color: #E5E7EB; font-weight: 500;")
        self.redact_chk.toggled.connect(self._on_redact_toggled)
        sec2_layout.addWidget(self.redact_chk)

        content_layout.addWidget(sec2)

        # ---------------------------------------------------------
        # SECTION 3: Vault Encryption & Automated Backups
        # ---------------------------------------------------------
        sec3 = self._create_section_card(
            "Database Encryption & Rolling Vault Backups",
            "Automated rolling backups compressed and encrypted into Kuber Backup Vaults (.kbv) using PBKDF2."
        )
        sec3_layout = sec3.layout()

        engine_info = QLabel(
            "<b>Storage Engine:</b> SQLite Local Disk + Automated PBKDF2 Encrypted Vault Export (.kbv)<br>"
            "<i>Your financial database never touches the cloud in plaintext. All rolling backups are encrypted with your security secret.</i>"
        )
        engine_info.setStyleSheet("font-size: 13px; color: #A7F3D0; line-height: 1.4;")
        sec3_layout.addWidget(engine_info)

        backup_btn_row = QHBoxLayout()
        self.backup_now_btn = QPushButton("Generate Backup Vault (.kbv) Now")
        self.backup_now_btn.setObjectName("GoldButton")
        self.backup_now_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.backup_now_btn.clicked.connect(self._on_backup_now)
        backup_btn_row.addWidget(self.backup_now_btn)

        self.restore_btn = QPushButton("Restore from Backup Vault...")
        self.restore_btn.setObjectName("PrimaryButton")
        self.restore_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.restore_btn.clicked.connect(self._on_restore_backup)
        backup_btn_row.addWidget(self.restore_btn)
        backup_btn_row.addStretch()
        sec3_layout.addLayout(backup_btn_row)

        content_layout.addWidget(sec3)

        # ---------------------------------------------------------
        # SECTION 4: Database Integrity & Diagnostics
        # ---------------------------------------------------------
        sec4 = self._create_section_card(
            "Database Integrity & Self-Healing Diagnostics",
            "Parameterized SQLite queries protect against SQL injection. Run structural diagnostics to verify disk health."
        )
        sec4_layout = sec4.layout()

        self.integrity_status_lbl = QLabel()
        self.integrity_status_lbl.setStyleSheet("font-size: 13px; color: #8892B0;")
        sec4_layout.addWidget(self.integrity_status_lbl)

        self.run_check_btn = QPushButton("Run Database Integrity & Index Check Now")
        self.run_check_btn.setObjectName("PrimaryButton")
        self.run_check_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.run_check_btn.clicked.connect(self._on_run_integrity)
        sec4_layout.addWidget(self.run_check_btn, alignment=Qt.AlignmentFlag.AlignLeft)

        self.diag_output = QFrame()
        self.diag_output.setVisible(False)
        self.diag_output.setStyleSheet("background-color: #0A0F0D; border: 1px solid #10B981; border-radius: 8px; padding: 12px;")
        diag_layout = QVBoxLayout(self.diag_output)
        self.diag_text = QLabel()
        self.diag_text.setStyleSheet("font-size: 13px; color: #34D399; font-family: Consolas, monospace;")
        diag_layout.addWidget(self.diag_text)
        sec4_layout.addWidget(self.diag_output)
        content_layout.addWidget(sec4)

                # ---------------------------------------------------------
        # SECTION 5: App Updates
        # ---------------------------------------------------------
        sec5 = self._create_section_card(
            "App Updates",
            "Check for new Kuber releases. Updates are installed automatically when you close the app."
        )
        sec5_layout = sec5.layout()

        update_info_row = QHBoxLayout()
        from utils.updater import APP_VERSION
        self.update_status_lbl = QLabel(f"Current Version: <b>v{APP_VERSION}</b>")
        self.update_status_lbl.setStyleSheet("font-size: 13px; color: #E5E7EB;")
        update_info_row.addWidget(self.update_status_lbl)
        update_info_row.addStretch()
        sec5_layout.addLayout(update_info_row)

        self.check_update_btn = QPushButton("Check for Updates")
        self.check_update_btn.setObjectName("PrimaryButton")
        self.check_update_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.check_update_btn.clicked.connect(self._on_check_updates)
        sec5_layout.addWidget(self.check_update_btn, alignment=Qt.AlignmentFlag.AlignLeft)

        self.update_output = QFrame()
        self.update_output.setVisible(False)
        self.update_output.setStyleSheet("background-color: #0A0F0D; border: 1px solid #3B82F6; border-radius: 8px; padding: 12px;")
        update_layout = QVBoxLayout(self.update_output)
        self.update_text = QLabel()
        self.update_text.setStyleSheet("font-size: 13px; color: #60A5FA; font-family: Consolas, monospace;")
        self.update_text.setWordWrap(True)
        update_layout.addWidget(self.update_text)
        sec5_layout.addWidget(self.update_output)
        content_layout.addWidget(sec5)

        # ---------------------------------------------------------
        # FOOTER: App Version
        # ---------------------------------------------------------
        from utils.updater import APP_VERSION
        version_lbl = QLabel(f"Kuber App Version: v{APP_VERSION}")
        version_lbl.setStyleSheet("font-size: 11px; color: #555; margin-top: 20px;")
        version_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        content_layout.addWidget(version_lbl)

        content_layout.addStretch()

        scroll.setWidget(content)
        main_layout.addWidget(scroll)

        self.refresh()

    def _create_stat_card(self, title_str: str) -> tuple[QFrame, QLabel, QLabel]:
        card = QFrame()
        card.setObjectName("CardPanel")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(4)

        t_lbl = QLabel(title_str)
        t_lbl.setObjectName("CardTitle")
        
        v_lbl = QLabel("")
        v_lbl.setObjectName("StatValue")
        v_lbl.setStyleSheet("font-size: 20px; font-weight: bold;")

        s_lbl = QLabel("")
        s_lbl.setObjectName("SubTitle")
        s_lbl.setStyleSheet("font-size: 11px; color: #8892B0;")

        layout.addWidget(t_lbl)
        layout.addWidget(v_lbl)
        layout.addWidget(s_lbl)
        return card, v_lbl, s_lbl

    def _create_section_card(self, title_str: str, desc_str: str) -> QFrame:
        card = QFrame()
        card.setObjectName("SectionPanel")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(14)

        t_lbl = QLabel(title_str)
        t_lbl.setObjectName("SectionTitleWhite")
        layout.addWidget(t_lbl)

        d_lbl = QLabel(desc_str)
        d_lbl.setWordWrap(True)
        d_lbl.setObjectName("SubTitle")
        layout.addWidget(d_lbl)

        return card

    def refresh(self):
        cfg = security.get_security_config()
        is_pin = security.is_pin_configured()

        if is_pin:
            self.stat_pin_val.setText("ACTIVE")
            self.stat_pin_val.setStyleSheet("color: #10B981; font-size: 20px; font-weight: bold;")
            self.stat_pin_sub.setText("Secured with PBKDF2 HMAC-SHA256")
            self.remove_pin_btn.setVisible(True)
            self.set_pin_btn.setText("Change Security PIN")
        else:
            self.stat_pin_val.setText("NOT CONFIGURED")
            self.stat_pin_val.setStyleSheet("color: #F59E0B; font-size: 20px; font-weight: bold;")
            self.stat_pin_sub.setText("Portfolio Unprotected")
            self.remove_pin_btn.setVisible(False)
            self.set_pin_btn.setText("Configure Security PIN")

        is_priv = cfg.get("privacy_mode_default", False)
        self.stat_priv_val.setText("MASKED" if is_priv else "VISIBLE")
        self.stat_priv_val.setStyleSheet("color: #F59E0B; font-size: 20px; font-weight: bold;" if is_priv else "color: #E5E7EB; font-size: 20px; font-weight: bold;")
        self.stat_priv_sub.setText("Default on startup: ON" if is_priv else "Default on startup: OFF")

        is_enc = cfg.get("encrypt_backups", True)
        self.stat_back_val.setText("ENABLED (.kbv)" if is_enc else "PLAIN (.db)")
        self.stat_back_val.setStyleSheet("color: #10B981; font-size: 20px; font-weight: bold;" if is_enc else "color: #9CA3AF; font-size: 20px; font-weight: bold;")
        self.stat_back_sub.setText("Automated on shutdown")

        timeout = cfg.get("auto_lock_minutes", 10)
        idx = self.timeout_combo.findData(timeout)
        if idx >= 0:
            self.timeout_combo.setCurrentIndex(idx)

        self.privacy_chk.blockSignals(True)
        self.privacy_chk.setChecked(is_priv)
        self.privacy_chk.blockSignals(False)

        self.redact_chk.blockSignals(True)
        self.redact_chk.setChecked(cfg.get("redact_export_default", True))
        self.redact_chk.blockSignals(False)

        last_check = cfg.get("last_integrity_check", "")
        if last_check:
            self.integrity_status_lbl.setText(f"Last Structural Check: <b>{last_check}</b> (Verified OK)")
        else:
            self.integrity_status_lbl.setText("Last Structural Check: <i>Never run on this device</i>")

    def _on_configure_pin(self):
        dlg = LockScreenDialog(self, is_setup_mode=True)
        if dlg.exec():
            self.refresh()
            self.security_updated.emit()

    def _on_disable_pin(self):
        reply = QMessageBox.question(
            self, "Disable Security Lock?",
            "Are you sure you want to disable PIN protection? Anyone opening Kuber on this computer will see your financial records.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            security.set_pin("")
            self.refresh()
            self.security_updated.emit()

    def _on_timeout_changed(self):
        mins = self.timeout_combo.currentData()
        security.update_security_config({"auto_lock_minutes": mins})
        self.security_updated.emit()

    def _on_privacy_toggled(self, checked: bool):
        security.update_security_config({"privacy_mode_default": checked})
        security.set_session_privacy_mode(checked)
        self.privacy_mode_toggled.emit(checked)
        self.refresh()

    def _on_redact_toggled(self, checked: bool):
        security.update_security_config({"redact_export_default": checked})

    def _on_backup_now(self):
        ok, msg = security.create_backup(encrypt=True)
        if ok:
            QMessageBox.information(self, "Backup Vault Created", msg)
        else:
            QMessageBox.warning(self, "Backup Failed", msg)

    def _on_restore_backup(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Select Kuber Backup Vault to Restore",
            security.BACKUPS_DIR,
            "Kuber Backups (*.kbv *.db.gz *.db);;All Files (*)"
        )
        if file_path:
            reply = QMessageBox.warning(
                self, "Confirm Vault Restore",
                f"Restoring from backup will overwrite your current financial database with the snapshot from:\n\n{file_path}\n\nAre you sure you want to proceed?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if reply == QMessageBox.StandardButton.Yes:
                ok, msg = security.restore_backup(file_path)
                if ok:
                    QMessageBox.information(self, "Restore Success", f"{msg}\n\nPlease restart Kuber or refresh tabs to see restored data.")
                    self.security_updated.emit()
                else:
                    QMessageBox.critical(self, "Restore Failed", msg)

    def _on_run_integrity(self):
        res = security.run_integrity_check()
        self.diag_output.setVisible(True)
        if res["ok"]:
            self.diag_output.setStyleSheet("background-color: #0A0F0D; border: 1px solid #10B981; border-radius: 8px; padding: 12px;")
            self.diag_text.setStyleSheet("font-size: 13px; color: #34D399; font-family: Consolas, monospace;")
            self.diag_text.setText("INTEGRITY CHECK PASSED (100% HEALTHY)\n\n" + "\n".join(res["messages"]))
        else:
            self.diag_output.setStyleSheet("background-color: #181212; border: 1px solid #EF4444; border-radius: 8px; padding: 12px;")
            self.diag_text.setStyleSheet("font-size: 13px; color: #EF4444; font-family: Consolas, monospace;")
            self.diag_text.setText("INTEGRITY CHECK WARNINGS DETECTED:\n\n" + "\n".join(res["messages"]))
        self.refresh()

    # ===== ADD THE 4 NEW METHODS BELOW THIS LINE =====
    
    def _on_check_updates(self):
        self.check_update_btn.setEnabled(False)
        self.check_update_btn.setText("Checking...")
        self.update_output.setVisible(True)
        self.update_text.setText("Checking the latest published release...")
        self.update_text.setStyleSheet("font-size: 13px; color: #60A5FA; font-family: Consolas, monospace;")
        
        self.update_worker = UpdateCheckerWorker()
        self.update_worker.update_available.connect(self._on_update_available)
        self.update_worker.no_update.connect(self._on_no_update_found)
        self.update_worker.check_failed.connect(self._on_update_check_failed)
        self.update_worker.start()

    def _on_update_available(self, update_info: dict):
        remote_ver = update_info.get("version", "Unknown")
        changelog = update_info.get("changelog", "No release notes")
        
        self.update_output.setStyleSheet("background-color: #0D2818; border: 1px solid #10B981; border-radius: 8px; padding: 12px;")
        self.update_text.setStyleSheet("font-size: 13px; color: #34D399; font-family: Consolas, monospace;")
        self.update_text.setText(f"✓ UPDATE AVAILABLE: v{remote_ver}\n\nChangelog:\n{changelog[:200]}...\n\nClick 'Install Update' button to download and install.")
        
        self.check_update_btn.setText("Install Update")
        self.check_update_btn.setObjectName("GoldButton")
        self.check_update_btn.style().polish(self.check_update_btn)
        self.check_update_btn.clicked.disconnect()
        self.check_update_btn.clicked.connect(lambda: self._install_update(update_info))
        self.check_update_btn.setEnabled(True)

    def _on_no_update_found(self, latest_version: str):
        self.update_output.setStyleSheet("background-color: #0D2818; border: 1px solid #10B981; border-radius: 8px; padding: 12px;")
        self.update_text.setStyleSheet("font-size: 13px; color: #34D399; font-family: Consolas, monospace;")
        self.update_text.setText(f"✓ You are up to date (latest release: v{latest_version}).")

        self.check_update_btn.setText("Check for Updates")
        self.check_update_btn.setObjectName("PrimaryButton")
        self.check_update_btn.style().polish(self.check_update_btn)
        self.check_update_btn.clicked.disconnect()
        self.check_update_btn.clicked.connect(self._on_check_updates)
        self.check_update_btn.setEnabled(True)

    def _on_update_check_failed(self, error_msg: str):
        self.update_output.setStyleSheet("background-color: #181212; border: 1px solid #F59E0B; border-radius: 8px; padding: 12px;")
        self.update_text.setStyleSheet("font-size: 13px; color: #FBBF24; font-family: Consolas, monospace;")
        self.update_text.setText(f"⚠ Could not check for updates:\n{error_msg}\n\nMake sure you have an internet connection.")
        
        self.check_update_btn.setText("Check for Updates")
        self.check_update_btn.setObjectName("PrimaryButton")
        self.check_update_btn.style().polish(self.check_update_btn)
        self.check_update_btn.clicked.disconnect()
        self.check_update_btn.clicked.connect(self._on_check_updates)
        self.check_update_btn.setEnabled(True)

    def _install_update(self, update_info: dict):
        installer = UpdateInstaller(parent_widget=self)
        installer.start_update_flow(update_info)