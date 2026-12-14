"""Fronteira offline entre a entrega aprovada e o perfil gravável da candidata."""

from dataclasses import replace
import hashlib
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from component_manager import ComponentManager, ComponentState
from component_runtime import verified_executables
from downloader import MissingToolsError, validate_external_tools
from media_tools import MediaToolsError, _validate_media_tools
from paths import ComponentRoots, get_managed_components_dir
from tests.component_authority import bundled_fixtures
from yt_dlp_update import resolve_active_yt_dlp


class ExecutionRootsTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        base = Path(temporary.name)
        self.roots = ComponentRoots(base / "distribuidos", base / "estado")
        self.roots.bundled.mkdir()
        self.roots.state.mkdir()
        self.names = ("yt-dlp.exe", "ffmpeg.exe", "ffprobe.exe", "deno.exe")
        bundled_fixtures(self, b"homologado")

    def test_profile_files_alone_never_reach_a_process(self):
        from file_preview import PreviewStatus
        from video_preview import preview_video

        for name in self.names:
            (self.roots.state / name).write_bytes(b"homologado")
        with (
            patch("component_manager._local_version") as probe,
            patch("video_preview._run") as frame,
            self.assertRaises(MissingToolsError),
        ):
            manager = ComponentManager(base_dir=self.roots)
            self.assertEqual(
                manager.refresh("ffmpeg-ffprobe").state, ComponentState.MISSING
            )
            self.assertEqual(
                preview_video(self.roots.state / "aula.mp4", self.roots).status,
                PreviewStatus.UNAVAILABLE,
            )
            probe.assert_not_called()
            frame.assert_not_called()
            with self.assertRaises(MediaToolsError):
                _validate_media_tools(self.roots)
            validate_external_tools(self.roots)
        self.assertTrue(
            get_managed_components_dir(self.roots).is_relative_to(self.roots.state)
        )
        self.assertEqual(list(self.roots.bundled.iterdir()), [])

    def test_offline_pair_is_atomic_and_the_bundle_hash_is_required(self):
        for name in self.names:
            (self.roots.bundled / name).write_bytes(b"homologado")
        self.assertEqual(
            validate_external_tools(self.roots).deno, self.roots.bundled / "deno.exe"
        )
        (self.roots.bundled / "ffprobe.exe").write_bytes(b"modificado")
        with self.assertRaises(MediaToolsError):
            _validate_media_tools(self.roots)
        with patch("component_manager._local_version") as probe:
            manager = ComponentManager(base_dir=self.roots)
            self.assertEqual(
                manager.refresh("ffmpeg-ffprobe").state, ComponentState.CORRUPTED
            )
            probe.assert_not_called()

    def test_managed_metadata_cannot_grant_approval_to_itself(self):
        version = "2026.08.19"
        component = get_managed_components_dir(self.roots) / "yt-dlp"
        target = component / version
        target.mkdir(parents=True)
        data = b"amostra inerte"
        record = {
            "component": "yt-dlp",
            "version": version,
            "sha256": hashlib.sha256(data).hexdigest(),
            "relative_path": f"{version}/yt-dlp.exe",
        }
        (target / "yt-dlp.exe").write_bytes(data)
        for path in (component / "active.json", target / "metadata.json"):
            path.write_text(json.dumps(record), encoding="utf-8")
        (self.roots.bundled / "yt-dlp.exe").write_bytes(b"homologado")
        runtime = resolve_active_yt_dlp(self.roots)
        self.assertFalse(runtime.managed)
        self.assertIsNotNone(runtime.managed_issue)
        self.assertEqual(
            verified_executables(self.roots, "yt-dlp"),
            (self.roots.bundled / "yt-dlp.exe",),
        )

    def test_offline_revocation_blocks_even_a_pinned_pair(self):
        from component_updates import effective_catalogue

        for name in ("ffmpeg.exe", "ffprobe.exe"):
            (self.roots.bundled / name).write_bytes(b"homologado")
        catalogue = replace(
            effective_catalogue(self.roots),
            revoked=frozenset({("ffmpeg-ffprobe", "8.1.2")}),
        )
        with (
            patch("component_updates.effective_catalogue", return_value=catalogue),
            self.assertRaises(OSError),
        ):
            verified_executables(self.roots, "ffmpeg-ffprobe")


