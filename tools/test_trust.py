"""Controles de proveniência, allowlist de assinatura e vinculação do PE."""

import base64
import hashlib
import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

import check_signed as check
import trust_inventory as inventory
import prepare_signed_payload as derived
import probe_uninstaller as probe
from prepare_release_inputs import _stage_ytdlp, extract_inputs


def pe(signed=False):
    data = bytearray(512)
    data[:2] = b"MZ"
    struct.pack_into("<I", data, 60, 64)
    data[64:68] = b"PE\0\0"
    struct.pack_into("<H", data, 84, 240)
    struct.pack_into("<H", data, 88, 0x20B)
    struct.pack_into("<I", data, 196, 16)
    if signed:
        struct.pack_into("<I", data, 152, 1)
        struct.pack_into("<II", data, 232, 512, 144)
        data += struct.pack("<IHH", 144, 0x200, 2) + b"\x30\x81\x80" + bytes(133)
    return data


class TrustTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        (root / "return").mkdir()
        self.source = root / "EduDownloader.exe"
        self.target = root / "return" / self.source.name
        self.source.write_bytes(pe())
        self.target.write_bytes(pe(True))

    def test_signed_derivation_preserves_every_other_file(self):
        app = {"path": "EduDownloader.exe", "sha256": "1" * 64, "size": 90}
        other = {"path": "deno.exe", "sha256": "5" * 64, "size": 70}
        signed = {**app, "sha256": "2" * 64, "size": 200}
        proof = {"sha256": signed["sha256"], "input_sha256": app["sha256"]}
        before = {"files": [app, other]}
        derived.validate_delta(before, {"files": [signed, other]}, proof)
        for files in (
            [app, other],
            [signed],
            [signed, other, other],
            [signed, other, {**other, "path": "extra.exe"}],
            [signed, {**other, "sha256": "7" * 64}],
            [{**signed, "sha256": "3" * 64}, other],
        ):
            with self.assertRaises(check.signing.SigningError):
                derived.validate_delta(before, {"files": files}, proof)

    def test_derivation_rejects_wrong_receipt_before_verifying_signature(self):
        root = self.source.parent
        portable = root / "source/dist/test"
        portable.mkdir(parents=True)
        receipt = root / "source/evidence/composition.json"
        receipt.parent.mkdir()
        receipt.write_bytes(b"{}")
        with (
            patch.object(derived, "verify") as verify,
            self.assertRaises(check.signing.SigningError),
        ):
            derived.prepare(
                portable,
                root / "new",
                "0" * 64,
                self.target,
                "0" * 64,
                "X",
                "A" * 40,
                None,
            )
        verify.assert_not_called()
        self.assertFalse((root / "new").exists())

    def test_synthetic_derivation_has_its_own_inventory_and_archive(self):
        # Somente para o contrato de transporte, sem autenticar ou gerar assinatura.
        base = self.source.parent
        original = base / "original/dist/Test"
        original.mkdir(parents=True)
        (original / "Downloads").mkdir()
        (original / "Logs").mkdir()
        (original / self.source.name).write_bytes(self.source.read_bytes())
        (original / "asset.txt").write_bytes(b"preservado")
        receipt = base / "original/evidence/composition.json"
        receipt.parent.mkdir()
        inventory.dump(
            receipt,
            {
                "distribution": derived.inventory(original),
                "source_inputs": {"sample": "0" * 64},
                "steps": [],
            },
        )
        proof = {
            "input_sha256": check.digest(self.source),
            "sha256": check.digest(self.target),
        }
        out = base / "derived"
        with (
            patch.object(derived, "verify", return_value=proof),
            patch.object(derived, "artifacts"),
            patch.object(
                derived, "verify_payload", side_effect=[("old", 521), ("new", 665)]
            ),
        ):
            value = derived.prepare(
                original,
                out,
                check.digest(receipt),
                self.target,
                proof["input_sha256"],
                "P",
                "A" * 40,
                None,
            )
        self.assertEqual(value, "new")
        record = json.loads((out / "evidence/composition.json").read_bytes())
        self.assertEqual(record["original_receipt_sha256"], check.digest(receipt))
        self.assertEqual(record["zip_sha256"], check.digest(out / "Test.zip").upper())
        self.assertEqual(record["distribution"], derived.inventory(out / "dist/Test"))
        self.assertEqual(record["source_inputs"], {"sample": "0" * 64})
        self.assertEqual(
            check.digest(original / self.source.name), proof["input_sha256"]
        )
        self.assertEqual(derived.zip_issues(out / "Test.zip", out / "dist/Test"), [])

    def test_inno_probe_is_separate_and_cannot_inherit_a_signing_profile(self):
        src, dest = Path("source"), Path("intermediate")
        self.assertNotIn(probe.STUB_NAME, check.ALLOWED)
        result = probe.probe_script("[Setup]\nAppName=EduDownloader\n", src, dest)
        self.assertIn("SignedUninstaller=yes", result)
        self.assertIn("SignedUninstallerDir=intermediate", result)
        for raw in (
            "",
            "[Setup]\n[Setup]\n",
            "[Setup]\nSignTool=custom",
            "[Setup]\nSignedUninstaller=no",
            "[Setup]\nSourceDir=other",
        ):
            with self.assertRaises(ValueError):
                probe.probe_script(raw, src, dest)
        with self.assertRaises(ValueError):
            probe.probe_script("[Setup]\n", Path("{app}"), dest)

    def test_compare_rejects_non_signature_changes(self):
        self.assertEqual(check.compare_payload(self.source, self.target), (520, 131))
        for index in [0, 152 + 4, 230, 232, 444, -1]:
            value = pe(True)
            value[index] ^= 1
            self.target.write_bytes(value)
            with (
                self.subTest(index=index),
                self.assertRaises(check.signing.SigningError),
            ):
                check.compare_payload(self.source, self.target)

    def test_wrong_build_and_external_names_are_rejected_before_windows(self):
        for name in ["deno.exe", "yt-dlp.exe", "ffmpeg.exe", "EduDownloader.exe"]:
            source = self.source.with_name(name)
            source.write_bytes(pe())
            with (
                self.assertRaises(check.signing.SigningError),
                patch.object(check.signing, "inspect_signature") as inspect,
            ):
                check.verify(source, self.target, "0" * 64, "X", "A" * 40, None)
            inspect.assert_not_called()

    def test_no_weak_digest_or_wrong_eku(self):
        cert = "A" * 40
        source = {
            "product": "EduDownloader",
            "product_version": check.signing.APP_VERSION,
            "status": "NotSigned",
        }
        cms = {
            "indirect_data": base64.b64encode(
                bytes.fromhex(
                    "3041300c060a2b06010401823702010f3031300d060960864801650304020105000420"
                )
                + bytes(32)
            ).decode("ascii"),
            "digest": check.SHA256_OID,
            "code_signing": True,
            "thumbprint": cert,
            "content_type": "1.3.6.1.4.1.311.2.1.4",
        }
        with (
            patch.object(
                check.signing,
                "verify_signature",
                return_value={**source, "status": "Valid"},
            ) as trust,
            patch.object(check.signing, "inspect_signature", return_value=source),
            patch.object(
                check.signing, "_powershell_json", return_value=cms
            ) as details,
        ):
            args = (
                self.source,
                self.target,
                hashlib.sha256(pe()).hexdigest(),
                "CN=TEST",
                cert,
                self.source,
            )
            result = check.verify(*args)
            self.assertTrue(trust.call_args.kwargs["require_timestamp"])
            self.assertEqual(result["sha256"], check.digest(self.target))
            for delta in (
                {"digest": "sha1"},
                {"indirect_data": "broken"},
                {"indirect_data": cms["indirect_data"] + "AA=="},
                {"code_signing": False},
                {"thumbprint": "B" * 40},
                {"content_type": "invalid"},
            ):
                details.return_value = {**cms, **delta}
                with self.assertRaises(check.signing.SigningError):
                    check.verify(*args)

    def test_inno_padding_is_accepted_only_on_exact_setup_metadata(self):
        name = f"EduDownloader-{check.signing.APP_VERSION}-Setup-Windows-x64.exe"
        info = {
            "product": "EduDownloader  ",
            "product_version": check.signing.APP_VERSION + ".0   ",
        }
        check.signing.validate_product(name, info)
        for other, change in (
            ("EduDownloader.exe", {}),
            (name, {"product": "EduDownloader X"}),
            (name, {"product_version": check.signing.APP_VERSION + ".0\t"}),
            (name, {"product_version": "0.0.0.0"}),
        ):
            with self.assertRaises(check.signing.SigningError):
                check.signing.validate_product(other, {**info, **change})

    def test_incorrect_ytdlp_never_becomes_a_release_input(self):
        dest = self.source.parent / "yt-dlp.exe"
        with self.assertRaises(ValueError):
            _stage_ytdlp(self.source, dest)
        self.assertFalse(dest.exists())

    def test_wrong_release_zip_never_creates_a_destination(self):
        dest = self.source.parent / "inputs"
        with self.assertRaises(ValueError):
            extract_inputs(self.source, dest, self.source)
        self.assertFalse(dest.exists())

    def test_sbom_references_and_coverage(self):
        bom = inventory.sources()
        ids = [c["bom-ref"] for c in bom["components"]] + ["EduDownloader"]
        self.assertEqual(len(ids), len(set(ids)))
        from yt_vendor_proof import VERIFIER

        for filename, digest in VERIFIER.items():
            item = next(
                c
                for c in bom["components"]
                if c["bom-ref"] == "yt-verifier/" + filename
            )
            self.assertEqual(item["hashes"], [{"alg": "SHA-256", "content": digest}])
        self.assertIn("Midia/ffmpeg.exe", ids)
        self.assertIn("Midia/avcodec-62.dll", ids)
        self.assertEqual(bom["compositions"][0]["aggregate"], "incomplete")
        for dep in bom["dependencies"]:
            self.assertIn(dep["ref"], ids)
            self.assertTrue(set(dep["dependsOn"]) <= set(ids))

    def test_unapproved_portable_cannot_receive_a_bom(self):
        with (
            patch.object(inventory, "inventory", return_value={"files": []}),
            patch.object(
                Path, "read_bytes", return_value=b'{"distribution":{"files":[0]}}'
            ),
        ):
            with self.assertRaises(ValueError):
                inventory.artifacts(self.target.parent)
