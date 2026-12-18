"""Internal build composition, activation boundaries and negative artifact gates."""

from __future__ import annotations

import ast
import json
import io
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from constants import ProductEdition
from edition_profiles import select_build_profile
from edition_staging import (
    COMPONENT_SOURCES,
    SHARED_SOURCES,
    QT_MODULE_SOURCES,
    EXCLUDED_MODULES,
    stage_sources,
)
from validate_edition_distribution import (
    collected_toc_issues,
    embedded_zip_issues,
    find_edition_issues,
    matching_code,
    module_issues,
    payload_issues,
    QT_VENDOR_PATH_HASHES,
    UPSTREAM_PATH_BINARIES,
    write_portable_zip,
    zip_issues,
)


ROOT = Path(__file__).resolve().parents[1]


class EditionBuildTests(unittest.TestCase):
    def test_staged_specs_compile_with_one_version_and_complete_shared_imports(self):
        source = (ROOT / "EduDownloader.spec").read_text("utf-8")
        for edition in ProductEdition:
            staged = source
            compile(staged, "isolated-edition.spec", "exec")
            tree = ast.parse(staged)
            exe = next(
                n
                for n in ast.walk(tree)
                if isinstance(n, ast.Call)
                and isinstance(n.func, ast.Name)
                and n.func.id == "EXE"
            )
            self.assertEqual(sum(k.arg == "version" for k in exe.keywords), 1)
        # Follow local runtime imports, including modules added in Goals 2–5.5.
        pending = ["frozen_community", *QT_MODULE_SOURCES]
        seen = set()
        while pending:
            name = pending.pop()
            if name in seen:
                continue
            seen.add(name)
            source_path = QT_MODULE_SOURCES.get(name, name + ".py")
            tree = ast.parse((ROOT / source_path).read_text("utf-8-sig"))
            for node in ast.walk(tree):
                imports = (
                    [a.name.split(".")[0] for a in node.names]
                    if isinstance(node, ast.Import)
                    else [node.module.split(".")[0]]
                    if isinstance(node, ast.ImportFrom)
                    and node.module
                    and node.level == 0
                    else []
                )
                pending.extend(
                    n
                    for n in imports
                    if (ROOT / (n + ".py")).is_file() and n not in seen
                )
        expected = seen - {"frozen_community"} - set(QT_MODULE_SOURCES)
        self.assertLessEqual(expected, set(SHARED_SOURCES) | set(COMPONENT_SOURCES))

    def test_edition_metadata_has_no_certified_publisher_by_default(self):
        for edition in ProductEdition:
            with tempfile.TemporaryDirectory() as temp:
                target = Path(temp) / "source"
                stage_sources(ROOT, target, select_build_profile(edition.value))
                metadata = (target / "version_info.txt").read_text("utf-8")
                profile = select_build_profile(edition.value)
                expected_name = "EduDownloader"
                self.assertIn(f"'FileDescription', '{expected_name}'", metadata)
                self.assertIn(profile.app_version, metadata)
                self.assertIn("CompanyName", metadata)
                self.assertNotIn(
                    "windows_signing.py", {p.name for p in target.iterdir()}
                )

    def test_upstream_path_exception_is_exact_bytes_and_path_only(self):
        import hashlib

        vendor = b"C:\\Users\\fixture-ci\\build"
        with patch.dict(
            UPSTREAM_PATH_BINARIES, {"vendor.dll": hashlib.sha256(vendor).hexdigest()}
        ):
            self.assertEqual(payload_issues("vendor.dll", vendor), [])
            self.assertTrue(payload_issues("other.dll", vendor))
            self.assertTrue(payload_issues("vendor.dll", vendor + b"changed"))
        secret = vendor + b"-----BEGIN " + b"PRIVATE KEY-----\n" + b"A" * 64
        with patch.dict(
            UPSTREAM_PATH_BINARIES, {"vendor.dll": hashlib.sha256(secret).hexdigest()}
        ):
            self.assertIn(
                "private-key-payload:vendor.dll", payload_issues("vendor.dll", secret)
            )

    def test_qt_vendor_debug_paths_are_limited_to_exact_bytes_and_origin(self):
        import hashlib

        name = "_internal/PySide6/vendor.dll"
        vendor = rb"C:\Users\qt\work\qt\qtbase_build\bin\vendor.pdb"
        other_path = rb"C:\Users\test-teacher\Downloads\aula.txt"
        secret = b"-----BEGIN " + b"PRIVATE KEY-----\n" + b"A" * 64
        with patch.dict(
            QT_VENDOR_PATH_HASHES, {name: hashlib.sha256(vendor).hexdigest()}
        ):
            self.assertEqual(payload_issues(name, vendor), [])
            self.assertTrue(payload_issues("wrong.dll", vendor))
            self.assertTrue(payload_issues(name, vendor + b"changed"))
        data = vendor + b"\0" + other_path + b"\0" + secret
        with patch.dict(
            QT_VENDOR_PATH_HASHES, {name: hashlib.sha256(data).hexdigest()}
        ):
            self.assertEqual(
                set(payload_issues(name, data)),
                {f"private-key-payload:{name}", f"personal-absolute-path:{name}"},
            )

    def test_toc_inspects_collected_files_not_exclusion_configuration(self):
        self.assertEqual(
            collected_toc_issues(
                (
                    ["license_manager", "activation_issuer"],
                    [("app", "source/app.py", "PYMODULE")],
                )
            ),
            [],
        )
        self.assertTrue(
            collected_toc_issues(
                [("innocent", "source/license_manager/keys.py", "DATA")]
            )
        )

    def test_embedded_zip_payload_inspection_finds_secret_under_innocent_name(self):
        data = io.BytesIO()
        with zipfile.ZipFile(data, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            archive.writestr(
                "innocent.txt", b"-----BEGIN " + b"PRIVATE KEY-----\n" + b"A" * 64
            )
        self.assertTrue(embedded_zip_issues("base_library.zip", data.getvalue()))

    def test_staging_is_allowlisted_static_and_keeps_source_unchanged(self):
        original = (ROOT / "constants.py").read_bytes()
        for edition in ProductEdition:
            profile = select_build_profile(edition)
            with tempfile.TemporaryDirectory() as temp:
                target = Path(temp) / "source"
                stage_sources(ROOT, target, profile)
                files = {
                    p.relative_to(target).as_posix()
                    for p in target.rglob("*")
                    if p.is_file()
                }
                self.assertIn("bootstrap.py", files)
                self.assertNotIn("main.py", files)
                self.assertTrue(set(QT_MODULE_SOURCES.values()) <= files)
                self.assertNotIn("ui_qt/gallery.py", files)
                self.assertNotIn("pyi_rth_edudownloader_tk.py", files)
                self.assertNotIn("license_manager/v2_signing.py", files)
                self.assertNotIn("commercial_activation.py", files)
                self.assertFalse(any(name.startswith("licensing/") for name in files))
                self.assertNotIn("licensing/service.py", files)
                self.assertEqual(
                    (target / "ui_qt/main_window.py").read_bytes(),
                    (ROOT / "ui_qt/main_window.py").read_bytes(),
                )
                identity = target.joinpath("constants.py").read_text("utf-8")
                self.assertIn(
                    f"PRODUCT_EDITION: Final = ProductEdition.{edition.name}", identity
                )
                with self.assertRaises(FileExistsError):
                    stage_sources(ROOT, target, profile)
        self.assertEqual(original, (ROOT / "constants.py").read_bytes())

    def test_unknown_and_missing_profiles_fail_before_side_effects(self):
        for args in ([], ["COMMUNITY"], ["unknown"]):
            with tempfile.TemporaryDirectory() as temp:
                result = subprocess.run(
                    [sys.executable, str(ROOT / "build_editions.py"), *args],
                    cwd=temp,
                    capture_output=True,
                    timeout=15,
                )
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(list(Path(temp).iterdir()), [])

    def test_spec_preserves_icon_datas_runtime_policy_and_private_exclusions(self):
        source = (ROOT / "EduDownloader.spec").read_text("utf-8")
        for edition in ProductEdition:
            profile = select_build_profile(edition)
            staged = source
            tree = ast.parse(staged)
            analysis = next(
                n
                for n in ast.walk(tree)
                if isinstance(n, ast.Call)
                and isinstance(n.func, ast.Name)
                and n.func.id == "Analysis"
            )
            self.assertEqual(ast.literal_eval(analysis.args[0]), [profile.entrypoint])
            keywords = {k.arg: k.value for k in analysis.keywords}
            self.assertTrue(
                set(EXCLUDED_MODULES) <= set(ast.literal_eval(keywords["excludes"]))
            )
            self.assertIn("edudownloader-symbol.ico", staged)
            self.assertIn("vcruntime140.dll", staged)
            self.assertIn("version_info.txt", staged)

    def test_code_comparison_accepts_only_exact_semantics_not_paths(self):
        source = (ROOT / "constants.py").read_text("utf-8")
        self.assertTrue(
            matching_code(
                compile(source, "other/constants.py", "exec", dont_inherit=True),
                source,
                "constants.py",
            )
        )
        changed = source.replace("3.1.0", "9.0.0")
        self.assertFalse(
            matching_code(
                compile(changed, "constants.py", "exec"), source, "constants.py"
            )
        )

    def test_community_entrypoint_has_no_activation_imports_even_fresh(self):
        code = "import sys; import frozen_community; print([m for m in sys.modules if m.startswith(('commercial_activation','licensing.v2','licensing.device','licensing.storage','activation_ui','license_manager'))])"
        result = subprocess.run(
            [sys.executable, "-c", code],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=30,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "[]")

    def test_frozen_community_handles_maintenance_without_opening_ui(self):
        import frozen_community as entry

        with (
            patch.object(sys, "argv", ["EduDownloader.exe"]),
            patch("bootstrap.run_application", return_value=0) as launch,
            patch(
                "installed_maintenance.command_exit", return_value=None
            ) as maintenance,
        ):
            self.assertEqual(entry.main(), 0)
            launch.assert_called_once_with([])
            maintenance.assert_called_once_with([])
        with (
            patch.object(sys, "argv", ["EduDownloader.exe", "--fixture"]),
            patch("bootstrap.run_application") as launch,
            patch("installed_maintenance.command_exit", return_value=7),
        ):
            self.assertEqual(entry.main(), 7)
            launch.assert_not_called()

    def test_module_guard_rejects_private_activation_and_abandoned_stacks(self):
        base = set(SHARED_SOURCES) | set(QT_MODULE_SOURCES)
        base |= {
            "pypdf",
            "PIL",
            "pypdfium2",
            "pefile",
            "PyInstaller.archive.readers",
            "PyInstaller.loader.pyimod01_archive",
        }
        self.assertEqual(module_issues(base | set(COMPONENT_SOURCES)), [])
        for name in (
            "license_manager.v2_signing",
            "activation_issuer.keys",
            "PIL.ImageTk",
            "PIL._imagingtk",
            "tkinter",
            "customtkinter",
            "lxml.etree",
            "docx",
            "tests.fixture",
            "commercial_activation",
            "licensing.v2_client",
        ):
            self.assertTrue(
                any(
                    i.startswith("forbidden-module:")
                    for i in module_issues(base | {name})
                )
            )
        self.assertIn(
            "missing-module:component_catalog",
            module_issues(base),
        )

    def test_nested_private_artifacts_paths_and_payloads_rejected(self):
        for name in (
            "nested/key.dpapi",
            "nested/activation.dat",
            "nested/test.edulic",
            "nested/customer.sqlite3",
            "nested/tessdata/por.traineddata",
        ):
            self.assertTrue(payload_issues(name, b"synthetic"))
        synthetic = b"-----BEGIN " + b"PRIVATE KEY-----\n" + b"A" * 64
        self.assertTrue(payload_issues("nested/innocent.bin", synthetic))
        self.assertTrue(
            payload_issues("module", b"C:\\Users\\fixture-user\\Desktop\\build")
        )
        self.assertEqual(payload_issues("module", b"public verification key"), [])

    def test_portable_names_require_the_current_or_legacy_layout(self):
        profile = select_build_profile("community")
        for name, valid in (
            (profile.output_directory, True),
            (profile.legacy_output_directory, True),
            ("EduDownloader-3.1.0-Commercial", False),
        ):
            with (
                self.subTest(name=name),
                tempfile.TemporaryDirectory() as temp,
                patch(
                    "validate_edition_distribution.find_distribution_issues",
                    return_value=[],
                ),
                patch(
                    "validate_edition_distribution.executable_version_issues",
                    return_value=[],
                ),
                patch(
                    "validate_edition_distribution.approved_ocr_tree",
                    return_value=True,
                ),
                patch(
                    "validate_edition_distribution.archive_contents",
                    side_effect=ValueError,
                ),
            ):
                root = Path(temp) / name
                root.mkdir()
                issues = find_edition_issues(root, profile)
                self.assertIn("frozen-archive-unreadable-or-incomplete", issues)
                self.assertEqual("edition-output-name-mismatch" not in issues, valid)

    def test_zip_extracts_required_empty_folders_and_preserves_files(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / select_build_profile("community").output_directory
            root.mkdir()
            (root / "Downloads").mkdir()
            (root / "Logs").mkdir()
            root.joinpath("data.txt").write_bytes(b"synthetic")
            archive = Path(temp) / "probe.zip"
            write_portable_zip(archive, root)
            self.assertEqual(zip_issues(archive, root), [])
            with zipfile.ZipFile(archive) as z:
                z.extractall(Path(temp) / "extracted")
            extracted = Path(temp) / "extracted" / root.name
            self.assertEqual((extracted / "data.txt").read_bytes(), b"synthetic")
            for name in ("Downloads", "Logs"):
                self.assertEqual(list((extracted / name).iterdir()), [])
            with zipfile.ZipFile(archive, "a") as z:
                z.writestr("private/admin.db", json.dumps({"synthetic": True}))
            self.assertEqual(zip_issues(archive, root), ["zip-members-mismatch"])

    def test_zip_requires_both_empty_entries_except_for_explicit_legacy_format(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "Program"
            (root / "Downloads").mkdir(parents=True)
            (root / "Logs").mkdir()
            (root / "data.txt").write_bytes(b"synthetic")
            archive = Path(temp) / "probe.zip"
            with zipfile.ZipFile(archive, "w") as z:
                z.write(root / "data.txt", "Program/data.txt")
            self.assertEqual(zip_issues(archive, root), ["zip-members-mismatch"])
            self.assertEqual(zip_issues(archive, root, legacy_file_only=True), [])
            with zipfile.ZipFile(archive, "a") as z:
                z.mkdir("Program/Downloads/")
            self.assertEqual(zip_issues(archive, root), ["zip-members-mismatch"])
            self.assertTrue(zip_issues(archive, root, legacy_file_only=True))
            with zipfile.ZipFile(archive, "a") as z:
                z.writestr("Program/Logs/", b"unexpected")
            self.assertEqual(zip_issues(archive, root), ["zip-directory-not-empty"])
            redirected = Path(temp) / "redirected.zip"
            with zipfile.ZipFile(redirected, "x") as z:
                z.mkdir("Program/Downloads/")
                z.mkdir("Program/Logs/")
                entry = zipfile.ZipInfo("Program/data.txt")
                entry.create_system = 3
                entry.external_attr = 0o120777 << 16
                z.writestr(entry, b"synthetic")
            self.assertEqual(zip_issues(redirected, root), ["zip-symlink"])

    def test_zip_refuses_missing_or_occupied_user_directories_before_writing(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "Program"
            (root / "Downloads").mkdir(parents=True)
            archive = Path(temp) / "probe.zip"
            with self.assertRaises(ValueError):
                write_portable_zip(archive, root)
            (root / "Logs").mkdir()
            (root / "Logs/user.txt").write_bytes(b"synthetic")
            with self.assertRaises(ValueError):
                write_portable_zip(archive, root)
            self.assertFalse(archive.exists())


if __name__ == "__main__":
    unittest.main()
