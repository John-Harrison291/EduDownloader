"""Contraprovas da auditoria com materiais sintéticos e diretórios descartáveis."""

from concurrent.futures import ThreadPoolExecutor
from importlib.util import find_spec
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Event
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from downloader import DownloadResult


@unittest.skipUnless(find_spec("PySide6"), "Requer o ambiente Qt")
class PublicationContracts(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))

    def test_confirmed_directory_replaced_before_run(self):
        from ui_qt.functional.tools_service import ToolError, ToolServices

        source = self.root / "original.txt"
        source.write_text("Atividade", encoding="utf-8")
        destination = self.root / "Saída"
        destination.mkdir()
        job = SimpleNamespace(
            route="documents_pdf", paths=(source,), output=destination / "aula.pdf"
        )
        tools = ToolServices.__new__(ToolServices)
        plan = tools.plan(job)
        destination.rename(self.root / "Anterior")
        destination.mkdir()
        with self.assertRaises(ToolError):
            tools.run(job, plan, Event(), None)
        self.assertEqual(list(destination.iterdir()), [])
        self.assertEqual(source.read_text("utf-8"), "Atividade")

    def test_publication_returns_proofs_and_revalidates_whole_batch(self):
        from file_publication import file_identity
        from ui_qt.functional.tools_publication import Publication, ToolError
        from ui_qt.functional.tools_service import Result, open_result

        outputs = tuple(self.root / name for name in ("p1.png", "p2.png"))
        plan = SimpleNamespace(outputs=outputs, existing=())
        with Publication(self.root) as stage:
            staged = tuple(stage.results / target.name for target in outputs)
            for i, source in enumerate(staged):
                source.write_bytes(b"x" * (i + 1))
            before = tuple(map(file_identity, staged))
            identities = stage.publish(staged, plan, Event())
        self.assertEqual(identities, before)
        result = Result(outputs, identities, "Concluído")
        self.assertEqual(result.size_bytes, 3)
        with patch("ui_qt.functional.tools_service.reveal_local_file") as reveal:
            open_result(result, True)
            reveal.assert_called_once()
            replacement = self.root / "substituto.png"
            replacement.write_bytes(b"yy")
            replacement.replace(outputs[1])
            with self.assertRaises(ToolError):
                open_result(result, True)
            with self.assertRaises(ToolError):
                open_result(result, False)
            reveal.assert_called_once()

    def test_replaced_download_is_never_opened(self):
        from download_queue import QueueState
        from ui_qt.functional.session import VIDEO, open_result

        path = self.root / "material.mp4"
        for reused in (False, True):
            path.write_bytes(b"original")
            item = SimpleNamespace(
                result=DownloadResult.confirmed(path, reused),
                state=QueueState.COMPLETED,
                request=SimpleNamespace(destination_dir=self.root, content_type=VIDEO),
            )
            opener = Mock()
            open_result(item, self.root, False, opener)
            changed = self.root / "novo.mp4"
            changed.write_bytes(b"trocado!")
            changed.replace(path)
            for folder in (False, True):
                with self.assertRaises(OSError):
                    open_result(item, self.root, folder, opener)
            opener.assert_called_once_with(path)


