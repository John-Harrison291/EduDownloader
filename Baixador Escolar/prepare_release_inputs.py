"""Confere os insumos do portátil histórico e o yt-dlp da versão atual."""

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
from validate_distribution import (
    YTDLP_APPROVED_SHA256,
    YTDLP_APPROVED_SIZE,
    sha256_file,
)
from validate_frozen_candidate import COMMUNITY_EXTERNAL_BINARY_BASELINE

ARCHIVE_NAME = "EduDownloader-3.0.0-Community"
ARCHIVE_SHA256 = "f912e4d067d3e4c0beb0385b67c8ff03177eff44c377fa3dfce8e292085b6a81"
ARCHIVE_SIZE = 204560270
ROOT = Path(__file__).resolve().parent


def _stage_ytdlp(source: Path, target: Path) -> None:
    if not ordinary_component_path(source) or not source.is_file():
        raise ValueError("Origem inválida do yt-dlp")
    if (
        source.stat().st_size != YTDLP_APPROVED_SIZE
        or sha256_file(source).upper() != YTDLP_APPROVED_SHA256
    ):
        raise ValueError("O yt-dlp não corresponde à versão da candidata")
    with source.open("rb") as stream, target.open("xb") as output:
        remaining = YTDLP_APPROVED_SIZE
        while remaining:
            chunk = stream.read(min(remaining, 1024**2))
            if not chunk:
                raise ValueError("yt-dlp incompleto")
            output.write(chunk)
            remaining -= len(chunk)
        if stream.read(1):
            raise ValueError("Tamanho inesperado do yt-dlp")
    if sha256_file(target).upper() != YTDLP_APPROVED_SHA256:
        raise ValueError("yt-dlp divergente após a cópia")


MEDIA_ARCHIVE_SHA256 = (
    "a0191b4fefe52e6f80478b59a81c04ff00eff0a61533211df8bc9fabe6e84088"
)
MEDIA_ARCHIVE_SIZE = 81419935
MEDIA_ARCHIVE_ROOT = "ffmpeg-n8.1.4-41-gffe6cbcbb3-win64-lgpl-shared-8.1"


def stage_media(archive: Path, stage: Path) -> None:
    if (
        not ordinary_component_path(archive)
        or not archive.is_file()
        or not ordinary_component_path(stage)
    ):
        raise ValueError("Arquivo ou destino de mídia inválido")
    with archive.open("rb") as stream:
        if (
            archive.stat().st_size != MEDIA_ARCHIVE_SIZE
            or hashlib.file_digest(stream, "sha256").hexdigest() != MEDIA_ARCHIVE_SHA256
        ):
            raise ValueError("ZIP de mídia divergente")
        stream.seek(0)
        with zipfile.ZipFile(stream) as package:
            names = package.namelist()
            (stage / "Midia").mkdir()
            for relative, spec in COMMUNITY_EXTERNAL_BINARY_BASELINE.items():
                if not relative.startswith("Midia/"):
                    continue
                key = MEDIA_ARCHIVE_ROOT + "/bin/" + Path(relative).name
                if (
                    names.count(key) != 1
                    or package.getinfo(key).file_size > 256 * 1024**2
                ):
                    raise ValueError("Membro de mídia inválido")
                target = stage / relative
                with package.open(key) as source, target.open("xb") as output:
                    shutil.copyfileobj(source, output, 1024**2)
                if sha256_file(target).upper() != spec["sha256"]:
                    raise ValueError("Hash de mídia divergente")


def extract_inputs(
    archive: Path, destination: Path, ytdlp: Path, media: Path | None = None
) -> None:
    if not ordinary_component_path(archive) or not ordinary_component_path(destination):
        raise ValueError("Caminho de insumo redirecionado")
    if destination.exists():
        raise FileExistsError("Escolha uma pasta nova para os insumos")
    manifest = json.loads(
        (ROOT / "docs/windows/OCR_COMMUNITY_DELIVERY_MANIFEST.json").read_bytes()
    )
    expected = {
        name: (name, spec["sha256"].lower(), None)
        for name, spec in COMMUNITY_EXTERNAL_BINARY_BASELINE.items()
        if name == "deno.exe"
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
            if media is None:
                raise ValueError("Informe o ZIP compartilhado do FFmpeg")
            stage_media(media, stage)
            _stage_ytdlp(ytdlp, stage / "yt-dlp.exe")
            validate_ocr_component(ROOT, source=stage / "Componentes/OCR-Community")
            stage.rename(destination)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("ytdlp", type=Path)
    parser.add_argument("media", type=Path)
    args = parser.parse_args()
    extract_inputs(args.archive, args.destination, args.ytdlp, args.media)
    print("Quatro executáveis, sete bibliotecas de mídia e OCR validados.")
