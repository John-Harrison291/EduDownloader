"""Recuperação conservadora e exclusão interprocesso do staging managed."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from component_manager import ComponentId, ComponentManager
from component_transactions import (
    cleanup_owned_stage,
    component_lock,
    create_stage,
    publish_component_directory,
    recover_staging,
)


class ComponentTransactionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name) / "Componentes"

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def test_payload_in_use_preserves_marker_and_allows_later_recovery(self):
        stage = create_stage(self.root, "deno", "2.9.8")
        payload = stage.path / "prepared"
        payload.mkdir()
        (payload / "deno.exe").write_bytes(b"fixture")
        with patch("component_transactions.shutil.rmtree", side_effect=PermissionError):
            with self.assertRaises(PermissionError):
                stage.cleanup()
        self.assertTrue((stage.path / "operation.json").is_file())
        self.assertTrue((stage.path / ".owner.lock").is_file())
        self.assertEqual(
            recover_staging(self.root, "deno", now=time.time() + 3).cleaned, 1
        )

    def test_publish_has_bounded_retries_only_for_windows_lock_errors(self):
        source, target = self.root / "prepared", self.root / "target"
        source.mkdir(parents=True)
        cancel = threading.Event()
        for code in (5, 32, 33, 112, None):
            error = PermissionError()
            if code is not None:
                error.winerror = code
            with (
                self.subTest(code=code),
                patch.object(cancel, "wait", return_value=False) as wait,
                patch.object(Path, "rename", side_effect=error) as rename,
                self.assertRaises(PermissionError),
            ):
                publish_component_directory(source, target, cancel, lambda _: None)
            count = 11 if code in (5, 32, 33) else 0
            self.assertEqual(wait.call_count, count)
            self.assertEqual(rename.call_count, count + 1)
            self.assertLess(sum(call.args[0] for call in wait.call_args_list), 8)

    def test_cancel_during_retry_never_moves_payload(self):
        source, target = self.root / "prepared", self.root / "target"
        source.mkdir(parents=True)
        cancel = threading.Event()
        error = PermissionError()
        error.winerror = 32
        with (
            patch.object(cancel, "wait", return_value=True),
            patch.object(Path, "rename", side_effect=error) as rename,
        ):
            self.assertFalse(
                publish_component_directory(source, target, cancel, lambda _: None)
            )
        self.assertEqual(rename.call_count, 1)
        self.assertTrue(source.exists())
        self.assertFalse(target.exists())

    def test_retry_refuses_new_destination_or_redirect(self):
        source, target = self.root / "prepared", self.root / "target"
        source.mkdir(parents=True)
        cancel = threading.Event()
        error = PermissionError()
        error.winerror = 5
        for redirect in (True, False):
            with (
                self.subTest(redirect=redirect),
                patch.object(
                    cancel,
                    "wait",
                    side_effect=lambda _: False if redirect else target.mkdir(),
                ),
                patch(
                    "component_transactions.ordinary_component_path",
                    side_effect=[True, True, True, not redirect],
                ),
                patch.object(Path, "rename", side_effect=error) as rename,
                self.assertRaisesRegex(OSError, "unsafe_component_publication"),
            ):
                publish_component_directory(source, target, cancel, lambda _: None)
            self.assertEqual(rename.call_count, 1)
            self.assertTrue(source.exists())

    def test_metadata_lock_still_allows_later_recovery(self):
        unlink = Path.unlink
        for name in (".owner.lock", "operation.json"):
            with self.subTest(name=name):
                stage = create_stage(self.root, "deno", "2.9.8")

                def fail_busy(path):
                    if path.name == name:
                        raise PermissionError
                    unlink(path)

                with (
                    patch.object(Path, "unlink", fail_busy),
                    self.assertRaises(PermissionError),
                ):
                    stage.cleanup()
                self.assertTrue((stage.path / "operation.json").is_file())
                self.assertTrue((stage.path / ".owner.lock").is_file())
                self.assertEqual(
                    recover_staging(self.root, "deno", now=time.time() + 3).cleaned, 1
                )

    def test_cancel_inside_validation_prevents_rename(self):
        source, target = self.root / "prepared", self.root / "target"
        source.mkdir(parents=True)
        cancel = threading.Event()
        self.assertFalse(
            publish_component_directory(source, target, cancel, lambda _: cancel.set())
        )
        self.assertTrue(source.exists())
        self.assertFalse(target.exists())

    def test_live_stage_survives_other_instance_and_orphan_is_cleaned(self) -> None:
        stage = create_stage(self.root, "yt-dlp", "2026.09.01")
        (stage.path / "yt-dlp.exe.part").write_bytes(b"partial")
        unknown = stage.path.parent / "foreign-dir"
        unknown.mkdir()
        (unknown / "user-file").write_bytes(b"preserve")
        now = time.time() + 3
        report = recover_staging(self.root, "yt-dlp", now=now)
        self.assertEqual((report.cleaned, report.active, report.unknown), (0, 1, 1))
        self.assertTrue(stage.path.exists())
        stage.close()  # simula encerramento/crash sem cleanup
        report = recover_staging(self.root, "yt-dlp", now=now)
        self.assertEqual((report.cleaned, report.active, report.unknown), (1, 0, 1))
        self.assertFalse(stage.path.exists())
        self.assertEqual((unknown / "user-file").read_bytes(), b"preserve")
        self.assertEqual(recover_staging(self.root, "yt-dlp", now=now).cleaned, 0)

    def test_component_lock_prevents_second_mutation_and_refresh_cleanup(self) -> None:
        stage = create_stage(self.root, "libreoffice", "26.2.4")
        first = component_lock(self.root, "libreoffice")
        second = component_lock(self.root, "libreoffice")
        self.assertTrue(first.acquire())
        self.assertFalse(second.acquire())
        stage.close()
        self.assertEqual(
            recover_staging(self.root, "libreoffice", now=time.time() + 3).active,
            1,
        )
        self.assertTrue(stage.path.exists())
        first.close()
        self.assertEqual(
            recover_staging(self.root, "libreoffice", now=time.time() + 3).cleaned,
            1,
        )

    def test_component_lock_is_cross_process(self) -> None:
        script = (
            "from pathlib import Path; from component_transactions import component_lock; "
            "lock = component_lock(Path(__import__('sys').argv[1]), 'yt-dlp'); "
            "print('ACQUIRED' if lock.acquire() else 'BUSY'); lock.close()"
        )
        with component_lock(self.root, "yt-dlp"):
            child = subprocess.run(
                [sys.executable, "-c", script, str(self.root)],
                capture_output=True,
                text=True,
                timeout=5,
                check=False,
            )
            self.assertEqual(child.returncode, 0, child.stderr)
            self.assertEqual(child.stdout.strip(), "BUSY")
        child = subprocess.run(
            [sys.executable, "-c", script, str(self.root)],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        self.assertEqual(child.returncode, 0, child.stderr)
        self.assertEqual(child.stdout.strip(), "ACQUIRED")

    def test_corrupt_marker_and_traversal_like_stage_are_preserved(self) -> None:
        stage = create_stage(self.root, "yt-dlp", "2026.09.01")
        stage.close()
        marker = stage.path / "operation.json"
        data = json.loads(marker.read_text(encoding="utf-8"))
        data["owned_paths"] = ["../../Downloads"]
        marker.write_text(json.dumps(data), encoding="utf-8")
        self.assertFalse(cleanup_owned_stage(stage.path, self.root, "yt-dlp"))
        self.assertEqual(
            recover_staging(self.root, "yt-dlp", now=time.time() + 3).unknown,
            1,
        )
        self.assertTrue(stage.path.exists())

    def test_new_stage_is_not_cleaned_on_immediate_refresh(self) -> None:
        stage = create_stage(self.root, "yt-dlp", "2026.09.01")
        stage.close()
        self.assertEqual(recover_staging(self.root, "yt-dlp").unknown, 1)
        self.assertTrue(stage.path.exists())

    def test_crash_boundaries_never_promote_partial_stage(self) -> None:
        for component, target, steps in (
            ("yt-dlp", "2026.09.01", ("download", "verified", "prepared")),
            ("libreoffice", "26.2.4", ("download", "verified", "installer", "verify")),
        ):
            for step in steps:
                with self.subTest(component=component, step=step):
                    stage = create_stage(self.root, component, target)
                    stage.set_stage(step)
                    (stage.path / "partial.bin").write_bytes(b"incomplete")
                    stage.close()  # queda lógica antes de qualquer ativação
                    self.assertEqual(
                        recover_staging(
                            self.root, component, now=time.time() + 3
                        ).cleaned,
                        1,
                    )
                    self.assertFalse(stage.path.exists())
        self.assertFalse((self.root / "yt-dlp" / "active.json").exists())
        self.assertFalse((self.root / "active.json").exists())

    def test_refresh_recovers_only_owned_stale_stage(self) -> None:
        stage = create_stage(self.root, "libreoffice", "26.2.4")
        stage.close()
        unknown = stage.path.parent / "operator-folder"
        unknown.mkdir()
        manager = ComponentManager(base_dir=self.root.parent)
        with patch("component_transactions.time.time", return_value=time.time() + 3):
            manager.refresh(ComponentId.LIBREOFFICE)
        self.assertFalse(stage.path.exists())
        self.assertTrue(unknown.exists())
