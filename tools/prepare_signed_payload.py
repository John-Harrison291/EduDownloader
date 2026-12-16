"""Prepare uma cópia para o Inno a partir de uma resposta Authenticode já recebida.

Não assina, solicita, executa, envia ou publica binários. O hash do recibo e o do
aplicativo de entrada devem vir da execução de build revisada separadamente.
"""

import argparse
import json
from pathlib import Path
import shutil
import tempfile

from check_signed import digest, signing, verify
from trust_inventory import artifacts, dump
from build_community_installer import _safe_path, verify_payload
from validate_edition_distribution import inventory, write_portable_zip, zip_issues

APP = "EduDownloader.exe"


def validate_delta(before, after, approved):
    old = {item["path"]: item for item in before["files"]}
    new = {item["path"]: item for item in after["files"]}
    if (
        old.keys() != new.keys()
        or len(old) != len(before["files"])
        or len(new) != len(after["files"])
        or APP not in new
        or any(old[k] != new[k] for k in new if k != APP)
        or new[APP]["sha256"].lower() != approved["sha256"]
        or old[APP]["sha256"].lower() != approved["input_sha256"].lower()
        or new[APP] == old[APP]
    ):
        raise signing.SigningError(
            "A derivação deve mudar apenas o aplicativo aprovado"
        )


def prepare(
    portable,
    output,
    receipt_hash,
    signed,
    expected_hash,
    publisher,
    thumbprint,
    signtool,
):
    source, out = _safe_path(portable), _safe_path(output)
    if (
        out.exists()
        or out.is_relative_to(source.parent.parent)
        or not out.parent.is_dir()
    ):
        raise ValueError("Use uma nova pasta separada do build original")
    original = source.parent.parent / "evidence/composition.json"
    signing._regular_file(original)
    if digest(original) != receipt_hash.lower():
        raise signing.SigningError("Recibo divergente")
    artifacts(source)
    original_hash, _ = verify_payload(source)
    proof = json.loads(original.read_bytes())
    if "approved_app" in proof:
        raise signing.SigningError("A origem precisa ser o build inicial")
    baseline = proof["distribution"]
    approved = verify(
        source / APP, signed, expected_hash, publisher, thumbprint, signtool
    )
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        stage = Path(tmp) / "input"
        payload = stage / "dist" / source.name
        shutil.copytree(source, payload, symlinks=True)
        if any(f.is_symlink() or f.is_junction() for f in payload.rglob("*")):
            raise signing.SigningError("Redirecionamento na cópia")
        shutil.copyfile(signed, payload / APP)
        after = inventory(payload)
        validate_delta(baseline, after, approved)
        if digest(original) != receipt_hash.lower() or inventory(source) != baseline:
            raise signing.SigningError("Origem modificada durante a preparação")
        (stage / "evidence").mkdir()
        archive_path = stage / (payload.name + ".zip")
        write_portable_zip(archive_path, payload)
        if zip_issues(archive_path, payload):
            raise signing.SigningError("ZIP não corresponde à derivação")
        record = {
            "source_inputs": proof["source_inputs"],
            "steps": [
                *proof["steps"],
                {"step": "verify-signed-derivation", "exit_code": 0},
            ],
            "zip_sha256": digest(archive_path).upper(),
            "zip_size": archive_path.stat().st_size,
            "scope": "Derived input only. Does not authorize release or signing.",
            "distribution": after,
            "original_receipt_sha256": receipt_hash,
            "original_payload_sha256": original_hash,
            "approved_app": approved,
        }
        receipt = stage / "evidence/composition.json"
        dump(receipt, record)
        derived_hash, size = verify_payload(payload)
        if derived_hash == original_hash:
            raise signing.SigningError("Identidade não mudou")
        dump(
            stage / "evidence/derivation.json",
            {
                "payload_sha256": derived_hash,
                "payload_bytes": size,
                "derived_receipt_sha256": digest(receipt),
            },
        )
        artifacts(payload)
        if (
            digest(original) != receipt_hash.lower()
            or digest(payload / APP) != approved["sha256"]
        ):
            raise signing.SigningError("Material alterado antes da conclusão")
        stage.rename(out)
    return derived_hash


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ("portable", "output", "signed", "signtool"):
        cli.add_argument("--" + key, type=Path, required=True)
    for key in ("receipt-hash", "expected-hash", "publisher", "thumbprint"):
        cli.add_argument("--" + key, required=True)
    print(prepare(**vars(cli.parse_args())))