class OfficeExecutionTests(unittest.TestCase):
    def setUp(self):
        from component_updates import builtin_catalogue
        from documents_component import DocumentsComponentService, ENGINE_VERSION
        from tests.test_documents_component import SyntheticUserRuntime

        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        base = Path(temporary.name)
        self.roots = ComponentRoots(base / "bundle", base / "state")
        self.roots.state.mkdir()
        authority = self.roots.bundled / "installer"
        authority.mkdir(parents=True)
        self.runtime = SyntheticUserRuntime(self.roots.state)
        self.service = DocumentsComponentService(component_base_dir=self.roots)
        self.enterContext(
            patch(
                "documents_component._windows_file_version", return_value=ENGINE_VERSION
            )
        )
        self.enterContext(
            patch("libreoffice_image.profile_directory", return_value=authority)
        )
        files = {
            path.relative_to(self.runtime.root).as_posix(): path.read_bytes()
            for path in self.runtime.root.rglob("*")
            if path.is_file()
        }
        engines = {
            name: hashlib.sha256(files["program/" + name]).hexdigest()
            for name in ("soffice.com", "soffice.exe", "soffice.bin")
        }
        (authority / "libreoffice-signatures.json").write_text(
            json.dumps({"version": ENGINE_VERSION, "sha256": engines}), encoding="utf-8"
        )
        self.inventory = (
            authority / f"libreoffice-execution-{ENGINE_VERSION}-complete.json"
        )
        msi = builtin_catalogue().available("libreoffice").assets[0]
        self.inventory.write_text(
            json.dumps(
                {
                    "engine_version": ENGINE_VERSION,
                    "source_msi_sha256": msi.sha256,
                    "entries": [
                        {
                            "path": name,
                            "size_bytes": len(data),
                            "sha256": hashlib.sha256(data).hexdigest(),
                        }
                        for name, data in files.items()
                    ],
                }
            ),
            encoding="utf-8",
        )

        self.enterContext(
            patch.dict(
                "component_transactions.BUILTIN_HASHES",
                {
                    self.inventory.name.replace("complete", variant): hashlib.sha256(
                        self.inventory.read_bytes()
                    )
                    .hexdigest()
                    .upper()
                    for variant in ("complete", "managed")
                },
            )
        )

    def test_independent_inventory_allows_exact_tree_and_rejects_unknown_files(self):
        from libreoffice_image import office_process_environment

        component = self.service.fast_check(self.runtime.root).component
        self.assertIsNotNone(component)
        with patch.dict(
            "os.environ",
            {"PATH": "diretorio-inerte", "PYTHONPATH": "modulos-do-perfil"},
        ):
            environment = office_process_environment(component, self.roots.state)
        self.assertNotIn("diretorio-inerte", environment["PATH"])
        self.assertNotIn("PYTHONPATH", environment)
        extra = self.runtime.program / "teste-inerte.dll"
        extra.write_bytes(b"somente dados")
        self.assertEqual(
            self.service.fast_check(self.runtime.root).diagnostic_code,
            "documents_image_integrity_failed",
        )
        extra.unlink()
        reference = self.inventory.read_bytes()
        wrong_msi = json.loads(reference)
        wrong_msi["source_msi_sha256"] = "0" * 64
        self.inventory.write_text(json.dumps(wrong_msi), encoding="utf-8")
        self.assertEqual(
            self.service.fast_check(self.runtime.root).diagnostic_code,
            "documents_image_inventory_missing",
        )
        self.inventory.write_bytes(reference)
        self.inventory.replace(self.roots.state / self.inventory.name)
        self.assertEqual(
            self.service.fast_check(self.runtime.root).diagnostic_code,
            "documents_image_inventory_missing",
        )

    def test_cancel_during_inventory_preserves_output_and_never_launches(self):
        from threading import Event
        from unittest.mock import Mock
        from documents_tools import (
            DocumentConversionRequest,
            DocumentConversionStatus,
            DocumentsConversionService,
        )
        from libreoffice_image import _check_inventory_contents

        cancel = Event()
        output = self.roots.state / "anterior.pdf"
        output.write_bytes(b"conteudo preservado")
        launch = Mock()
        service = DocumentsConversionService(
            component_service=self.service, process_runner=launch
        )

        def cancel_when_read_starts(paths, entries):
            cancel.set()
            return _check_inventory_contents(paths, entries)

        with patch(
            "libreoffice_image._check_inventory_contents",
            side_effect=cancel_when_read_starts,
        ) as read:
            result = service.convert(
                DocumentConversionRequest(
                    self.roots.state / "origem.docx",
                    output,
                    self.runtime.root,
                    overwrite=True,
                    cancel_event=cancel,
                )
            )
        read.assert_called_once()
        self.assertEqual(result.status, DocumentConversionStatus.CANCELLED)
        self.assertEqual(output.read_bytes(), b"conteudo preservado")
        launch.assert_not_called()

    @unittest.skipUnless(os.name == "nt", "O lançamento em Job Object requer Windows.")
    def test_native_conversion_authorizes_only_inside_lease_after_input_validation(
        self,
    ):
        from component_transactions import component_lock
        from documents_tools import (
            DocumentConversionRequest,
            DocumentConversionStatus,
            DocumentsConversionService,
        )
        from libreoffice_image import verify_office_image
        from tests.test_documents_tools import _write_docx

        source = self.roots.state / "origem.docx"
        output = self.roots.state / "saida.pdf"
        output.write_bytes(b"preservado")
        request = DocumentConversionRequest(
            source, output, self.runtime.root, overwrite=True
        )
        service = DocumentsConversionService(
            component_base_dir=self.roots, temporary_parent=self.roots.state
        )
        root = get_managed_components_dir(self.roots)

        def observe(*args, **kwargs):
            exclusive = component_lock(root, "libreoffice")
            try:
                self.assertFalse(exclusive.acquire())
            finally:
                exclusive.close()
            return verify_office_image(*args, **kwargs)

        with (
            patch(
                "documents_component.verify_office_image", side_effect=observe
            ) as verify,
            patch("documents_tools._WindowsJobProcess.start") as launch,
        ):
            self.assertEqual(
                service.convert(request).status, DocumentConversionStatus.INVALID_INPUT
            )
            verify.assert_not_called()
            _write_docx(source)
            (self.runtime.program / "adicional.dll").write_bytes(b"inerte")
            rejected = service.convert(request)
            self.assertEqual(
                rejected.status, DocumentConversionStatus.COMPONENT_UNAVAILABLE
            )
            self.assertEqual(
                rejected.diagnostic_code, "documents_image_integrity_failed"
            )
            verify.assert_called_once()
            launch.assert_not_called()
            self.assertEqual(output.read_bytes(), b"preservado")

    def test_discovery_of_two_plausible_images_keeps_first_verified_choice(self):
        import shutil

        preferred = self.runtime.root
        second = self.roots.state / "outra-imagem"
        shutil.copytree(preferred, second)

        def chosen():
            return self.service.discover(
                preferred, system=(second,), identify_only=True
            ).component.root

        self.assertEqual(chosen(), preferred)
        (preferred / "program/adicional.dll").write_bytes(b"inerte")
        self.assertEqual(chosen(), second)

    def test_library_rechecked_inside_conversion_lease_before_process_creation(self):
        from contextlib import contextmanager
        from threading import Event
        from component_transactions import component_lock
        from documents_tools import _ConversionFailure, _run_windows_job_process

        ready = self.service.fast_check(self.runtime.root)
        self.assertIsNotNone(ready.component)

        @contextmanager
        def change_after_lock(*args, **kwargs):
            with component_lock(*args, **kwargs):
                with (self.runtime.program / "mergedlo.dll").open("ab") as file:
                    file.write(b"alteracao inerte")
                yield

        with (
            patch(
                "component_transactions.component_lock", side_effect=change_after_lock
            ),
            patch("documents_tools._WindowsJobProcess.start") as launch,
            self.assertRaisesRegex(
                _ConversionFailure, "documents_image_integrity_failed"
            ),
        ):
            _run_windows_job_process(
                [ready.component.soffice_entrypoint],
                {},
                self.roots.state,
                self.roots.state / "stdout",
                self.roots.state / "stderr",
                Event(),
                1,
                component_base_dir=self.roots,
            )
        launch.assert_not_called()

    def test_cancel_inside_conversion_lease_stops_before_process_creation(self):
        from threading import Event
        from documents_tools import _run_windows_job_process
        from libreoffice_image import _check_inventory_contents

        cancel = Event()

        def cancel_when_locked(paths, entries):
            cancel.set()
            return _check_inventory_contents(paths, entries)

        with (
            patch(
                "libreoffice_image._check_inventory_contents",
                side_effect=cancel_when_locked,
            ),
            patch("documents_tools._WindowsJobProcess.start") as launch,
        ):
            result = _run_windows_job_process(
                [self.runtime.program / "soffice.com"],
                {},
                self.roots.state,
                self.roots.state / "stdout",
                self.roots.state / "stderr",
                cancel,
                1,
                component_base_dir=self.roots,
            )
        self.assertTrue(result.cancelled)
        launch.assert_not_called()

    def test_normalize_fresh_extraction_before_runtime_verification(self):
        from libreoffice_managed import AcquisitionError, LibreOfficeAcquisitionService

        service = LibreOfficeAcquisitionService(self.roots)
        sidecar = self.runtime.root / service.baseline.installer_filename
        payload = b"administrative copy"
        profile = {
            "source_msi_sha256": service.baseline.installer_sha256.lower(),
            "administrative_msi_copy_bytes": len(payload),
        }
        with patch(
            "libreoffice_managed.read_removal_catalog", return_value=(profile, ())
        ):
            sidecar.write_bytes(payload + b"x")
            with self.assertRaises(AcquisitionError):
                service._remove_administrative_msi(self.runtime.root)
            self.assertEqual(sidecar.read_bytes(), payload + b"x")
            sidecar.write_bytes(payload)
            service._remove_administrative_msi(self.runtime.root)
        self.assertFalse(sidecar.exists())
        self.assertIsNotNone(self.service.fast_check(self.runtime.root).component)
        (self.runtime.root / "outra-copia.msi").write_bytes(payload)
        self.assertEqual(
            self.service.fast_check(self.runtime.root).diagnostic_code,
            "documents_image_integrity_failed",
        )

    def test_added_file_during_inventory_read_is_rejected(self):
        from libreoffice_image import _check_inventory_contents

        def insert_after_read(candidates, files):
            result = _check_inventory_contents(candidates, files)
            (self.runtime.program / "incluida-depois.dll").write_bytes(b"inerte")
            return result

        with patch(
            "libreoffice_image._check_inventory_contents", side_effect=insert_after_read
        ):
            checked = self.service.fast_check(self.runtime.root)
        self.assertEqual(checked.diagnostic_code, "documents_image_integrity_failed")

    def test_managed_profile_files_require_the_same_approval_and_exact_bytes(self):
        from component_catalog import PackageAsset, PackageFile
        from component_updates import builtin_catalogue
        from libreoffice_image import (
            IMAGE_FILES,
            OfficeImageMismatch,
            verify_office_image,
        )

        catalogue = builtin_catalogue()
        office = catalogue.available("libreoffice")
        self.inventory.rename(
            self.inventory.with_name(self.inventory.name.replace("complete", "managed"))
        )
        profile = self.runtime.root / ".edudownloader-profile"
        profile.mkdir()
        assets = list(office.assets)
        for name in IMAGE_FILES:
            data = name.encode("ascii")
            digest = hashlib.sha256(data).hexdigest()
            (profile / name).write_bytes(data)
            file = PackageFile(name, name, len(data), digest)
            assets.append(
                PackageAsset(
                    office.assets[0].url, "file", len(data), digest, None, (file,)
                )
            )
        with self.assertRaises(OfficeImageMismatch):
            verify_office_image(self.runtime.root, office.version, self.roots)
        signed = replace(catalogue, approvals=(replace(office, assets=tuple(assets)),))
        with patch("component_updates.effective_catalogue", return_value=signed):
            verify_office_image(self.runtime.root, office.version, self.roots)
            extra = profile / "inesperada.dll"
            extra.write_bytes(b"inerte")
            with self.assertRaises(OfficeImageMismatch):
                verify_office_image(self.runtime.root, office.version, self.roots)
            extra.unlink()
            (profile / IMAGE_FILES[0]).write_bytes(b"alterado")
            with self.assertRaises(OfficeImageMismatch):
                verify_office_image(self.runtime.root, office.version, self.roots)

    def test_inventory_reader_checks_final_handle_and_same_size_content(self):
        import os

        if os.name != "nt":
            self.skipTest("Consulta do caminho final do handle no Windows")
        from libreoffice_image import _check_inventory_contents

        target = self.roots.state / "controle"
        target.mkdir()
        content = b"material inerte"
        original = target / "leitura.bin"
        original.write_bytes(content)
        files = {"leitura.bin": (len(content), hashlib.sha256(content).hexdigest())}
        self.assertTrue(_check_inventory_contents({"leitura.bin": original}, files))
        different = target / "outro.bin"
        different.write_bytes(content)
        with (
            different.open("rb") as other,
            patch.object(Path, "open", return_value=other),
        ):
            self.assertFalse(
                _check_inventory_contents({"leitura.bin": original}, files)
            )
        stamp = original.stat()
        original.write_bytes(b"x" * len(content))
        os.utime(original, ns=(stamp.st_atime_ns, stamp.st_mtime_ns))
        self.assertFalse(_check_inventory_contents({"leitura.bin": original}, files))
