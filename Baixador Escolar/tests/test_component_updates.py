import hashlib
import os
from pathlib import Path
import struct
import tempfile
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import zipfile

from component_catalog import parse_catalogue
from component_updates import (
    ComponentUpdateService,
    active_component,
    component_use,
    remove_owned_components,
)
from component_transactions import ManagedStage
from tests.test_component_catalog import catalogue
from yt_dlp_update import UpdateStatus


def _exe():
    value = bytearray(96)
    value[:2] = b"MZ"
    struct.pack_into("<I", value, 60, 64)
    value[64:70] = b"PE\0\0\x64\x86"
    return bytes(value)


def _manifest(archive, binary, version="2.9.8"):
    def field(name, data):
        return {
            "source": name,
            "target": name,
            "size": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
        }

    return {
        "component": "deno",
        "version": version,
        "architecture": "windows-x64",
        "minimum_app": "3.1.0",
        "maximum_app": "3.1.0",
        "provenance": "https://github.com/example/fixture",
        "notices": ["LICENSE.txt"],
        "assets": [
            {
                "url": "https://github.com/example/fixture.zip",
                "kind": "zip",
                "size": len(archive),
                "sha256": hashlib.sha256(archive).hexdigest(),
                "signer": None,
                "files": [field("deno.exe", binary), field("LICENSE.txt", b"Fixture")],
            }
        ],
    }


class _Transport:
    def __init__(self, payload):
        self.payload = payload
        self.attempts = 0

    def download(self, _url, destination, **kwargs):
        self.attempts += 1
        destination.write_bytes(self.payload)
        return hashlib.sha256(self.payload).hexdigest()


class BuiltinTrustTests(unittest.TestCase):
    def test_bundled_approvals_previously_installed(self):
        from dataclasses import replace
        from component_updates import _identity, builtin_catalogue

        bundled = builtin_catalogue()
        self.assertEqual(len(bundled.approvals), 5)
        for item in bundled.approvals:
            with self.subTest(component=item.component):
                old = replace(item, minimum_app="3.0.0", maximum_app="3.0.0")
                self.assertFalse(old.compatible())
                self.assertEqual(bundled.available(item.component), item)
                if item.component == "yt-dlp":
                    # O conteúdo de dezembro nunca integrou o perfil 3.0.0.
                    self.assertNotEqual(_identity(item), _identity(old))
                    self.assertEqual(item.version, "2026.12.12")
                elif item.component == "ffmpeg-ffprobe":
                    from component_updates import (
                        MEDIA_DLLS,
                        _needs_shared_media,
                        _layout,
                    )

                    self.assertNotEqual(_identity(item), _identity(old))
                    self.assertEqual(item.version, "8.1.4")
                    self.assertTrue(MEDIA_DLLS <= _layout(item).keys())
                    self.assertTrue(_needs_shared_media(item, {}))
                else:
                    self.assertEqual(_identity(item), _identity(old))
                changed = replace(item.assets[0], sha256="0" * 64)
                other = replace(item, assets=(changed,) + item.assets[1:])
                self.assertNotEqual(_identity(other), _identity(old))

    def test_shared_group_is_checked_before_execution(self):
        from component_updates import MEDIA_DLLS, TOOL_FILES, _closed_media

        fixture = _exe()
        names = MEDIA_DLLS | TOOL_FILES["ffmpeg-ffprobe"]
        layout = {n: (len(fixture), hashlib.sha256(fixture).hexdigest()) for n in names}
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for name in names:
                (root / name).write_bytes(fixture)
            self.assertTrue(_closed_media(root, layout, managed=False))
            self.assertFalse(
                _closed_media(
                    root,
                    {n: v for n, v in layout.items() if n.endswith(".exe")},
                    managed=False,
                )
            )
            (root / "other.dll").touch()
            self.assertFalse(_closed_media(root, layout, managed=False))
            (root / "other.dll").unlink()
            target = root / "avcodec-62.dll"
            target.write_bytes(fixture[:-1] + b"X")
            self.assertFalse(_closed_media(root, layout, managed=False))
            target.unlink()
            self.assertFalse(_closed_media(root, layout, managed=False))

    def test_rejects_modified_authorities_before_parsing(self):
        from component_transactions import BUILTIN_HASHES, verified_builtin

        with tempfile.TemporaryDirectory() as temporary:
            for name in BUILTIN_HASHES:
                source = Path(__file__).resolve().parents[1] / "installer" / name
                raw = verified_builtin(source, source.stat().st_size)
                copy = Path(temporary) / name
                copy.write_bytes(raw + b" ")
                with self.assertRaises(ValueError):
                    verified_builtin(copy, len(raw) + 1)
                with self.assertRaises(ValueError):
                    verified_builtin(source, len(raw) - 1)


class ManagedPrivilegeTests(unittest.TestCase):
    def test_elevated_update_is_refused_before_transport(self):
        if os.name != "nt":
            return
        import ctypes
        from component_updates import _managed_allowed

        self.assertEqual(
            _managed_allowed(), not bool(ctypes.windll.shell32.IsUserAnAdmin())
        )
        with (
            tempfile.TemporaryDirectory() as temporary,
            patch.object(ctypes.windll.shell32, "IsUserAnAdmin", return_value=1),
        ):
            backend = _Transport(b"fixture")
            service = ComponentUpdateService(Path(temporary), transport=backend)
            approved = parse_catalogue(
                catalogue(assets=[_manifest(b"fixture", _exe())])
            )
            self.assertEqual(
                service.update(approved.available("deno"), cancel=threading.Event()),
                (UpdateStatus.FAILED, "managed_root_unavailable"),
            )
            self.assertEqual(backend.attempts, 0)


