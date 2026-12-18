"""Confere a execução pública e monta uma proposta sem assinatura."""

from __future__ import annotations
import argparse
from datetime import UTC, datetime, timedelta
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import yt_catalogue_check as audit  # noqa: E402
import component_catalog as catalog  # noqa: E402
from component_updates import REMOTE_CATALOGUE_URL  # noqa: E402
from verify_yt_release import read_file, require, sha, APP  # noqa: E402
from yt_dlp_update import MAX_METADATA_BYTES  # noqa: E402


def propose(base_raw, candidate, prior_raw=None, prior_digest=None, *, now=None):
    base = catalog.load_local_catalogue(base_raw)
    document = json.loads(base_raw)
    previous = base
    instant = (now or datetime.now(UTC)).replace(microsecond=0)
    if prior_raw is not None:
        require(sha(prior_raw) == prior_digest, "Histórico divergente")
        previous = catalog.verify_signed_catalogue(
            prior_raw, catalog.REMOTE_CATALOGUE_KEYS
        )
        require(
            previous.revision > base.revision
            and previous.issued <= instant
            and base.revoked <= previous.revoked,
            "Antecessor inválido",
        )
        catalog._check_yt_history(base, base, previous)
        document = json.loads(prior_raw)["payload"]
        require(
            all(r["component"] == "yt-dlp" for r in document["approvals"]),
            "Canal misto exige revisão separada",
        )
    else:
        require(
            not catalog.REMOTE_CATALOGUE_KEYS
            and not REMOTE_CATALOGUE_URL
            and prior_digest is None,
            "Catálogo assinado anterior obrigatório",
        )
        document["approvals"] = [
            a for a in document["approvals"] if a["component"] == "yt-dlp"
        ]
    version = candidate["version"]
    require(candidate["component"] == "yt-dlp", "Componente inesperado")
    for authority in (base, previous):
        require(not authority.is_revoked("yt-dlp", version), "Revogada")
        for old in authority.approvals:
            if old.component == "yt-dlp":
                require(
                    catalog.version_key(old.version) <= catalog.version_key(version),
                    "Versão anterior",
                )
    if not any(
        x["component"] == "yt-dlp" and x["version"] == version
        for x in document["approvals"]
    ):
        document["approvals"].append(candidate)
    else:
        require(candidate in document["approvals"], "Conteúdo divergente")
    document.update(
        revision=previous.revision + 1,
        issued=instant.strftime("%Y-%m-%dT%H:%M:%SZ"),
        expires=(instant + timedelta(days=89)).strftime("%Y-%m-%dT%H:%M:%SZ"),
    )
    result = catalog.parse_catalogue(document)
    catalog._check_yt_history(base, previous, result)
    target = result.available("yt-dlp")
    require(
        target and target.version == version and target.compatible(),
        "Aprovação incompatível",
    )
    require(previous.revoked == result.revoked, "Revogações divergentes")
    raw = catalog.canonical_catalogue(document)
    require(len(raw) + 512 <= catalog.CATALOGUE_LIMIT, "Catálogo grande demais")
    return {
        "approved": False,
        "stage": "NEEDS_INDEPENDENT_REVIEW",
        "previous_sha256": sha(prior_raw or base_raw),
        "message_sha256": sha(catalog.CATALOGUE_DOMAIN + raw),
        "draft": document,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("metadata", type=Path)
    parser.add_argument("run_id", type=int)
    parser.add_argument("commit")
    parser.add_argument("--previous", type=Path)
    parser.add_argument("--previous-sha256")
    args = parser.parse_args()
    proposal, pin = audit.evaluate(
        args.folder, read_file(args.metadata, MAX_METADATA_BYTES)
    )
    from yt_run_receipt import confirmed

    receipt = confirmed(args.run_id, args.commit, pin)
    base = audit.verified_builtin(
        APP / "installer/community-components-v1.json", catalog.CATALOGUE_LIMIT
    )
    previous = (
        None
        if args.previous is None
        else read_file(args.previous, catalog.CATALOGUE_LIMIT)
    )
    require(
        proposal.get("previous_sha256") == args.previous_sha256,
        "O histórico selecionado difere do verificado",
    )
    draft = propose(base, proposal["candidate"], previous, args.previous_sha256)
    draft["receipt"] = receipt
    print(json.dumps(draft, indent=2, sort_keys=True, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        raise SystemExit(f"Rascunho recusado ({type(exc).__name__}).") from None
