import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from html.parser import HTMLParser
from urllib.parse import unquote, urljoin, urlparse

from PyQt6.QtCore import QObject, QThread, pyqtSignal
from PyQt6.QtWidgets import QApplication, QMessageBox, QProgressDialog


try:
    from utils.build_version import APP_VERSION
except ImportError:
    APP_VERSION = "1.1.0"

GITHUB_RELEASES_URL = "https://github.com/Aarya-Shinde/Kuber/releases/latest"


def parse_version(v_str: str) -> tuple[int, int, int]:
    match = re.fullmatch(r"v?(\d+)(?:\.(\d+))?(?:\.(\d+))?", v_str.strip(), re.IGNORECASE)
    if not match:
        return (0, 0, 0)
    return tuple(int(part or 0) for part in match.groups())


def is_update_available(current_ver: str, remote_ver: str) -> bool:
    return parse_version(remote_ver) > parse_version(current_ver)


class _ReleaseAssetParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.assets = []
        self._asset = None
        self._in_link = False
        self._in_digest = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "li" and "Box-row" in attrs.get("class", ""):
            self._asset = {"name": "", "url": "", "sha256": ""}
            return
        if not self._asset:
            return

        if tag == "a" and "/releases/download/" in attrs.get("href", ""):
            self._asset["url"] = attrs["href"]
            self._in_link = True
        elif tag == "span" and "Truncate-text" in attrs.get("class", ""):
            self._in_digest = True

    def handle_data(self, data):
        if self._asset and self._in_link:
            self._asset["name"] += data.strip()
        if self._asset and self._in_digest:
            match = re.search(r"sha256:([0-9a-fA-F]{64})", data)
            if match:
                self._asset["sha256"] = match.group(1).lower()

    def handle_endtag(self, tag):
        if not self._asset:
            return
        if tag == "a":
            self._in_link = False
        elif tag == "span":
            self._in_digest = False
        elif tag == "li":
            if self._asset["url"]:
                self.assets.append(self._asset)
            self._asset = None


def _find_release_installer(
    assets: list[dict],
    preferred_extension: str = ".exe",
) -> dict | None:
    fallback_extension = ".msi" if preferred_extension == ".exe" else ".exe"
    for extension in (preferred_extension, fallback_extension):
        for asset in assets:
            name = asset["name"].lower()
            is_setup_exe = extension == ".exe" and name.startswith("kuber-setup")
            is_setup_msi = (
                extension == ".msi"
                and name.startswith("kuber-v")
                and name.endswith("-x64.msi")
            )
            if is_setup_exe or is_setup_msi:
                return asset

    for asset in assets:
        if asset["name"].lower() == "kuber-windows-portable.zip":
            return asset
    return None


def _fetch_latest_release(
    preferred_extension: str = ".exe",
) -> tuple[str, str, dict | None]:
    request = urllib.request.Request(
        GITHUB_RELEASES_URL,
        headers={"User-Agent": "Kuber-App", "Accept": "text/html"},
    )
    with urllib.request.urlopen(request, timeout=15) as response:
        release_url = response.geturl()

    parsed_url = urlparse(release_url)
    if "/releases/tag/" not in parsed_url.path:
        raise ValueError("GitHub did not redirect to a published release.")
    tag = unquote(parsed_url.path.rsplit("/", 1)[-1])
    remote_version = tag.lstrip("vV")
    if parse_version(remote_version) == (0, 0, 0):
        raise ValueError(f"Latest release has an invalid version tag: {tag}")

    assets_url = urljoin(
        release_url,
        f"/Aarya-Shinde/Kuber/releases/expanded_assets/{tag}",
    )
    assets_request = urllib.request.Request(
        assets_url,
        headers={"User-Agent": "Kuber-App", "Accept": "text/html"},
    )
    with urllib.request.urlopen(assets_request, timeout=15) as response:
        parser = _ReleaseAssetParser()
        parser.feed(response.read().decode("utf-8", errors="replace"))

    return (
        remote_version,
        release_url,
        _find_release_installer(parser.assets, preferred_extension),
    )


