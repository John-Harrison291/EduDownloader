"""Regressões de política, sem baixar ou executar ferramentas."""

import json
import tempfile
import threading
import unittest
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest.mock import Mock, patch

import component_updates as updates
import yt_dlp_update as service
import yt_vendor as policy
import yt_vendor_proof as proof


def document():
    now = datetime.now(UTC) - timedelta(hours=3)
    tag = now.strftime("%Y.%m.%d")
    return {
        "draft": False,
        "prerelease": False,
        "immutable": True,
        "id": 34,
        "tag_name": tag,
        "published_at": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "url": f"{policy.API}/34",
        "html_url": f"{service.SOURCE_ROOT}/{tag}",
        "assets": [
            {
                "id": i,
                "name": name,
                "state": "uploaded",
                "size": 5,
                "browser_download_url": f"{service.RELEASE_ROOT}/{tag}/{name}",
                "url": f"{policy.API}/assets/{i}",
                "digest": "sha256:" + "a" * 64,
            }
            for i, name in enumerate(policy.LIMITS, 1)
        ],
    }


def offer(row):
    return policy.publication(json.dumps(row).encode())


class VendorTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.root = service._component_dir(self.base)
        self.root.mkdir(parents=True)

    def test_origin_and_release_identity(self):
        row = document()
        self.assertTrue(offer(row).publication)
        for change in (
            {"draft": True},
            {"prerelease": True},
            {"immutable": False},
            {"id": True},
            {"tag_name": "nightly"},
            {"url": "fork"},
            {"html_url": "other"},
            {"assets": row["assets"] * 2},
        ):
            with (
                self.subTest(change=tuple(change)),
                self.assertRaises(service.UpdateError),
            ):
                offer(row | change)
        for name in policy.LIMITS:
            data = document()
            next(a for a in data["assets"] if a["name"] == name)["state"] = "open"
            with self.assertRaises(service.UpdateError):
                offer(data)

    def test_ambiguous_or_missing_source(self):
        sums = b"a" * 64 + b"  yt-dlp.exe\n" + b"b" * 64 + b"  yt-dlp.tar.gz\n"
        self.assertEqual(proof.signed_pair(sums), ("a" * 64, "b" * 64))
        for invalid in (
            sums.splitlines()[0],
            sums + sums,
            sums + b"c" * 64 + b"  YT-DLP.EXE\n",
            sums + b"d" * 64 + b"  yt-dlp.exe.\n",
            sums + b"d" * 64 + b"  yt-dlp.exe \n",
        ):
            with self.assertRaises(service.UpdateError):
                proof.signed_pair(invalid)

    def test_confirmation_binds_assets_and_immutable_id(self):
        data = document()
        approved = offer(data)
        data["assets"][-1]["digest"] = "sha256:" + "1" * 64
        transport = Mock()
        transport.read_bytes.return_value = json.dumps(data).encode()
        with self.assertRaisesRegex(service.UpdateError, "offer_changed"):
            policy.refresh(transport, approved)
        self.assertEqual(transport.read_bytes.call_count, 1)

    def test_untrusted_key_or_unknown_platform(self):
        transport = Mock()
        transport.read_bytes.return_value = b"replacement key"
        with self.assertRaisesRegex(service.UpdateError, "key_changed"):
            policy.check_key(transport)
        with self.assertRaises(service.UpdateError):
            policy.check_platform(b"lockV2 yt-dlp/yt-dlp 2026.11.01 win_exe .+")

    def test_cancel_prevents_following_request(self):
        event = threading.Event()
        transport = Mock()
        transport.read_bytes.side_effect = lambda *a, **kw: event.set()
        svc = service.YtDlpUpdateService(
            self.base, usage_gate=Mock(), vendor_updates=True, transport=transport
        )
        with (
            patch(
                "component_runtime.verified_executables", return_value=[Path("unused")]
            ),
            patch.object(service, "_probe_version", return_value="2026.11.23"),
        ):
            result = svc.check(cancel=event)
        self.assertEqual(result.diagnostic_code, "cancelled")
        self.assertEqual(transport.read_bytes.call_count, 1)

    def test_revocations_and_invalid_catalogue_fail_closed(self):
        v = "2027.05.01"
        catalogue = updates.builtin_catalogue()
        denied = replace(catalogue, revoked=frozenset({("yt-dlp", v)}))
        with patch.object(updates, "effective_catalogue", return_value=denied):
            with self.assertRaisesRegex(service.UpdateError, "revoked"):
                policy.guard(self.base, v, "a" * 64, 10, "b" * 64)
        with patch.object(updates, "effective_catalogue", side_effect=ValueError):
            with self.assertRaises(ValueError):
                policy.guard(self.base, v, "a" * 64, 10, "b" * 64)

    def test_conflict_with_existing_approval(self):
        entry = next(
            a for a in updates.builtin_catalogue().approvals if a.component == "yt-dlp"
        )
        with self.assertRaisesRegex(service.UpdateError, "approval_changed"):
            policy.guard(self.base, entry.version, "a" * 64, 10, "b" * 64)

    def test_persistent_floor_and_incomplete_receipt(self):
        path = self.root / policy.FLOOR
        value = {
            "authority": policy.AUTHORITY,
            "component": "yt-dlp",
            "version": "2027.05.01",
            "relative_path": "2027.05.01/yt-dlp.exe",
            "operation_id": "a" * 32,
        }
        path.write_text(json.dumps(value))
        with self.assertRaisesRegex(service.UpdateError, "invalid_floor"):
            policy.floor(self.base)
        path.write_text(json.dumps(value | {"sha256": "c" * 64}))
        for version in ("2027.04.30", "2027.05.01"):
            with self.assertRaisesRegex(service.UpdateError, "downgrade"):
                policy.guard(self.base, version, "a" * 64, 10, "b" * 64)

    def test_offline_proof_without_completed_operation(self):
        path = self.root / "2027.05.01" / "yt-dlp.exe"
        with self.assertRaisesRegex(service.UpdateError, "activation_not_committed"):
            updates.verify_managed_yt_dlp(
                self.base,
                path.parent.name,
                path,
                {},
                {
                    "authority": policy.AUTHORITY,
                    "version": path.parent.name,
                    "notices": {},
                },
            )

    def test_undeclared_file_blocks_first_probe(self):
        (self.root / "extra.dll").touch()
        with self.assertRaisesRegex(service.UpdateError, "unexpected_file"):
            policy.verify(self.base, self.root / "yt-dlp.exe", {}, preparing=True)

    def test_usage_and_space_precede_download(self):
        transport = Mock()
        gate = Mock()
        svc = service.YtDlpUpdateService(
            self.base, usage_gate=gate, vendor_updates=True, transport=transport
        )
        release = offer(document())
        gate.begin_yt_dlp_update.return_value = False
        with patch.object(updates, "_managed_allowed", return_value=True):
            self.assertEqual(
                svc.update(release, cancel=threading.Event()).status,
                service.UpdateStatus.BUSY,
            )
            gate.begin_yt_dlp_update.return_value = True
            with patch("shutil.disk_usage", return_value=Mock(free=0)):
                self.assertEqual(
                    svc.update(release, cancel=threading.Event()).diagnostic_code,
                    "insufficient_space",
                )
        transport.download.assert_not_called()
