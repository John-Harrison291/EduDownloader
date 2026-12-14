"""Recupera apenas os componentes fixados do portátil oficial, sem executá-lo."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import zipfile

from component_transactions import ordinary_component_path
from ocr_component_delivery import validate_ocr_component
from validate_distribution import sha256_file
from validate_frozen_candidate import V1_4_RC2_EXTERNAL_BINARY_BASELINE

ARCHIVE_NAME = "EduDownloader-3.0.0-Community"
ARCHIVE_SHA256 = "f912e4d067d3e4c0beb0385b67c8ff03177eff44c377fa3dfce8e292085b6a81"
ARCHIVE_SIZE = 204560270
ROOT = Path(__file__).resolve().parent


def extract_inputs(archive: Path, destination: Path) -> None:
    if not ordinary_component_path(archive) or not ordinary_component_path(destination):
        raise ValueError("Caminho de insumo redirecionado")
    if destination.exists():
        raise FileExistsError("Escolha uma pasta nova para os insumos")
    manifest = json.loads(
        (ROOT / "docs/windows/OCR_COMMUNITY_DELIVERY_MANIFEST.json").read_bytes()
    )
    expected = {
        name: (name, spec["sha256"].lower(), None)
        for name, spec in V1_4_RC2_EXTERNAL_BINARY_BASELINE.items()
    }
    for name, spec in manifest["files"].items():
        if (
            not name
            or any(part in ("", ".", "..") for part in name.split("/"))
            or ":" in name
            or "\\" in name
        ):
            raise ValueError("Caminho inválido no manifesto OCR")
        expected["Componentes/OCR/" + name] = (
            "Componentes/OCR-Community/" + name,
            spec["sha256"],
            spec["bytes"],
        )
    with archive.open("rb") as stream:
        if (
            archive.stat().st_size != ARCHIVE_SIZE
            or hashlib.file_digest(stream, "sha256").hexdigest() != ARCHIVE_SHA256
        ):
            raise ValueError("ZIP oficial não corresponde à versão homologada")
        stream.seek(0)
        with (
            zipfile.ZipFile(stream) as package,
            tempfile.TemporaryDirectory(dir=destination.parent) as temp,
        ):
            names = package.namelist()
            stage = Path(temp) / "inputs"
            for member, (relative, digest, size) in expected.items():
                key = ARCHIVE_NAME + "/" + member
                if names.count(key) != 1:
                    raise ValueError(f"Membro ausente ou duplicado: {member}")
                info = package.getinfo(key)
                if info.file_size > 256 * 1024**2 or (
                    size is not None and size != info.file_size
                ):
                    raise ValueError(f"Tamanho inesperado: {member}")
                target = stage / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                with package.open(info) as source, target.open("xb") as output:
                    shutil.copyfileobj(source, output, length=1024**2)
                if sha256_file(target).lower() != digest:
                    raise ValueError(f"Componente divergente: {member}")
            validate_ocr_component(ROOT, source=stage / "Componentes/OCR-Community")
            stage.rename(destination)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    extract_inputs(args.archive, args.destination)
    print("Quatro executáveis e OCR validados.")
