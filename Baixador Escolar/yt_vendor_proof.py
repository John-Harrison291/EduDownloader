"""Autoridade estável do yt-dlp x64. Só dados autenticados chegam aos leitores de PE e tar."""

from __future__ import annotations

import hashlib
import io
import os
import re
import subprocess
import sys
import tarfile
import tempfile
from datetime import UTC, datetime, timedelta
from functools import lru_cache
from pathlib import Path

from component_transactions import ordinary_component_path
from yt_dlp_update import (
    MAX_METADATA_BYTES,
    MAX_SUMS_BYTES,
    UpdateError,
    _read_metadata,
    _sha256_file,
    _version_tuple,
    parse_official_sums,
)

PUBLIC_KEY_SHA256 = "45d6b415928b5f3e228b461fa9e6d7eb56a824931c785ece00279a06c7a6d6e5"
SIGNER = "AC0CBBE6848D6A873464AF4E57CF65933B5A7581"
VERIFIER = {
    "gpgv.exe": "e5b9f232083ac4c7427ad4923e21d26bae0c8b8554db3344ef388088f92919fe",
    "msys-assuan-9.dll": "3eaf1c57c85b1ca2303e7d9544c0a96507f483aae7ae5a1125dfde09bdb12b26",
    "msys-gpg-error-0.dll": "a53ec385fd2133d39dd6074ee8262a6904d0c5f63ec30720e0d8acb1a75fd38c",
    "msys-intl-8.dll": "50f7de0c712d867ddca2c9eb8562ca6ee2d69e120e798ec6126ad29dd1ed5402",
    "msys-iconv-2.dll": "50012969ed96a5232220185d2fc1ac1e3abe5790f6b3027f4fc3c4cad3fd38f0",
    "msys-2.0.dll": "e55be2d89f2756f540a8f2acf18cd14bf275d1187a32d5189946ee5c896bcf03",
    "msys-bz2-1.dll": "1082896c71da5e62dfd8e421fba35fa3123e6e1e2782381c08258917117b51cd",
    "msys-gcrypt-20.dll": "660e7e5441e6ddb9debb5db0f04b3e56c0cf7a6a22be14958a40b366e5f32e1c",
    "msys-gcc_s-seh-1.dll": "59b816ee2880c2140ac8d7726f59e4e7435e309f272a80fd590d3130215f77f5",
    "msys-npth-0.dll": "740e76727c26411d263788f175e4d12420a88079544bb690fd3a2f4d97f4845b",
    "msys-z.dll": "f548bb1632160282c3853415182d695c655d0eb7c12aa42a0538161898694b6f",
    "keyring.gpg": "37c26884ec87abd20e37869a40a86c1c6a3e3683190d7057b2ee0ab021d55312",
}
PROOF = {
    "SHA2-256SUMS": MAX_SUMS_BYTES,
    "SHA2-256SUMS.sig": 16384,
    "yt-dlp.tar.gz": 32 * 1024 * 1024,
}
NOTICES = ("LICENSE", "THIRD_PARTY_LICENSES.txt")


def require(ok, reason):
    if not ok:
        raise UpdateError(reason)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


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


def verifier_root():
    return Path(getattr(sys, "_MEIPASS", Path(__file__).parent)) / "yt-verifier"


def check_verifier(root):
    require(
        ordinary_component_path(root)
        and root.is_dir()
        and {p.name for p in root.iterdir()} == set(VERIFIER),
        "verifier_missing",
    )
    for name, digest in VERIFIER.items():
        path = root / name
        require(
            ordinary_component_path(path)
            and path.is_file()
            and path.stat().st_size < 8 * 1024 * 1024
            and _sha256_file(path) == digest,
            "verifier_changed",
        )


