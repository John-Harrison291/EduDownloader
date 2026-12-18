"""Vincula uma proposta ao resultado público dos dois jobs. Nunca transmite credenciais."""

from datetime import datetime, UTC, timedelta
import json
import re
from verify_yt_release import require
from yt_dlp_update import OfficialTransport

REPO = "John-Harrison291/EduDownloader"
WORKFLOW = ".github/workflows/yt-catalogue.yml"


def confirmed(run_id, commit, pin, *, transport=None, now=None):
    require(
        type(run_id) is int
        and 0 < run_id < 2**63
        and re.fullmatch("[0-9a-f]{40}", commit)
        and re.fullmatch("[0-9a-f]{64}", pin),
        "Identidade inválida",
    )
    transport = transport or OfficialTransport()
    url = f"https://api.github.com/repos/{REPO}/actions/runs/{run_id}"

    def read(suffix):
        return json.loads(
            transport.read_bytes(
                url + suffix,
                limit=512 * 1024,
                allowed_hosts=frozenset({"api.github.com"}),
            )
        )

    def success(item):
        return (
            item["status"] == "completed"
            and item["conclusion"] == "success"
            and item["head_sha"] == commit
        )

    run = read("")
    attempt = run["run_attempt"]
    require(
        success(run)
        and run["id"] == run_id
        and type(attempt) is int
        and 1 <= attempt <= 100
        and run["path"] == WORKFLOW
        and run["event"] in ("workflow_dispatch", "schedule")
        and run["head_branch"] == "main"
        and run["repository"]["full_name"] == REPO
        and run["head_repository"]["full_name"] == REPO,
        "Execução divergente",
    )
    started = datetime.fromisoformat(run["run_started_at"])
    require(
        timedelta(0) <= (now or datetime.now(UTC)) - started <= timedelta(days=8),
        "Execução vencida",
    )
    result = read(f"/attempts/{attempt}/jobs")
    jobs = result["jobs"]
    require(
        result["total_count"] == len(jobs) == 2
        and {job["name"] for job in jobs} == {"inspect", "probe-" + pin}
        and all(
            success(job) and job["run_id"] == run_id and job["run_attempt"] == attempt
            for job in jobs
        ),
        "Sondagem ausente, trocada ou sem êxito",
    )
    return {
        "run_id": run_id,
        "attempt": attempt,
        "commit": commit,
        "review_digest": pin,
        "started": started.isoformat(),
    }
