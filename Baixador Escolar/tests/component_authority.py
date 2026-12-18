"""Catálogo isolado com aprovações exatas de bytes inertes usados pelos mocks."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta
import hashlib
from unittest.mock import patch

from component_updates import builtin_catalogue


def synthetic_catalogue(case, entries):
    original = builtin_catalogue()
    approvals = []
    for component, version, files in entries:
        release = original.available(component)
        assets = []
        for asset in release.assets:
            # Esta fixture simula a versão estática anterior, sem bibliotecas auxiliares.
            if (
                component == "ffmpeg-ffprobe"
                and version == "8.1.2"
                and asset.files[0].target.endswith(".dll")
            ):
                continue
            members = []
            for member in asset.files:
                if member.target in files:
                    payload = files[member.target]
                    member = replace(
                        member,
                        size=len(payload),
                        sha256=hashlib.sha256(payload).hexdigest(),
                    )
                members.append(member)
            updated = replace(
                asset,
                files=tuple(members),
                url=asset.url.replace(release.version, version),
            )
            if len(members) == 1 and members[0].target in files:
                updated = replace(
                    updated,
                    size=members[0].size,
                    sha256=members[0].sha256,
                )
            assets.append(updated)
        approvals.append(
            replace(
                release,
                version=version,
                provenance=release.provenance.replace(release.version, version),
                assets=tuple(assets),
            )
        )
    case.enterContext(
        patch(
            "component_updates.builtin_catalogue",
            return_value=replace(
                original,
                approvals=tuple(approvals),
                issued=datetime.now(UTC) - timedelta(days=1),
                expires=datetime.now(UTC) + timedelta(days=1),
            ),
        )
    )


def bundled_fixtures(case, payload):
    synthetic_catalogue(
        case,
        [
            ("yt-dlp", "2026.08.19", {"yt-dlp.exe": payload}),
            ("deno", "2.9.5", {"deno.exe": payload}),
            (
                "ffmpeg-ffprobe",
                "8.1.2",
                {"ffmpeg.exe": payload, "ffprobe.exe": payload},
            ),
        ],
    )
