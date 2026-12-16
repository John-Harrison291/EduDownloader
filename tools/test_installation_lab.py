"""Fixtures inertes. O único script chamado com sucesso é o verificador de leitura."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
import zipfile

import prepare_installation_lab as lab


@unittest.skipUnless(os.name == "nt" and shutil.which("pwsh"), "PowerShell 7 x64")
class InstallationLabTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.out = self.root / "kit"
        self.old = self.fixture("old")
        self.new = self.fixture("new")

    def fixture(self, stage):
        root = self.root / stage
        portable = root / "dist/Programa"
        portable.mkdir(parents=True)
        (portable / "Downloads").mkdir()
        (portable / "Logs").mkdir()
        (portable / "EduDownloader.exe").write_bytes(stage.encode())
        (portable / "aviso.txt").write_bytes(b"fixture")
        setup = root / lab.setup_filename(stage)
        setup.write_bytes(b"not executable " + stage.encode())
        digest, size = lab.payload_identity(portable)
        archive = root / "Programa.zip"
        with zipfile.ZipFile(archive, "x") as z:
            for file in portable.iterdir():
                z.write(file, "Programa/" + file.name)
        proof = root / "evidence/composition.json"
        proof.parent.mkdir()
        proof.write_text(
            json.dumps(
                {
                    "source_inputs": {"installer/community.iss": "a" * 64},
                    "distribution": lab.inventory(portable),
                    "zip_size": archive.stat().st_size,
                    "zip_sha256": lab.sha256_file(archive),
                }
            )
        )
        (root / "instalador-qa.json").write_text(
            json.dumps(
                {
                    "classification": "QA_LOCAL",
                    "edition": "community",
                    "version": "3.0.0" if stage == "old" else "3.1.0",
                    "compiler": lab.COMPILER_VERSION,
                    "compiler_sha256": lab.COMPILER_SHA256,
                    "script_sha256": "a" * 64,
                    "composition_sha256": lab.sha256_file(proof),
                    "installer_bytes": setup.stat().st_size,
                    "installer_sha256": lab.sha256_file(setup),
                    "payload_sha256": digest,
                    "payload_bytes": size,
                }
            )
        )
        return portable, setup

    def test_reject_version_from_wrong_stage(self):
        for stage, files in (("new", self.new), ("old", self.old)):
            record = files[1].parent / "instalador-qa.json"
            data = json.loads(record.read_bytes())
            data["version"] = "3.0.0" if stage == "new" else "3.1.0"
            record.write_text(json.dumps(data))
            with self.assertRaises(ValueError):
                lab.measure(stage, *files)

    def verify(self, script="Confirm-InstallationPlan.ps1"):
        return subprocess.run(
            [
                "pwsh",
                "-NoProfile",
                "-NonInteractive",
                "-File",
                self.out / script,
                "-Lab",
                self.out,
                "-PlanSha256",
                lab.sha256_file(self.out / "installation-plan.json"),
            ],
            capture_output=True,
            timeout=30,
        )

    def test_portable_preflight_checks_folder_presence_and_changed_or_extra_files(self):
        portable, _ = self.new
        archive = self.root / "new/Programa.zip"
        proof = self.root / "new/evidence/composition.json"
        command = [
            "pwsh",
            "-NoProfile",
            "-NonInteractive",
            "-File",
            lab.TOOLS / "Confirm-Portable.ps1",
            "-Archive",
            archive,
            "-Composition",
            proof,
            "-CompositionSha256",
            lab.sha256_file(proof),
        ]

        def check(*args):
            return subprocess.run([*command, *args], capture_output=True, timeout=30)

        self.assertEqual(check().returncode, 0)
        with zipfile.ZipFile(archive) as z:
            z.extractall(self.out)
        extracted = self.out / portable.name
        result = check("-Extracted", extracted)
        self.assertEqual(result.returncode, 0, result.stderr)
        (extracted / "Logs").rmdir()
        self.assertIn(b"Faltam", check("-Extracted", extracted).stderr)
        (extracted / "Logs").mkdir()
        (extracted / "aviso.txt").write_bytes(b"altered")
        self.assertIn(b"SHA-256 divergente", check("-Extracted", extracted).stderr)
        (extracted / "aviso.txt").write_bytes(b"fixture")
        (extracted / "Downloads/sintetico.txt").write_bytes(b"extra")
        self.assertIn(b"Arquivo inesperado", check("-Extracted", extracted).stderr)
        archive.write_bytes(b"other")
        self.assertIn(b"SHA-256 divergente", check().stderr)

    def test_preflight_and_guest_guard(self):
        lab.prepare(self.out, self.old, self.new)
        result = self.verify()
        self.assertEqual(result.returncode, 0, result.stderr)
        blocked = self.verify("Test-Installation.ps1")
        self.assertNotEqual(blocked.returncode, 0)
        self.assertIn(b"Somente em convidado", blocked.stderr)
        (self.out / "new" / lab.FILENAME).write_bytes(b"other")
        self.assertNotEqual(self.verify().returncode, 0)

    def test_rejects_same_build_and_different_archive(self):
        with self.assertRaisesRegex(ValueError, "distintas"):
            lab.prepare(self.out, self.new, self.new)
        (self.root / "new/Programa.zip").write_bytes(b"other")
        with self.assertRaisesRegex(ValueError, "divergentes"):
            lab.prepare(self.out, self.old, self.new)
        self.assertFalse(self.out.exists())

    def test_tampered_receipt_and_forged_paths(self):
        lab.prepare(self.out, self.old, self.new)
        path = self.out / "installation-plan.json"
        plan = json.loads(path.read_bytes())
        plan["new"]["files"][0]["path"] = "../a.txt"
        path.write_text(json.dumps(plan))
        self.assertNotEqual(self.verify().returncode, 0)
        (self.out / "old/instalador-qa.json").write_text("{}")
        self.assertIn(b"SHA-256 divergente", self.verify().stderr)
