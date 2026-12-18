"""Regras do mantenedor, com metadados sintéticos e sem executar binários."""

import io
from pathlib import Path
import sys
import tarfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_yt_release as release  # noqa: E402


class VerifyYtReleaseTests(unittest.TestCase):
    def test_reject_unpinned_key_before_gnupg(self):
        with patch.object(release.subprocess, "run") as run:
            with self.assertRaisesRegex(ValueError, "Chave pública"):
                release.verify_gpg(b"unknown", b"sig", b"sums")
            run.assert_not_called()

    def test_strict_status_and_signer(self):
        fp = release.SIGNER
        good = (
            f"[GNUPG:] NEWSIG\n[GNUPG:] GOODSIG {fp[-16:]} vendor\n"
            f"[GNUPG:] VALIDSIG {fp} 2026-12-13 1797120954 0 4 0 1 10 00 {fp}\n"
        )
        self.assertEqual(release.signer_time(good.encode()).timestamp(), 1797120954)
        for raw in (
            "",
            good + good,
            good.replace(fp, "0" * 40),
            good.replace("1 10 00", "1 2 00"),
            good.replace("1 10 00", "1 10 01"),
            good + "[GNUPG:] EXPKEYSIG\n",
            good + "[GNUPG:] REVKEYSIG\n",
            good + "[GNUPG:] BADSIG\n",
        ):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                release.signer_time(raw.encode())

    def test_source_must_match_the_release_and_license(self):
        tag = "2026.12.12"
        commit = "a" * 40
        version = (
            f"__version__ = '{tag}'\n_pkg_version = '{tag}'\n"
            f"ORIGIN = 'yt-dlp/yt-dlp'\nCHANNEL = 'stable'\nRELEASE_GIT_HEAD = '{commit}'\n"
        )

        def source(metadata, duplicate=False):
            buf = io.BytesIO()
            with tarfile.open(fileobj=buf, mode="w:gz") as archive:
                entries = [
                    ("yt_dlp/version.py", metadata.encode()),
                    ("LICENSE", b"terms"),
                ]
                if duplicate:
                    entries.append(entries[0])
                for name, raw in entries:
                    info = tarfile.TarInfo("yt-dlp/" + name)
                    info.size = len(raw)
                    archive.addfile(info, io.BytesIO(raw))
            return buf.getvalue()

        self.assertEqual(
            release.source_identity(source(version), tag, b"terms"), commit
        )
        for raw, license_raw in (
            (source(version), b"changed"),
            (source(version, True), b"terms"),
            (source(version.replace(tag, "2026.11.23")), b"terms"),
            (source(version.replace("stable", "nightly")), b"terms"),
            (source(version.replace("yt-dlp/yt-dlp", "fork/yt-dlp")), b"terms"),
        ):
            with self.assertRaises(ValueError):
                release.source_identity(raw, tag, license_raw)


if __name__ == "__main__":
    unittest.main()