def _get_installed_package_extension() -> str:
    if not getattr(sys, "frozen", False):
        return ".exe"

    try:
        import winreg
    except ImportError:
        return ".exe"

    install_dir = os.path.normcase(os.path.normpath(_get_install_dir()))
    uninstall_path = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"
    registry_views = (
        getattr(winreg, "KEY_WOW64_64KEY", 0),
        getattr(winreg, "KEY_WOW64_32KEY", 0),
    )
    registry_roots = (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER)

    for root in registry_roots:
        for view in registry_views:
            try:
                root_key = winreg.OpenKey(
                    root,
                    uninstall_path,
                    0,
                    winreg.KEY_READ | view,
                )
            except OSError:
                continue

            with root_key:
                index = 0
                while True:
                    try:
                        subkey_name = winreg.EnumKey(root_key, index)
                    except OSError:
                        break
                    index += 1

                    try:
                        product_key = winreg.OpenKey(root_key, subkey_name)
                    except OSError:
                        continue

                    with product_key:
                        try:
                            display_name = winreg.QueryValueEx(
                                product_key, "DisplayName"
                            )[0]
                            is_windows_installer = winreg.QueryValueEx(
                                product_key, "WindowsInstaller"
                            )[0] == 1
                        except OSError:
                            continue

                        if display_name != "Kuber" or not is_windows_installer:
                            continue

                        try:
                            registered_dir = winreg.QueryValueEx(
                                product_key, "InstallLocation"
                            )[0]
                        except OSError:
                            registered_dir = ""

                        if registered_dir:
                            registered_dir = os.path.normcase(
                                os.path.normpath(registered_dir)
                            )
                            if registered_dir == install_dir:
                                return ".msi"
                        else:
                            program_files = (
                                os.environ.get("ProgramW6432")
                                or os.environ.get("ProgramFiles")
                                or r"C:\Program Files"
                            )
                            default_msi_dir = os.path.normcase(
                                os.path.normpath(
                                    os.path.join(program_files, "Kuber")
                                )
                            )
                            if install_dir == default_msi_dir:
                                return ".msi"

    return ".exe"


class UpdateCheckerWorker(QThread):
    """Checks the latest published release without using GitHub's rate-limited API."""
    update_available = pyqtSignal(dict)
    no_update = pyqtSignal(str)
    check_failed = pyqtSignal(str)

    def run(self):
        print(f"[Update Checker] Starting update check. Current version: {APP_VERSION}")
        try:
            preferred_extension = _get_installed_package_extension()
            print(
                f"[Update Checker] Matching installed package type: "
                f"{preferred_extension}"
            )
            print("[Update Checker] Fetching latest published GitHub release...")
            remote_ver, release_url, installer = _fetch_latest_release(
                preferred_extension
            )
            if not is_update_available(APP_VERSION, remote_ver):
                print(f"[Update Checker] Already up to date (latest: {remote_ver})")
                self.no_update.emit(remote_ver)
                return
            if not installer:
                raise ValueError(f"Release v{remote_ver} has no supported installer asset.")

            update_info = {
                "version": remote_ver,
                "release_date": "",
                "changelog": f"See the v{remote_ver} release notes on GitHub.",
                "release_url": release_url,
                "download_url": urljoin(release_url, installer["url"]),
                "sha256": installer["sha256"],
            }
            print(f"[Update Checker] Update available: {remote_ver} ({installer['name']})")
            self.update_available.emit(update_info)
        except Exception as err:
            error_msg = f"Could not check for updates: {err}"
            print(f"[Update Checker] Error: {error_msg}")
            self.check_failed.emit(error_msg)


