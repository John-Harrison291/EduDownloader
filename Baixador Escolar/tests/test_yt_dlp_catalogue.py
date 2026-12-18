"""Atualizações de yt-dlp com bytes inertes e autoridades efêmeras de teste."""

import base64
from dataclasses import replace
from datetime import UTC, datetime, timedelta
import hashlib
import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

import component_catalog as catalog
import component_updates as components
from component_runtime import verified_executables
from tests.component_authority import synthetic_catalogue
from tests.test_yt_dlp_update import FakeGate, FakeTransport
import yt_dlp_update as yt


class YtDlpCatalogueTests(unittest.TestCase):
    def setUp(self):
        root = tempfile.TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.base = Path(root.name)
        self.installed = "2026.12.12"
        self.offered = "2027.01.04"
        self.transport = FakeTransport(self.offered, b"inert-new")
        self.release = self.transport.release
        self.bundled = self.base / "yt-dlp.exe"
        self.bundled.write_bytes(b"inert-base")
        synthetic_catalogue(
            self,
            [("yt-dlp", self.installed, {"yt-dlp.exe": self.bundled.read_bytes()})],
        )
        self.local = components.builtin_catalogue()
        self.signing_key = Ed25519PrivateKey.generate()
        self.enterContext(
            patch.dict(
                catalog.REMOTE_CATALOGUE_KEYS,
                {"test-only": self.signing_key.public_key().public_bytes_raw()},
                clear=True,
            )
        )
        self.cache = catalog.CatalogueCache(
            components.runtime_package_root(self.base), self.local
        )
        self.service = yt.YtDlpUpdateService(
            self.base, usage_gate=FakeGate(), transport=self.transport
        )
        self.policy = components.ComponentUpdateService(self.base)
        self.enterContext(
            patch(
                "yt_dlp_update._probe_version",
                side_effect=lambda path, cancel=None: (
                    self.installed if path == self.bundled else self.offered
                ),
            )
        )
        source = (
            Path(components.__file__).parent / "installer/community-components-v1.json"
        )
        self.candidate = next(
            item
            for item in json.loads(source.read_bytes())["approvals"]
            if item["component"] == "yt-dlp"
        )
        self.candidate.update(version=self.offered, provenance=self.release.release_url)
        for asset in self.candidate["assets"]:
            member = asset["files"][0]
            data = (
                self.transport.payload
                if member["target"] == "yt-dlp.exe"
                else self.transport.sums
            )
            for obj in (asset, member):
                obj.update(sha256=hashlib.sha256(data).hexdigest(), size=len(data))
            asset["url"] = asset["url"].replace(self.installed, self.offered)

    def signed(self, *, revision=0, revoked=False, approvals=None):
        now = datetime.now(UTC).replace(microsecond=0)
        document = {
            "schema": 1,
            "edition": "community",
            "revision": self.local.revision + 1 + revision,
            "issued": (now - timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "expires": (now + timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "approvals": [self.candidate] if approvals is None else approvals,
            "revoked": [{"component": "yt-dlp", "version": self.offered}]
            if revoked
            else [],
        }
        payload = catalog.canonical_catalogue(document)
        sig = self.signing_key.sign(catalog.CATALOGUE_DOMAIN + payload)
        return catalog.canonical_catalogue(
            {
                "payload": document,
                "key_id": "test-only",
                "signature": base64.b64encode(sig).decode(),
            }
        )

    def update(self):
        return self.service.update(self.release, cancel=threading.Event())

    def test_unapproved_then_signed_then_offline_then_revoked(self):
        self.assertIs(self.service.check().status, yt.UpdateCheckStatus.NOT_APPROVED)
        self.assertIs(self.update().status, yt.UpdateStatus.FAILED)
        self.assertEqual(self.transport.calls, [yt.LATEST_RELEASE_URL])
        envelope = self.signed()
        changed = json.loads(envelope)
        changed["payload"]["revision"] += 1
        with self.assertRaises(catalog.CatalogueError):
            self.cache.accept(catalog.canonical_catalogue(changed))
        url = "https://" + "raw.githubusercontent.com/fixture/catalogue.json"
        with (
            patch.object(components, "REMOTE_CATALOGUE_URL", url),
            patch.object(
                self.policy.transport, "read_bytes", return_value=envelope
            ) as fetch,
        ):
            self.assertEqual(
                self.policy.refresh_catalogue().revision, self.local.revision + 1
            )
            self.assertEqual(fetch.call_args.args, (url,))
        self.assertIs(
            self.service.check().status, yt.UpdateCheckStatus.UPDATE_AVAILABLE
        )
        self.assertEqual(self.transport.calls, [yt.LATEST_RELEASE_URL] * 2)
        self.assertFalse((self.base / "Componentes/yt-dlp/active.json").exists())
        self.assertIs(self.update().status, yt.UpdateStatus.UPDATED)
        self.transport.fail = "network"
        before = list(self.transport.calls)
        self.assertEqual(
            verified_executables(self.base, "yt-dlp")[0].read_bytes(),
            self.transport.payload,
        )
        self.assertEqual(before, self.transport.calls)
        self.assertEqual(self.update().diagnostic_code, "not_newer")
        self.cache.accept(self.signed(revision=1, revoked=True))
        self.assertFalse(self.policy.approve_yt_dlp(self.release))
        self.assertEqual(verified_executables(self.base, "yt-dlp"), (self.bundled,))
        with self.assertRaises(catalog.CatalogueError):
            self.cache.accept(envelope)

    def test_cache_expiry_offline_and_clock_before_issuance(self):
        # O vencimento permite uso offline. A emissão futura exige voltar à base.
        self.cache.accept(self.signed())
        self.assertIs(self.update().status, yt.UpdateStatus.UPDATED)
        valid = self.cache.effective()
        for instant, managed in (
            (valid.expires, True),
            (valid.issued - timedelta(seconds=1), False),
        ):
            with self.subTest(instant=instant):
                acq = self.cache.effective(now=instant)
                offline = self.cache.effective(now=instant, for_execution=True)
                self.assertNotIn(self.offered, [a.version for a in acq.approvals])
                self.assertEqual(
                    self.offered in [a.version for a in offline.approvals], managed
                )

                class Clock(datetime):
                    @classmethod
                    def now(cls, tz=None):
                        return instant.astimezone(tz)

                with (
                    patch.object(catalog, "datetime", Clock),
                    patch.object(components, "datetime", Clock),
                ):
                    self.assertFalse(self.policy.approve_yt_dlp(self.release))
                    active = yt.resolve_active_yt_dlp(self.base)
                    self.assertEqual(active.managed, managed)
                    if not managed:
                        self.assertEqual(active.path, self.bundled)
        self.assertTrue(yt.resolve_active_yt_dlp(self.base).managed)
        self.cache.accept(self.signed(revision=1, revoked=True))
        for instant in (
            valid.expires + timedelta(days=1),
            valid.issued - timedelta(days=1),
        ):
            self.assertTrue(
                self.cache.effective(now=instant, for_execution=True).is_revoked(
                    "yt-dlp", self.offered
                )
            )

    def test_signed_renewal_preserves_approved_bytes_until_revocation(self):
        self.cache.accept(self.signed())
        self.assertIs(self.update().status, yt.UpdateStatus.UPDATED)
        with self.assertRaisesRegex(catalog.CatalogueError, "approval_removed"):
            self.cache.accept(self.signed(revision=1, approvals=[]))
        changed = json.loads(json.dumps(self.candidate))
        asset = changed["assets"][0]
        asset["sha256"] = asset["files"][0]["sha256"] = "f" * 64
        with self.assertRaisesRegex(catalog.CatalogueError, "approval_changed"):
            self.cache.accept(self.signed(revision=1, approvals=[changed]))
        self.assertTrue(yt.resolve_active_yt_dlp(self.base).managed)
        self.cache.accept(self.signed(revision=1, revoked=True, approvals=[]))
        self.assertFalse(yt.resolve_active_yt_dlp(self.base).managed)
        with self.assertRaisesRegex(catalog.CatalogueError, "revocation_regressed"):
            self.cache.accept(self.signed(revision=2))

    def test_cannot_repin_bundled_version_even_in_first_signed_catalogue(self):
        changed = json.loads(
            json.dumps(self.candidate).replace(self.offered, self.installed)
        )
        with self.assertRaisesRegex(catalog.CatalogueError, "approval_changed"):
            self.cache.accept(self.signed(approvals=[changed]))
        self.assertFalse(self.cache.path.exists())

    def test_older_signed_offer_cannot_lower_bundled_floor(self):
        old = "2026.11.23"
        entry = json.loads(json.dumps(self.candidate).replace(self.offered, old))
        self.cache.accept(self.signed(approvals=[entry]))
        release = FakeTransport(old, self.transport.payload).release
        with self.assertRaisesRegex(yt.UpdateError, "yt_dlp_release_not_approved"):
            self.policy.yt_dlp_notices(release)
        self.assertEqual(self.transport.calls, [])

    def test_renewal_after_local_expiry_and_rollback_to_first_managed_version(self):
        now = datetime.now(UTC)
        expired = replace(
            self.local, issued=now - timedelta(days=45), expires=now - timedelta(days=1)
        )
        with patch("component_updates.builtin_catalogue", return_value=expired):
            self.assertFalse(self.policy.approve_yt_dlp(self.release))
            self.cache.accept(self.signed())
            self.assertIs(self.update().status, yt.UpdateStatus.UPDATED)
            first = verified_executables(self.base, "yt-dlp")[0]
            second = "2027.01.05"
            entry = json.loads(json.dumps(self.candidate).replace(self.offered, second))
            next_transport = FakeTransport(second, b"inert-second")
            for asset in entry["assets"]:
                member = asset["files"][0]
                content = (
                    next_transport.payload
                    if member["target"] == "yt-dlp.exe"
                    else next_transport.sums
                )
                for node in (asset, member):
                    node.update(
                        sha256=hashlib.sha256(content).hexdigest(), size=len(content)
                    )
            self.cache.accept(
                self.signed(revision=1, approvals=[self.candidate, entry])
            )
            service = yt.YtDlpUpdateService(
                self.base, usage_gate=FakeGate(), transport=next_transport
            )
            self.assertIs(service.check().status, yt.UpdateCheckStatus.UPDATE_AVAILABLE)
            with patch(
                "yt_dlp_update._probe_version",
                side_effect=[self.offered, second, "invalid"],
            ):
                outcome = service.update(
                    next_transport.release, cancel=threading.Event()
                )
            self.assertEqual(outcome.diagnostic_code, "post_activation_failure")
            self.assertEqual(verified_executables(self.base, "yt-dlp"), (first,))
            with patch(
                "yt_dlp_update._probe_version",
                side_effect=lambda path, cancel=None: (
                    self.offered if path == first else second
                ),
            ):
                outcome = service.update(
                    next_transport.release, cancel=threading.Event()
                )
            self.assertIs(outcome.status, yt.UpdateStatus.UPDATED)
            self.assertEqual(
                verified_executables(self.base, "yt-dlp")[0].read_bytes(),
                next_transport.payload,
            )

    def test_elevated_update_refused_before_transfer(self):
        self.cache.accept(self.signed())
        with patch("component_updates._managed_allowed", return_value=False):
            self.assertIs(self.update().status, yt.UpdateStatus.FAILED)
        self.assertEqual(self.transport.calls, [])

    def test_missing_notice_and_redirected_origin_are_refused(self):
        for key, val in (
            ("notices", ["LICENSE"]),
            ("provenance", self.release.release_url + "-wrong"),
            ("minimum_app", "3.2.0"),
        ):
            with self.subTest(key=key), patch.dict(self.candidate, {key: val}):
                if key == "minimum_app":
                    with self.assertRaises(catalog.CatalogueError):
                        self.cache.accept(self.signed(revision=2))
                else:
                    proposed = catalog.verify_signed_catalogue(
                        self.signed(), self.cache.keys
                    )
                    with patch(
                        "component_updates.effective_catalogue", return_value=proposed
                    ):
                        self.assertFalse(self.policy.approve_yt_dlp(self.release))
        self.assertEqual(self.transport.calls, [])

    def test_altered_notices_rejected_before_candidate_probe(self):
        self.cache.accept(self.signed())
        reader = self.transport.read_bytes

        def read(url, **kw):
            return b"modified" if url.endswith("LICENSES.txt") else reader(url, **kw)

        with (
            patch.object(self.transport, "read_bytes", side_effect=read),
            patch("yt_dlp_update._probe_version", return_value=self.installed) as probe,
        ):
            self.assertEqual(self.update().diagnostic_code, "notice_hash_mismatch")
            self.assertEqual(probe.call_count, 1)
            self.assertEqual(probe.call_args.args[0], self.bundled)
        self.assertFalse(yt.resolve_active_yt_dlp(self.base).managed)

    def test_duplicate_metadata_and_noncanonical_versions_are_rejected(self):
        raw = json.dumps(self.transport.data).encode()
        for value in (
            b'{"draft":true,' + raw[1:],
            raw.replace(b"2027.01.04", b"2027.02.29"),
            raw.replace(b"2027.01.04", b"2027.01.04.0"),
        ):
            with self.assertRaises(yt.UpdateError):
                yt.parse_official_release(value)
