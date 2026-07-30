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
APP_VERSION = "1.0.1"

# Remote update manifest URL (can point to GitHub Raw or Kuber Website downloads)
UPDATE_MANIFEST_URL = "https://raw.githubusercontent.com/Aarya-Shinde/Kuber/main/Kuber%20Website/downloads/latest.json"
FALLBACK_GITHUB_API_URL = "https://api.github.com/repos/Aarya-Shinde/Kuber/releases/latest"

from utils.paths import UPDATE_STATE_PATH as UPDATE_STATE_FILE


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
        try:
            # Attempt fetching latest.json from primary URL with 5s timeout
            req = urllib.request.Request(UPDATE_MANIFEST_URL, headers={'User-Agent': 'Kuber-App'})
            with urllib.request.urlopen(req, timeout=5) as resp:
                data = json.loads(resp.read().decode('utf-8'))
                
            remote_ver = data.get("version", "1.0.0")
            if is_update_available(APP_VERSION, remote_ver) and check_update_loop_guard(remote_ver):
                self.update_available.emit(data)
                return
        except Exception as primary_err:
            # Fallback to GitHub Releases API if primary manifest url fails
            try:
                req = urllib.request.Request(FALLBACK_GITHUB_API_URL, headers={'User-Agent': 'Kuber-App'})
                with urllib.request.urlopen(req, timeout=5) as resp:
                    gh_data = json.loads(resp.read().decode('utf-8'))
                    remote_ver = gh_data.get("tag_name", "").lstrip('v')
                    
                    if is_update_available(APP_VERSION, remote_ver) and check_update_loop_guard(remote_ver):
                        # Construct standardized update info dict from GitHub Release
                        assets = gh_data.get("assets", [])
                        download_url = assets[0]["browser_download_url"] if assets else ""
                        self.update_available.emit({
                            "version": remote_ver,
                            "release_date": gh_data.get("published_at", "")[:10],
                            "changelog": gh_data.get("body", "New version available."),
                            "download_url": download_url,
                            "sha256": ""  # Optional hash verification
                        })
                        return
            except Exception as gh_err:
                self.check_failed.emit(f"Could not check for updates: {primary_err}")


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
            QMessageBox.warning(self.parent_widget, "Update Error", "No valid download URL found in update manifest.")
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
        progress.setWindowModality(QProgressDialog.WindowModality.WindowModal)
        progress.setMinimumDuration(0)
        progress.setValue(0)

        temp_dir = tempfile.mkdtemp(prefix="kuber_update_")
        filename = download_url.split("/")[-1] or "Kuber_Update.zip"
        local_path = os.path.join(temp_dir, filename)

        try:
            req = urllib.request.Request(download_url, headers={'User-Agent': 'Kuber-App'})
            with urllib.request.urlopen(req, timeout=15) as resp, open(local_path, "wb") as out_file:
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
                        progress.close()
                        shutil.rmtree(temp_dir, ignore_errors=True)
                        return

            progress.setValue(100)
            progress.close()

            # Verify SHA-256 Checksum if provided
            if expected_sha256:
                hash_sha256 = hashlib.sha256()
                with open(local_path, "rb") as f:
                    for chunk in iter(lambda: f.read(4096), b""):
                        hash_sha256.update(chunk)
                calc_hash = hash_sha256.hexdigest().lower()
                if calc_hash != expected_sha256:
                    QMessageBox.critical(
                        self.parent_widget,
                        "Integrity Error",
                        "The downloaded update file failed SHA-256 verification.\nUpdate aborted for your security."
                    )
                    shutil.rmtree(temp_dir, ignore_errors=True)
                    return

            # Execute Clean Replacement Script
            self._execute_update_script_and_reboot(local_path, temp_dir)

        except Exception as e:
            progress.close()
            QMessageBox.critical(self.parent_widget, "Update Failed", f"An error occurred while downloading the update:\n{e}")
            shutil.rmtree(temp_dir, ignore_errors=True)

    def _execute_update_script_and_reboot(self, package_path: str, temp_dir: str):
        """
        Generates a temporary Windows PowerShell script that:
        1. Waits for Kuber to cleanly exit.
        2. Preserves user databases (kuber.db, security_config.json, backups/).
        3. Extracts/Installs new app files, replacing old code cleanly.
        4. Relaunches Kuber.
        """
        app_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        script_path = os.path.join(temp_dir, "run_update.ps1")

        if package_path.endswith(".exe") or package_path.endswith(".msi"):
            # Setup Installer execution
            ps_content = f"""
Write-Host "Waiting for Kuber to close before installing update..."
Start-Sleep -Seconds 2
Start-Process -FilePath "{package_path}" -Wait
"""
        else:
            # Portable ZIP extraction with Data Preservation
            ps_content = f"""
Write-Host "Waiting for Kuber to close..."
Start-Sleep -Seconds 3
Write-Host "Updating Kuber files in {app_dir}..."

# Ensure we never overwrite user databases or credentials during zip extraction
$excludeList = @("kuber.db", "kuber.db-journal", "security_config.json", "update_state.json", "backups")

# Extract archive to a staging folder inside temp
$stagingDir = Join-Path "{temp_dir}" "staging"
Expand-Archive -Path "{package_path}" -DestinationPath $stagingDir -Force

# Detect if the zip contains a single wrapper directory (e.g. GitHub source zip)
$sourceDir = $stagingDir
$rootItems = Get-ChildItem -Path $stagingDir
if ($rootItems.Count -eq 1 -and $rootItems[0].PSIsContainer) {{
    $sourceDir = $rootItems[0].FullName
}}

# Clean old source folders to prevent ghost files
$foldersToClean = @("ui", "db", "utils", "assets")
foreach ($folder in $foldersToClean) {{
    $targetFolder = Join-Path "{app_dir}" $folder
    if (Test-Path $targetFolder) {{
        Remove-Item -Path $targetFolder -Recurse -Force
    }}
}}

# Copy updated files over, preserving user data
Get-ChildItem -Path $sourceDir -Recurse | ForEach-Object {{
    $relPath = $_.FullName.Substring($sourceDir.Length + 1)
    $targetPath = Join-Path "{app_dir}" $relPath
    
    # Check if item is in exclude list
    $shouldExclude = $false
    foreach ($ex in $excludeList) {{
        if ($relPath -like "*$ex*") {{ $shouldExclude = $true; break }}
    }}
    
    if (-not $shouldExclude) {{
        if ($_.PSIsContainer) {{
            if (-not (Test-Path $targetPath)) {{ New-Item -ItemType Directory -Path $targetPath -Force | Out-Null }}
        }} else {{
            Copy-Item -Path $_.FullName -Destination $targetPath -Force
        }}
    }}
}}

Write-Host "Update complete! Relaunching Kuber..."
$pythonExe = Join-Path "{app_dir}" "venv\\Scripts\\python.exe"
$mainPy = Join-Path "{app_dir}" "main.py"

if (Test-Path $pythonExe) {{
    Start-Process -FilePath $pythonExe -ArgumentList $mainPy -WorkingDirectory "{app_dir}"
}} elseif (Test-Path (Join-Path "{app_dir}" "Kuber.exe")) {{
    Start-Process -FilePath (Join-Path "{app_dir}" "Kuber.exe") -WorkingDirectory "{app_dir}"
}} else {{
    Start-Process -FilePath "python" -ArgumentList $mainPy -WorkingDirectory "{app_dir}"
}}
"""

        with open(script_path, "w", encoding="utf-8") as f:
            f.write(ps_content)

        # Launch PowerShell script in a new detached window and quit app
        cmd = ["powershell", "-ExecutionPolicy", "Bypass", "-File", script_path]
        subprocess.Popen(cmd, creationflags=subprocess.CREATE_NEW_CONSOLE)
        QApplication.quit()
