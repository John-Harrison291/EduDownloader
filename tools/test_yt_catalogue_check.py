"""Exercita a fronteira do catálogo sem chaves privadas, rede ou executáveis."""

from datetime import datetime, UTC, timedelta
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import yt_catalogue_check as audit  # noqa: E402
import yt_catalogue_draft as planner  # noqa: E402
import component_catalog as catalog  # noqa: E402


class CatalogueAutomation(unittest.TestCase):
    def setUp(self):
        self.raw = audit.verified_builtin(
            planner.APP / "installer/community-components-v1.json",
            catalog.CATALOGUE_LIMIT,
        )
        self.data = json.loads(self.raw)
        self.entry = next(
            r for r in self.data["approvals"] if r["component"] == "yt-dlp"
        )
        self.now = datetime(2027, 2, 1, tzinfo=UTC)

    def preview(self):
        return planner.propose(self.raw, self.entry, now=self.now)

    def test_preview_is_never_an_authority(self):
        result = self.preview()
        self.assertFalse(result["approved"])
        self.assertNotIn("signature", result)
        payload = result["draft"]
        self.assertEqual(payload["revision"], self.data["revision"] + 1)
        self.assertEqual(payload["approvals"], [self.entry])
        parsed = catalog.parse_catalogue(payload)
        self.assertLessEqual(parsed.expires - self.now, timedelta(days=90))
        with self.assertRaises(ValueError):
            catalog.verify_signed_catalogue(catalog.canonical_catalogue(result), {})

    def test_no_rollback_or_repin(self):
        self.entry["version"] = "2026.01.01"
        with self.assertRaises(ValueError):
            self.preview()
        self.entry["version"] = json.loads(self.raw)["approvals"][0]["version"]
        self.entry["assets"][0]["sha256"] = "f" * 64
        with self.assertRaises(ValueError):
            self.preview()

    def test_no_bootstrap_on_configured_channel(self):
        with patch.object(
            planner, "REMOTE_CATALOGUE_URL", "https://github.com/example"
        ):
            with self.assertRaises(ValueError):
                self.preview()

    def test_unsigned_or_replayed_history(self):
        for digest in ("0" * 64, audit.sha(self.raw)):
            with self.assertRaises(ValueError):
                planner.propose(self.raw, self.entry, self.raw, digest)

    def test_revoked_version_cannot_be_renewed(self):
        self.data["revoked"] = [
            {"component": "yt-dlp", "version": self.entry["version"]}
        ]
        self.raw = catalog.canonical_catalogue(self.data)
        with self.assertRaisesRegex(ValueError, "Revogada"):
            self.preview()

    def test_diff_between_jobs_stops_before_execution(self):
        trial = {"approved": False, "candidate": self.entry}
        with (
            patch.object(audit.verifier, "verify", return_value=trial),
            patch("yt_catalogue_probe.media_test") as run,
        ):
            with self.assertRaisesRegex(ValueError, "trocada"):
                audit.evaluate(None, None, expected="a" * 64)
            run.assert_not_called()

    def test_job_receipt_binds_attempt_commit_and_candidate(self):
        from yt_run_receipt import confirmed, REPO, WORKFLOW
        from unittest.mock import Mock

        pin = "a" * 64
        commit = "b" * 40
        success = dict(
            status="completed", conclusion="success", head_sha=commit, run_attempt=2
        )
        repo = {"full_name": REPO}
        run = dict(
            success,
            id=12,
            path=WORKFLOW,
            event="schedule",
            head_branch="main",
            repository=repo,
            head_repository=repo,
            run_started_at=self.now.isoformat(),
        )
        jobs = [dict(success, run_id=12, name=x) for x in ["inspect", "probe-" + pin]]

        def receipt():
            transport = Mock()
            transport.read_bytes.side_effect = [
                json.dumps(run),
                json.dumps(dict(total_count=len(jobs), jobs=jobs)),
            ]
            return confirmed(12, commit, pin, transport=transport, now=self.now)

        self.assertEqual(receipt()["review_digest"], pin)
        for dest, key, value in [
            (run, "head_sha", "e" * 40),
            (run, "head_branch", "fork"),
            (run, "run_started_at", "2026-12-01T00:00:00Z"),
            (jobs[1], "name", "probe-" + ("c" * 64)),
            (jobs[1], "run_attempt", 1),
            (jobs[1], "conclusion", "cancelled"),
            (run, "path", "unexpected"),
        ]:
            with (
                self.subTest(key=key),
                patch.dict(dest, {key: value}),
                self.assertRaises(ValueError),
            ):
                receipt()

    def test_mixed_channel_cannot_silently_renew_other_components(self):
        document = dict(self.data, revision=self.data["revision"] + 1)
        history = catalog.canonical_catalogue({"payload": document})
        with patch.object(
            catalog,
            "verify_signed_catalogue",
            return_value=catalog.parse_catalogue(document),
        ):
            with self.assertRaisesRegex(ValueError, "misto"):
                planner.propose(
                    self.raw, self.entry, history, audit.sha(history), now=self.now
                )

    def test_verified_history_must_not_lose_revocations(self):
        revocations = [dict(component="yt-dlp", version="2026.08.19")]
        document = dict(
            self.data,
            revision=self.data["revision"] + 1,
            approvals=[self.entry],
            revoked=revocations,
        )
        history = catalog.canonical_catalogue({"payload": document})
        with patch.object(
            catalog,
            "verify_signed_catalogue",
            return_value=catalog.parse_catalogue(document),
        ):
            draft = planner.propose(
                self.raw, self.entry, history, audit.sha(history), now=self.now
            )
        self.assertEqual(draft["draft"]["revoked"], revocations)
        self.assertFalse(draft["approved"])

    def test_active_history_rejects_revocation_and_rollback_before_probe(self):
        from yt_catalogue_history import guard, CHANNEL, updates
        from unittest.mock import Mock

        first = catalog.load_local_catalogue(self.raw)
        bad = dict(
            self.data,
            revision=self.data["revision"] + 1,
            approvals=[self.entry],
            revoked=[dict(component="yt-dlp", version=self.entry["version"])],
        )
        transport = Mock()
        transport.read_bytes.return_value = b"alterado"
        with (
            patch.object(updates, "REMOTE_CATALOGUE_URL", CHANNEL),
            patch.object(catalog, "REMOTE_CATALOGUE_KEYS", {"test": b"invalid"}),
            patch("yt_catalogue_history.read_file", return_value=b"historico"),
        ):
            with self.assertRaisesRegex(ValueError, "checkout"):
                guard(first, self.entry, transport=transport)
            with self.assertRaises(ValueError):
                guard(first, self.entry)
            with patch.object(
                catalog,
                "verify_signed_catalogue",
                return_value=catalog.parse_catalogue(bad),
            ):
                with self.assertRaisesRegex(ValueError, "revogada"):
                    guard(first, self.entry)
                with self.assertRaisesRegex(ValueError, "Downgrade"):
                    guard(first, dict(self.entry, version="2026.11.23"))
            bad["revoked"] = []
            with patch.object(
                catalog,
                "verify_signed_catalogue",
                return_value=catalog.parse_catalogue(bad),
            ):
                self.assertEqual(guard(first, self.entry), audit.sha(b"historico"))
                with self.assertRaisesRegex(ValueError, "Substituição"):
                    guard(
                        first,
                        dict(self.entry, provenance=self.entry["provenance"] + "0"),
                    )


if __name__ == "__main__":
    unittest.main()
