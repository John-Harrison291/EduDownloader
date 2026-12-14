"""Verifica a resposta Authenticode de um serviço externo. Nunca solicita assinatura."""

import argparse
import base64
import hashlib
import json
from pathlib import Path
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "Baixador Escolar"))
from constants import APP_NAME, APP_VERSION  # noqa: E402
import windows_signing as signing  # noqa: E402

ALLOWED = signing.OWN_EXECUTABLES
SHA256_OID = "2.16.840.1.101.3.4.2.1"
CMS = r"""
Add-Type -AssemblyName System.Security
$f=[IO.File]::OpenRead($env:EDU_FILE)
try {
  $f.Position=[long]$env:EDU_OFFSET
  $r=[IO.BinaryReader]::new($f)
  $blob=$r.ReadBytes([int]$env:EDU_SIZE)
} finally { $f.Dispose() }
$cms=[Security.Cryptography.Pkcs.SignedCms]::new()
$cms.Decode($blob)
if ($cms.SignerInfos.Count -ne 1) { throw 'unexpected signer count' }
$c=$cms.SignerInfos[0].Certificate
$oids=@($c.Extensions | Where-Object {$_.Oid.Value -eq '2.5.29.37'} | ForEach-Object {$_.EnhancedKeyUsages} | ForEach-Object {$_.Value})
[ordered]@{
  indirect_data=[Convert]::ToBase64String($cms.ContentInfo.Content)
  digest=$cms.SignerInfos[0].DigestAlgorithm.Value
  thumbprint=$c.Thumbprint
  code_signing=($oids -contains '1.3.6.1.5.5.7.3.3')
  content_type=$cms.ContentInfo.ContentType.Value
}|ConvertTo-Json -Compress
"""


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def pe_layout(stream):
    header = stream.read(64)
    if len(header) != 64 or header[:2] != b"MZ":
        raise signing.SigningError("Missing DOS header")
    offset = struct.unpack_from("<I", header, 60)[0]
    stream.seek(offset)
    pe = stream.read(24)
    if len(pe) != 24 or pe[:4] != b"PE\0\0":
        raise signing.SigningError("Missing PE header")
    optional = stream.read(int.from_bytes(pe[20:22], "little"))
    magic = int.from_bytes(optional[:2], "little")
    table = {0x10B: 96, 0x20B: 112}.get(magic)
    if (
        table is None
        or len(optional) < table + 40
        or int.from_bytes(optional[table - 4 : table], "little") < 5
    ):
        raise signing.SigningError("Invalid PE directories")
    certificate = table + 32
    return (
        offset + 24 + 64,
        offset + 24 + certificate,
        *struct.unpack_from("<II", optional, certificate),
    )


def compare_payload(unsigned, signed):
    """Compara todos os bytes salvo checksum, diretório, alinhamento e WIN_CERTIFICATE."""
    with unsigned.open("rb") as a, signed.open("rb") as b:
        check, directory, old_offset, old_size = pe_layout(a)
        c, d, offset, size = pe_layout(b)
        length = a.seek(0, 2)
        if (
            old_offset
            or old_size
            or (check, directory) != (c, d)
            or offset != (length + 7) & ~7
            or size < 8
            or size > 4 * 1024**2
            or offset + size != b.seek(0, 2)
        ):
            raise signing.SigningError("Unexpected PE signature layout")
        for start, stop in (
            (0, check),
            (check + 4, directory),
            (directory + 8, length),
        ):
            a.seek(start)
            b.seek(start)
            left = stop - start
            while left > 0:
                n = min(left, 1024**2)
                if a.read(n) != b.read(n):
                    raise signing.SigningError(
                        "Signed payload differs from the approved build"
                    )
                left -= n
        if b.read(offset - length) != bytes(offset - length):
            raise signing.SigningError("Unexpected padding")
        n, rev, kind = struct.unpack("<IHH", b.read(8))
        if not 8 < n <= size or size - n > 7 or (rev, kind) != (0x200, 2):
            raise signing.SigningError("Expected a single PKCS#7 signature")
        blob = b.read(n - 8)
        # Comprimento DER da ContentInfo, sem dados adicionais no alinhamento.
        if len(blob) < 4 or blob[0] != 0x30 or not 0x81 <= blob[1] <= 0x84:
            raise signing.SigningError("Invalid CMS length")
        pos = 2 + blob[1] - 128
        used = pos + int.from_bytes(blob[2:pos], "big")
        if used > len(blob) or size - 8 - used > 7 or any(blob[used:] + b.read()):
            raise signing.SigningError("Unexpected certificate padding")
        return offset + 8, used