@unittest.skipUnless(find_spec("PySide6"), "Requer o ambiente Qt")
class ProfileContracts(unittest.TestCase):
    def test_product_profile_shares_installed_contracts_and_portable_paths(self):
        from component_updates import _installation, runtime_package_root
        from component_transactions import component_lock, ComponentBusyError
        from documents_tools import DocumentsConversionService
        from libreoffice_managed import documents_data_root
        from paths import (
            COMMUNITY_INSTALL_MARKER,
            ComponentRoots,
            get_app_dir,
            get_downloads_dir,
            get_managed_components_dir,
            get_runtime_state_dir,
        )
        from ui_qt.functional.internal import _read_preferences, _write_preferences
        from ui_qt.functional.internal_services import Maintenance
        from ui_qt.functional.profile import (
            check_isolated_profile,
            profile_settings_path,
        )

        root = Path(self.enterContext(TemporaryDirectory()))
        install = root / "EduDownloader"
        bundle = install / "Programa" / "3.0"
        bundle.mkdir(parents=True)
        local = root / "Local"
        local.mkdir()
        marker = bundle / COMMUNITY_INSTALL_MARKER
        marker.touch()
        with (
            patch.object(sys, "frozen", True, create=True),
            patch.object(sys, "executable", str(bundle / "EduDownloader.exe")),
            patch.dict(os.environ, LOCALAPPDATA=str(local)),
            patch("paths._known_downloads_folder", return_value=root / "Biblioteca"),
        ):
            profile = get_app_dir()
            runtime = get_runtime_state_dir()
            runtime.mkdir(parents=True)
            legacy = runtime / "settings.json"
            original = b'{ "tema":"escuro", "ultima_qualidade":"720p" }'
            legacy.write_bytes(original)
            for reserved in (bundle, runtime, local / "EduDocuments"):
                for collision in (
                    reserved,
                    reserved / "dir" / "..",
                    reserved / "Componentes" / "ensaio",
                    reserved.parent,
                ):
                    with self.assertRaises(ValueError):
                        check_isolated_profile(collision)
            check_isolated_profile(root / "ensaio")
            self.assertEqual(profile_settings_path(profile), legacy)
            self.assertEqual(
                get_downloads_dir(profile), root / "Biblioteca" / "EduDownloader"
            )
            _, settings, _, ini = _read_preferences(profile, True)
            self.assertEqual(
                (settings["tema"], settings["ultima_qualidade"], ini),
                ("escuro", "720p", {}),
            )
            _write_preferences(
                profile, {"appearance": {"theme": "Sistema", "scale": "150%"}}
            )
            self.assertEqual(legacy.read_bytes(), original)
            self.assertTrue((runtime / "JanelaQt.ini").is_file())
            self.assertFalse((bundle / "JanelaQt.ini").exists())
            self.assertEqual(_read_preferences(profile, True)[3]["scale"], "150%")

            roots = ComponentRoots.for_profile(profile)
            services = Maintenance(profile)
            self.assertEqual(_installation(roots), _installation(profile))
            self.assertEqual(services.installer._community_install, install)
            self.assertEqual(runtime_package_root(roots), runtime_package_root(profile))
            self.assertEqual(get_managed_components_dir(roots), runtime / "Componentes")
            office = documents_data_root(services.managed.office_data_root)
            self.assertEqual(office, local / "EduDocuments")
            with component_lock(office / "Componentes", "libreoffice"):
                with self.assertRaises(ComponentBusyError):
                    DocumentsConversionService(
                        component_base_dir=roots
                    )._process_runner(
                        [], {}, root, root / "out", root / "err", Event(), 2
                    )
            isolated = ComponentRoots.for_profile(root / "isolado")
            self.assertEqual(isolated.office_data_override, root / "isolado")
            self.assertNotEqual(_installation(isolated), _installation(roots))
            marker.unlink()
            portable = ComponentRoots.for_profile(profile)
            self.assertEqual(
                get_managed_components_dir(portable), bundle / "Componentes"
            )
            self.assertEqual(
                runtime_package_root(portable), runtime_package_root(profile)
            )
            self.assertEqual(_installation(portable), _installation(profile))
            self.assertEqual(profile_settings_path(profile), legacy)

    def test_concurrent_import_is_exclusive_and_legacy_bytes_survive_rollback(self):
        from ui_qt.functional.internal import _read_preferences
        from ui_qt.functional.profile import migrate_profile

        root = Path(self.enterContext(TemporaryDirectory()))
        legacy, ini, candidate = (
            root / "antigo.json",
            root / "aparencia.ini",
            root / "nova",
        )
        original = b'{ "tema": "escuro", "text_scale": 110 }\r\n'
        legacy.write_bytes(original)
        ini.write_bytes(b"[General]\r\ntheme=Sistema\r\nscale=150%\r\n")
        with ThreadPoolExecutor(2) as pool:
            imports = [
                pool.submit(migrate_profile, legacy, candidate, ini) for _ in range(2)
            ]
        self.assertEqual(sum(f.exception() is None for f in imports), 1)
        self.assertEqual((candidate / "settings.json").read_bytes(), original)
        _, prefs, _, qt = _read_preferences(candidate, True)
        self.assertEqual((qt["theme"], qt["scale"]), ("Sistema", "150%"))
        self.assertEqual((prefs["tema"], prefs["text_scale"]), ("escuro", 110))
        self.assertEqual(legacy.read_bytes(), original)
        bad = root / "inválido.json"
        bad.write_bytes(b"salvar este conteudo")
        with self.assertRaises(ValueError):
            migrate_profile(bad, root / "falha")
        self.assertEqual(bad.read_bytes(), b"salvar este conteudo")
        self.assertFalse((root / "falha").exists())
        ini.write_bytes(b"[General\ntheme=Escuro\n")
        with self.assertRaises(ValueError):
            migrate_profile(legacy, root / "erro-ini", ini)
        self.assertFalse((root / "erro-ini").exists())
        self.assertEqual(legacy.read_bytes(), original)
        self.assertEqual(ini.read_bytes(), b"[General\ntheme=Escuro\n")
        ini.write_bytes(b"[General]\ntheme=Antigo\nscale=200%\n")
        imported = migrate_profile(legacy, root / "desconhecidas", ini)
        _, fallback, _, appearance = _read_preferences(imported, True)
        self.assertNotIn("theme", appearance)
        self.assertNotIn("scale", appearance)
        self.assertEqual((fallback["tema"], fallback["text_scale"]), ("escuro", 110))

    def test_two_processes_preserve_unrelated_edits(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        script = (
            "from pathlib import Path; import sys; from ui_qt.functional.profile import update_profile; "
            "update_profile(Path(sys.argv[1]), {sys.argv[2]:sys.argv[3]})"
        )
        children = [
            subprocess.Popen(
                [sys.executable, "-B", "-c", script, str(root), key, value],
                cwd=Path(__file__).resolve().parents[1],
            )
            for key, value in (("tema", "claro"), ("ultima_qualidade", "720p"))
        ]
        try:
            self.assertEqual([p.wait(timeout=20) for p in children], [0, 0])
        finally:
            for child in children:
                if child.poll() is None:
                    child.kill()
                    child.wait()
        prefs = json.loads((root / "settings.json").read_text("utf-8"))
        self.assertEqual((prefs["tema"], prefs["ultima_qualidade"]), ("claro", "720p"))


class PortableDispatch(unittest.TestCase):
    def test_helper_exits_without_importing_a_gui(self):
        script = (
            "import sys; from frozen_qt_experiment import main; "
            "assert main(['--verify-download-attachment']) == 36; "
            "assert not {'PySide6','ui_qt','tkinter','_tkinter','customtkinter'} & sys.modules.keys()"
        )
        subprocess.run(
            [sys.executable, "-B", "-c", script],
            cwd=Path(__file__).resolve().parents[1],
            check=True,
            timeout=20,
        )
