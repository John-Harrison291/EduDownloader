import json
import tempfile
import unittest
from unittest.mock import patch

import installed_maintenance as maintenance
from pathlib import Path

from installed_maintenance import cleanup_user_installation
from libreoffice_image import file_hash, record_office_ownership


class InstalledMaintenanceTests(unittest.TestCase):
    def test_maintenance_requires_exact_marker_and_revision(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            app = root / "Programa" / ("f" * 24)
            app.mkdir(parents=True)
            marker = app / maintenance.COMMUNITY_INSTALL_MARKER
            source = Path(__file__).resolve().parents[1] / "installer" / marker.name
            with (
                patch.object(maintenance, "get_app_dir", return_value=app) as current,
                patch.object(
                    maintenance, "get_community_install_root", return_value=root
                ),
                patch.object(maintenance, "cleanup_user_installation") as cleanup,
            ):
                for data in (b"", b"x" * 51, source.read_bytes() + b"!"):
                    marker.write_bytes(data)
                    self.assertEqual(maintenance.uninstall_current_user(True), 2)
                    self.assertEqual(maintenance.update_installed_components(), 2)
                cleanup.assert_not_called()
                marker.write_bytes(source.read_bytes())
                if maintenance.os.name == "nt":
                    self.assertEqual(maintenance._maintenance_installation(), root)
                with patch.object(maintenance, "is_redirected", return_value=True):
                    self.assertIsNone(maintenance._maintenance_installation())
                renamed = app.rename(app.with_name("z" * 24))
                current.return_value = renamed
                self.assertIsNone(maintenance._maintenance_installation())

    @unittest.skipUnless(
        maintenance.os.name == "nt", "Manutenção do instalador Windows"
    )
    def test_partial_update_stays_visible_after_other_successes(self):
        from yt_dlp_update import UpdateCheckStatus, UpdateStatus

        with (
            patch.object(
                maintenance, "_maintenance_installation", return_value=Path.cwd()
            ),
            patch("ctypes.windll.shell32.IsUserAnAdmin", return_value=False),
            patch("component_manager.ComponentManager"),
            patch("component_updates.ComponentUpdateService") as packages,
            patch("downloader.DownloadService") as gate,
            patch("yt_dlp_update.YtDlpUpdateService") as downloader,
        ):
            check = downloader.return_value.check.return_value
            check.status = UpdateCheckStatus.UP_TO_DATE
            result = packages.return_value.update
            result.side_effect = [
                OSError(),
                (UpdateStatus.UPDATED, None),
                (UpdateStatus.UPDATED, None),
            ]
            self.assertEqual(maintenance.update_installed_components(), 8)
            result.side_effect = None
            result.return_value = (UpdateStatus.UPDATED, None)
            self.assertEqual(maintenance.update_installed_components(), 3)
            check.status = UpdateCheckStatus.CHECK_FAILED
            self.assertEqual(maintenance.update_installed_components(), 8)
            result.return_value = (UpdateStatus.FAILED, None)
            check.status = UpdateCheckStatus.NOT_APPROVED
            self.assertEqual(maintenance.update_installed_components(), 8)
            self.assertEqual(gate.return_value.close.call_count, 4)

    def test_authenticated_profile_pointer_is_removed_with_owned_image(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            installation = root / "App"
            documents = root / "Documents"
            image = documents / "Componentes/L-repair-112233aa"
            image.mkdir(parents=True)
            (image / "program.bin").write_bytes(b"gerenciado")
            record_office_ownership(image, installation)
            pointer = image.parent / "active.json"
            pointer.write_text(
                json.dumps(
                    {
                        "schema": 2,
                        "identity": "1" * 24,
                        "version": "26.8.3.1",
                        "relative_path": image.name,
                    }
                ),
                encoding="utf-8",
            )
            cleanup_user_installation(
                installation, root / "Runtime", documents, remove_preferences=False
            )
            self.assertFalse(image.exists())
            self.assertFalse(pointer.exists())

    def test_only_owned_components_are_removed_and_preferences_are_optional(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            install, runtime, documents = (
                root / "App",
                root / "Runtime",
                root / "Documents",
            )
            office = documents / "Componentes" / "L"
            office.mkdir(parents=True)
            engine = office / "soffice.com"
            engine.write_bytes(b"installed")
            record_office_ownership(office, install)
            personal = office / "arquivo.pdf"
            personal.write_bytes(b"personal")
            other = documents / "Componentes" / "L-repair-112233aa"
            other.mkdir()
            (other / "independente.exe").write_bytes(b"independent")
            record_office_ownership(other, root / "OtherApp")

            yt = runtime / "Componentes" / "yt-dlp" / "2026.11.23"
            yt.mkdir(parents=True)
            binary = yt / "yt-dlp.exe"
            binary.write_bytes(b"test")
            metadata = {
                "component": "yt-dlp",
                "version": yt.name,
                "relative_path": yt.name + "/yt-dlp.exe",
                "sha256": file_hash(binary),
            }
            (yt / "metadata.json").write_text(json.dumps(metadata), encoding="utf-8")
            pointer = yt.parent / "active.json"
            pointer.write_text(json.dumps(metadata), encoding="utf-8")
            logs = runtime / "Logs"
            logs.mkdir()
            for suffix in ("", ".1", ".2", ".outro"):
                (logs / ("edudownloader.log" + suffix)).write_bytes(b"local")
            prefs = runtime / "settings.json"
            prefs.write_bytes(b'{"tema":"dark"}')
            appearance = runtime / "JanelaQt.ini"
            appearance.write_bytes(b"[General]\nscale=150%\n")
            private_pdf = runtime / "Downloads" / "resultado.pdf"
            private_pdf.parent.mkdir()
            private_pdf.write_bytes(b"result")

            cleanup_user_installation(
                install, runtime, documents, remove_preferences=False
            )
            self.assertFalse(engine.exists())
            self.assertFalse(binary.exists())
            self.assertFalse(pointer.exists())
            self.assertTrue(prefs.is_file())
            self.assertEqual(len(list(logs.iterdir())), 4)
            self.assertTrue(appearance.is_file())
            self.assertEqual(personal.read_bytes(), b"personal")
            self.assertEqual((other / "independente.exe").read_bytes(), b"independent")
            cleanup_user_installation(
                install, runtime, documents, remove_preferences=True
            )
            self.assertFalse(prefs.exists())
            self.assertEqual(list(logs.iterdir()), [logs / "edudownloader.log.outro"])
            self.assertFalse(appearance.exists())
            self.assertEqual(private_pdf.read_bytes(), b"result")
