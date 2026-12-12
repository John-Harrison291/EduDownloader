"""Contratos de isolamento entre a demonstração e a composição oficial."""

import ast
from importlib.util import resolve_name
from importlib.util import find_spec
import subprocess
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
    @unittest.skipUnless(find_spec("PySide6"), "Requer o ambiente separado de Qt")
    def test_functional_window_import_does_not_load_tk(self):
        subprocess.run(
            [
                sys.executable,
                "-B",
                "-c",
                "import sys, ui_qt.main_window; "
                "assert not {'tkinter','_tkinter','customtkinter','app','ui_pages'} & sys.modules.keys()",
            ],
            cwd=ROOT,
            check=True,
            timeout=20,
        )

    def test_service_imports_are_limited_to_explicit_adapters(self):
        adapters = {
            "session": {
                "constants",
                "download_queue",
                "downloader",
                "mp3_quality",
                "paths",
                "utils",
            },
            "profile": {"constants", "paths", "settings"},
            "library_services": {
                "paths",
                "local_files",
                "settings",
                "utils",
                "file_preview",
                "documents_component",
            },
            "internal_services": {
                "component_manager",
                "component_release_policy",
                "component_updates",
                "constants",
                "documents_component",
                "libreoffice_managed",
                "libreoffice_image",
                "paths",
                "yt_dlp_update",
            },
            "tools_config": {"mp3_quality", "settings"},
            "tools_page": {"pdf_page_selection", "utils"},
            "tools": {"pdf_tools", "documents_component"},
            "tools_publication": {"file_publication", "pdf_results"},
            "tools_service": {
                "file_publication",
                "paths",
                "utils",
                "documents_tools",
                "file_preview",
                "image_preparation",
                "local_files",
                "media_time",
                "media_tools",
                "mp3_quality",
                "pdf_ocr_runtime",
                "pdf_previews",
                "pdf_results",
                "pdf_to_docx",
                "pdf_tools",
                "poster_tools",
                "print_layout",
                "PIL",
            },
        }
        allowed = (sys.stdlib_module_names | QT_MODULES) - {"tkinter", "_tkinter"}
        for path in sorted((ROOT / "ui_qt").rglob("*.py")):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            with self.subTest(module=path.name):
                extra = set()
                if path.parent == ROOT / "ui_qt/functional":
                    extra = adapters.get(path.stem, set())
                roots = set(absolute_import_roots(tree))
                self.assertLessEqual(roots, allowed | extra)
                self.assertFalse(roots & {"tkinter", "customtkinter", "_tkinter"})

    def test_demo_and_gallery_cannot_reach_functional_composition(self):
        modules = {
            ".".join(path.relative_to(ROOT).with_suffix("").parts).removesuffix(
                ".__init__"
            ): path
            for path in (ROOT / "ui_qt").rglob("*.py")
        }
        pending = ["ui_qt", "ui_qt.demo", "ui_qt.gallery"]
        seen = set()
        while pending:
            name = pending.pop()
            if name in seen:
                continue
            seen.add(name)
            self.assertFalse(
                name.startswith("ui_qt.functional")
                or name in {"ui_qt.main", "ui_qt.main_window"},
                name,
            )
            path = modules[name]
            package = name if path.stem == "__init__" else name.rpartition(".")[0]
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if isinstance(node, ast.Import):
                    names = [alias.name for alias in node.names]
                elif isinstance(node, ast.ImportFrom):
                    base = resolve_name("." * node.level + (node.module or ""), package)
                    names = [base, *(f"{base}.{alias.name}" for alias in node.names)]
                else:
                    continue
                pending.extend(dep for dep in names if dep in modules)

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
                for forbidden in (
                    "from ui_qt.demo",
                    "from ui_qt.shell",
                    "from ui_qt.gallery",
                    "import customtkinter",
                    "customtkinter==",
                    "pyi_rth_edudownloader_tk",
                ):
                    self.assertNotIn(forbidden, content)

    def test_frozen_demo_exits_before_importing_qt(self):
        with (
            patch.object(sys, "frozen", True, create=True),
            patch.dict(sys.modules, {"PySide6": None}),
        ):
            with self.assertRaisesRegex(SystemExit, "apenas pelo código-fonte"):
                demo.main()
