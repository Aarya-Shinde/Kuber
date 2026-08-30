import os
import sys
import json
import time
import shutil
import hashlib
import tempfile
import subprocess
import urllib.request
from PyQt6.QtCore import QThread, pyqtSignal, QObject
from PyQt6.QtWidgets import QMessageBox, QProgressDialog, QApplication

# Current Application Version
APP_VERSION = "1.0.6"

# GitHub Releases API (Primary method - no manifest file needed)
FALLBACK_GITHUB_API_URL = "https://api.github.com/repos/Aarya-Shinde/Kuber/releases/latest"

try:
    from utils.paths import UPDATE_STATE_PATH as UPDATE_STATE_FILE
except ImportError:
    UPDATE_STATE_FILE = os.path.join(os.path.expanduser("~"), ".kuber", "update_state.json")
    os.makedirs(os.path.dirname(UPDATE_STATE_FILE), exist_ok=True)


def parse_version(v_str: str) -> tuple:
    """Safely parse semantic version strings like 'v1.1.0' or '1.0.10' into comparable integer tuples."""
    try:
        clean_v = v_str.lower().lstrip('v').strip()
        parts = [int(p) for p in clean_v.split('.') if p.isdigit()]
        while len(parts) < 3:
            parts.append(0)
        return tuple(parts[:3])
    except Exception:
        return (0, 0, 0)


def is_update_available(current_ver: str, remote_ver: str) -> bool:
    """Compare semantic version tuples."""
    return parse_version(remote_ver) > parse_version(current_ver)


def check_update_loop_guard(remote_ver: str) -> bool:
    """
    Prevent infinite update loops!
    If we previously attempted to install remote_ver, but the app rebooted and is STILL running
    an older version (e.g. version string was not bumped in code or install failed), do NOT prompt again.
    """
    if not os.path.exists(UPDATE_STATE_FILE):
        return True

    try:
        with open(UPDATE_STATE_FILE, "r", encoding="utf-8") as f:
            state = json.load(f)
            attempted_ver = state.get("attempted_version")
            status = state.get("status")
            
            # If we already tried upgrading to this exact version and finished the attempt, block re-prompt
            if attempted_ver == remote_ver and status == "attempted":
                print(f"[Update Guard] Prevented update loop: Already attempted update to {remote_ver}, but APP_VERSION is still {APP_VERSION}.")
                return False
    except Exception as e:
        print(f"[Update Guard] Error reading update state: {e}")

    return True


def record_update_attempt(remote_ver: str):
    """Record that we are attempting an upgrade to remote_ver to prevent future infinite loops."""
    try:
        state = {
            "attempted_version": remote_ver,
            "previous_version": APP_VERSION,
            "timestamp": time.time(),
            "status": "attempted"
        }
        with open(UPDATE_STATE_FILE, "w", encoding="utf-8") as f:
            json.dump(state, f, indent=4)
    except Exception as e:
        print(f"[Update Guard] Failed to record update attempt: {e}")


def clear_update_state_on_success():
    """If current APP_VERSION matches or exceeds attempted version, clear update state."""
    if os.path.exists(UPDATE_STATE_FILE):
        try:
            with open(UPDATE_STATE_FILE, "r", encoding="utf-8") as f:
                state = json.load(f)
                if parse_version(APP_VERSION) >= parse_version(state.get("attempted_version", "0.0.0")):
                    os.remove(UPDATE_STATE_FILE)
        except Exception:
            pass


class UpdateCheckerWorker(QThread):
    """Asynchronous background worker that checks for Kuber updates without freezing the UI."""
    update_available = pyqtSignal(dict)
    check_failed = pyqtSignal(str)

    def run(self):
        clear_update_state_on_success()
        print(f"[Update Checker] Starting update check. Current version: {APP_VERSION}")
        
        try:
            print(f"[Update Checker] Fetching latest release from GitHub API...")
            req = urllib.request.Request(FALLBACK_GITHUB_API_URL, headers={'User-Agent': 'Kuber-App'})
            with urllib.request.urlopen(req, timeout=5) as resp:
                gh_data = json.loads(resp.read().decode('utf-8'))
                remote_ver = gh_data.get("tag_name", "").lstrip('v')
                
                print(f"[Update Checker] GitHub API returned version: {remote_ver}")
                
                if is_update_available(APP_VERSION, remote_ver) and check_update_loop_guard(remote_ver):
                    # Construct update info dict from GitHub Release
                    assets = gh_data.get("assets", [])
                    
                    # Find .exe or .msi installer
                    download_url = ""
                    for asset in assets:
                        if asset["name"].endswith((".exe", ".msi")):
                            download_url = asset["browser_download_url"]
                            print(f"[Update Checker] Found installer: {asset['name']}")
                            break
                    
                    if not download_url and assets:
                        download_url = assets[0]["browser_download_url"]
                    
                    update_info = {
                        "version": remote_ver,
                        "release_date": gh_data.get("published_at", "")[:10],
                        "changelog": gh_data.get("body", "New version available."),
                        "download_url": download_url,
                        "sha256": ""
                    }
                    print(f"[Update Checker] Update available: {remote_ver}")
                    self.update_available.emit(update_info)
                else:
                    print(f"[Update Checker] No update needed or loop guard blocked")
                return
                    
        except Exception as err:
            error_msg = f"Could not check for updates: {err}"
            print(f"[Update Checker] Error: {error_msg}")
            self.check_failed.emit(error_msg)


