"""Limites da montagem de produção. Fixtures locais, sem chamar compiladores."""

from __future__ import annotations

import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import build_editions
from edition_profiles import select_build_profile
import production_contract as pc
from validate_edition_distribution import edition_classification


class ProductionContractTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.identity = {"tree": "synthetic", "version": "test", "products": ["test"]}
        self.proof = self.root / "example.md"
        self.proof.write_bytes(b"test only")
        self.decision = self.root / "decisao.json"
        self.record = {
            "operation": "test-only",
            "binding": self.identity,
            "reviewer": "fixture",
            "documents": {"example": pc.digest(self.proof)},
        }

    def write_decision(self):
        raw = pc.canonical(self.record)
        self.decision.write_bytes(raw)
        return hashlib.sha256(raw).hexdigest()

    def check(self, pin, operation="test-only"):
        pc.check_decision(self.root, pin, self.identity, operation, ("example",))

    def test_reference_and_evidence_are_independent(self):
        pin = self.write_decision()
        self.check(pin)
        for invalid in ("", "0" * 64, pin + "\n", None):
            with self.subTest(pin=invalid), self.assertRaises(ValueError):
                self.check(invalid)
        self.decision.write_bytes(self.decision.read_bytes() + b"\n")
        with self.assertRaises(ValueError):
            self.check(pin)
        self.write_decision()
        self.proof.write_bytes(b"changed")
        with self.assertRaises(ValueError):
            self.check(pin)
        self.proof.unlink()
        with self.assertRaises(OSError):
            self.check(pin)

    def test_different_operation_identity_and_missing_proof_fail(self):
        with self.assertRaises(ValueError):
            self.check(self.write_decision(), "accept-local-artifacts")
        for override in [
            {"binding": {**self.identity, "tree": "changed"}},
            {"documents": {}},
            {"reviewer": "  "},
            {"bypass": True},
        ]:
            with self.subTest(override=override), self.assertRaises(ValueError):
                with patch.dict(self.record, override):
                    self.check(self.write_decision())
        self.proof.write_bytes(b"")
        self.record["documents"]["example"] = pc.digest(self.proof)
        with self.assertRaises(ValueError):
            self.check(self.write_decision())

    def test_ambiguous_json_fails(self):
        for raw in (b"[]", b'{"a":{"x":1,"x":2}}', b'{"a":NaN}'):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                pc.strict(raw)

    def test_no_switch_or_reused_output(self):
        output = self.root / "new"
        with self.assertRaises(ValueError):
            pc.permit(True, self.root)
        with patch("build_editions.subprocess.run") as run:
            for dest in (output, self.root):
                with self.assertRaises((ValueError, RuntimeError)):
                    build_editions.run_build(
                        "community",
                        inputs_root=self.root,
                        output_root=dest,
                        production_review=True,
                    )
            run.assert_not_called()
        self.assertFalse(output.exists())

    def test_review_rejects_different_inputs(self):
        review = pc.Review(self.root, self.root, self.root, "a" * 64)
        with (
            self.assertRaises(ValueError),
            patch("production_contract.binding") as planned,
        ):
            pc.permit(review, self.root.parent)
        planned.assert_not_called()

    def test_incomplete_sources_and_inputs_are_rejected(self):
        with self.assertRaises(ValueError):
            pc.material_identity(self.root)
        with self.assertRaises(ValueError):
            pc.evaluate_inputs(self.root)

    def test_qa_receipt_and_readme_cannot_be_relabelled(self):
        profile = select_build_profile("community")
        qa = {
            "profile": profile.as_contract(),
            "classification": edition_classification(profile),
        }
        readme = self.root / "README.txt"
        qa_line = "Cópia de avaliação. Distribuição ainda não autorizada."
        readme.write_text("a\nb\n" + qa_line, encoding="utf-8")
        pc.validate_qa_record(qa, self.root)
        with self.assertRaises(ValueError):
            pc.validate_record(qa, self.identity)
        with self.assertRaises(ValueError):
            pc.validate_qa_record({**qa, "production": {}}, self.root)
        with self.assertRaises(ValueError):
            pc.check_readme(self.root, True)
        readme.write_text("a\nb\n" + pc.PRODUCTION_NOTE, encoding="utf-8")
        pc.check_readme(self.root, True)
        with self.assertRaises(ValueError):
            pc.validate_qa_record(qa, self.root)
        readme.write_text(
            "a\nb\n" + pc.PRODUCTION_NOTE + "\n" + qa_line, encoding="utf-8"
        )
        with self.assertRaises(ValueError):
            pc.check_readme(self.root, True)

    def test_composition_requires_every_gate_and_exact_identity(self):
        steps = [{"step": name, "exit_code": 0} for name in pc.STEPS]
        sources = {"sample": "hash"}
        manifest = {
            "production": self.identity,
            "classification": pc.BUILD_CLASS,
            "profile": pc.production_profile(),
            "steps": steps,
            "source_inputs": sources,
            "visual_check": "PENDING",
            "frozen_smoke": "PENDING",
            "zip_size": 1,
            "zip_sha256": "A" * 64,
            "distribution": {"file": "sample"},
        }
        with patch("build_editions.source_inventory", return_value=sources):
            pc.validate_record(manifest, self.identity)
            for change in [
                {"profile": {**manifest["profile"], "public_release_allowed": True}},
                {"classification": "QA_LOCAL"},
                {"steps": steps[:-1]},
                {"steps": [{**steps[0], "exit_code": False}, *steps[1:]]},
                {"steps": [*steps[:-1], {**steps[-1], "exit_code": 1}]},
                {"source_inputs": {}},
                {"approved_app": {}},
                {"frozen_smoke": "passed"},
                {"production": {}},
            ]:
                with self.subTest(keys=list(change)), self.assertRaises(ValueError):
                    pc.validate_record({**manifest, **change}, self.identity)

    def test_every_offered_source_has_an_identity_and_notice(self):
        files = {}
        assets = []
        lines = []
        for pos, label in enumerate(
            ("yt-dlp", "Deno", "FFmpeg/FFprobe BtbN", "Qt", "GnuPG/MSYS")
        ):
            name = f"source-{pos}.zip"
            value = pc.fingerprint(name)
            inventory = pc.fingerprint([name])
            files[name] = value
            assets.append((label, name, 7, value, inventory))
            lines.append(" ".join((name, value, inventory)))
        notice = "\n".join(lines)
        pc.check_assets(files, tuple(assets), notice)
        for names, rows, text in [
            (files, assets[:-1], notice),
            ({**files, "extra": "other"}, assets, notice),
            ({**files, "source-2.zip": "0" * 64}, assets, notice),
            (files, assets, "\n".join(lines[:-1])),
        ]:
            with self.assertRaises(ValueError):
                pc.check_assets(names, tuple(rows), text)

    def test_directory_covers_nested_files_and_rejects_traversal(self):
        folder = self.root / "one"
        folder.mkdir()
        (folder / "two.txt").write_bytes(b"1234")
        self.assertEqual(
            pc.directory(self.root),
            {
                "one/two.txt": hashlib.sha256(b"1234").hexdigest(),
                "example.md": pc.digest(self.proof),
            },
        )
        with self.assertRaises(ValueError):
            pc.ordinary(folder / ".." / "example.md")

    def test_gate_list_matches_build_sequence(self):
        import ast
        import inspect

        tree = ast.parse(inspect.getsource(build_editions.run_build))
        steps = [
            node.value.args[0].value
            for node in sorted(
                ast.walk(tree.body[0]), key=lambda n: getattr(n, "lineno", 0)
            )
            if isinstance(node, ast.Expr)
            and isinstance(node.value, ast.Call)
            and isinstance(node.value.func, ast.Name)
            and node.value.func.id == "run"
        ]
        self.assertEqual(steps, pc.STEPS)
        self.assertEqual(steps[steps.index("wheel-integrity") + 1], "qt-runtime")

    def test_pair_receipt_is_bound_to_the_actual_zip_setup_and_payload(self):
        import sys
        from validate_edition_distribution import write_portable_zip

        with patch.object(sys, "path", [str(pc.REPO / "tools"), *sys.path]):
            import build_production as prod

        run = self.root / "build" / "community-test"
        portable = run / "dist" / select_build_profile("community").output_directory
        setup = self.root / "setup" / prod.installer.FILENAME
        for folder in (
            portable / "Downloads",
            portable / "Logs",
            run / "evidence",
            setup.parent,
        ):
            folder.mkdir(parents=True)
        (portable / "README.txt").write_text(
            "a\nb\n" + pc.PRODUCTION_NOTE, encoding="utf-8"
        )
        (portable / "EduDownloader.exe").write_bytes(b"not executable")
        setup.write_bytes(b"synthetic setup")
        zip_path = run / (portable.name + ".zip")
        write_portable_zip(zip_path, portable)
        proof = run / "evidence" / "composition.json"
        prod.write_new(
            proof,
            {
                "production": self.identity,
                "classification": pc.BUILD_CLASS,
                "profile": pc.production_profile(),
                "steps": [{"step": k, "exit_code": 0} for k in pc.STEPS],
                "source_inputs": {"sample": "test"},
                "visual_check": "PENDING",
                "frozen_smoke": "PENDING",
                "zip_size": zip_path.stat().st_size,
                "zip_sha256": pc.digest(zip_path).upper(),
                "distribution": {"fixture": True},
            },
        )
        content, size = prod.installer.payload_identity(portable)
        receipt = setup.parent / "instalador-producao.json"
        prod.write_new(
            receipt,
            {
                "classification": pc.BUILD_CLASS,
                "edition": "community",
                "production": self.identity,
                "version": pc.APP_VERSION,
                "compiler": prod.installer.COMPILER_VERSION,
                "compiler_sha256": prod.installer.COMPILER_SHA256,
                "composition_sha256": pc.digest(proof),
                "script_sha256": pc.digest(prod.installer.SOURCE / "community.iss"),
                "payload_sha256": content,
                "payload_bytes": size,
                "installer_sha256": pc.digest(setup),
                "installer_bytes": setup.stat().st_size,
            },
        )
        with (
            patch("build_editions.source_inventory", return_value={"sample": "test"}),
            patch.object(
                prod.installer,
                "verify_payload",
                side_effect=prod.installer.payload_identity,
            ),
            patch.object(
                prod.inventory_tools,
                "artifacts",
                return_value=({}, {"composition_sha256": pc.digest(proof)}),
            ),
            patch.object(prod.inventory_tools, "sources", return_value={}),
        ):
            pair, _ = prod.verify_pair(portable, setup, self.identity)
            self.assertEqual(pair["installer_sha256"], pc.digest(setup))
            for item in (
                setup,
                zip_path,
                portable / "EduDownloader.exe",
                proof,
                receipt,
            ):
                saved = item.read_bytes()
                item.write_bytes(saved + b"x")
                with self.subTest(name=item.name), self.assertRaises(ValueError):
                    prod.verify_pair(portable, setup, self.identity)
                item.write_bytes(saved)
