"""Pré-homologação offline do yt-dlp para o mantenedor. Não executa nem aprova o arquivo."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
import hashlib
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tarfile
import tempfile

APP = Path(__file__).resolve().parents[1] / "Baixador Escolar"
sys.path.insert(0, str(APP))
from component_transactions import verified_builtin  # noqa: E402
from component_catalog import (  # noqa: E402
    parse_catalogue,
    version_key,
    CATALOGUE_LIMIT,
    load_local_catalogue,
)
from yt_dlp_update import (  # noqa: E402
    MAX_BINARY_BYTES,
    MAX_METADATA_BYTES,
    MAX_SUMS_BYTES,
    RELEASE_ROOT,
    UpdateError,
    parse_official_release,
    parse_official_sums,
)

# Fixados fora do conjunto recebido. Uma rotação exige autenticação independente.
PUBLIC_KEY_SHA256 = "45d6b415928b5f3e228b461fa9e6d7eb56a824931c785ece00279a06c7a6d6e5"
SIGNER = "AC0CBBE6848D6A873464AF4E57CF65933B5A7581"
GPG_BIN = Path("C:/Program Files/Git/usr/bin")


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def read_file(path, limit):
    require(
        path.is_file()
        and not any(x.is_symlink() or x.is_junction() for x in (path, *path.parents)),
        "Arquivo local inválido",
    )
    with path.open("rb") as fp:
        raw = fp.read(limit + 1)
    require(0 < len(raw) <= limit, "Tamanho fora da política")
    return raw


def signer_time(raw):
    events = [line.split() for line in raw.decode("ascii", "replace").splitlines()]
    require(
        all(
            len(item) >= 2
            and item[0] == "[GNUPG:]"
            and item[1] in {"NEWSIG", "KEY_CONSIDERED", "SIG_ID", "GOODSIG", "VALIDSIG"}
            for item in events
        ),
        "Status GPG inválido",
    )
    valid = [item[2:] for item in events if item[1] == "VALIDSIG"]
    require(
        len(valid) == 1
        and sum(item[1] == "GOODSIG" for item in events) == 1
        and sum(item[1] == "NEWSIG" for item in events) == 1,
        "Assinatura ausente ou ambígua",
    )
    fields = valid[0]
    require(
        len(fields) == 10
        and fields[0] == fields[-1] == SIGNER
        and fields[3:7] == ["0", "4", "0", "1"]
        and fields[7] in ("8", "9", "10")
        and fields[8] == "00",
        "Signatário ou algoritmo não aprovado",
    )
    return datetime.fromtimestamp(int(fields[2]), UTC)


def verify_gpg(key, signature, sums):
    require(sha(key) == PUBLIC_KEY_SHA256, "Chave pública divergente")
    # Não usar o chaveiro pessoal, chaves de rede ou programas encontrados no PATH.
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp)
        env = {
            name: os.environ[name]
            for name in ("SYSTEMROOT", "WINDIR")
            if name in os.environ
        }
        env.update(GNUPGHOME=temp, HOME=temp, LC_ALL="C", TEMP=temp, TMP=temp)

        def run(name, args, raw=b""):
            program = GPG_BIN / name
            require(
                program.is_file()
                and not any(
                    f.is_symlink() or f.is_junction()
                    for f in (program, *program.parents)
                ),
                "Ferramenta GnuPG indisponível",
            )
            proc = subprocess.run(
                [str(program), *args],
                cwd=work,
                env=env,
                input=raw,
                capture_output=True,
                timeout=15,
                shell=False,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            require(proc.returncode == 0, "GnuPG recusou a assinatura ou o chaveiro")
            return proc.stdout

        keyring = run(
            "gpg.exe", ["--no-options", "--batch", "--no-autostart", "--dearmor"], key
        )
        (work / "keyring.gpg").write_bytes(keyring)
        (work / "sums").write_bytes(sums)
        (work / "sums.sig").write_bytes(signature)
        result = run(
            "gpgv.exe",
            [
                "--homedir",
                ".",
                "--keyring",
                "./keyring.gpg",
                "--status-fd",
                "1",
                "sums.sig",
                "sums",
            ],
        )
        return signer_time(result)


def source_identity(raw, tag, license_raw):
    found = {}
    total = 0
    names = {"yt-dlp/yt_dlp/version.py", "yt-dlp/LICENSE"}
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r|gz") as archive:
        for index, member in enumerate(archive):
            total += member.size
            require(
                0 <= member.size and total <= 128 * 1024 * 1024 and index < 20000,
                "Fonte fora dos limites",
            )
            if member.name not in names:
                continue
            require(
                member.isfile() and member.name not in found and member.size <= 65536,
                "Entrada inválida ou duplicada",
            )
            found[member.name] = archive.extractfile(member).read()
    require(
        set(found) == names and found["yt-dlp/LICENSE"] == license_raw,
        "Licença ou identidade ausente",
    )
    version = found["yt-dlp/yt_dlp/version.py"].decode("ascii")
    for field, wanted in (
        ("__version__", tag),
        ("_pkg_version", tag),
        ("CHANNEL", "stable"),
        ("ORIGIN", "yt-dlp/yt-dlp"),
    ):
        require(
            re.findall(r"(?m)^" + field + r" = (.+)$", version) == [repr(wanted)],
            "Versão, canal ou origem divergente",
        )
    heads = re.findall(r"(?m)^RELEASE_GIT_HEAD = '([0-9a-f]{40})'$", version)
    require(len(heads) == 1, "Revisão ausente")
    return heads[0]


def verify_binary(raw, notice):
    from PyInstaller.archive.readers import CArchiveReader
    import pefile

    pe = pefile.PE(data=raw, fast_load=True)
    try:
        require(
            pe.FILE_HEADER.Machine == 0x8664 and pe.OPTIONAL_HEADER.Magic == 0x20B,
            "Executável diferente de Windows x64",
        )
    finally:
        pe.close()
    with tempfile.TemporaryDirectory() as temp:
        path = Path(temp) / "archive.bin"
        path.write_bytes(raw)
        archive = CArchiveReader(str(path))
        key = "THIRD_PARTY_LICENSES.txt"
        require(
            key in archive.toc and 0 < archive.toc[key][2] <= MAX_METADATA_BYTES,
            "Avisos internos ausentes",
        )
        require(
            archive.extract(key).replace(b"\r\n", b"\n")
            == notice.replace(b"\r\n", b"\n"),
            "Avisos internos divergentes",
        )


def verify(folder, metadata):
    release = parse_official_release(metadata)
    version = release.version
    issued = date.fromisoformat(version[:10].replace(".", "-"))
    raw_catalogue = verified_builtin(
        APP / "installer/community-components-v1.json", CATALOGUE_LIMIT
    )
    builtin = load_local_catalogue(raw_catalogue)
    prior = builtin.available("yt-dlp")
    require(
        prior
        and not builtin.is_revoked("yt-dlp", version)
        and version_key(version) >= version_key(prior.version),
        "Versão revogada ou anterior à base",
    )
    record = json.loads(metadata)
    require(record.get("immutable") is True, "Release ainda mutável")
    assets = record["assets"]

    def asset(name, limit):
        rows = [item for item in assets if item.get("name") == name]
        require(
            len(rows) == 1
            and rows[0]["state"] == "uploaded"
            and rows[0]["browser_download_url"] == f"{RELEASE_ROOT}/{version}/{name}",
            "Ativo inesperado",
        )
        raw = read_file(folder / name, limit)
        require(
            rows[0]["size"] == len(raw) and rows[0]["digest"] == "sha256:" + sha(raw),
            "Metadados divergentes",
        )
        return raw

    sums = asset("SHA2-256SUMS", MAX_SUMS_BYTES)
    signature = asset("SHA2-256SUMS.sig", 16384)
    signed = verify_gpg(read_file(folder / "public.key", 65536), signature, sums)
    require(
        issued <= signed.date() <= issued + timedelta(days=3)
        and signed <= datetime.now(UTC) + timedelta(minutes=5),
        "Data de assinatura incompatível",
    )
    binary = asset("yt-dlp.exe", MAX_BINARY_BYTES)
    require(
        parse_official_sums(sums) == sha(binary) == release.binary_digest,
        "Executável ausente da lista assinada",
    )
    source = asset("yt-dlp.tar.gz", 32 * 1024 * 1024)
    require(
        re.findall(rb"(?m)^([0-9a-f]{64}) [ *]yt-dlp\.tar\.gz\r?$", sums)
        == [sha(source).encode()],
        "Fonte não autenticada",
    )
    notices = {
        item.files[0].target: item.sha256
        for item in prior.assets
        if item.files[0].target in prior.notices
    }
    require(
        notices.keys() == {"LICENSE", "THIRD_PARTY_LICENSES.txt"},
        "Conjunto de avisos não aprovado",
    )
    docs = {name: read_file(folder / name, MAX_METADATA_BYTES) for name in notices}
    require(
        {key: sha(raw) for key, raw in docs.items()} == notices,
        "Avisos alterados, revisar antes de prosseguir",
    )
    commit = source_identity(source, version, docs["LICENSE"])
    verify_binary(binary, docs["THIRD_PARTY_LICENSES.txt"])
    template = json.loads(raw_catalogue)
    entry = next(
        x
        for x in template["approvals"]
        if x["component"] == "yt-dlp" and x["version"] == prior.version
    )
    entry["version"] = version
    entry["provenance"] = release.release_url
    entries = {"yt-dlp.exe": binary, "SHA2-256SUMS": sums, **docs}
    for item in entry["assets"]:
        (file,) = item["files"]
        payload = entries[file["target"]]
        if version == prior.version:
            require(
                sha(payload) == file["sha256"],
                "Não reemitir a mesma versão com bytes diferentes",
            )
        for node in [item, file]:
            node.update(sha256=sha(payload), size=len(payload))
        item["url"] = item["url"].replace(prior.version, version)
    parse_catalogue(template)
    return {
        "status": "REQUIRES_COMPATIBILITY_TESTS",
        "approved": False,
        "signer": SIGNER,
        "signed_utc": signed.isoformat(),
        "signature_sha256": sha(signature),
        "source_sha256": sha(source),
        "source_commit": commit,
        "candidate": entry,
    }


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Informe a pasta de arquivos oficiais e o JSON da release.")
    try:
        result = verify(
            Path(sys.argv[1]), read_file(Path(sys.argv[2]), MAX_METADATA_BYTES)
        )
        print(json.dumps(result, sort_keys=True, indent=2))
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        RuntimeError,
        tarfile.TarError,
        subprocess.SubprocessError,
        UpdateError,
    ) as exc:
        raise SystemExit(f"Pré-homologação recusada ({type(exc).__name__})") from None