class UpdateInstaller(QObject):
    """Downloads update package, validates integrity, preserves user data, and executes clean update."""
    def __init__(self, parent_widget=None):
        super().__init__(parent_widget)
        self.parent_widget = parent_widget

    def start_update_flow(self, update_info: dict):
        remote_ver = update_info.get("version", "Unknown")
        download_url = update_info.get("download_url")
        expected_sha256 = update_info.get("sha256", "").lower().strip()
        changelog = update_info.get("changelog", "No release notes provided.")

        if not download_url:
            QMessageBox.warning(self.parent_widget, "Update Error", "No valid download URL found in release.")
            return

        reply = QMessageBox.question(
            self.parent_widget,
            f"Update Available: v{remote_ver}",
            f"A new version of Kuber (v{remote_ver}) is ready to install!\n\n"
            f"Current Version: v{APP_VERSION}\n"
            f"Release Notes:\n{changelog[:300]}...\n\n"
            f"Your financial database (kuber.db), security PIN, and backups will be automatically preserved.\n\n"
            f"Would you like to download and install this update now?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.Yes
        )

        if reply != QMessageBox.StandardButton.Yes:
            return

        # Record attempt before starting to guard against loops
        record_update_attempt(remote_ver)

        # Download Progress Dialog
        progress = QProgressDialog("Downloading Kuber update...", "Cancel", 0, 100, self.parent_widget)
        progress.setWindowTitle("Updating Kuber")
        progress.setWindowModality(progress.WindowModality.WindowModal)
        progress.setMinimumDuration(0)
        progress.setValue(0)

        temp_dir = tempfile.mkdtemp(prefix="kuber_update_")
        filename = download_url.split("/")[-1] or "Kuber_Update.exe"
        local_path = os.path.join(temp_dir, filename)

        print(f"[Update Installer] Downloading from: {download_url}")
        print(f"[Update Installer] Saving to: {local_path}")

        try:
            req = urllib.request.Request(download_url, headers={'User-Agent': 'Kuber-App'})
            with urllib.request.urlopen(req, timeout=30) as resp, open(local_path, "wb") as out_file:
                total_size = int(resp.headers.get("Content-Length", 0))
                downloaded = 0
                block_size = 8192

                while True:
                    buffer = resp.read(block_size)
                    if not buffer:
                        break
                    out_file.write(buffer)
                    downloaded += len(buffer)
                    if total_size > 0:
                        pct = int((downloaded / total_size) * 100)
                        progress.setValue(pct)
                    if progress.wasCanceled():
                        print(f"[Update Installer] Download cancelled by user")
                        progress.close()
                        shutil.rmtree(temp_dir, ignore_errors=True)
                        return

            progress.setValue(100)
            progress.close()
            print(f"[Update Installer] Download complete: {downloaded} bytes")

            # Verify SHA-256 Checksum if provided
            if expected_sha256:
                print(f"[Update Installer] Verifying SHA-256 checksum...")
                hash_sha256 = hashlib.sha256()
                with open(local_path, "rb") as f:
                    for chunk in iter(lambda: f.read(4096), b""):
                        hash_sha256.update(chunk)
                calc_hash = hash_sha256.hexdigest().lower()
                if calc_hash != expected_sha256:
                    print(f"[Update Installer] Checksum mismatch! Expected {expected_sha256}, got {calc_hash}")
                    QMessageBox.critical(
                        self.parent_widget,
                        "Integrity Error",
                        "The downloaded update file failed SHA-256 verification.\nUpdate aborted for your security."
                    )
                    shutil.rmtree(temp_dir, ignore_errors=True)
                    return
                print(f"[Update Installer] SHA-256 verified successfully")

            # Execute Clean Replacement Script
            self._execute_update_script_and_reboot(local_path, temp_dir)

        except Exception as e:
            progress.close()
            error_msg = f"An error occurred while downloading the update:\n{str(e)}"
            print(f"[Update Installer] Error: {error_msg}")
            QMessageBox.critical(self.parent_widget, "Update Failed", error_msg)
            shutil.rmtree(temp_dir, ignore_errors=True)

    def _execute_update_script_and_reboot(self, package_path: str, temp_dir: str):
        """
        Generates a temporary Windows PowerShell script that:
        1. Waits for Kuber to cleanly exit.
        2. Preserves user databases (kuber.db, security_config.json, backups/).
        3. Executes installer (.exe or .msi) OR extracts ZIP files.
        4. Relaunches Kuber.
        """
        app_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        script_path = os.path.join(temp_dir, "run_update.ps1")

        print(f"[Update Installer] App directory: {app_dir}")
        print(f"[Update Installer] Creating update script at: {script_path}")

        if package_path.endswith(".exe") or package_path.endswith(".msi"):
            # Setup Installer execution (.exe or .msi)
            ps_content = f"""
Write-Host "Waiting for Kuber to close before installing update..."
Start-Sleep -Seconds 2
Write-Host "Executing installer: {package_path}"
Start-Process -FilePath "{package_path}" -Wait
Write-Host "Update complete!"
"""
        else:
            # Portable ZIP extraction with Data Preservation
            ps_content = f"""
Write-Host "======================================"
Write-Host "  Kuber Update Script"
Write-Host "======================================"
Write-Host "Waiting for Kuber to close..."
Start-Sleep -Seconds 3

$appDir = "{app_dir}"
$stagingDir = Join-Path "{temp_dir}" "staging"

Write-Host "App directory: $appDir"
Write-Host "Extracting update package..."

# Extract archive to staging folder
Expand-Archive -Path "{package_path}" -DestinationPath $stagingDir -Force

# Detect if the zip contains a single wrapper directory (e.g. GitHub source zip)
$rootItems = @(Get-ChildItem -Path $stagingDir)
$sourceDir = $stagingDir

if ($rootItems.Count -eq 1 -and $rootItems[0].PSIsContainer) {{
    $sourceDir = $rootItems[0].FullName
    Write-Host "Detected wrapper directory, using: $sourceDir"
}}

Write-Host "Source directory: $sourceDir"

# Define critical files to preserve
$preserveFiles = @(
    "kuber.db",
    "kuber.db-journal",
    "security_config.json",
    "update_state.json"
)

$preserveFolders = @(
    "backups"
)

Write-Host "Cleaning old code directories..."

# Clean old source code folders to prevent ghost files
$foldersToClean = @("ui", "db", "utils", "assets", "installer")
foreach ($folder in $foldersToClean) {{
    $targetFolder = Join-Path $appDir $folder
    if (Test-Path $targetFolder) {{
        Write-Host "  Removing $folder..."
        Remove-Item -Path $targetFolder -Recurse -Force
    }}
}}

Write-Host "Copying updated files..."

# Copy all new files, preserving critical user data
Get-ChildItem -Path $sourceDir | ForEach-Object {{
    $name = $_.Name
    $sourcePath = $_.FullName
    $targetPath = Join-Path $appDir $name
    
    # Check if this is a preserved folder
    $isPreserved = $false
    foreach ($preserveFolder in $preserveFolders) {{
        if ($name -eq $preserveFolder) {{
            $isPreserved = $true
            break
        }}
    }}
    
    # Check if this is a preserved file
    if (-not $isPreserved) {{
        foreach ($preserveFile in $preserveFiles) {{
            if ($name -eq $preserveFile) {{
                $isPreserved = $true
                break
            }}
        }}
    }}
    
    if (-not $isPreserved) {{
        if ($_.PSIsContainer) {{
            Write-Host "  Copying folder: $name"
            Copy-Item -Path $sourcePath -Destination $targetPath -Recurse -Force
        }} else {{
            Write-Host "  Copying file: $name"
            Copy-Item -Path $sourcePath -Destination $targetPath -Force
        }}
    }} else {{
        Write-Host "  Preserving: $name"
    }}
}}

Write-Host "======================================"
Write-Host "  Update Complete!"
Write-Host "======================================"
Write-Host "Relaunching Kuber..."

# Try to relaunch using available methods
$pythonExe = Join-Path $appDir "venv\\\\Scripts\\\\python.exe"
$mainPy = Join-Path $appDir "main.py"
$kuberExe = Join-Path $appDir "Kuber.exe"

if (Test-Path $pythonExe) {{
    Write-Host "Using venv Python..."
    Start-Process -FilePath $pythonExe -ArgumentList "`"$mainPy`"" -WorkingDirectory $appDir
}} elseif (Test-Path $kuberExe) {{
    Write-Host "Using compiled executable..."
    Start-Process -FilePath $kuberExe -WorkingDirectory $appDir
}} else {{
    Write-Host "Using system Python..."
    Start-Process -FilePath "python" -ArgumentList "`"$mainPy`"" -WorkingDirectory $appDir
}}

Start-Sleep -Seconds 1
Write-Host "Script complete. Closing this window..."
"""

        with open(script_path, "w", encoding="utf-8") as f:
            f.write(ps_content)

        print(f"[Update Installer] Script created, launching PowerShell...")
        print(f"[Update Installer] Application will exit and update will proceed")

        # Launch PowerShell script in a new detached window and quit app
        cmd = ["powershell", "-ExecutionPolicy", "Bypass", "-NoProfile", "-File", script_path]
        try:
            subprocess.Popen(cmd, creationflags=subprocess.CREATE_NEW_CONSOLE)
            print(f"[Update Installer] PowerShell launched, exiting app...")
            QApplication.quit()
        except Exception as e:
            print(f"[Update Installer] Failed to launch PowerShell: {e}")
            QMessageBox.critical(
                self.parent_widget,
                "Update Error",
                f"Failed to launch update script:\n{e}"
            )