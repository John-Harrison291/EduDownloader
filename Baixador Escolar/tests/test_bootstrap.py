"""Contratos públicos da entrada Qt de fontes e congelada."""

import subprocess
import sys
import unittest
from unittest.mock import patch

import bootstrap
import main
from constants import APP_VERSION, PRODUCT_EDITION, ProductEdition


class CommunityStartupTests(unittest.TestCase):
    def test_source_uses_production_once_and_propagates_exit(self):
        with (
            patch("ui_qt.main.run", return_value=0) as shell,
            patch.object(sys, "argv", ["main.py"]),
        ):
            self.assertEqual(main.main(), 0)
        shell.assert_called_once_with([], production=True)

    def test_frozen_helpers_run_before_qt(self):
        code = (
            "import sys, frozen_community; "
            "sys.argv=['EduDownloader', '--verify-download-attachment']; "
            "assert frozen_community.main()==36; "
            "assert not {'tkinter', '_tkinter', 'customtkinter','PySide6', 'ui_qt'} & sys.modules.keys()"
        )
        subprocess.run([sys.executable, "-B", "-c", code], check=True, timeout=30)

    def test_start_failure_reports_public_error(self):
        with (
            patch(
                "app_factory.ApplicationFactory.run",
                side_effect=RuntimeError("detalhe interno"),
            ),
            patch.object(bootstrap, "_show_public_bootstrap_error") as report,
        ):
            self.assertEqual(bootstrap.run_application([]), 1)
            report.assert_called_once_with()

    def test_import_does_not_start_toolkits(self):
        code = (
            "import main, sys; assert callable(main.main); "
            "assert not {'tkinter', '_tkinter','customtkinter','PySide6'} & sys.modules.keys()"
        )
        subprocess.run([sys.executable, "-B", "-c", code], check=True, timeout=30)

    def test_product_identity_preserved(self):
        self.assertIs(PRODUCT_EDITION, ProductEdition.COMMUNITY)
        self.assertEqual(APP_VERSION, "3.0.0")
