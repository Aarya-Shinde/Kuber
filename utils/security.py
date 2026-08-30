"""
Security & Privacy Management Module for Kuber.
Provides Master Password/PIN authentication, PBKDF2 key derivation,
automated encrypted vault backups (.kbv), and database integrity checks.
"""
import os
import json
import shutil
import hashlib
import secrets
import zlib
from datetime import datetime
from db.init_db import engine, text
from utils.paths import CONFIG_PATH, BACKUPS_DIR, DB_PATH
from utils.updater import UpdateCheckerWorker, UpdateInstaller

try:
    from cryptography.fernet import Fernet
    from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
    from cryptography.hazmat.primitives import hashes
    import base64
    HAS_CRYPTO = True
except ImportError:
    HAS_CRYPTO = False


def _load_config() -> dict:
    if not os.path.exists(CONFIG_PATH):
        default_config = {
            "is_pin_enabled": False,
            "pin_hash": "",
            "pin_salt": "",
            "failed_attempts": 0,
            "recovery_key_hash": "",
            "recovery_key_salt": "",
            "auto_lock_minutes": 10,  # 0 means never
            "privacy_mode_default": False,
            "encrypt_backups": True,
            "redact_export_default": True,
            "last_integrity_check": ""
        }
        _save_config(default_config)
        return default_config
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def _save_config(cfg: dict):
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=4)


def get_security_config() -> dict:
    return _load_config()


def update_security_config(updates: dict):
    cfg = _load_config()
    cfg.update(updates)
    _save_config(cfg)


_SESSION_PRIVACY_MODE = None


def is_privacy_mode_active() -> bool:
    global _SESSION_PRIVACY_MODE
    if _SESSION_PRIVACY_MODE is None:
        return _load_config().get("privacy_mode_default", False)
    return _SESSION_PRIVACY_MODE


def set_session_privacy_mode(active: bool):
    global _SESSION_PRIVACY_MODE
    _SESSION_PRIVACY_MODE = active


def set_pin(pin: str) -> str:
    if not pin:
        update_security_config({
            "is_pin_enabled": False, "pin_hash": "", "pin_salt": "",
            "failed_attempts": 0, "recovery_key_hash": "", "recovery_key_salt": ""
        })
        return ""
    salt = secrets.token_hex(16)
    hash_val = hashlib.pbkdf2_hmac("sha256", pin.encode("utf-8"), bytes.fromhex(salt), 100000).hex()
    
    rec_key = f"KUBER-{secrets.token_hex(2).upper()}-{secrets.token_hex(2).upper()}"
    rec_salt = secrets.token_hex(16)
    rec_hash = hashlib.pbkdf2_hmac("sha256", rec_key.encode("utf-8"), bytes.fromhex(rec_salt), 100000).hex()
    
    update_security_config({
        "is_pin_enabled": True,
        "pin_hash": hash_val,
        "pin_salt": salt,
        "failed_attempts": 0,
        "recovery_key_hash": rec_hash,
        "recovery_key_salt": rec_salt
    })
    return rec_key


def verify_pin(pin: str) -> bool:
    cfg = _load_config()
    if not cfg.get("is_pin_enabled"):
        return True
    salt = cfg.get("pin_salt", "")
    expected_hash = cfg.get("pin_hash", "")
    if not salt or not expected_hash:
        return True
    calc_hash = hashlib.pbkdf2_hmac("sha256", pin.encode("utf-8"), bytes.fromhex(salt), 100000).hex()
    is_valid = secrets.compare_digest(calc_hash, expected_hash)
    if is_valid:
        if cfg.get("failed_attempts", 0) > 0:
            update_security_config({"failed_attempts": 0})
    else:
        fails = cfg.get("failed_attempts", 0) + 1
        update_security_config({"failed_attempts": fails})
    return is_valid


def get_failed_attempts() -> int:
    return _load_config().get("failed_attempts", 0)


def verify_recovery_key(key: str) -> bool:
    cfg = _load_config()
    rec_salt = cfg.get("recovery_key_salt", "")
    expected_hash = cfg.get("recovery_key_hash", "")
    if not rec_salt or not expected_hash:
        return False
    clean_key = key.strip().upper()
    calc_hash = hashlib.pbkdf2_hmac("sha256", clean_key.encode("utf-8"), bytes.fromhex(rec_salt), 100000).hex()
    if secrets.compare_digest(calc_hash, expected_hash):
        update_security_config({"failed_attempts": 0})
        return True
    return False


def is_pin_configured() -> bool:
    cfg = _load_config()
    return bool(cfg.get("is_pin_enabled") and cfg.get("pin_hash"))