class ManagedUpdatesTests(unittest.TestCase):
    def setUp(self):
        if os.name == "nt":
            import ctypes

            # Simula apenas a consulta de privilégio do usuário comum na fixture.
            self.enterContext(
                patch.object(ctypes.windll.shell32, "IsUserAnAdmin", return_value=0)
            )

    def test_updates_lock_and_activate_and_cleanup_only_owned_files(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            executable = _exe()
            archive = root / "fixture.zip"
            with zipfile.ZipFile(archive, "w") as output:
                output.writestr("deno.exe", executable)
                output.writestr("LICENSE.txt", b"Fixture")
            payload = archive.read_bytes()
            approved = parse_catalogue(
                catalogue(assets=[_manifest(payload, executable)])
            )
            release = approved.available("deno")
            transport = _Transport(payload)
            service = ComponentUpdateService(root, transport=transport)
            cancel = threading.Event()
            with (
                patch("component_updates.effective_catalogue", return_value=approved),
                patch("component_updates.verify_component") as smoke,
            ):
                with component_use(root, "deno"), component_use(root, "deno"):
                    self.assertEqual(
                        service.update(release, cancel=cancel)[1], "component_busy"
                    )
                self.assertEqual(transport.attempts, 0)
                cancel.set()
                self.assertEqual(
                    service.update(release, cancel=cancel)[0], UpdateStatus.CANCELLED
                )
                cancel.clear()
                self.assertEqual(
                    service.update(release, cancel=cancel)[0], UpdateStatus.UPDATED
                )
                smoke.assert_called_once()
                folder, version = active_component(root, "deno")
                self.assertEqual(version, "2.9.8")
                additional = folder / "documento.txt"
                additional.write_bytes(b"Arquivo do usuario")
                transport.payload = b"wrong data"
                self.assertEqual(
                    service.update(release, cancel=cancel)[1],
                    "component_sha256_mismatch",
                )
                self.assertEqual(active_component(root, "deno"), (folder, version))
                remove_owned_components(root)
                self.assertEqual(additional.read_bytes(), b"Arquivo do usuario")
                self.assertIsNone(active_component(root, "deno"))

    def test_retry_publishes_only_if_bytes_are_still_approved(self):
        for corrupt in (False, True):
            with (
                self.subTest(corrupt=corrupt),
                tempfile.TemporaryDirectory() as temporary,
            ):
                root = Path(temporary)
                archive = root / "fixture.zip"
                binary = _exe()
                with zipfile.ZipFile(archive, "x") as output:
                    output.writestr("deno.exe", binary)
                    output.writestr("LICENSE.txt", b"Fixture")
                payload = archive.read_bytes()
                approved = parse_catalogue(
                    catalogue(assets=[_manifest(payload, binary)])
                )
                service = ComponentUpdateService(root, transport=_Transport(payload))
                rename = Path.rename
                error = PermissionError()
                error.winerror = 5
                attempts = []

                def delayed(source, target):
                    attempts.append(source)
                    if len(attempts) == 1:
                        if corrupt:
                            (source / "deno.exe").write_bytes(binary[:-1] + b"x")
                        raise error
                    return rename(source, target)

                with (
                    patch(
                        "component_updates.effective_catalogue", return_value=approved
                    ),
                    patch("component_updates.verify_component") as smoke,
                    patch.object(Path, "rename", delayed),
                ):
                    result = service.update(
                        approved.available("deno"), cancel=threading.Event()
                    )
                    self.assertEqual(len(attempts), 1 if corrupt else 2)
                    smoke.assert_called_once()
                    self.assertEqual(
                        (service.root / "deno/active.json").exists(), not corrupt
                    )
                    if corrupt:
                        self.assertEqual(
                            result, (UpdateStatus.FAILED, "invalid_component_layout")
                        )
                        result = service.update(
                            approved.available("deno"), cancel=threading.Event()
                        )
                    self.assertEqual(result, (UpdateStatus.UPDATED, "updated"))

    def test_cleanup_failure_leaves_previous_active_and_prevents_publication(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            archive = root / "fixture.zip"
            binary = _exe()
            with zipfile.ZipFile(archive, "x") as output:
                output.writestr("deno.exe", binary)
                output.writestr("LICENSE.txt", b"Fixture")
            payload = archive.read_bytes()
            approved = parse_catalogue(catalogue(assets=[_manifest(payload, binary)]))
            service = ComponentUpdateService(root, transport=_Transport(payload))

            def leave_stage_for_recovery(stage):
                stage.close()
                return False

            with (
                patch("component_updates.effective_catalogue", return_value=approved),
                patch("component_updates.verify_component"),
                patch.object(
                    ManagedStage,
                    "cleanup",
                    autospec=True,
                    side_effect=leave_stage_for_recovery,
                ) as cleanup,
            ):
                release = approved.available("deno")
                result = service.update(release, cancel=threading.Event())
            self.assertEqual(result, (UpdateStatus.FAILED, "component_cleanup_pending"))
            self.assertEqual(cleanup.call_count, 1)
            self.assertFalse((service.root / "deno/active.json").exists())

    def test_space_failure_never_downloads(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            binary = _exe()
            approved = parse_catalogue(
                catalogue(assets=[_manifest(b"fixture", binary)])
            )
            backend = _Transport(b"fixture")
            service = ComponentUpdateService(root, transport=backend)
            with (
                patch("component_updates.effective_catalogue", return_value=approved),
                patch(
                    "component_updates.shutil.disk_usage",
                    return_value=SimpleNamespace(free=0),
                ),
            ):
                result = service.update(
                    approved.available("deno"), cancel=threading.Event()
                )
            self.assertEqual(result[1], "insufficient_space")
            self.assertEqual(backend.attempts, 0)
