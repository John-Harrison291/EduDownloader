"""Pré-homologação sem segredos. Nenhuma etapa assina ou publica."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import sys
import tempfile

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import verify_yt_release as verifier  # noqa: E402
from component_catalog import (  # noqa: E402
    CATALOGUE_LIMIT,
    canonical_catalogue,
    load_local_catalogue,
    version_key,
)
from component_transactions import verified_builtin  # noqa: E402
from yt_dlp_update import (  # noqa: E402
    OfficialTransport,
    LATEST_RELEASE_URL,
    MAX_METADATA_BYTES,
    MAX_SUMS_BYTES,
    MAX_BINARY_BYTES,
    RELEASE_ROOT,
    parse_official_release,
)
from verify_yt_release import require, sha  # noqa: E402

RAW = "https://raw.githubusercontent.com/yt-dlp/yt-dlp/"
FILES = {
    "yt-dlp.exe": MAX_BINARY_BYTES,
    "SHA2-256SUMS": MAX_SUMS_BYTES,
    "SHA2-256SUMS.sig": 16384,
    "yt-dlp.tar.gz": 32 * 1024 * 1024,
}
ASSETS = frozenset(
    {
        "github.com",
        "objects.githubusercontent.com",
        "release-assets.githubusercontent.com",
    }
)
RAW_HOST = frozenset({"raw.githubusercontent.com"})
from yt_catalogue_history import AUTH_WHEELS, guard, load_crypto  # noqa: E402

WHEELS = AUTH_WHEELS | {
    "packaging",
    "pefile",
    "altgraph",
    "pyinstaller",
    "pywin32-ctypes",
    "setuptools",
}


def wheel_paths(wheelhouse):
    manifest = json.loads(
        (
            verifier.APP / "docs/compliance/python/PYTHON_WHEEL_PROVENANCE.json"
        ).read_bytes()
    )
    lock = (
        (verifier.APP / "requirements-build-hashes.lock").read_text("utf8").splitlines()
    )
    found = {}
    for record in manifest["packages"]:
        name = record["distribution"]
        if name not in WHEELS:
            continue
        fn = record["filename"]
        require(
            name not in found and re.fullmatch(r"[a-zA-Z0-9._-]+\.whl", fn),
            "Wheel inválido",
        )
        digest = record["sha256"].lower()
        require(
            f"{name}=={record['version']} --hash=sha256:{digest}" in lock,
            "Lock divergente",
        )
        path = wheelhouse / fn
        content = verifier.read_file(path, 16 * 1024 * 1024)
        require(
            len(content) == record["size"] and sha(content) == digest,
            "Wheel divergente",
        )
        found[name] = str(path.resolve())
    require(found.keys() == WHEELS, "Wheels ausentes")
    return list(found.values())


def acquire(transport, folder):
    metadata = transport.read_bytes(
        LATEST_RELEASE_URL,
        limit=MAX_METADATA_BYTES,
        allowed_hosts=frozenset({"api.github.com"}),
    )
    release = parse_official_release(metadata)
    require(json.loads(metadata).get("immutable") is True, "Release mutável")
    tag = release.version
    latest = transport.read_bytes(
        RAW + "master/public.key", limit=65536, allowed_hosts=RAW_HOST
    )
    require(sha(latest) == verifier.PUBLIC_KEY_SHA256, "Chave atual mudou")
    for name, limit in [
        ("public.key", 65536),
        ("LICENSE", MAX_METADATA_BYTES),
        ("THIRD_PARTY_LICENSES.txt", MAX_METADATA_BYTES),
        *FILES.items(),
    ]:
        asset = name in FILES
        url = f"{RELEASE_ROOT}/{tag}/{name}" if asset else f"{RAW}{tag}/{name}"
        raw = transport.read_bytes(
            url, limit=limit, allowed_hosts=ASSETS if asset else RAW_HOST
        )
        if name == "public.key":
            require(raw == latest, "Chave divergente")
        with (folder / name).open("xb") as stream:
            stream.write(raw)
    return metadata


def evaluate(folder, metadata, *, expected=None, transport=None):
    result = verifier.verify(folder, metadata)
    candidate = result["candidate"]
    base = load_local_catalogue(
        verified_builtin(
            verifier.APP / "installer/community-components-v1.json", CATALOGUE_LIMIT
        )
    )
    prior = base.available("yt-dlp")
    require(prior is not None and result.get("approved") is False, "Proposta inválida")
    result["purpose"] = "yt-dlp-compatibility-v1"
    result["local_revision"] = base.revision
    result["local_expiry"] = base.expires.isoformat()
    result["new_version"] = version_key(candidate["version"]) > version_key(
        prior.version
    )
    previous = guard(base, candidate, transport=transport)
    if previous is not None:
        result["previous_sha256"] = previous
    pin = sha(canonical_catalogue(result))
    if expected is not None:
        require(
            re.fullmatch("[0-9a-f]{64}", expected) and expected == pin,
            "Proposta trocada entre etapas",
        )
        from yt_catalogue_probe import media_test

        media_test(folder, candidate)
    return result, pin


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=["inspect", "probe"])
    parser.add_argument("wheelhouse", type=Path)
    args = parser.parse_args()
    require(sys.flags.isolated and sys.flags.no_site, "Use -I -S")
    wheels = wheel_paths(args.wheelhouse)
    sys.path.extend(wheels)
    dynamic = args.stage == "probe"
    expected = os.environ["REVIEW_DIGEST"] if dynamic else None
    with tempfile.TemporaryDirectory() as scratch:
        folder = Path(scratch)
        # O Windows mantém os .pyd abertos até o fim deste processo.
        # A árvore exclusiva do runner é descartada pelo GitHub ao terminar.
        from component_catalog import REMOTE_CATALOGUE_KEYS

        if REMOTE_CATALOGUE_KEYS:
            load_crypto(wheels, args.wheelhouse.parent)
        transport = OfficialTransport()
        metadata = acquire(transport, folder)
        result, pin = evaluate(folder, metadata, expected=expected, transport=transport)
    if not dynamic:
        with Path(os.environ["GITHUB_OUTPUT"]).open("a", encoding="utf8") as stream:
            stream.write("pin=" + pin + chr(10))
        return
    run_id = os.environ["GITHUB_RUN_ID"]
    commit = os.environ["GITHUB_SHA"]
    require(
        re.fullmatch("[0-9a-f]{40}", commit) and run_id.isdecimal(), "Execução inválida"
    )
    version = result["candidate"]["version"]
    message = (
        "versão posterior à base" if result["new_version"] else "mesma versão da base"
    )
    with Path(os.environ["GITHUB_STEP_SUMMARY"]).open("a", encoding="utf8") as stream:
        stream.write(f"## yt-dlp {version} · {message}\n\n")
        stream.write(
            f"Sondagens concluídas na execução {run_id} do commit {commit}. Proposta sem aprovação. SHA-256 `{pin}`\n\n"
        )
        stream.write(
            "```json\n" + json.dumps(result, indent=2, sort_keys=True) + "\n```\n"
        )


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        raise SystemExit(f"Verificação interrompida ({type(exc).__name__}).") from None
