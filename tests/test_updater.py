import unittest

from utils.updater import _find_release_installer


class ReleaseInstallerSelectionTests(unittest.TestCase):
    def setUp(self):
        self.assets = [
            {"name": "Kuber-Setup-v1.1.0.exe", "url": "/setup.exe", "sha256": ""},
            {"name": "Kuber-v1.1.0-x64.msi", "url": "/setup.msi", "sha256": ""},
            {"name": "Kuber-Windows-Portable.zip", "url": "/portable.zip", "sha256": ""},
        ]

    def test_prefers_installer_matching_existing_install_type(self):
        installer = _find_release_installer(self.assets, ".msi")

        self.assertEqual(installer["name"], "Kuber-v1.1.0-x64.msi")

    def test_uses_other_setup_format_if_preferred_format_is_unavailable(self):
        assets = [self.assets[0]]

        installer = _find_release_installer(assets, ".msi")

        self.assertEqual(installer["name"], "Kuber-Setup-v1.1.0.exe")


if __name__ == "__main__":
    unittest.main()