def sha256_indirect_data(value):
    """Valida o DigestInfo do arquivo. SignTool confere o digest contra o PE."""
    if not isinstance(value, str):
        return False
    try:
        data = base64.b64decode(value, validate=True)
    except ValueError:
        return False

    def sequence(buffer):
        if len(buffer) < 2 or buffer[0] != 0x30:
            raise ValueError
        length = buffer[1]
        start = 2
        if length >= 128:
            if not 0x81 <= length <= 0x84:
                raise ValueError
            start += length - 128
            length = int.from_bytes(buffer[2:start], "big")
        if start + length > len(buffer):
            raise ValueError
        return buffer[start : start + length], buffer[start + length :]

    try:
        fields, extra = sequence(data)
        subject, rest = sequence(fields)
        digest_info, trailing = sequence(rest)
        algorithm, digest = sequence(digest_info)
    except ValueError:
        return False
    # SPC_PE_IMAGE_DATA_OBJID e SHA-256 com parâmetros NULL ou ausentes.
    oid = bytes.fromhex("0609608648016503040201")
    return (
        not extra
        and not trailing
        and subject.startswith(bytes.fromhex("060a2b06010401823702010f"))
        and algorithm in (oid, oid + b"\x05\x00")
        and len(digest) == 34
        and digest[:2] == b"\x04\x20"
    )


def validate_product(name, info):
    product = info.get("product")
    version = info.get("product_version")
    if isinstance(product, str) and isinstance(version, str):
        # O recurso VERSIONINFO do Inno reserva campos com espaços finais.
        if name == f"{APP_NAME}-{APP_VERSION}-Setup-Windows-x64.exe":
            if (
                product.rstrip(" ") == APP_NAME
                and version.rstrip(" ") == APP_VERSION + ".0"
            ):
                return
        elif name == f"{APP_NAME}.exe" and (product, version) == (
            APP_NAME,
            APP_VERSION,
        ):
            return
    raise signing.SigningError("Product metadata mismatch")


def verify(unsigned, signed, expected_hash, publisher, thumbprint, signtool):
    unsigned = signing._regular_file(unsigned)
    signed = signing._regular_file(signed)
    if (
        unsigned.name not in ALLOWED
        or signed.name != unsigned.name
        or digest(unsigned) != expected_hash.lower()
    ):
        raise signing.SigningError("Unapproved name or build hash")
    before = digest(signed)
    source = signing.inspect_signature(unsigned)
    if source["status"] != "NotSigned":
        raise signing.SigningError("Expected an unsigned own build")
    offset, size = compare_payload(unsigned, signed)
    sig = signing.verify_signature(
        signed,
        expected_publisher=publisher,
        expected_thumbprint=thumbprint,
        signtool=signing._regular_file(signtool),
        require_timestamp=True,
    )
    for info in (source, sig):
        validate_product(unsigned.name, info)
    cms = signing._powershell_json(
        CMS, {"EDU_FILE": str(signed), "EDU_OFFSET": str(offset), "EDU_SIZE": str(size)}
    )
    if (
        not sha256_indirect_data(cms.get("indirect_data"))
        or cms.get("digest") != SHA256_OID
        or cms.get("code_signing") is not True
        or cms.get("content_type") != "1.3.6.1.4.1.311.2.1.4"
        or cms.get("thumbprint") != signing._thumbprint(thumbprint)
    ):
        raise signing.SigningError("Unexpected CMS, digest, certificate or EKU")
    if digest(signed) != before or digest(unsigned) != expected_hash.lower():
        raise signing.SigningError("File changed during verification")
    return {
        "name": signed.name,
        "sha256": before,
        "input_sha256": expected_hash,
        "signature": sig,
        "cms": cms,
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ("unsigned", "signed", "signtool"):
        cli.add_argument("--" + key, type=Path, required=True)
    for key in ("expected-hash", "publisher", "thumbprint"):
        cli.add_argument("--" + key, required=True)
    print(json.dumps(verify(**vars(cli.parse_args())), indent=2))
