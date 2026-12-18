"""Pinned source assets for EduDownloader 3.1.0.

This module validates local evidence only. It never publishes or downloads it.
"""

from __future__ import annotations

import hashlib
import shutil
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent
SOURCE_INFORMATION = PROJECT_ROOT / "Licencas" / "THIRD_PARTY_SOURCE_INFORMATION.txt"
SOURCE_ASSETS = (
    (
        "Qt",
        "build-compliance-qt/EduDownloader-ThirdParty-Source-Qt-6.12.1-CVE-2026-124650.zip",
        86958130,
        "F612396724CD126344F4D3639150AEE7BE00E116F3D2189A12EA27062EE763F4",
        "1095E29A1C9B7B5FC4A6C48A431CFB4A712607802561328039AB576527E0E4CE",
    ),
    (
        "GnuPG/MSYS",
        "build-compliance-verifier/EduDownloader-ThirdParty-Source-GnuPG-MSYS-2.4.9.zip",
        175022390,
        "F4FF23E85DDE5E8627F5A0BB332257DFA096D446ED8DE647909ACB5F9D4A07E9",
        "F2F9E6E643DA75126A752E0CD5C3E29916C97E78FD2521C751B686E0CC8ADAF1",
    ),
    (
        "yt-dlp",
        "build-compliance-yt-dlp/EduDownloader-ThirdParty-Source-yt-dlp-2026.12.12.zip",
        222801191,
        "D7ECF4AEEAF59F3185B7F9E8C4D52A59005C559B803EF0048AA518498C86A3E8",
        "1A6711AC9CD870F9DFDF463C710C01E49B7B334AE221C7BEF22AF80A3E829F03",
    ),
    (
        "Deno",
        "build-compliance-deno/EduDownloader-ThirdParty-Source-Deno-2.9.5-COMPLETE.zip",
        268_052_753,
        "C0A2B121B96AF8E52DE6A01E31DBD5711948F19B3550E57DB4C27A5F558A54C8",
        "631B9722D989E073651B928AC79F42B02F4330941D3BBC668FEE8BD19F43ED6F",
    ),
    (
        "FFmpeg/FFprobe BtbN",
        "build-compliance-ffmpeg-btbn/EduDownloader-ThirdParty-Source-FFmpeg-BtbN-8.1.4-41-shared.zip",
        709838750,
        "EF0F2DA9AD3EE091F10F24E40F5DBBA2C3386AF8DEAA4D27C209DF7D2C9E7887",
        "CA5048893E1120CB2EAC1E53C223B6C952A269D5DAE50BA1726F328A6665A1FE",
    ),
)


def _source_version_issues() -> list[str]:
    """A fonte histórica de agosto não serve ao novo executável combinado."""
    return [
        "yt-dlp 2026.12.12: fontes correspondentes incompletas"
        for component, path, *_ in SOURCE_ASSETS
        if component == "yt-dlp"
        and Path(path).name != "EduDownloader-ThirdParty-Source-yt-dlp-2026.12.12.zip"
    ] + [
        "FFmpeg/FFprobe 8.1.4: a oferta de agosto não corresponde ao par ativo"
        for component, relative, *_ in SOURCE_ASSETS
        if component == "FFmpeg/FFprobe BtbN"
        and Path(relative).name
        != "EduDownloader-ThirdParty-Source-FFmpeg-BtbN-8.1.4-41-shared.zip"
    ]


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest().upper()


def find_source_delivery_issues(root: Path = PROJECT_ROOT) -> list[str]:
    """Reject missing, changed, or undocumented separate source assets."""
    issues = _source_version_issues()
    try:
        notice = (root / "Licencas" / SOURCE_INFORMATION.name).read_text(
            encoding="utf-8"
        )
    except (OSError, UnicodeError):
        return ["Informação de fontes entregue no pacote ausente ou ilegível"]
    for component, relative, size, digest, inventory in SOURCE_ASSETS:
        source = root / relative
        if source.name not in notice or digest not in notice or inventory not in notice:
            issues.append(f"Asset de fonte sem instrução/identidade: {component}")
        if not source.is_file():
            issues.append(f"Asset de fonte ausente: {component}")
            continue
        if source.stat().st_size != size or _sha256(source) != digest:
            issues.append(f"Asset de fonte divergente: {component}")
    return issues


def stage_source_assets(
    release_dir: Path, *, root: Path = PROJECT_ROOT, replace: bool = False
) -> tuple[Path, ...]:
    """Copy pinned bundles beside a future public ZIP, never silently replacing."""
    issues = find_source_delivery_issues(root)
    if issues:
        raise ValueError("; ".join(issues))
    release_dir.mkdir(parents=True, exist_ok=True)
    targets: list[Path] = []
    for _, relative, size, digest, _ in SOURCE_ASSETS:
        source = root / relative
        target = release_dir / source.name
        if target.exists():
            if target.stat().st_size == size and _sha256(target) == digest:
                targets.append(target)
                continue
            if not replace:
                raise ValueError(f"Asset de fonte existente diverge: {target.name}")
        temporary = release_dir / f"{source.name}.tmp"
        if temporary.exists():
            raise ValueError(f"Cópia parcial de fonte encontrada: {temporary.name}")
        try:
            shutil.copyfile(source, temporary)
            if temporary.stat().st_size != size or _sha256(temporary) != digest:
                raise ValueError(f"Cópia de fonte divergente: {source.name}")
            temporary.replace(target)
        finally:
            if temporary.exists():
                temporary.unlink()
        targets.append(target)
    return tuple(targets)


def find_staged_source_issues(release_dir: Path) -> list[str]:
    """Validate the separate files beside a public release ZIP."""
    issues = _source_version_issues()
    for component, relative, size, digest, _ in SOURCE_ASSETS:
        path = release_dir / Path(relative).name
        if not path.is_file():
            issues.append(f"Asset de fonte não entregue: {component}")
        elif path.stat().st_size != size or _sha256(path) != digest:
            issues.append(f"Asset de fonte entregue diverge: {component}")
    return issues


def main() -> int:
    issues = find_source_delivery_issues()
    if issues:
        for issue in issues:
            print(f"ERRO: {issue}", file=sys.stderr)
        return 1
    print("Materiais de fontes verificados localmente.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
