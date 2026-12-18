"""Valida histórico e revogações antes de executar qualquer candidata."""

from pathlib import Path
import sys
import zipfile

import component_catalog as catalog
import component_updates as updates
from verify_yt_release import require, read_file, sha
from datetime import UTC, datetime

SIGNED = "yt-catalogue.signed.json"
CHANNEL = (
    "https://raw.githubusercontent.com/John-Harrison291/EduDownloader/main/tools/"
    + SIGNED
)
AUTH_WHEELS = {"cryptography", "cffi", "pycparser"}


def load_crypto(paths, root):
    """Usa somente wheels previamente conferidos nos dois registros do projeto."""
    dest = root / "authority"
    dest.mkdir()
    total = 0
    for path in paths:
        if Path(path).name.split("-")[0] not in AUTH_WHEELS:
            continue
        with zipfile.ZipFile(path) as archive:
            for entry in archive.infolist():
                parts = entry.filename.split("/")
                if entry.is_dir():
                    continue
                require(
                    all(
                        x and x not in (".", "..") and ":" not in x and "\\" not in x
                        for x in parts
                    ),
                    "Nome inválido",
                )
                total += entry.file_size
                require(total <= 24 * 1024 * 1024, "Dependência excessiva")
                output = dest.joinpath(*parts)
                output.parent.mkdir(parents=True, exist_ok=True)
                with output.open("xb") as stream:
                    stream.write(archive.read(entry))
    sys.path.insert(0, str(dest))
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

    require(Ed25519PublicKey is not None, "Ed25519 indisponível")


def guard(base, candidate, *, transport=None):
    keys = catalog.REMOTE_CATALOGUE_KEYS
    path = Path(__file__).resolve().parent / SIGNED
    url = updates.REMOTE_CATALOGUE_URL
    if not keys and url is None:
        require(not path.exists(), "Canal não configurado")
        return None
    require(bool(keys) and url == CHANNEL, "Canal divergente")
    raw = read_file(path, catalog.CATALOGUE_LIMIT)
    if transport is not None:
        current = transport.read_bytes(
            CHANNEL,
            limit=catalog.CATALOGUE_LIMIT,
            allowed_hosts=frozenset({"raw.githubusercontent.com"}),
        )
        require(current == raw, "Histórico publicado diferente do checkout")
    history = catalog.verify_signed_catalogue(raw, keys)
    require(
        history.issued <= datetime.now(UTC)
        and history.revision > base.revision
        and base.revoked <= history.revoked,
        "Histórico divergente",
    )
    catalog._check_yt_history(base, base, history)
    version = candidate["version"]
    require(not history.is_revoked("yt-dlp", version), "Versão revogada")
    for entry in history.approvals:
        require(entry.component == "yt-dlp", "Catálogo misto")
        require(
            catalog.version_key(version) >= catalog.version_key(entry.version),
            "Downgrade",
        )
    updated = catalog.parse_catalogue(
        dict(
            schema=1,
            edition="community",
            revision=history.revision + 1,
            approvals=[candidate],
            revoked=[],
            issued=history.issued.strftime("%Y-%m-%dT%H:%M:%SZ"),
            expires=history.expires.strftime("%Y-%m-%dT%H:%M:%SZ"),
        )
    )
    for entry in history.approvals:
        if catalog.version_key(entry.version) == catalog.version_key(version):
            require(entry == updated.approvals[0], "Substituição de versão")
    return sha(raw)