def _powershell_quote(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def _get_install_dir() -> str:
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class UpdateInstaller(QObject):
    """Downloads, verifies, and launches the release installer after Kuber exits."""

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
            f"Release Notes:\n{changelog[:300]}\n\n"
            "Your database, security PIN, and backups are stored separately and will be preserved.\n\n"
            "Download and start the installer after Kuber closes?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.Yes,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        progress = QProgressDialog("Downloading Kuber update...", "Cancel", 0, 100, self.parent_widget)
        progress.setWindowTitle("Updating Kuber")
        progress.setWindowModality(progress.WindowModality.WindowModal)
        progress.setMinimumDuration(0)
        progress.setValue(0)

        filename = os.path.basename(unquote(urlparse(download_url).path))
        if not filename:
            filename = "Kuber-Update"
        temp_dir = tempfile.mkdtemp(prefix="kuber_update_")
        local_path = os.path.join(temp_dir, filename)
        print(f"[Update Installer] Downloading {download_url}")

        try:
            request = urllib.request.Request(download_url, headers={"User-Agent": "Kuber-App"})
            with urllib.request.urlopen(request, timeout=60) as response, open(local_path, "wb") as out_file:
                total_size = int(response.headers.get("Content-Length", 0))
                downloaded = 0
                while True:
                    chunk = response.read(64 * 1024)
                    if not chunk:
                        break
                    out_file.write(chunk)
                    downloaded += len(chunk)
                    if total_size:
                        progress.setValue(int(downloaded * 100 / total_size))
                    QApplication.processEvents()
                    if progress.wasCanceled():
                        progress.close()
                        shutil.rmtree(temp_dir, ignore_errors=True)
                        return

            progress.setValue(100)
            progress.close()
            if downloaded == 0:
                raise ValueError("GitHub returned an empty update file.")

            if expected_sha256:
                if not re.fullmatch(r"[0-9a-f]{64}", expected_sha256):
                    raise ValueError("The release published an invalid SHA-256 checksum.")
                digest = hashlib.sha256()
                with open(local_path, "rb") as update_file:
                    for chunk in iter(lambda: update_file.read(64 * 1024), b""):
                        digest.update(chunk)
                if digest.hexdigest() != expected_sha256:
                    raise ValueError("Downloaded update failed SHA-256 verification.")
                print("[Update Installer] SHA-256 verified")

            self._execute_update_script_and_reboot(local_path, temp_dir)
        except Exception as err:
            progress.close()
            print(f"[Update Installer] Download or launch failed: {err}")
            QMessageBox.critical(
                self.parent_widget,
                "Update Failed",
                f"The update could not be downloaded or started:\n{err}",
            )
            shutil.rmtree(temp_dir, ignore_errors=True)

    def _execute_update_script_and_reboot(self, package_path: str, temp_dir: str):
        extension = os.path.splitext(package_path)[1].lower()
        if extension not in {".exe", ".msi", ".zip"}:
            raise ValueError(f"Unsupported update package: {extension or 'unknown format'}")

        script_path = os.path.join(temp_dir, "run_update.ps1")
        package = _powershell_quote(package_path)
        lines = [
            "$ErrorActionPreference = 'Stop'",
            "try {",
            f"    Wait-Process -Id {os.getpid()} -ErrorAction SilentlyContinue",
        ]

        if extension == ".exe":
            lines.extend([
                f"    $appDir = {_powershell_quote(_get_install_dir())}",
                f"    $packagePath = {package}",
                "    $arguments = '/SILENT /SUPPRESSMSGBOXES /NORESTART /SP- /DIR=\"' + $appDir + '\"'",
                "    $installer = Start-Process -FilePath $packagePath -ArgumentList $arguments -Wait -PassThru",
                "    if ($installer.ExitCode -ne 0) { throw \"Installer exited with code $($installer.ExitCode).\" }",
                "    Start-Process -FilePath (Join-Path $appDir 'Kuber.exe') -WorkingDirectory $appDir",
            ])
        elif extension == ".msi":
            lines.extend([
                f"    $appDir = {_powershell_quote(_get_install_dir())}",
                f"    $packagePath = {package}",
                '    $arguments = \'/i "\' + $packagePath + \'" /qn /norestart\'',
                "    $installer = Start-Process -FilePath 'msiexec.exe' -ArgumentList $arguments -Wait -PassThru",
                "    if ($installer.ExitCode -notin @(0, 3010, 1641)) { throw \"Installer exited with code $($installer.ExitCode).\" }",
                "    if ($installer.ExitCode -ne 1641) { Start-Process -FilePath (Join-Path $appDir 'Kuber.exe') -WorkingDirectory $appDir }",
            ])
        else:
            app_dir = _powershell_quote(_get_install_dir())
            lines.extend([
                f"    $appDir = {app_dir}",
                f"    $packagePath = {package}",
                "    $stagingDir = Join-Path $env:TEMP ('kuber_update_stage_' + [guid]::NewGuid().ToString())",
                "    Expand-Archive -LiteralPath $packagePath -DestinationPath $stagingDir -Force",
                "    $sourceDir = $stagingDir",
                "    $rootItems = @(Get-ChildItem -LiteralPath $stagingDir)",
                "    if ($rootItems.Count -eq 1 -and $rootItems[0].PSIsContainer) { $sourceDir = $rootItems[0].FullName }",
                "    if (-not (Test-Path (Join-Path $sourceDir 'Kuber.exe'))) { throw 'Portable release does not contain Kuber.exe.' }",
                "    foreach ($name in @('Kuber.exe', '_internal')) {",
                "        $target = Join-Path $appDir $name",
                "        if (Test-Path $target) { Remove-Item -LiteralPath $target -Recurse -Force }",
                "    }",
                "    Get-ChildItem -LiteralPath $sourceDir | Where-Object { $_.Name -notin @('kuber.db', 'kuber.db-journal', 'security_config.json', 'backups') } | ForEach-Object {",
                "        Copy-Item -LiteralPath $_.FullName -Destination (Join-Path $appDir $_.Name) -Recurse -Force",
                "    }",
                "    Start-Process -FilePath (Join-Path $appDir 'Kuber.exe') -WorkingDirectory $appDir",
                "    Remove-Item -LiteralPath $stagingDir -Recurse -Force",
            ])

        lines.extend([
            "} catch {",
            '    Write-Host "Update failed: $_" -ForegroundColor Red',
            "    Read-Host 'Press Enter to close this window'",
            "    exit 1",
            "}",
            "Write-Host 'Update completed and Kuber has been restarted.'",
        ])
        with open(script_path, "w", encoding="utf-8") as script:
            script.write("\n".join(lines))

        command = ["powershell.exe", "-ExecutionPolicy", "Bypass", "-NoProfile", "-File", script_path]
        try:
            subprocess.Popen(
                command,
                creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0),
            )
        except OSError as err:
            raise RuntimeError(f"Could not launch the update process: {err}") from err
        print("[Update Installer] Update process launched; closing Kuber.")
        QApplication.quit()
