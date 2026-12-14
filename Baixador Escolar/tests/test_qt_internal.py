"""Preferências e manutenção com um perfil sintético e aquisição substituída no limite do serviço."""

from importlib.util import find_spec
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
from types import SimpleNamespace
import unittest
from unittest.mock import patch

HAS_QT = find_spec("PySide6") is not None
if HAS_QT:
    from PySide6.QtCore import QEventLoop, QTimer
    from PySide6.QtWidgets import QWidget
    from component_manager import ComponentId
    from libreoffice_managed import AcquisitionResult, AcquisitionStatus
    from settings import save_settings
    from ui_qt.appearance import Appearance, create_application
    from ui_qt.functional.internal import InternalWorkspace
    from ui_qt.functional.internal_services import (
        Maintenance,
        license_text,
        office_root,
    )
    from ui_qt.pages import SettingsPage


@unittest.skipUnless(HAS_QT, "Requer PySide6")
class InternalPagesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_application([])
        cls.app.setQuitOnLastWindowClosed(False)

    def setUp(self):
        self.profile = Path(self.enterContext(TemporaryDirectory()))
        self.owner = QWidget()
        self.appearance = Appearance(self.app, self.owner)
        self.workspace = None
        self.routes = []
        self.addCleanup(self.dispose)

    def dispose(self):
        if self.workspace:
            self.workspace.wait_closed()
            for page in self.workspace.pages.values():
                page.close()
                page.deleteLater()
            self.workspace = None

    def make(self):
        self.controls = SettingsPage()
        self.workspace = InternalWorkspace(
            self.appearance,
            self.profile,
            self.controls,
            self.routes.append,
            lambda: None,
        )
        self.until(lambda: not self.workspace._reads)
        return self.workspace

    def until(self, condition):
        if not condition():
            loop = QEventLoop()
            poll = QTimer(loop, interval=8)
            poll.timeout.connect(lambda: loop.quit() if condition() else None)
            poll.start()
            QTimer.singleShot(7000, loop, loop.quit)
            loop.exec()
            poll.stop()
            poll.timeout.disconnect()
        self.assertTrue(condition())

    def test_historic_profile_extended_scale_motion_restore_and_navigation(self):
        save_settings(
            {
                "tema": "escuro",
                "text_scale": 120,
                "favorite_folders": [str(self.profile)],
                "ultimo_tipo": "Áudio MP3",
            },
            self.profile / "settings.json",
        )
        ws = self.make()
        self.assertEqual(
            (ws.prefs.theme.currentText(), ws.prefs.scale.currentText()),
            ("Escuro", "120%"),
        )
        self.assertEqual(ws.prefs.scale.count(), 6)
        ws.prefs.reduced.setChecked(True)
        ws.prefs.scale.setCurrentText("150%")
        ws.prefs.theme.setCurrentText("Sistema")
        self.dispose()
        ws = self.make()
        self.assertEqual(
            (ws.prefs.theme.currentText(), ws.prefs.scale.currentText()),
            ("Sistema", "150%"),
        )
        self.assertFalse(self.controls.animations.isChecked())
        ws.prefs.restore.click()
        self.assertEqual(self.controls.text_scale.currentText(), "100%")
        for route, btn in ws.prefs.links.items():
            btn.click()
            self.assertEqual(self.routes[-1], route)
        self.dispose()
        stored = json.loads((self.profile / "settings.json").read_text("utf-8"))
        self.assertEqual(stored["favorite_folders"], [str(self.profile)])
        self.assertEqual(stored["ultimo_tipo"], "Áudio MP3")

    def test_unreadable_preferences_preserved(self):
        file = self.profile / "settings.json"
        file.write_bytes(b"<invalido>")
        ws = self.make()
        ws.prefs.theme.setCurrentText("Escuro")
        self.until(lambda: not ws._save_future)
        self.assertIn("salvar", ws.prefs.feedback.text())
        self.assertEqual(file.read_bytes(), b"<invalido>")

    def test_local_verification_and_diagnostics_use_sanitized_results(self):
        ws = self.make()
        with patch(
            "yt_dlp_update.OfficialTransport.read_bytes",
            side_effect=AssertionError("rede"),
        ):
            ws.components.show()
            self.until(lambda: not ws.busy)
            self.assertEqual(ws.components.rows[ComponentId.YT_DLP].text(), "Ausente")
            ws.diagnostics.run.click()
            self.until(lambda: not ws.busy)
        self.assertIn("Última verificação", ws.diagnostics.time.text())
        content = " ".join(label.text() for row in ws.diagnostics.rows for label in row)
        self.assertNotIn(str(self.profile), content)
        self.assertNotIn("https", content)
        self.assertIn("Não configurado", content)
        self.assertIn("Acessível", content)

    def test_about_opens_offline_text_on_request(self):
        ws = self.make()
        for title in ("EduDownloader", "Avisos de terceiros", "Nunito Sans"):
            ws.about.licenses.setCurrentText(title)
            ws.about.read.click()
            self.until(lambda: not ws._reads)
            self.assertEqual(
                ws.about.viewer.toPlainText().strip(), license_text(title).strip()
            )

    def test_install_waits_for_destination_validation(self):
        ws = self.make()
        folder = self.profile / "Destino"
        entered, release = Event(), Event()

        def validate(path):
            entered.set()
            release.wait()
            return path

        with (
            patch.object(
                ws, "_directory", side_effect=lambda p, t, chosen: chosen(folder)
            ),
            patch.object(
                ws.services.installer, "destination_parent", side_effect=validate
            ),
            patch("ui_qt.functional.internal.confirm", return_value=False) as confirm,
        ):
            try:
                ws._choose_install_folder()
                self.until(entered.is_set)
                self.assertTrue(ws.busy)
                self.assertFalse(ws.components.install.isEnabled())
                ws._install()
                confirm.assert_not_called()
            finally:
                release.set()
            self.until(lambda: not ws.busy)
        self.assertEqual(ws._install_folder, folder)
        self.assertTrue(ws.components.install.isEnabled())

    def test_guided_installer_waits_for_open_or_cancel_and_uses_profile(self):
        ws = self.make()
        entered = Event()
        targets = []

        def fake_install(*, cancel, phase, progress, await_launch, **options):
            phase("download")
            progress(2, 4)
            entered.set()
            targets.append(await_launch(self.profile / "Componentes" / "L"))
            return AcquisitionResult(AcquisitionStatus.CANCELLED, None, "cancelled")

        with (
            patch.object(ws.services.installer, "install", side_effect=fake_install),
            patch("ui_qt.functional.internal.confirm", return_value=True),
        ):
            ws.components.install.click()
            self.until(lambda: entered.is_set() and not ws.components.launch.isHidden())
            self.assertEqual(targets, [])
            ws.components.cancel.click()
            self.until(lambda: not ws.busy)
            self.assertEqual(targets, [None])
            self.assertIn("cancelada", ws.components.feedback.text())
            ws.components.install.click()
            self.until(lambda: not ws.components.launch.isHidden())
            ws.components.launch.click()
            ws.components.launch.click()
            self.until(lambda: not ws.busy)
            self.assertEqual(targets[-1], self.profile / "Componentes" / "L")
        # Apenas as instâncias selecionadas para a candidata usam essa raiz.
        self.assertEqual(ws.services.installer._data_root, self.profile)
        self.assertEqual(ws.services.managed.office_data_root, self.profile)
        self.assertTrue(ws.services.installer._user_data)

    def test_shutdown_while_waiting_for_explicit_launch(self):
        ws = self.make()
        released = Event()

        def acquire(**args):
            self.assertIsNone(args["await_launch"](self.profile))
            released.set()
            return AcquisitionResult(AcquisitionStatus.CANCELLED, None, "cancelled")

        with (
            patch.object(ws.services.installer, "install", side_effect=acquire),
            patch("ui_qt.functional.internal.confirm", return_value=True),
        ):
            ws.components.install.click()
            self.until(lambda: not ws.components.launch.isHidden())
            ws.wait_closed()
            self.assertTrue(released.is_set())
            self.assertTrue(ws.stopped)

    def test_maintenance_gate_and_missing_office(self):
        services = Maintenance(self.profile)
        with self.assertRaises(RuntimeError):
            services.yt_service(None)
        self.assertIn("compatível", services.select_office(self.profile))
        self.assertFalse(services.installer.has_pending_installer)

    def test_managed_office_consults_only_profile_authority_and_never_falls_back(self):
        from documents_component import DocumentsComponentStatus
        from tests.test_documents_component import SyntheticUserRuntime

        runtime = SyntheticUserRuntime(self.profile)
        check = Maintenance(self.profile).documents.fast_check
        with (
            patch("documents_component._windows_file_version", return_value="99.0.0"),
            patch(
                "libreoffice_managed.documents_data_root",
                side_effect=AssertionError("estado externo"),
            ),
            patch(
                "component_updates.signed_office_root", return_value=None
            ) as authority,
        ):
            self.assertEqual(
                check(runtime.root).status, DocumentsComponentStatus.VERSION_MISMATCH
            )
            authority.assert_called_once_with(self.profile, catalogue_root=self.profile)
        save_settings(
            {
                "documents_component_origin": "MANAGED",
                "documents_component_path": str(self.profile / "manual"),
            },
            self.profile / "settings.json",
        )
        self.assertIsNone(office_root(self.profile))
        managed = self.profile / "Componentes"
        managed.mkdir()
        (managed / "active.json").write_text(
            json.dumps(
                {
                    "schema": 2,
                    "version": "1.0",
                    "relative_path": "L",
                    "identity": "fixture",
                }
            ),
            encoding="ascii",
        )
        with (
            patch("component_updates._managed_allowed", return_value=True),
            patch(
                "component_updates.get_app_dir",
                side_effect=AssertionError("perfil diferente"),
            ),
            patch(
                "component_updates.effective_catalogue",
                return_value=SimpleNamespace(approvals=()),
            ) as lookup,
        ):
            self.assertIsNone(office_root(self.profile))
            lookup.assert_called_once_with(self.profile, for_execution=True)