def signature(tag, sums, sig):
    root = verifier_root()
    check_verifier(root)
    require(
        0 < len(sig) <= PROOF["SHA2-256SUMS.sig"] and 0 < len(sums) <= MAX_SUMS_BYTES,
        "invalid_signature_size",
    )
    with tempfile.TemporaryDirectory(prefix="yt-proof-") as scratch:
        folder = Path(scratch)
        require(ordinary_component_path(folder), "unsafe_scratch")
        (folder / "sums").write_bytes(sums)
        (folder / "sums.sig").write_bytes(sig)
        (folder / "keyring.gpg").write_bytes((root / "keyring.gpg").read_bytes())
        require(
            _sha256_file(folder / "keyring.gpg") == VERIFIER["keyring.gpg"],
            "key_changed",
        )
        env = {k: os.environ[k] for k in ("SYSTEMROOT", "WINDIR") if k in os.environ}
        env.update(
            HOME=scratch, GNUPGHOME=scratch, TMP=scratch, TEMP=scratch, LC_ALL="C"
        )
        result = subprocess.run(
            [
                str(root / "gpgv.exe"),
                "--homedir",
                ".",
                "--keyring",
                "./keyring.gpg",
                "--status-fd",
                "1",
                "sums.sig",
                "sums",
            ],
            cwd=folder,
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            timeout=10,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
    require(result.returncode == 0, "signature_invalid")
    signed = signer_time(result.stdout)
    issued = datetime.strptime(tag[:10], "%Y.%m.%d").date()
    require(
        issued <= signed.date() <= issued + timedelta(days=3)
        and signed <= datetime.now(UTC) + timedelta(minutes=5),
        "signature_time",
    )
    return signed


def signed_pair(sums):
    binary = parse_official_sums(sums)
    files = {}
    for line in sums.decode("ascii").splitlines():
        name = line[66:]
        require(
            re.fullmatch(r"[A-Za-z0-9_.-]+", name)
            and name == name.rstrip(".")
            and name.lower() not in files,
            "ambiguous_sum",
        )
        files[name.lower()] = line[:64].lower()
    require(
        re.search(rb"(?m)^[0-9a-f]{64} [ *]yt-dlp\.tar\.gz\r?$", sums),
        "unsigned_source",
    )
    return binary, files["yt-dlp.tar.gz"]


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


def binary_identity(path, version, notice):
    import pefile
    from PyInstaller.archive.readers import CArchiveReader

    with pefile.PE(str(path), fast_load=True) as pe:
        require(
            pe.FILE_HEADER.Machine == 0x8664 and pe.OPTIONAL_HEADER.Magic == 0x20B,
            "not_windows_x64",
        )
        pe.parse_data_directories(
            directories=[pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_RESOURCE"]]
        )
        (fixed,) = pe.VS_FIXEDFILEINFO
        words = (
            fixed.FileVersionMS >> 16,
            fixed.FileVersionMS & 65535,
            fixed.FileVersionLS >> 16,
            fixed.FileVersionLS & 65535,
        )
        values = _version_tuple(version)
        require(words == values + (0,) * (4 - len(values)), "version_resource")
        tables = [
            t.entries
            for group in pe.FileInfo
            for info in group
            for t in getattr(info, "StringTable", ())
        ]
        require(
            tables
            and all(
                t.get(b"FileVersion") == version.encode("ascii")
                and t.get(b"ProductName") == b"yt-dlp"
                and t.get(b"OriginalFilename") == b"yt-dlp.exe"
                for t in tables
            ),
            "pe_identity",
        )
    archive = CArchiveReader(str(path))
    key = "THIRD_PARTY_LICENSES.txt"
    require(
        key in archive.toc
        and 0 < archive.toc[key][2] <= MAX_METADATA_BYTES
        and archive.extract(key).replace(b"\r\n", b"\n")
        == notice.replace(b"\r\n", b"\n"),
        "notice_mismatch",
    )


@lru_cache(maxsize=4)
def _validated(version, binary, digests, executable_hash):
    # Chave do cache inclui todos os bytes por SHA-256. Reabertura começa sem cache.
    files = {
        name: _read_metadata(binary.parent / name, limit)
        for name, limit in {
            **PROOF,
            **dict.fromkeys(NOTICES, MAX_METADATA_BYTES),
        }.items()
    }
    require(
        all(
            contents and sha(contents) == dict(digests)[name]
            for name, contents in files.items()
        ),
        "evidence_changed",
    )
    sums = files["SHA2-256SUMS"]
    signed = signature(version, sums, files["SHA2-256SUMS.sig"])
    source = files["yt-dlp.tar.gz"]
    require(signed_pair(sums) == (executable_hash, sha(source)), "wrong_signed_pair")
    source_identity(source, version, files["LICENSE"])
    require(_sha256_file(binary) == executable_hash, "binary_hash_mismatch")
    binary_identity(binary, version, files["THIRD_PARTY_LICENSES.txt"])
    return signed


def authenticate(version, binary, digests, executable_hash):
    try:
        require(set(digests) == set(PROOF) | set(NOTICES), "missing_evidence")
        for name, limit in {
            **PROOF,
            **dict.fromkeys(NOTICES, MAX_METADATA_BYTES),
        }.items():
            path = binary.parent / name
            require(
                ordinary_component_path(path)
                and path.is_file()
                and 0 < path.stat().st_size <= limit
                and _sha256_file(path) == digests[name],
                "invalid_evidence",
            )
        require(
            ordinary_component_path(binary) and _sha256_file(binary) == executable_hash,
            "binary_hash_mismatch",
        )
        signed = _validated(
            version, binary, tuple(sorted(digests.items())), executable_hash
        )
        require(signed <= datetime.now(UTC) + timedelta(minutes=5), "signature_time")
    except UpdateError:
        raise
    except Exception:
        raise UpdateError("verification_unavailable") from None
