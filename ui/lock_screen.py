"""
Lock Screen & Authentication Dialog for Kuber.
Provides a luxury glassmorphic PIN keypad / password modal
that blocks access to financial data until verified.
Includes 5-attempt lockout and Recovery Key reset mechanism.
"""
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QLineEdit,
    QFrame, QGridLayout, QGraphicsDropShadowEffect, QApplication,
    QMessageBox, QInputDialog
)
from PyQt6.QtCore import Qt, pyqtSignal, QTimer
from PyQt6.QtGui import QFont, QColor
import utils.security as security
from utils import icons


class LockScreenDialog(QDialog):
    unlocked = pyqtSignal()

    def __init__(self, parent=None, is_setup_mode=False):
        super().__init__(parent)
        self.is_setup_mode = is_setup_mode
        self.setup_step = 1  # 1: Enter new PIN, 2: Confirm new PIN
        self.first_pin = ""
        
        self.setWindowTitle("Kuber")
        self.setWindowIcon(icons.get_app_icon())
        self.setModal(True)
        self.setFixedSize(420, 600)
        self.setWindowFlags(Qt.WindowType.Dialog | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

        self._init_ui()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(10, 10, 10, 10)

        # Main Card Panel
        self.card = QFrame()
        self.card.setObjectName("CardPanel")
        self.card.setStyleSheet("""
            QFrame#CardPanel {
                background-color: #0E1411;
                border: 2px solid #1A241E;
                border-radius: 20px;
            }
        """)

        # Drop Shadow
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(30)
        shadow.setColor(QColor(0, 0, 0, 180))
        shadow.setOffset(0, 10)
        self.card.setGraphicsEffect(shadow)

        card_layout = QVBoxLayout(self.card)
        card_layout.setContentsMargins(30, 30, 30, 30)
        card_layout.setSpacing(18)

        # Header Title & Subtitle
        header_layout = QVBoxLayout()
        header_layout.setSpacing(8)

        self.title_lbl = QLabel("Kuber" if not self.is_setup_mode else "Create Secure PIN")
        self.title_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.title_lbl.setStyleSheet("font-size: 22px; font-weight: 800; color: #FFFFFF; background: transparent; border: none;")
        header_layout.addWidget(self.title_lbl)

        self.subtitle_lbl = QLabel(
            "Enter your PIN to unlock your portfolio." if not self.is_setup_mode else "Enter a 4-6 digit PIN to protect your wealth."
        )
        self.subtitle_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.subtitle_lbl.setWordWrap(True)
        self.subtitle_lbl.setStyleSheet("font-size: 13px; color: #8892B0; background: transparent; border: none;")
        header_layout.addWidget(self.subtitle_lbl)

        card_layout.addLayout(header_layout)

        # PIN Input Field
        self.pin_input = QLineEdit()
        self.pin_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.pin_input.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.pin_input.setMaxLength(8)
        self.pin_input.setStyleSheet("""
            QLineEdit {
                background-color: #0A0D0B;
                color: #F59E0B;
                border: 2px solid #1C2621;
                border-radius: 12px;
                padding: 12px;
                font-size: 24px;
                font-weight: bold;
                letter-spacing: 12px;
            }
            QLineEdit:focus {
                border: 2px solid #F59E0B;
            }
        """)
        self.pin_input.returnPressed.connect(self._on_submit)
        card_layout.addWidget(self.pin_input)

        # Error / Status Message
        self.status_lbl = QLabel("")
        self.status_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status_lbl.setStyleSheet("font-size: 12px; color: #EF4444; font-weight: bold; min-height: 18px; background: transparent; border: none;")
        card_layout.addWidget(self.status_lbl)

        # Numeric Keypad (3x4 Grid)
        grid_layout = QGridLayout()
        grid_layout.setSpacing(12)

        buttons = [
            ('1', 0, 0), ('2', 0, 1), ('3', 0, 2),
            ('4', 1, 0), ('5', 1, 1), ('6', 1, 2),
            ('7', 2, 0), ('8', 2, 1), ('9', 2, 2),
            ('Clear', 3, 0), ('0', 3, 1), ('BS', 3, 2)
        ]

        for text, row, col in buttons:
            btn = QPushButton(text)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setFixedSize(75, 48)
            if text in ('Clear', 'BS'):
                btn.setStyleSheet("""
                    QPushButton {
                        background-color: #141A17;
                        color: #8892B0;
                        border: 1px solid #1C2621;
                        border-radius: 10px;
                        font-size: 14px;
                        font-weight: bold;
                    }
                    QPushButton:hover {
                        background-color: #1E2B23;
                        color: #FFFFFF;
                    }
                """)
                if text == 'Clear':
                    btn.clicked.connect(self.pin_input.clear)
                else:
                    btn.clicked.connect(self._backspace)
            else:
                btn.setStyleSheet("""
                    QPushButton {
                        background-color: #121815;
                        color: #FFFFFF;
                        border: 1px solid #1C2621;
                        border-radius: 10px;
                        font-size: 18px;
                        font-weight: 800;
                    }
                    QPushButton:hover {
                        background-color: #1A241E;
                        border-color: #F59E0B;
                        color: #F59E0B;
                    }
                    QPushButton:pressed {
                        background-color: #0A0D0B;
                    }
                """)
                btn.clicked.connect(lambda _, t=text: self._append_digit(t))
            grid_layout.addWidget(btn, row, col)

        card_layout.addLayout(grid_layout)

        # Unlock / Submit Action Button
        self.submit_btn = QPushButton("Open" if not self.is_setup_mode else "Save Security PIN")
        self.submit_btn.setObjectName("GoldButton")
        self.submit_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.submit_btn.setFixedHeight(44)
        self.submit_btn.setStyleSheet("""
            QPushButton {
                background-color: #F59E0B;
                color: #0A0D0B;
                font-size: 15px;
                font-weight: 800;
                border: none;
                border-radius: 10px;
            }
            QPushButton:hover {
                background-color: #FBBF24;
            }
            QPushButton:pressed {
                background-color: #D97706;
            }
        """)
        self.submit_btn.clicked.connect(self._on_submit)
        card_layout.addWidget(self.submit_btn)

        if not self.is_setup_mode:
            self.recovery_btn = QPushButton("Forgot PIN?")
            self.recovery_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            self.recovery_btn.setStyleSheet("""
                QPushButton {
                    background: transparent;
                    color: #8892B0;
                    border: none;
                    font-size: 13px;
                    text-decoration: underline;
                    padding-top: 6px;
                }
                QPushButton:hover {
                    color: #F59E0B;
                }
            """)
            self.recovery_btn.clicked.connect(self._on_recovery_clicked)
            card_layout.addWidget(self.recovery_btn)
            
            # Check if already locked out
            if security.get_failed_attempts() >= 5:
                self.status_lbl.setText("Maximum attempts (5/5) exceeded. Use Recovery Key.")
                self.pin_input.setEnabled(False)

        main_layout.addWidget(self.card)
        self.pin_input.setFocus()

    def _append_digit(self, digit: str):
        if not self.pin_input.isEnabled():
            return
        if len(self.pin_input.text()) < 8:
            self.pin_input.setText(self.pin_input.text() + digit)
            self.status_lbl.setText("")

    def _backspace(self):
        if not self.pin_input.isEnabled():
            return
        current = self.pin_input.text()
        if current:
            self.pin_input.setText(current[:-1])
            self.status_lbl.setText("")

    def _on_submit(self):
        if not self.pin_input.isEnabled():
            return
        pin = self.pin_input.text().strip()
        if len(pin) < 4:
            self.status_lbl.setText("PIN must be at least 4 digits.")
            return

        if self.is_setup_mode:
            if self.setup_step == 1:
                self.first_pin = pin
                self.setup_step = 2
                self.title_lbl.setText("Confirm Security PIN")
                self.subtitle_lbl.setText("Re-enter the exact PIN to confirm.")
                self.pin_input.clear()
                self.status_lbl.setText("")
            else:
                if pin == self.first_pin:
                    rec_key = security.set_pin(pin)
                    if rec_key:
                        QMessageBox.information(
                            self,
                            "Security PIN Configured",
                            f"Your Security PIN has been saved using PBKDF2 HMAC-SHA256 encryption.\n\n"
                            f"IMPORTANT RECOVERY KEY:\n{rec_key}\n\n"
                            f"Please store this Recovery Key in a safe location. If you forget your PIN or exceed 5 failed login attempts, "
                            f"you will need this exact key to reset your PIN and restore access to your financial data."
                        )
                    self.unlocked.emit()
                    self.accept()
                else:
                    self.status_lbl.setText("PINs do not match. Try again.")
                    self.setup_step = 1
                    self.first_pin = ""
                    self.title_lbl.setText("Create Secure PIN")
                    self.subtitle_lbl.setText("Enter a 4-6 digit PIN to protect your wealth.")
                    self.pin_input.clear()
        else:
            if security.get_failed_attempts() >= 5:
                self.status_lbl.setText("Maximum attempts (5/5) exceeded. Use Recovery Key.")
                self.pin_input.setEnabled(False)
                return

            if security.verify_pin(pin):
                self.status_lbl.setStyleSheet("color: #10B981; font-weight: bold; font-size: 13px;")
                self.status_lbl.setText("Unlocked Successfully.")
                QTimer.singleShot(400, lambda: (self.unlocked.emit(), self.accept()))
            else:
                fails = security.get_failed_attempts()
                self.status_lbl.setStyleSheet("color: #EF4444; font-weight: bold; font-size: 12px;")
                if fails >= 5:
                    self.status_lbl.setText("Maximum attempts (5/5) exceeded. Portfolio locked.")
                    self.pin_input.setEnabled(False)
                else:
                    self.status_lbl.setText(f"Incorrect PIN. Attempt {fails} of 5.")
                self.pin_input.clear()
                self.pin_input.setStyleSheet("""
                    QLineEdit {
                        background-color: #181212;
                        color: #EF4444;
                        border: 2px solid #EF4444;
                        border-radius: 12px;
                        padding: 12px;
                        font-size: 24px;
                        font-weight: bold;
                        letter-spacing: 12px;
                    }
                """)
                QTimer.singleShot(1500, self._reset_input_style)

    def _reset_input_style(self):
        if not self.pin_input.isEnabled():
            return
        self.pin_input.setStyleSheet("""
            QLineEdit {
                background-color: #0A0D0B;
                color: #F59E0B;
                border: 2px solid #1C2621;
                border-radius: 12px;
                padding: 12px;
                font-size: 24px;
                font-weight: bold;
                letter-spacing: 12px;
            }
            QLineEdit:focus {
                border: 2px solid #F59E0B;
            }
        """)

    def _on_recovery_clicked(self):
        key, ok = QInputDialog.getText(
            self,
            "PIN Recovery & Reset",
            "Enter your 14-character Recovery Key (e.g. KUBER-XXXX-XXXX):",
            QLineEdit.EchoMode.Normal
        )
        if ok and key:
            if security.verify_recovery_key(key):
                QMessageBox.information(
                    self,
                    "Recovery Successful",
                    "Your Recovery Key has been verified. Please create a new Security PIN now."
                )
                self.is_setup_mode = True
                self.setup_step = 1
                self.first_pin = ""
                self.title_lbl.setText("Create Secure PIN")
                self.subtitle_lbl.setText("Enter a 4-6 digit PIN to protect your wealth.")
                self.submit_btn.setText("Save Security PIN")
                self.recovery_btn.setVisible(False)
                self.pin_input.setEnabled(True)
                self.pin_input.clear()
                self.status_lbl.setText("")
                self._reset_input_style()
            else:
                QMessageBox.warning(self, "Recovery Failed", "Invalid Recovery Key. Access denied.")
