"""Verifica a fronteira de produção com arquivos locais inertes."""

from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import production_qt as qt
from production_contract import digest


class QtProductionTests(unittest.TestCase):
    def test_reference(self):
        runtime, retained = qt.payloads()
        self.assertEqual(len(qt.input_files()), 27)
        self.assertEqual(len([k for k in runtime if k.startswith("plugins/")]), 20)
        self.assertEqual(len(retained), 106)
        self.assertIn("Qt6Gui.dll", runtime)
        self.assertIn("plugins/generic/qtuiotouchplugin.dll", runtime)
        self.assertIn("plugins/platforms/qwindows.dll", runtime)
        self.assertIn("plugins/tls/qschannelbackend.dll", runtime)
        self.assertIn("plugins/imageformats/qwebp.dll", runtime)
        self.assertNotIn("opengl32sw.dll", runtime)
        with patch.object(qt, "LOCK_SHA256", "0" * 64), self.assertRaises(ValueError):
            qt.payloads()

    def test_payload_rejects_original_or_duplicate(self):
        with tempfile.TemporaryDirectory() as temp:
            app = Path(temp)
            root = app / "_internal/PySide6"
            runtime = {}
            for name in ("Qt6Gui.dll", "plugins/platforms/qwindows.dll"):
                path = root / name
                path.parent.mkdir(exist_ok=True, parents=True)
                path.write_bytes(name.encode())
                runtime[name] = digest(path)
            with patch.object(qt, "payloads", return_value=(runtime, {})):
                qt.verify_payload(app)
                for path in (
                    app / "Qt6Gui.dll",
                    app / "qwindows.dll",
                    root / "opengl32sw.dll",
                    root / "Qt6Test.dll",
                    root / "plugins/injected.dll",
                ):
                    with self.subTest(path=path):
                        path.write_bytes(b"unapproved")
                        with self.assertRaises(ValueError):
                            qt.verify_payload(app)
                        path.unlink()
                path = root / "Qt6Gui.dll"
                path.write_bytes(b"original")
                with self.assertRaises(ValueError):
                    qt.verify_payload(app)
                path.unlink()
                with self.assertRaises(ValueError):
                    qt.verify_payload(app)
