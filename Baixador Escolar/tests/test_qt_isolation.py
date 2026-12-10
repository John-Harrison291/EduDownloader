"""Contratos de isolamento entre a demonstração e a composição oficial."""

import ast
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from ui_qt import demo


ROOT = Path(__file__).resolve().parents[1]
QT_MODULES = {"PySide6", "shiboken6", "ui_qt"}


def absolute_import_roots(tree):
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            yield from (name.name.partition(".")[0] for name in node.names)
        elif isinstance(node, ast.ImportFrom) and not node.level and node.module:
            yield node.module.partition(".")[0]


class QtIsolationTests(unittest.TestCase):
    def test_demo_has_no_product_imports(self):
        allowed = (sys.stdlib_module_names | QT_MODULES) - {"tkinter", "_tkinter"}
        for path in sorted((ROOT / "ui_qt").rglob("*.py")):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            with self.subTest(module=path.name):
                self.assertLessEqual(set(absolute_import_roots(tree)), allowed)

    def test_official_entrypoints_and_staging_do_not_reference_the_demo(self):
        inputs = (
            "main.py",
            "bootstrap.py",
            "app_factory.py",
            "frozen_community.py",
            "edition_profiles.py",
            "edition_staging.py",
            "EduDownloader.spec",
            "requirements.txt",
            "requirements-build.lock",
            "requirements-build-hashes.lock",
        )
        for name in inputs:
            with self.subTest(path=name):
                content = (ROOT / name).read_text(encoding="utf-8-sig").casefold()
                for forbidden in (*QT_MODULES, "requirements-qt-demo.txt"):
                    self.assertNotIn(forbidden.casefold(), content)

    def test_frozen_demo_exits_before_importing_qt(self):
        with (
            patch.object(sys, "frozen", True, create=True),
            patch.dict(sys.modules, {"PySide6": None}),
        ):
            with self.assertRaisesRegex(SystemExit, "apenas pelo código-fonte"):
                demo.main()
