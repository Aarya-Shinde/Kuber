"""
Centralized Path & Application Data Locator for Kuber.
Ensures user databases (kuber.db), security configurations, and rolling backups
are stored in a writable user directory (%LOCALAPPDATA%/Kuber on Windows, ~/.kuber on Unix/Mac),
preventing SQLite 'unable to open database file' permission errors when installed in Program Files.
"""
import os
import sys


def get_app_dir() -> str:
    """
    Returns the writable application data directory for Kuber.
    If running compiled as an installed Windows app (in Program Files / frozen),
    or if the current executable directory is not writable, stores user data in %LOCALAPPDATA%/Kuber.
    Otherwise (during dev), uses the local project directory.
    """
    root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    
    # Check if running as frozen executable or inside Program Files
    is_frozen = getattr(sys, 'frozen', False)
    in_prog_files = "program files" in root_dir.lower() or "program files (x86)" in root_dir.lower()
    
    # Check if root_dir is writable by creating a small temporary test file
    is_writable = False
    try:
        test_file = os.path.join(root_dir, ".write_test")
        with open(test_file, "w") as f:
            f.write("ok")
        if os.path.exists(test_file):
            os.remove(test_file)
        is_writable = True
    except Exception:
        is_writable = False
        
    if is_frozen or in_prog_files or not is_writable:
        if sys.platform.startswith("win"):
            base = os.environ.get("LOCALAPPDATA", os.path.expanduser("~\\AppData\\Local"))
            app_dir = os.path.join(base, "Kuber")
        else:
            app_dir = os.path.expanduser("~/.kuber")
        os.makedirs(app_dir, exist_ok=True)
        return app_dir
    else:
        return root_dir


APP_DIR = get_app_dir()
DB_PATH = os.path.join(APP_DIR, "kuber.db")
CONFIG_PATH = os.path.join(APP_DIR, "security_config.json")
BACKUPS_DIR = os.path.join(APP_DIR, "backups")
UPDATE_STATE_PATH = os.path.join(APP_DIR, "update_state.json")
