import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtWidgets import QApplication, QDialogButtonBox, QLabel

from ui.dialog_components import FormComponent


class FormComponentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_custom_and_standard_buttons_emit_submit_and_cancel(self):
        custom = FormComponent(button_style="custom")
        standard = FormComponent(button_style="standard")
        submitted = []
        cancelled = []
        custom.submit_requested.connect(lambda: submitted.append("custom"))
        custom.cancelled.connect(lambda: cancelled.append("custom"))
        standard.submit_requested.connect(lambda: submitted.append("standard"))
        standard.cancelled.connect(lambda: cancelled.append("standard"))

        custom.save_btn.click()
        custom.cancel_btn.click()
        standard.button_box.button(QDialogButtonBox.StandardButton.Save).click()
        standard.button_box.button(QDialogButtonBox.StandardButton.Cancel).click()

        self.assertEqual(submitted, ["custom", "standard"])
        self.assertEqual(cancelled, ["custom", "standard"])

    def test_extra_content_is_inserted_before_action_buttons(self):
        form = FormComponent()
        extra_content = QLabel("Additional form content")

        form.add_content_widget(extra_content)

        self.assertIs(form.content_layout.itemAt(1).widget(), extra_content)
        self.assertIs(form.content_layout.itemAt(2).widget(), form.button_box)


if __name__ == "__main__":
    unittest.main()
