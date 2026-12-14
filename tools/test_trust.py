"""Controles de proveniência, allowlist de assinatura e vinculação do PE."""

import base64
import hashlib
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

import check_signed as check
import trust_inventory as inventory
from prepare_release_inputs import extract_inputs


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

    def test_wrong_release_zip_never_creates_a_destination(self):
        dest = self.source.parent / "inputs"
        with self.assertRaises(ValueError):
            extract_inputs(self.source, dest)
        self.assertFalse(dest.exists())

    def test_sbom_references_and_coverage(self):
        bom = inventory.sources()
        ids = [c["bom-ref"] for c in bom["components"]] + ["EduDownloader"]
        self.assertEqual(len(ids), len(set(ids)))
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
