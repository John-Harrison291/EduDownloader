"""Testes offline da consolidação de notices do próximo candidato."""

from __future__ import annotations

import copy
import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path

import notice_delivery
from tests.git_fixture import clone_with_autocrlf, commit, git, new_repository


PROJECT_DIR = Path(__file__).resolve().parents[1]
TEXT_NORMALIZED_DELIVERY_PATHS = ()
BYTE_CANONICAL_AUTHORITY_PATHS = (
    "docs/compliance/deno/DENO_THIRD_PARTY_INVENTORY.json",
    "docs/compliance/deno/DENO_THIRD_PARTY_NOTICES.txt",
    "docs/compliance/notices/NOTICE_DELIVERY_INVENTORY.json",
)


class NoticeDeliveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.project_root = PROJECT_DIR
        cls.inventory = json.loads(
            notice_delivery.INVENTORY_PATH.read_text(encoding="utf-8")
        )

    @classmethod
    def _byte_canonical_notice_paths(cls) -> tuple[str, ...]:
        text_normalized = set(TEXT_NORMALIZED_DELIVERY_PATHS)
        delivered = {
            f"Licencas/{item['path']}" for item in cls.inventory["delivery_artifacts"]
        }
        return tuple(
            sorted(
                (delivered - text_normalized) | set(BYTE_CANONICAL_AUTHORITY_PATHS),
                key=str.casefold,
            )
        )

    def test_notice_attributes_cover_exact_byte_canonical_set(self):
        paths = self._byte_canonical_notice_paths()
        optional = (
            *TEXT_NORMALIZED_DELIVERY_PATHS,
            "docs/compliance/notices/NOTICE_DELIVERY_CONSOLIDATION.md",
        )
        with tempfile.TemporaryDirectory() as temp:
            repo = Path(temp) / "source"
            new_repository(repo)
            shutil.copyfile(PROJECT_DIR / ".gitattributes", repo / ".gitattributes")
            output = git(repo, "check-attr", "text", "--", *paths, *optional)
        attrs = dict(line.split(": ", 2)[::2] for line in output.decode().splitlines())
        self.assertTrue(all(attrs[path] == "unset" for path in paths))
        self.assertTrue(all(attrs[path] == "unspecified" for path in optional))

    def test_byte_canonical_notice_worktree_matches_inventory(self):
        for item in self.inventory["delivery_artifacts"]:
            with self.subTest(path=item["path"]):
                data = (PROJECT_DIR / "Licencas" / item["path"]).read_bytes()
                self.assertEqual(len(data), item["size_bytes"])
                self.assertEqual(notice_delivery.sha256_bytes(data), item["sha256"])

    @unittest.skipUnless(os.name == "nt", "autocrlf regression is Windows-specific")
    def test_autocrlf_checkout_preserves_and_validates_canonical_notices(self):
        if shutil.which("git") is None:
            self.skipTest("Git indisponível")
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "Fonte de avisos"
            checkout = root / "Checkout Educação com espaços"
            new_repository(source)
            # Keep the whole legal source layout used by find_issues, with no
            # repository metadata or personal files from the host.
            from build_editions import source_inventory

            paths = tuple(
                name
                for name in source_inventory(PROJECT_DIR)
                if name.startswith(("docs/", "Licencas/"))
                or name == "ui_qt/fonts/OFL.txt"
                or name == ".gitattributes"
            )
            for name in paths:
                destination = source / name
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(PROJECT_DIR / name, destination)

            index = source / "Licencas/THIRD_PARTY_NOTICES.txt"
            preserved = index.read_bytes()
            index.write_bytes(b"Legacy notice fixture.\n")
            git(source, "add", "--", *paths)
            commit(source, root, "legacy notice fixture")
            self.assertTrue(notice_delivery.find_issues(source))

            index.write_bytes(preserved)
            git(source, "add", "--", "Licencas/THIRD_PARTY_NOTICES.txt")
            commit(source, root, "canonical notice fixture")
            clone_with_autocrlf(source, checkout)
            for name in self._byte_canonical_notice_paths():
                data = (checkout / name).read_bytes()
                self.assertEqual(data, (PROJECT_DIR / name).read_bytes(), name)
                self.assertEqual(data, git(checkout, "show", f"HEAD:{name}"), name)
            self.assertEqual(notice_delivery.find_issues(checkout), [])

    def _temporary_project(self) -> tuple[tempfile.TemporaryDirectory[str], Path]:
        temporary = tempfile.TemporaryDirectory()
        root = Path(temporary.name)
        shutil.copytree(self.project_root / "Licencas", root / "Licencas")
        (root / "ui_qt/fonts").mkdir(parents=True)
        shutil.copyfile(
            self.project_root / "ui_qt/fonts/OFL.txt", root / "ui_qt/fonts/OFL.txt"
        )
        composition_dir = root / "docs" / "compliance" / "notices"
        composition_dir.mkdir(parents=True)
        shutil.copyfile(
            notice_delivery.R2_COMPOSITION_PATH,
            composition_dir / "NOTICE_BASELINE.json",
        )
        inventory_dir = root / "docs" / "compliance" / "notices"
        inventory_dir.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(
            notice_delivery.INVENTORY_PATH,
            inventory_dir / "NOTICE_DELIVERY_INVENTORY.json",
        )
        deno_dir = root / "docs" / "compliance" / "deno"
        deno_dir.mkdir(parents=True)
        shutil.copyfile(
            self.project_root
            / "docs"
            / "compliance"
            / "deno"
            / "DENO_THIRD_PARTY_NOTICES.txt",
            deno_dir / "DENO_THIRD_PARTY_NOTICES.txt",
        )
        base = Path("docs/compliance")
        wheel = base / "python/PYTHON_WHEEL_PROVENANCE.json"
        (root / wheel.parent).mkdir()
        shutil.copyfile(self.project_root / wheel, root / wheel)
        record = "DENO_THIRD_PARTY_INVENTORY.json"
        shutil.copyfile(self.project_root / base / "deno" / record, deno_dir / record)
        for name in ("DENO_CREDITS.json", "RUNTIME_INPUTS.json"):
            shutil.copyfile(
                self.project_root / base / "notices" / name, inventory_dir / name
            )
        shutil.copytree(self.project_root / base / "licenses", root / base / "licenses")
        return temporary, root

    def test_deno_supplement_covers_all_fifteen_and_rejects_changes(self) -> None:
        temp, root = self._temporary_project()
        self.addCleanup(temp.cleanup)
        base = root / "docs/compliance"
        raw = notice_delivery._deno_supplement(base)
        self.assertEqual(raw.count("Cargo license = "), 15)
        self.assertEqual(raw.count("https://raw.githubusercontent.com/spdx/"), 4)
        self.assertIn("Copyright 2018-2025 the Deno authors.", raw)
        for path in (
            base / "licenses/spdx-reference/text/MIT.txt",
            base / "notices/DENO_CREDITS.json",
            base / "deno/DENO_THIRD_PARTY_INVENTORY.json",
        ):
            before = path.read_bytes()
            path.write_bytes(before + b" ")
            self.assertIn(
                "deno-notice-supplement-unavailable-or-modified",
                notice_delivery.find_issues(root),
            )
            path.write_bytes(before)

    def test_runtime_inputs_and_outputs_are_pinned(self) -> None:
        temp, root = self._temporary_project()
        self.addCleanup(temp.cleanup)
        for name in (
            "docs/compliance/notices/RUNTIME_INPUTS.json",
            "Licencas/Qt/AVISOS.txt",
            "Licencas/CPYTHON_RUNTIME_NOTICES.txt",
            "Licencas/CRYPTOGRAPHY_CFFI_THIRD_PARTY_NOTICES.txt",
        ):
            path = root / name
            raw = path.read_bytes()
            path.write_bytes(raw + b" ")
            self.assertIn(
                "runtime-notice-or-authority-mismatch",
                notice_delivery.find_issues(root),
            )
            path.write_bytes(raw)

    def test_runtime_notices_reject_unrelated_locks(self) -> None:
        temp, root = self._temporary_project()
        self.addCleanup(temp.cleanup)
        path = root / "docs/compliance/python/PYTHON_WHEEL_PROVENANCE.json"
        original = json.loads(path.read_bytes())
        for row in (
            "cryptography",
            "cffi",
            "pyside6-essentials",
            "shiboken6",
            "CPython",
        ):
            data = copy.deepcopy(original)
            if row == "CPython":
                data["target"]["python_version"] = "3.14.6"
            else:
                next(x for x in data["packages"] if x["distribution"] == row)[
                    "sha256"
                ] = "0" * 64
            path.write_bytes(notice_delivery.canonical_json_bytes(data))
            with self.subTest(row=row), self.assertRaises(ValueError):
                notice_delivery._check_runtime_notices(root)

    def test_ijg_link_matches_vendor_text_only_in_source(self) -> None:
        temp, root = self._temporary_project()
        with temp:
            original = root / "Licencas" / notice_delivery.IJG_ORIGINAL
            readme = root / "Licencas" / notice_delivery.IJG_README
            link = original.with_suffix(".md").read_text(encoding="utf-8")
            self.assertIn("[README.ijg](README.ijg)", link)
            self.assertEqual(readme.read_bytes(), original.read_bytes())
            delivered = {item["path"] for item in self.inventory["delivery_artifacts"]}
            self.assertIn(notice_delivery.IJG_ORIGINAL, delivered)
            self.assertNotIn(notice_delivery.IJG_README, delivered)
            self.assertEqual(notice_delivery.find_issues(root), [])
            readme.write_bytes(b"!" + original.read_bytes()[1:])
            self.assertIn("ijg-source-copy-mismatch", notice_delivery.find_issues(root))

    def test_current_delivery_tree_is_valid(self) -> None:
        self.assertEqual(notice_delivery.find_issues(), [])

    def test_candidate_staging_copies_only_the_exact_allowlist(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_dir:
            candidate = Path(temporary_dir) / "EduDownloader-Portable"
            candidate.mkdir()
            notice_delivery.stage_candidate_delivery(candidate)

            issues = notice_delivery.find_candidate_delivery_issues(candidate)
            actual = {
                path.relative_to(candidate / "Licencas").as_posix()
                for path in (candidate / "Licencas").rglob("*")
                if path.is_file()
            }

        self.assertEqual(issues, [])
        self.assertEqual(
            actual, {item["path"] for item in self.inventory["delivery_artifacts"]}
        )

    def test_candidate_delivery_fails_closed_for_missing_extra_or_changed_file(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as temporary_dir:
            candidate = Path(temporary_dir) / "EduDownloader-Portable"
            candidate.mkdir()
            notice_delivery.stage_candidate_delivery(candidate)
            (candidate / "Licencas" / "Qt/LGPL-3.0.txt").unlink()
            (candidate / "Licencas" / "MICROSOFT_RUNTIME_NOTICE.txt").write_text(
                "alterado", encoding="utf-8"
            )
            (candidate / "Licencas" / "INTERNAL_PROVENANCE.json").write_text(
                "{}\n", encoding="utf-8"
            )
            issues = notice_delivery.find_candidate_delivery_issues(candidate)

        self.assertIn("candidate-delivery-artifact-missing:Qt/LGPL-3.0.txt", issues)
        self.assertIn(
            "candidate-delivery-artifact-mismatch:MICROSOFT_RUNTIME_NOTICE.txt",
            issues,
        )
        self.assertIn(
            "candidate-unexpected-license-artifact:INTERNAL_PROVENANCE.json", issues
        )

    def test_physical_delivery_does_not_erase_partial_identity_or_review(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_dir:
            candidate = Path(temporary_dir) / "EduDownloader-Portable"
            candidate.mkdir()
            notice_delivery.stage_candidate_delivery(candidate)
            record = notice_delivery.candidate_delivery_record(candidate)

        families = {item["component"]: item for item in record["families"]}
        self.assertEqual(
            record["physical_delivery_status"], "COMPLETE_FOR_D14A_ALLOWLIST"
        )
        self.assertEqual(record["notice_identity_set"], "PARTIAL")
        self.assertEqual(families["Deno"]["notice_delivery"], "DELIVERED")
        self.assertIn("15_UPSTREAM_TEXT_GAPS", families["Deno"]["notice_identity"])
        self.assertIn(
            "QT_6_12_1_PATCHED_SOURCE_AND_BINDINGS",
            families["Qt for Python"]["notice_identity"],
        )

    def test_corrected_license_metadata_and_freetype_credit_are_delivered(self) -> None:
        families = {item["component"]: item for item in self.inventory["families"]}
        self.assertIn(
            "runtime hooks Apache-2.0",
            families["PyInstaller and hooks"]["license_identity"],
        )
        self.assertIn(
            "cryptography Apache-2.0 OR BSD-3-Clause",
            families["cffi and cryptography closure"]["license_identity"],
        )
        self.assertIn(
            "pypdf BSD-3-Clause",
            families["Other Python runtime packages"]["license_identity"],
        )
        index = (self.project_root / "Licencas" / "THIRD_PARTY_NOTICES.txt").read_text(
            encoding="utf-8"
        )
        self.assertIn(
            "This software is based in part of the work of the FreeType Team.",
            index,
        )

    def test_runtime_to_notice_coverage_is_exact(self) -> None:
        composition = json.loads(
            notice_delivery.R2_COMPOSITION_PATH.read_text(encoding="utf-8")
        )
        self.assertEqual(notice_delivery._composition_issues(composition), [])
        families = {item["component"]: item for item in self.inventory["families"]}
        self.assertEqual(
            families["Microsoft Visual C++ Runtime"]["distributed_material"], []
        )
        self.assertEqual(families["Qt for Python"]["version"], "6.12.1")
        self.assertNotIn("CustomTkinter", families)
        self.assertIn(
            "pyinstaller-hooks-contrib",
            families["PyInstaller and hooks"]["runtime_components"],
        )
        self.assertEqual(
            families["cffi and cryptography closure"]["runtime_components"],
            ["cffi", "cryptography"],
        )
        self.assertEqual(families["Pillow"]["version"], "13.0.0")
        self.assertIn("PILLOW_SBOM.cdx.json", families["Pillow"]["delivery_artifacts"])
        self.assertEqual(families["pypdfium2/PDFium"]["version"], "5.12.1")
        self.assertEqual(families["yt-dlp"]["version"], "2026.12.12")

    def test_missing_notice_fails_closed(self) -> None:
        temporary, root = self._temporary_project()
        self.addCleanup(temporary.cleanup)
        (root / "Licencas" / "Qt/LGPL-3.0.txt").unlink()
        issues = notice_delivery.find_issues(root)
        self.assertTrue(
            any("delivery-artifact-unavailable" in issue for issue in issues), issues
        )

    def test_wrong_version_fails_closed(self) -> None:
        mutated = copy.deepcopy(self.inventory)
        microsoft = next(
            item
            for item in mutated["families"]
            if item["component"] == "Microsoft Visual C++ Runtime"
        )
        microsoft["version"] = "0.0.0.0"
        self.assertIn(
            "notice-delivery-inventory-content-mismatch",
            notice_delivery.find_issues(inventory_override=mutated),
        )

    def test_unexpected_compliance_artifact_fails_closed(self) -> None:
        temporary, root = self._temporary_project()
        self.addCleanup(temporary.cleanup)
        (root / "Licencas" / "INTERNAL_PROVENANCE.json").write_text(
            "{}\n", encoding="utf-8", newline="\n"
        )
        self.assertIn(
            "unexpected-license-artifact:INTERNAL_PROVENANCE.json",
            notice_delivery.find_issues(root),
        )

    def test_deno_spdx_and_upstream_texts_remain_distinct(self) -> None:
        self.assertEqual(notice_delivery._deno_inventory_issues(self.project_root), [])
        deno = (
            self.project_root / "Licencas" / "deno" / "DENO_THIRD_PARTY_NOTICES.txt"
        ).read_text(encoding="utf-8")
        self.assertIn("SPDX_CANONICAL_REFERENCE_TEXT", deno)
        self.assertIn("upstream_license_text: ABSENT", deno)
        self.assertIn("upstream_license_text: PARTIAL", deno)
        family = next(
            item for item in self.inventory["families"] if item["component"] == "Deno"
        )
        self.assertEqual(family["delivery_status"], "PARTIAL_PREPARED_NOT_DELIVERED")

    def test_qt_notice_and_dynamic_library_terms_are_delivered(self) -> None:
        family = next(
            f for f in self.inventory["families"] if f["component"] == "Qt for Python"
        )
        self.assertEqual(family["version"], "6.12.1")
        self.assertIn("Qt/LGPL-3.0.txt", family["delivery_artifacts"])
        notice = (self.project_root / "Licencas/Qt/AVISOS.txt").read_text("utf-8")
        self.assertIn("bibliotecas modificadas compatíveis", notice)
        self.assertIn("qtbase/util/gradientgen • webgradients", notice)
        self.assertIn("Copyright (c) 2017 itmeo", notice)

    def test_current_bundles_match_source_information(self) -> None:
        notice = (self.project_root / "Licencas" / "FFMPEG_BTBN_NOTICE.txt").read_text(
            encoding="utf-8"
        )
        self.assertIn("Provedor ativo: BtbN/FFmpeg-Builds", notice)
        self.assertIn("LGPL-3.0-or-later", notice)
        source = (
            self.project_root / "Licencas" / "THIRD_PARTY_SOURCE_INFORMATION.txt"
        ).read_text(encoding="utf-8")
        self.assertIn(
            "EF0F2DA9AD3EE091F10F24E40F5DBBA2C3386AF8DEAA4D27C209DF7D2C9E7887", source
        )
        self.assertIn(
            "CA5048893E1120CB2EAC1E53C223B6C952A269D5DAE50BA1726F328A6665A1FE", source
        )
        for expected in (
            "EduDownloader-ThirdParty-Source-yt-dlp-2026.12.12.zip",
            "EduDownloader-ThirdParty-Source-Deno-2.9.5-COMPLETE.zip",
            "EduDownloader-ThirdParty-Source-FFmpeg-BtbN-8.1.4-41-shared.zip",
        ):
            self.assertIn(expected, source)

    def test_rendering_and_inventory_are_deterministic(self) -> None:
        sections = (("B", "dois  \r\n"), ("A", "um\n"))
        first = notice_delivery.render_consolidated_notice("T", sections)
        self.assertEqual(
            first, notice_delivery.render_consolidated_notice("T", sections)
        )
        self.assertNotIn(b"\r", first)
        self.assertNotIn(b"dois  \n", first)
        self.assertEqual(
            notice_delivery.canonical_json_bytes(notice_delivery.build_inventory()),
            notice_delivery.INVENTORY_PATH.read_bytes(),
        )


if __name__ == "__main__":
    unittest.main()