def run_integrity_check() -> dict:
    """
    Executes SQLite PRAGMA integrity_check and foreign_key_check.
    Returns status dict with results.
    """
    result = {"ok": True, "messages": [], "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
    try:
        with engine.connect() as conn:
            # 1. Integrity check
            res = conn.execute(text("PRAGMA integrity_check;")).fetchall()
            for r in res:
                msg = str(r[0])
                if msg.lower() != "ok":
                    result["ok"] = False
                    result["messages"].append(f"Integrity error: {msg}")
            
            # 2. Foreign key check
            fk_res = conn.execute(text("PRAGMA foreign_key_check;")).fetchall()
            if fk_res:
                result["ok"] = False
                for fk in fk_res:
                    result["messages"].append(f"Foreign key violation: table {fk[0]}, row {fk[1]}")
            
            if result["ok"]:
                result["messages"].append("Database structure & foreign key indices verified OK.")

        update_security_config({"last_integrity_check": result["timestamp"]})
    except Exception as e:
        result["ok"] = False
        result["messages"].append(f"Check failed with error: {str(e)}")
    return result


def _derive_vault_key(password: str, salt: bytes) -> bytes:
    if HAS_CRYPTO:
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
        )
        return base64.urlsafe_b64encode(kdf.derive(password.encode("utf-8")))
    else:
        # Fallback SHA-256 derivation
        return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100000)


def create_backup(custom_dir: str | None = None, encrypt: bool = True, password: str | None = None) -> tuple[bool, str]:
    """
    Creates an automated rolling backup of kuber.db.
    If encrypt is True and password is provided (or PIN is configured),
    compresses and encrypts the backup into a .kbv (Kuber Backup Vault) file.
    """
    try:
        os.makedirs(BACKUPS_DIR, exist_ok=True)
        target_dir = custom_dir or BACKUPS_DIR
        timestamp = datetime.now().strftime("%Y_%m_%d_%H%M%S")

        if not os.path.exists(DB_PATH):
            return False, "Database file kuber.db not found."

        with open(DB_PATH, "rb") as f:
            raw_data = f.read()

        compressed = zlib.compress(raw_data, level=9)

        if encrypt and (password or is_pin_configured()):
            secret = password or _load_config().get("pin_hash", "default_kuber_secret")
            salt = secrets.token_bytes(16)
            
            if HAS_CRYPTO:
                key = _derive_vault_key(secret, salt)
                f_obj = Fernet(key)
                encrypted_payload = f_obj.encrypt(compressed)
                final_data = b"KBV1" + salt + encrypted_payload
            else:
                # Standard Python PBKDF2 XOR Stream Fallback
                key = _derive_vault_key(secret, salt)
                # Extend key to match data length
                keystream = (key * ((len(compressed) // len(key)) + 1))[:len(compressed)]
                xored = bytes(a ^ b for a, b in zip(compressed, keystream))
                final_data = b"KBV0" + salt + xored

            filename = f"kuber_backup_{timestamp}.kbv"
            out_path = os.path.join(target_dir, filename)
            with open(out_path, "wb") as f:
                f.write(final_data)
            return True, f"Encrypted Vault Backup saved to:\n{out_path}"
        else:
            filename = f"kuber_backup_{timestamp}.db.gz"
            out_path = os.path.join(target_dir, filename)
            with open(out_path, "wb") as f:
                f.write(compressed)
            return True, f"Standard Backup saved to:\n{out_path}"
    except Exception as e:
        return False, f"Backup failed: {str(e)}"


def restore_backup(backup_path: str, password: str | None = None) -> tuple[bool, str]:
    """
    Restores kuber.db from a .kbv encrypted vault or .db.gz backup file.
    """
    try:
        if not os.path.exists(backup_path):
            return False, "Backup file does not exist."

        with open(backup_path, "rb") as f:
            data = f.read()

        if data.startswith(b"KBV1") or data.startswith(b"KBV0"):
            secret = password or _load_config().get("pin_hash", "default_kuber_secret")
            salt = data[4:20]
            payload = data[20:]
            
            if data.startswith(b"KBV1") and HAS_CRYPTO:
                key = _derive_vault_key(secret, salt)
                f_obj = Fernet(key)
                try:
                    compressed = f_obj.decrypt(payload)
                except Exception:
                    return False, "Invalid Password or Corrupted Vault File."
            elif data.startswith(b"KBV0"):
                key = _derive_vault_key(secret, salt)
                keystream = (key * ((len(payload) // len(key)) + 1))[:len(payload)]
                compressed = bytes(a ^ b for a, b in zip(payload, keystream))
            else:
                return False, "Crypto module required to restore this vault format."
        else:
            compressed = data

        raw_data = zlib.decompress(compressed)

        # Write to temporary file first, then overwrite
        tmp_path = DB_PATH + ".tmp_restore"
        with open(tmp_path, "wb") as f:
            f.write(raw_data)
        
        if os.path.exists(DB_PATH):
            shutil.copy(DB_PATH, DB_PATH + ".bak_before_restore")
        shutil.move(tmp_path, DB_PATH)
        return True, "Database successfully restored from vault backup!"
    except Exception as e:
        return False, f"Restore failed: {str(e)}"

    def _on_check_updates(self):
        self.check_update_btn.setEnabled(False)
        self.check_update_btn.setText("Checking...")
        self.update_output.setVisible(True)
        self.update_text.setText("Checking for updates from GitHub...")
        self.update_text.setStyleSheet("font-size: 13px; color: #60A5FA; font-family: Consolas, monospace;")
        
        self.update_worker = UpdateCheckerWorker()
        self.update_worker.update_available.connect(self._on_update_available)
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