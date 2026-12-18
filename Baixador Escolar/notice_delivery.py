"""Prepara, entrega e valida a árvore de notices do candidato Community.

``prepare`` usa somente evidências locais preservadas; ``stage`` copia a
allowlist D14A para um candidato novo. ``validate`` e ``validate-candidate``
operam offline e falham de forma fechada diante de qualquer divergência.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sys
import zipfile
from collections import defaultdict
from pathlib import Path, PurePosixPath
from typing import Any, Iterable, Mapping, Sequence


PROJECT_ROOT = Path(__file__).resolve().parent
LICENSE_ROOT = PROJECT_ROOT / "Licencas"
INVENTORY_PATH = (
    PROJECT_ROOT / "docs" / "compliance" / "notices" / "NOTICE_DELIVERY_INVENTORY.json"
)
R2_COMPOSITION_PATH = (
    PROJECT_ROOT / "docs" / "compliance" / "notices" / "NOTICE_BASELINE.json"
)

R2_INVENTORY_SHA256 = "2977A447168A9E82B97A1691648DBB3DBEE434002BEDDFE3C86609FAFE755AF3"
HISTORICAL_INVENTORY_SHA256 = (
    "26B6CCDAA3332D46DAF30DCEE44100EADFA53971C990F995A418A0A65B073857"
)

GENERATED_TEXT_ARTIFACTS = (
    "CPYTHON_RUNTIME_NOTICES.txt",
    "CRYPTOGRAPHY_CFFI_THIRD_PARTY_NOTICES.txt",
    "CUSTOMTKINTER_THIRD_PARTY_NOTICES.txt",
    "FFMPEG_BTBN_NOTICE.txt",
    "YT_VERIFIER_NOTICES.txt",
    "MICROSOFT_RUNTIME_NOTICE.txt",
    "PACKAGING_LICENSES.txt",
    "TCL_LICENSES.txt",
    "THIRD_PARTY_NOTICES.txt",
    "THIRD_PARTY_SOURCE_INFORMATION.txt",
    "TK_LICENSE.txt",
)

GLOBAL_DELIVERY_ARTIFACTS = ("THIRD_PARTY_NOTICES.txt",)

PYPDFIUM2_ARTIFACTS = (
    "PYPDFIUM2_LICENSES/LICENSES/Apache-2.0.txt",
    "PYPDFIUM2_LICENSES/LICENSES/BSD-3-Clause.txt",
    "PYPDFIUM2_LICENSES/LICENSES/CC-BY-4.0.txt",
    "PYPDFIUM2_LICENSES/data/windows_x64/BUILD_LICENSES/abseil.txt",
    "PYPDFIUM2_LICENSES/data/windows_x64/BUILD_LICENSES/agg23.txt",
    "PYPDFIUM2_LICENSES/data/windows_x64/BUILD_LICENSES/fast_float.txt",
    "PYPDFIUM2_LICENSES/data/windows_x64/BUILD_LICENSES/freetype.txt",
    "PYPDFIUM2_LICENSES/data/windows_x64/BUILD_LICENSES/icu.txt",
    "PYPDFIUM2_LICENSES/data/windows_x64/BUILD_LICENSES/lcms.txt",
    "PYPDFIUM2_LICENSES/data/windows_x64/BUILD_LICENSES/libjpeg_turbo.ijg",
    "PYPDFIUM2_LICENSES/data/windows_x64/BUILD_LICENSES/libjpeg_turbo.md",
    "PYPDFIUM2_LICENSES/data/windows_x64/BUILD_LICENSES/libopenjpeg.txt",
    "PYPDFIUM2_LICENSES/data/windows_x64/BUILD_LICENSES/libpng.txt",
    "PYPDFIUM2_LICENSES/data/windows_x64/BUILD_LICENSES/libtiff.txt",
    "PYPDFIUM2_LICENSES/data/windows_x64/BUILD_LICENSES/llvm-libc.txt",
    "PYPDFIUM2_LICENSES/data/windows_x64/BUILD_LICENSES/pdfium-binaries.txt",
    "PYPDFIUM2_LICENSES/data/windows_x64/BUILD_LICENSES/pdfium.txt",
    "PYPDFIUM2_LICENSES/data/windows_x64/BUILD_LICENSES/simdutf.txt",
    "PYPDFIUM2_LICENSES/data/windows_x64/BUILD_LICENSES/zlib.txt",
)

# O aviso original do PDFium referencia README.ijg. Mantenha a cópia só nas fontes.
IJG_ORIGINAL = "PYPDFIUM2_LICENSES/data/windows_x64/BUILD_LICENSES/libjpeg_turbo.ijg"
IJG_README = "PYPDFIUM2_LICENSES/data/windows_x64/BUILD_LICENSES/README.ijg"

SOURCE_ONLY_LICENSE_ARTIFACTS = (
    IJG_README,
    "CUSTOMTKINTER_LICENSE.txt",
    "CUSTOMTKINTER_THIRD_PARTY_NOTICES.txt",
    "DARKDETECT_LICENSE.txt",
    "TCL_LICENSES.txt",
    "TK_LICENSE.txt",
    "yt-dlp/COMPOSITION.md",
    "yt-dlp/PROVENANCE.json",
    "yt-dlp/SHA2-256SUMS",
    "yt-dlp/SOURCE_CORRESPONDENCE.md",
    "yt-dlp/SOURCE_PROVENANCE.json",
)


def _family_specs() -> tuple[dict[str, Any], ...]:
    return (
        {
            "component": "Verificador OpenPGP do yt-dlp",
            "version": "GnuPG 2.4.9 / MSYS 3.6.10 / pefile 2024.8.26",
            "runtime_components": ["GnuPG/MSYS", "pefile"],
            "distributed_material": [
                "_internal/yt-verifier/gpgv.exe",
                "_internal/yt-verifier/keyring.gpg",
                "_internal/yt-verifier/msys-2.0.dll",
                "_internal/yt-verifier/msys-assuan-9.dll",
                "_internal/yt-verifier/msys-bz2-1.dll",
                "_internal/yt-verifier/msys-gcc_s-seh-1.dll",
                "_internal/yt-verifier/msys-gcrypt-20.dll",
                "_internal/yt-verifier/msys-gpg-error-0.dll",
                "_internal/yt-verifier/msys-iconv-2.dll",
                "_internal/yt-verifier/msys-intl-8.dll",
                "_internal/yt-verifier/msys-npth-0.dll",
                "_internal/yt-verifier/msys-z.dll",
                "pefile",
                "ordlookup",
            ],
            "license_identity": "GPL-3.0-or-later (gpgv), LGPL, GCC Runtime Library Exception, bzip2, Zlib, MIT (pefile) e demais termos próprios anexos",
            "notice_identity": "UPSTREAM_TEXTS_PRESERVED",
            "delivery_artifacts": ["YT_VERIFIER_NOTICES.txt"],
            "source_authority": "EduDownloader-ThirdParty-Source-GnuPG-MSYS-2.4.9.zip",
            "delivery_status": "PREPARED_NOT_PUBLISHED",
            "review_status": "NEW_BINARY_COMPOSITION",
        },
        {
            "component": "Microsoft Visual C++ Runtime",
            "version": "Compatible x64 v14 runtime installed by the user/system",
            "runtime_components": ["Microsoft Visual C++ Runtime"],
            "distributed_material": [],
            "license_identity": "External system prerequisite; Microsoft terms apply to the user's installation",
            "notice_identity": "DIRECT_DLLS_NOT_DISTRIBUTED_TRANSITIVE_RISK_RECORDED",
            "delivery_artifacts": ["MICROSOFT_RUNTIME_NOTICE.txt"],
            "source_authority": "Microsoft official installation guidance; no installer redistributed",
            "delivery_status": "PREREQUISITE_INSTRUCTIONS",
            "review_status": "DIRECT_CLOSED_TRANSITIVE_RECORDED_RISK",
        },
        {
            "component": "CPython runtime",
            "version": "3.14.11",
            "runtime_components": ["CPython"],
            "distributed_material": [
                "python314.dll",
                "base_library.zip",
                "stdlib extensions",
            ],
            "license_identity": "Python-2.0 and exact bundled-component texts",
            "notice_identity": "RESOLVED",
            "delivery_artifacts": ["CPYTHON_RUNTIME_NOTICES.txt"],
            "source_authority": "PSF Windows 3.14.11 SPDX and RUNTIME_INPUTS.json",
            "delivery_status": "PREPARED_NOT_DELIVERED",
            "review_status": "P3_REQUIRED",
        },
        {
            "component": "PyInstaller and hooks",
            "version": "6.21.0 / 2026.6",
            "runtime_components": ["pyinstaller", "pyinstaller-hooks-contrib"],
            "distributed_material": [
                "EduDownloader.exe bootloader",
                "runtime hooks",
                "archive.readers",
                "loader.pyimod01_archive",
            ],
            "license_identity": "PyInstaller GPL-2.0-or-later; bootloader exception for frozen applications; bundled runtime hooks Apache-2.0 (analysis hooks are build-time)",
            "notice_identity": "RESOLVED",
            "delivery_artifacts": [
                "PyInstaller/COPYING.txt",
                "PyInstaller/ZLIB_LICENSE.txt",
                "pyinstaller-hooks-contrib/LICENSE",
            ],
            "source_authority": "PyInstaller/hooks source correspondence D4",
            "delivery_status": "DELIVERED_IN_R2_AND_RETAINED",
            "review_status": "P3_REQUIRED",
        },
        {
            "component": "cffi and cryptography closure",
            "version": "cffi 2.1.1 / cryptography 51.0.1 / OpenSSL 4.1.1 / Rust 1.100.1",
            "runtime_components": ["cffi", "cryptography"],
            "distributed_material": ["_cffi_backend.pyd", "cryptography _rust.pyd"],
            "license_identity": "cffi MIT-0; cryptography Apache-2.0 OR BSD-3-Clause; OpenSSL Apache-2.0; Rust/crates per exact closure notices (alternative licenses and exceptions retained)",
            "notice_identity": "RESOLVED",
            "delivery_artifacts": ["CRYPTOGRAPHY_CFFI_THIRD_PARTY_NOTICES.txt"],
            "source_authority": "cffi 2.1.1 D6 and cryptography wheel SBOM, Cargo.lock, RUNTIME_INPUTS.json",
            "delivery_status": "PREPARED_NOT_DELIVERED",
            "review_status": "P3_REQUIRED",
        },
        {
            "component": "Deno",
            "version": "2.9.5 x86_64-pc-windows-msvc",
            "runtime_components": ["Deno"],
            "distributed_material": ["deno.exe"],
            "license_identity": "Resolved; 916 upstream texts and four canonical SPDX references",
            "notice_identity": "RESOLVED_WITH_15_UPSTREAM_TEXT_GAPS",
            "delivery_artifacts": [
                "DENO_LICENSE.txt",
                "deno/DENO_THIRD_PARTY_NOTICES.txt",
            ],
            "source_authority": "Deno 2.9.5 D11I review bundle and D11H SPDX policy",
            "delivery_status": "PARTIAL_PREPARED_NOT_DELIVERED",
            "review_status": "P3_REQUIRED",
        },
        {
            "component": "Qt for Python",
            "version": "6.12.1",
            "runtime_components": [
                "PySide6-Essentials",
                "shiboken6",
                "Qt",
                "Nunito Sans",
            ],
            "distributed_material": [
                "Qt DLLs",
                "Qt plugins",
                "Python bindings",
                "Nunito Sans",
            ],
            "license_identity": "LGPL-3.0-only; Nunito Sans SIL OFL-1.1",
            "notice_identity": "QT_6_12_1_PATCHED_SOURCE_AND_BINDINGS",
            "delivery_artifacts": [
                "Qt/AVISOS.txt",
                "Qt/LGPL-3.0.txt",
                "yt-dlp/GPL-3.0.txt",
                "Qt/Nunito-Sans-OFL.txt",
            ],
            "source_authority": "Qt 6.12.1 + CVE-2026-124650, PyPI 6.12.1 and Nunito Sans OFL",
            "delivery_status": "PREPARED_NOT_DELIVERED",
            "review_status": "P3_REQUIRED",
        },
        {
            "component": "Pillow",
            "version": "13.0.0",
            "runtime_components": ["pillow"],
            "distributed_material": [
                "PIL Python modules and material native extensions"
            ],
            "license_identity": "MIT-CMU with wheel-provided component notices",
            "notice_identity": "RESOLVED",
            "delivery_artifacts": [
                "PILLOW_COMPOSITION.md",
                "PILLOW_LICENSE.txt",
                "PILLOW_SBOM.cdx.json",
            ],
            "source_authority": "Pillow 13.0.0 approved Windows x64 wheel",
            "delivery_status": "PREPARED_FOR_CURRENT_BUILDS",
            "review_status": "P3_REQUIRED",
        },
        {
            "component": "pypdfium2/PDFium",
            "version": "5.12.1",
            "runtime_components": ["pypdfium2"],
            "distributed_material": ["pypdfium2 Python modules", "pdfium.dll"],
            "license_identity": "Apache-2.0/BSD-3-Clause and exact PDFium build notices",
            "notice_identity": "RESOLVED",
            "delivery_artifacts": list(PYPDFIUM2_ARTIFACTS),
            "source_authority": "pypdfium2 wheel-provided LICENSES tree",
            "delivery_status": "PREPARED_AND_PRESENT_IN_R2",
            "review_status": "P3_REQUIRED",
        },
        {
            "component": "yt-dlp",
            "version": "2026.12.12",
            "runtime_components": ["yt-dlp"],
            "distributed_material": ["yt-dlp.exe"],
            "license_identity": "Unlicense and bundled GPLv3+ executable with third-party notices",
            "notice_identity": "UPSTREAM_VERIFIED_RUNTIME_REVIEW_PENDING",
            "delivery_artifacts": [
                "yt-dlp/GPL-3.0.txt",
                "yt-dlp/RUNTIME_SOURCE_NOTICES.md",
                "yt-dlp/THIRD_PARTY_LICENSES.txt",
                "yt-dlp/YT-DLP-UNLICENSE.txt",
            ],
            "source_authority": "EduDownloader-ThirdParty-Source-yt-dlp-2026.12.12.zip",
            "delivery_status": "PREPARED_FOR_NEXT_CANDIDATE",
            "review_status": "P3_REQUIRED",
        },
        {
            "component": "FFmpeg/FFprobe BtbN",
            "version": "n8.1.4-41-gffe6cbcbb3-20261216 win64-lgpl-shared-8.1",
            "runtime_components": ["FFmpeg", "FFprobe"],
            "distributed_material": [
                "Midia/avcodec-62.dll",
                "Midia/avdevice-62.dll",
                "Midia/avfilter-11.dll",
                "Midia/avformat-62.dll",
                "Midia/avutil-60.dll",
                "Midia/ffmpeg.exe",
                "Midia/ffprobe.exe",
                "Midia/swresample-6.dll",
                "Midia/swscale-9.dll",
            ],
            "license_identity": "LGPL-3.0-or-later (BtbN LGPL shared, third-party libraries include static links)",
            "notice_identity": "RESOLVED_FOR_ACTIVE_BTBN_BASELINE",
            "delivery_artifacts": [
                "FFMPEG_BTBN_LICENSE.txt",
                "FFMPEG_BTBN_NOTICE.txt",
                "THIRD_PARTY_SOURCE_INFORMATION.txt",
            ],
            "source_authority": "FFmpeg-Builds autobuild-2026-12-16-13-58 · fontes, receitas e bibliotecas de importação",
            "delivery_status": "PREPARED_NOT_PUBLISHED",
            "review_status": "P3_REQUIRED",
        },
        {
            "component": "Other Python runtime packages",
            "version": "packaging 26.3 / pypdf 7.1.1",
            "runtime_components": ["packaging", "pypdf"],
            "distributed_material": ["PYZ modules"],
            "license_identity": "packaging Apache-2.0 OR BSD-2-Clause; pypdf BSD-3-Clause",
            "notice_identity": "RESOLVED",
            "delivery_artifacts": [
                "PACKAGING_LICENSES.txt",
                "PYPDF_LICENSE.txt",
            ],
            "source_authority": "approved exact wheels and package metadata",
            "delivery_status": "PREPARED_NOT_DELIVERED",
            "review_status": "P3_REQUIRED",
        },
    )


def canonical_json_bytes(value: Any) -> bytes:
    return (
        json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    ).encode("utf-8")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def _read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _artifact_metadata(path: Path, relative: str) -> dict[str, Any]:
    data = path.read_bytes()
    return {
        "path": relative,
        "sha256": sha256_bytes(data),
        "size_bytes": len(data),
    }


def _delivery_paths(families: Iterable[Mapping[str, Any]]) -> list[str]:
    return sorted(
        {path for family in families for path in family["delivery_artifacts"]},
        key=str.casefold,
    )


def _runtime_components(composition: Mapping[str, Any]) -> set[str]:
    packages = {
        item["package"]
        for item in composition["package_materiality"]
        if item["classification"] not in {"BUILD_ONLY", "BUILD_TOOL_ONLY"}
    }
    externals = {item["component"] for item in composition["external_binaries"]}
    return (
        (packages - {"customtkinter", "darkdetect"})
        | externals
        | {
            "CPython",
            "Microsoft Visual C++ Runtime",
            "Qt",
            "PySide6-Essentials",
            "shiboken6",
            "Nunito Sans",
            "GnuPG/MSYS",
            "pefile",
        }
    )


def build_inventory(project_root: Path = PROJECT_ROOT) -> dict[str, Any]:
    license_root = project_root / "Licencas"
    composition = _read_json(
        project_root / "docs" / "compliance" / "notices" / "NOTICE_BASELINE.json"
    )
    families = list(_family_specs())
    paths = sorted(
        set(_delivery_paths(families)) | set(GLOBAL_DELIVERY_ARTIFACTS),
        key=str.casefold,
    )
    artifacts = [
        _artifact_metadata(license_root / relative, relative) for relative in paths
    ]
    inventory: dict[str, Any] = {
        "baseline": {
            "app_version": "0.9.5",
            "historical_candidate_inventory_sha256": HISTORICAL_INVENTORY_SHA256,
            "product_edition": "community",
            "r2_candidate_inventory_sha256": R2_INVENTORY_SHA256,
        },
        "delivery_artifacts": artifacts,
        "global_delivery_artifacts": list(GLOBAL_DELIVERY_ARTIFACTS),
        "families": families,
        "next_candidate_notice_set": "PARTIAL",
        "r2_notice_delivery": composition["notice_delivery"],
        "schema_version": 1,
        "separations": {
            "build_reproducibility": "P2_SEPARATE_PENDING",
            "legal_review": "P3_REQUIRED",
            "notice_delivery": "THIS_INVENTORY_ONLY",
            "source_correspondence": "SEPARATE_TRACKED_BUNDLES_AND_MANIFESTS",
        },
        "source_only_license_artifacts": list(SOURCE_ONLY_LICENSE_ARTIFACTS),
    }
    inventory["delivery_tree_sha256"] = sha256_bytes(canonical_json_bytes(artifacts))
    return inventory


def _actual_license_files(root: Path) -> set[str]:
    return {
        path.relative_to(root).as_posix() for path in root.rglob("*") if path.is_file()
    }


def _composition_issues(composition: Mapping[str, Any]) -> list[str]:
    issues: list[str] = []
    if composition["application"] != {
        "activation_required_for_current_edition": False,
        "app_version": "0.9.5",
        "name": "EduDownloader",
        "product_edition": "community",
    }:
        issues.append("r2-application-identity-mismatch")
    if composition["pristine_inventory"]["inventory_sha256"] != R2_INVENTORY_SHA256:
        issues.append("r2-inventory-identity-mismatch")

    externals = {item["component"]: item for item in composition["external_binaries"]}
    expected_external = {
        "Deno": (
            "2.9.5 x86_64-pc-windows-msvc",
            "98F8C2A2D470E4CCB04C935C86FF8050817D877762AEC5EAEEB9E409CCB3B9FD",
        ),
        "FFmpeg": (
            "8.1.2 essentials",
            "1326DDE4C84FF1F96FE6B8916C5BED29E163E9B5DCCF995F6F3DB069D143EC5E",
        ),
        "FFprobe": (
            "8.1.2 essentials",
            "B49CCC7C6547B141AD5A2F6EC69CC04323D7133D7704D70B331B904C63EECB07",
        ),
        "yt-dlp": (
            "2026.07.04",
            "52FE3C26DCF71FBDC85B528589020BB0B8E383155CFA81B64DD447BBE35E24B8",
        ),
    }
    for component, (version, digest) in expected_external.items():
        record = externals.get(component)
        if not record or (record["version"], record["sha256"]) != (version, digest):
            issues.append(f"external-identity-mismatch:{component}")

    microsoft = composition["microsoft_runtime_packaging"]
    runtime_files = microsoft["runtime_files"]
    if microsoft["vc_runtime_authority"]["version"] != "14.51.36247.0":
        issues.append("microsoft-runtime-version-mismatch")
    if [item["filename"] for item in runtime_files] != [
        "VCRUNTIME140.dll",
        "VCRUNTIME140_1.dll",
    ]:
        issues.append("microsoft-runtime-file-set-mismatch")

    covered = {
        component
        for family in _family_specs()
        for component in family["runtime_components"]
    }
    expected = _runtime_components(composition)
    if covered != expected:
        missing = sorted(expected - covered, key=str.casefold)
        extra = sorted(covered - expected, key=str.casefold)
        issues.append(
            f"runtime-notice-coverage-mismatch:missing={missing}:extra={extra}"
        )
    return issues


def _deno_inventory_issues(project_root: Path) -> list[str]:
    issues: list[str] = []
    inventory_path = (
        project_root
        / "docs"
        / "compliance"
        / "deno"
        / "DENO_THIRD_PARTY_INVENTORY.json"
    )
    notice_path = inventory_path.with_name("DENO_THIRD_PARTY_NOTICES.txt")
    try:
        inventory = _read_json(inventory_path)
        notice_data = notice_path.read_bytes()
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return ["deno-tracked-notice-inventory-unavailable"]
    expected_counts = {
        "components": 931,
        "d11h_canonical_reference_available": 15,
        "d11h_canonical_reference_missing": 0,
        "d11h_upstream_license_text_absent": 13,
        "d11h_upstream_license_text_partial": 2,
        "license_expression_pending": 0,
        "license_text_pending": 15,
        "license_text_resolved": 916,
        "unknown": 0,
    }
    if inventory.get("authority") != (
        "PROJECT_GENERATED_FROM_EXACT_MATERIAL_CLOSURE_NOT_UPSTREAM_DENO_NOTICE"
    ):
        issues.append("deno-notice-authority-mismatch")
    if inventory.get("status") != "PARTIAL_GENERATED_INVENTORY":
        issues.append("deno-notice-status-mismatch")
    counts = inventory.get("counts", {})
    for key, value in expected_counts.items():
        if counts.get(key) != value:
            issues.append(f"deno-notice-count-mismatch:{key}")
    generated = inventory.get("generated_notice", {})
    if (
        generated.get("path") != "docs/compliance/deno/DENO_THIRD_PARTY_NOTICES.txt"
        or generated.get("sha256") != sha256_bytes(notice_data)
        or generated.get("size") != len(notice_data)
    ):
        issues.append("deno-generated-notice-identity-mismatch")
    spdx = inventory.get("spdx_canonical_reference_policy", {})
    if spdx.get("classification") != "SPDX_CANONICAL_REFERENCE_TEXT":
        issues.append("deno-spdx-reference-classification-mismatch")
    return issues


def find_issues(
    project_root: Path = PROJECT_ROOT,
    *,
    inventory_override: Mapping[str, Any] | None = None,
) -> list[str]:
    issues: list[str] = []
    inventory_path = (
        project_root
        / "docs"
        / "compliance"
        / "notices"
        / "NOTICE_DELIVERY_INVENTORY.json"
    )
    if inventory_override is None:
        try:
            raw_inventory = inventory_path.read_bytes()
            inventory = json.loads(raw_inventory.decode("utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            return ["notice-delivery-inventory-unavailable"]
        if raw_inventory != canonical_json_bytes(inventory):
            issues.append("notice-delivery-inventory-not-canonical")
    else:
        inventory = dict(inventory_override)

    composition_path = (
        project_root / "docs" / "compliance" / "notices" / "NOTICE_BASELINE.json"
    )
    try:
        composition = _read_json(composition_path)
        issues.extend(_composition_issues(composition))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, KeyError, TypeError):
        issues.append("r2-composition-unavailable-or-invalid")
        return sorted(set(issues))
    issues.extend(_deno_inventory_issues(project_root))
    try:
        _check_runtime_notices(project_root)
    except (ValueError, OSError, KeyError):
        issues.append("runtime-notice-or-authority-mismatch")

    try:
        expected = build_inventory(project_root)
    except OSError as exc:
        issues.append(f"delivery-artifact-unavailable:{exc.filename}")
        return sorted(set(issues))
    if inventory != expected:
        issues.append("notice-delivery-inventory-content-mismatch")

    license_root = project_root / "Licencas"
    classified = (
        set(_delivery_paths(inventory.get("families", [])))
        | set(inventory.get("global_delivery_artifacts", []))
        | set(inventory.get("source_only_license_artifacts", []))
    )
    original = license_root / IJG_ORIGINAL
    readme = license_root / IJG_README
    try:
        if (
            any(p.is_symlink() or not p.is_file() for p in (original, readme))
            or readme.stat().st_size != original.stat().st_size
            or readme.read_bytes() != original.read_bytes()
        ):
            issues.append("ijg-source-copy-mismatch")
    except OSError:
        issues.append("ijg-source-copy-unavailable")

    actual = _actual_license_files(license_root)
    for path in sorted(actual - classified, key=str.casefold):
        issues.append(f"unexpected-license-artifact:{path}")
    for path in sorted(classified - actual, key=str.casefold):
        issues.append(f"classified-license-artifact-missing:{path}")

    for relative in GENERATED_TEXT_ARTIFACTS:
        path = license_root / relative
        try:
            data = path.read_bytes()
            text = data.decode("utf-8")
        except (OSError, UnicodeDecodeError):
            issues.append(f"generated-notice-unavailable-or-not-utf8:{relative}")
            continue
        if b"\r" in data or not data.endswith(b"\n"):
            issues.append(f"generated-notice-not-canonical-lf:{relative}")
        if re.search(r"(?i)\b[A-Z]:[\\/]", text) or re.search(
            r"(?i)\\Users\\|/home/|/Users/", text
        ):
            issues.append(f"local-path-leak:{relative}")
        if any(
            marker in text
            for marker in (
                "-----BEGIN PRIVATE KEY-----",
                "-----BEGIN ENCRYPTED PRIVATE KEY-----",
                "issuer-signing-key-v1.dpapi",
            )
        ):
            issues.append(f"private-material-marker:{relative}")

    microsoft_notice = (license_root / "MICROSOFT_RUNTIME_NOTICE.txt").read_text(
        encoding="utf-8"
    )
    for marker in (
        "EXTERNAL_PREREQUISITE",
        "NENHUMA DLL MICROSOFT DISTRIBUÍDA DIRETAMENTE",
        "COMMUNITY_1_4_RECORDED_RISK",
    ):
        if marker not in microsoft_notice:
            issues.append(f"microsoft-notice-marker-missing:{marker}")
    if re.search(r"(?i)ucrtbase|api-ms-win", microsoft_notice):
        issues.append("microsoft-notice-presents-system-runtime")

    ffmpeg_notice = (license_root / "FFMPEG_BTBN_NOTICE.txt").read_text(
        encoding="utf-8"
    )
    for marker in ("BtbN", "n8.1.4-41-gffe6cbcbb3-20261216", "LGPL-3.0-or-later"):
        if marker not in ffmpeg_notice:
            issues.append(f"ffmpeg-notice-marker-missing:{marker}")
    if "Gyan é a baseline ativa" in ffmpeg_notice:
        issues.append("gyan-presented-as-active")
    ffmpeg_license = license_root / "FFMPEG_BTBN_LICENSE.txt"
    try:
        license_hash = sha256_bytes(ffmpeg_license.read_bytes())
    except OSError:
        license_hash = None
    if (
        license_hash
        != "DA7EABB7BAFDF7D3AE5E9F223AA5BDC1EECE45AC569DC21B3B037520B4464768"
    ):
        issues.append("ffmpeg-btbn-license-diverges-from-upstream")
    try:
        source_information = (
            license_root / "THIRD_PARTY_SOURCE_INFORMATION.txt"
        ).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        source_information = ""
    for marker in (
        "EduDownloader-ThirdParty-Source-Qt-6.12.1-CVE-2026-124650.zip",
        "F612396724CD126344F4D3639150AEE7BE00E116F3D2189A12EA27062EE763F4",
        "1095E29A1C9B7B5FC4A6C48A431CFB4A712607802561328039AB576527E0E4CE",
        "8376E3B29D340851A8E17FE1D061DC78C9E9FF137F0E3BC21581105039ACEC25",
        "4ECF269CF8D492DF9A1E5C8B52658A2B531BB18CB7739045229707FA3D8C76B6",
        "EduDownloader-ThirdParty-Source-yt-dlp-2026.12.12.zip",
        "D7ECF4AEEAF59F3185B7F9E8C4D52A59005C559B803EF0048AA518498C86A3E8",
        "1A6711AC9CD870F9DFDF463C710C01E49B7B334AE221C7BEF22AF80A3E829F03",
        "C0A2B121B96AF8E52DE6A01E31DBD5711948F19B3550E57DB4C27A5F558A54C8",
        "631B9722D989E073651B928AC79F42B02F4330941D3BBC668FEE8BD19F43ED6F",
        "EF0F2DA9AD3EE091F10F24E40F5DBBA2C3386AF8DEAA4D27C209DF7D2C9E7887",
        "CA5048893E1120CB2EAC1E53C223B6C952A269D5DAE50BA1726F328A6665A1FE",
        "F4FF23E85DDE5E8627F5A0BB332257DFA096D446ED8DE647909ACB5F9D4A07E9",
        "F2F9E6E643DA75126A752E0CD5C3E29916C97E78FD2521C751B686E0CC8ADAF1",
        "134BA5D1BB2AD87C2E61FF11F84A08D21EA16F5490C7BF2D62951EE8577FD66B",
        "87CB47D6BF8E3DE2D13DB89EF6148003ED08FA82F4B0D9479839243E0D827135",
        "EduDownloader-ThirdParty-Source-FFmpeg-BtbN-8.1.4-41-shared.zip",
    ):
        if marker not in source_information:
            issues.append(f"ffmpeg-source-information-marker-missing:{marker}")

    deno_notice = license_root / "deno" / "DENO_THIRD_PARTY_NOTICES.txt"
    source_deno_notice = (
        project_root / "docs" / "compliance" / "deno" / "DENO_THIRD_PARTY_NOTICES.txt"
    )
    try:
        if deno_notice.read_bytes() != _render_deno_delivery(source_deno_notice):
            issues.append("deno-delivery-notice-diverges-from-tracked-inventory-render")
    except (ValueError, OSError, KeyError):
        issues.append("deno-notice-supplement-unavailable-or-modified")
    deno_text = deno_notice.read_text(encoding="utf-8")
    if "SPDX_CANONICAL_REFERENCE_TEXT" not in deno_text:
        issues.append("deno-spdx-reference-distinction-missing")
    if not all(
        marker in deno_text
        for marker in (
            "upstream_license_text: ABSENT",
            "upstream_license_text: PARTIAL",
        )
    ):
        issues.append("deno-upstream-text-gap-distinction-missing")

    qt_notices = license_root / "Qt"
    if (qt_notices / "Nunito-Sans-OFL.txt").read_bytes() != (
        project_root / "ui_qt" / "fonts" / "OFL.txt"
    ).read_bytes():
        issues.append("nunito-license-differs-from-font-source")
    if (
        sha256_bytes((qt_notices / "LGPL-3.0.txt").read_bytes())
        != "5F6FA17E721C383FEB5EBBA2029B4F7497D45BE8F780B815FD8BFEE28339A311"
    ):
        issues.append("qt-lgpl-license-diverges-from-upstream")

    return sorted(set(issues))


def find_candidate_delivery_issues(
    candidate: Path,
    project_root: Path = PROJECT_ROOT,
) -> list[str]:
    """Validate the candidate's physical notice tree against the D14A allowlist."""

    issues = find_issues(project_root)
    inventory_path = (
        project_root
        / "docs"
        / "compliance"
        / "notices"
        / "NOTICE_DELIVERY_INVENTORY.json"
    )
    try:
        inventory = _read_json(inventory_path)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return sorted(set([*issues, "notice-delivery-inventory-unavailable"]))

    license_root = candidate.resolve() / "Licencas"
    if not license_root.is_dir():
        return sorted(set([*issues, "candidate-license-root-missing"]))
    expected = {item["path"]: item for item in inventory["delivery_artifacts"]}
    actual = _actual_license_files(license_root)
    for relative in sorted(actual - expected.keys(), key=str.casefold):
        issues.append(f"candidate-unexpected-license-artifact:{relative}")
    for relative in sorted(expected.keys() - actual, key=str.casefold):
        issues.append(f"candidate-delivery-artifact-missing:{relative}")
    for relative in sorted(actual & expected.keys(), key=str.casefold):
        path = license_root / PurePosixPath(relative)
        if path.is_symlink():
            issues.append(f"candidate-delivery-artifact-link:{relative}")
            continue
        record = _artifact_metadata(path, relative)
        if record != expected[relative]:
            issues.append(f"candidate-delivery-artifact-mismatch:{relative}")
    return sorted(set(issues))


def candidate_delivery_record(
    candidate: Path,
    project_root: Path = PROJECT_ROOT,
) -> dict[str, Any]:
    """Describe physical delivery separately from notice identity and review."""

    inventory_path = (
        project_root
        / "docs"
        / "compliance"
        / "notices"
        / "NOTICE_DELIVERY_INVENTORY.json"
    )
    inventory = _read_json(inventory_path)
    issues = find_candidate_delivery_issues(candidate, project_root)
    return {
        "artifact_count": len(inventory["delivery_artifacts"]),
        "delivery_tree_sha256": inventory["delivery_tree_sha256"],
        "families": [
            {
                "component": family["component"],
                "notice_delivery": "DELIVERED" if not issues else "FAIL",
                "notice_identity": family["notice_identity"],
                "review_status": family["review_status"],
            }
            for family in inventory["families"]
        ],
        "inventory": {
            "path": "docs/compliance/notices/NOTICE_DELIVERY_INVENTORY.json",
            "sha256": sha256_bytes(inventory_path.read_bytes()),
        },
        "notice_identity_set": inventory["next_candidate_notice_set"],
        "physical_delivery_status": (
            "COMPLETE_FOR_D14A_ALLOWLIST" if not issues else "FAIL"
        ),
        "validation_issues": issues,
    }


def stage_candidate_delivery(
    candidate: Path,
    project_root: Path = PROJECT_ROOT,
) -> None:
    """Copy only the exact D14A delivery allowlist into a fresh candidate."""

    source_issues = find_issues(project_root)
    if source_issues:
        raise ValueError("source notice delivery is invalid")
    inventory = _read_json(
        project_root
        / "docs"
        / "compliance"
        / "notices"
        / "NOTICE_DELIVERY_INVENTORY.json"
    )
    target_root = candidate.resolve() / "Licencas"
    if target_root.exists() and any(target_root.rglob("*")):
        raise ValueError("candidate license target is not empty")
    target_root.mkdir(parents=True, exist_ok=True)
    for artifact in inventory["delivery_artifacts"]:
        relative = PurePosixPath(artifact["path"])
        source = project_root / "Licencas" / relative
        target = target_root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
    candidate_issues = find_candidate_delivery_issues(candidate, project_root)
    if candidate_issues:
        raise ValueError("staged candidate notice delivery is invalid")


def _normalized_text(path: Path) -> str:
    return _normalize_notice_text(path.read_text(encoding="utf-8"))


def _normalize_notice_text(text: str) -> str:
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    return "\n".join(line.rstrip(" \t") for line in normalized.split("\n")).rstrip("\n")


def render_consolidated_notice(
    title: str, sections: Sequence[tuple[str, str]]
) -> bytes:
    lines = [
        title,
        "",
        "Artifact de entrega gerado deterministicamente a partir de evidência local preservada.",
        "A inclusão técnica não constitui revisão jurídica nem autorização de publicação.",
    ]
    for heading, text in sections:
        normalized = _normalize_notice_text(text)
        lines.extend(("", "=" * 78, heading, "=" * 78, normalized))
    return ("\n".join(lines) + "\n").encode("utf-8")


def _checked_bytes(path: Path, expected: str) -> bytes:
    data = path.read_bytes()
    if sha256_bytes(data) != expected.upper():
        raise ValueError(f"notice authority digest mismatch: {path.name}")
    return data


def _deno_supplement(compliance: Path) -> str:
    """Pair exact Cargo evidence with complementary references, preserving OR."""
    inventory = json.loads(
        _checked_bytes(
            compliance / "deno/DENO_THIRD_PARTY_INVENTORY.json",
            "155D6C10D7021108ED27BCEE928C436742E9EC91F9910382C3FE76D743F210CF",
        )
    )
    credits = json.loads(
        _checked_bytes(
            compliance / "notices/DENO_CREDITS.json",
            "3C9B00FF7BBFA07C93A7583937B017F81CD94932A69676BA6CF4B489D72F5ED3",
        )
    )
    policy = inventory["spdx_canonical_reference_policy"]
    manifest = json.loads(
        _checked_bytes(
            compliance / "licenses/spdx-reference/SPDX_CANONICAL_REFERENCES.json",
            policy["manifest_sha256"],
        )
    )
    rows = [
        "COMPLEMENTO DE DISTRIBUIÇÃO • Deno 2.9.5",
        "Créditos conforme Cargo e cabeçalhos originais. Autoria declarada não presume titularidade.",
        "Cada alternativa OR foi preservada. As referências SPDX não preenchem titulares ou datas.",
        "A revisão P3 continua pendente. A fonte exata acompanha o inventário D11I.",
    ]
    missing = {
        c["checksum"]: c
        for c in inventory["components"]
        if c["license_text_status"] == "TEXT_PENDING"
    }
    for record in credits:
        item = missing.pop(record["sha256"])
        evidence = item["d11h_license_policy"]
        if (
            record["license"] != item["license_expression"]
            or record["role"] != item["materiality"]
            or record["crate"] != f"{item['component']}-{item['version']}"
        ):
            raise ValueError("deno-credit-mismatch")
        rows.extend(
            [
                "",
                "Cargo • " + record["crate"],
                record["revision"],
                "SHA-256 " + record["sha256"],
                record["role"],
                "Cargo license = " + record["license"],
                "Cargo authors = " + (", ".join(record["authors"]) or "—"),
                "upstream_license_text: " + evidence["upstream_license_text"],
                "SPDX_CANONICAL_REFERENCE_TEXT • "
                + ", ".join(evidence["canonical_reference_set"]),
            ]
        )
        headers: dict[str, list[str]] = defaultdict(list)
        for h in record["headers"]:
            headers[h["notice"]].append(f"{h['name']}:{h['line']}")
        for header, files in headers.items():
            rows.extend([header, *files])
    if missing:
        raise ValueError("deno-incomplete-supplement")
    for ref in manifest["references"]:
        label = ref["identifier"]
        raw = _checked_bytes(
            compliance / f"licenses/spdx-reference/text/{label}.txt", ref["sha256"]
        )
        rows.extend(
            [
                "",
                f"SPDX_CANONICAL_REFERENCE_TEXT • {label}",
                ref["source_url"],
                ref["sha256"],
                raw.decode("utf-8").rstrip(),
            ]
        )
    return "\n".join(rows) + "\n"


def _render_deno_delivery(source_notice: Path) -> bytes:
    source = _normalized_text(source_notice)
    preface = """DENO 2.9.5 — THIRD-PARTY NOTICE DELIVERY

Este arquivo preserva o inventário técnico rastreado da composição material.
As marcações abaixo são distintas e não são intercambiáveis:

- UPSTREAM_LICENSE_TEXT: texto publicado pelo upstream exato;
- SPDX_CANONICAL_REFERENCE_TEXT: referência canônica complementar, nunca
  apresentada como texto upstream;
- P3_REQUIRED: revisão jurídica continua necessária.

Quinze componentes permanecem com upstream_license_text ABSENT ou PARTIAL.
O complemento ao final entrega os créditos disponíveis e quatro referências integrais.
O inventário histórico mantém suas marcações originais. A revisão permanece PARTIAL.

"""
    return (
        preface + source + "\n\n" + _deno_supplement(source_notice.parents[1])
    ).encode("utf-8")


def _write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def _check_runtime_notices(project_root: Path) -> None:
    """D3 and D6 describe older releases. Never restore their texts over this set."""
    manifest = json.loads(
        _checked_bytes(
            project_root / "docs/compliance/notices/RUNTIME_INPUTS.json",
            "56E42AB2ECB4C93510BE7B0ACA42BFB06F99914DEDFBCF187B61493EDC3E4165",
        )
    )
    proof = _read_json(
        project_root / "docs/compliance/python/PYTHON_WHEEL_PROVENANCE.json"
    )
    psf = f"python-{proof['target']['python_version']}-amd64.zip"
    if psf not in manifest["inputs"]:
        raise ValueError("CPython runtime notice version mismatch")
    wheels = {
        name: row["sha256"]
        for name, row in manifest["inputs"].items()
        if name.endswith(".whl")
    }
    active = {
        row["filename"]: row["sha256"].lower()
        for row in proof["packages"]
        if row["distribution"]
        in {"cffi", "cryptography", "pyside6-essentials", "shiboken6"}
    }
    if wheels != active:
        raise ValueError("Active wheels do not match runtime notices")
    for relative, digest in manifest["outputs"].items():
        _checked_bytes(project_root / "Licencas" / relative, digest)


def _prepare_packaging(project_root: Path) -> None:
    wheel = (
        project_root
        / "build-compliance-wheels"
        / "wheelhouse"
        / "packaging-26.3-py3-none-any.whl"
    )
    with zipfile.ZipFile(wheel) as archive:
        members = (
            "packaging-26.3.dist-info/licenses/LICENSE",
            "packaging-26.3.dist-info/licenses/LICENSE.APACHE",
            "packaging-26.3.dist-info/licenses/LICENSE.BSD",
        )
        sections = [
            (member, archive.read(member).decode("utf-8").replace("\r\n", "\n"))
            for member in members
        ]
    _write(
        project_root / "Licencas" / "PACKAGING_LICENSES.txt",
        render_consolidated_notice("PACKAGING 26.3 — LICENSES", sections),
    )


def _prepare_static_notices(project_root: Path) -> None:
    license_root = project_root / "Licencas"
    microsoft = """MICROSOFT VISUAL C++ RUNTIME — PRÉ-REQUISITO EXTERNO

Modelo: EXTERNAL_PREREQUISITE
NENHUMA DLL MICROSOFT DISTRIBUÍDA DIRETAMENTE pelo EduDownloader.
O Windows precisa ter Microsoft Visual C++ Runtime x64 compatível instalado
antes de iniciar o aplicativo. O EduDownloader não inclui nem hospeda o
instalador Microsoft. Se necessário, obtenha-o na fonte oficial:
https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist?view=msvc-170

Material Microsoft incorporado por binários upstream é assunto separado:
COMMUNITY_1_4_RECORDED_RISK. Este aviso não resolve sua cadeia transitiva.
Não há versão mínima comprovada para todos os binários atuais; a versão
14.51.36247.0 foi observada apenas no host de teste.

Este notice não declara LEGAL_APPROVED, autorização comercial, production_ready
ou public_release_allowed.
"""
    _write(license_root / "MICROSOFT_RUNTIME_NOTICE.txt", microsoft.encode("utf-8"))

    ffmpeg = """FFMPEG / FFPROBE — BASELINE ATIVA BTBN

Componente: FFmpeg e FFprobe
Versão: n8.1.4-41-gffe6cbcbb3-20261216 win64-lgpl-shared-8.1
Provedor ativo: BtbN/FFmpeg-Builds
Pasta Midia com ffmpeg.exe, ffprobe.exe e sete DLLs privadas
Licença declarada pela build ativa: LGPL-3.0-or-later
Texto da licença: FFMPEG_BTBN_LICENSE.txt
GPLv3 incorporada pela LGPLv3: yt-dlp/GPL-3.0.txt
Receita BtbN 0b392d468c422feddf541738819e53fcc5a857c4.

ffmpeg.exe SHA-256:
134BA5D1BB2AD87C2E61FF11F84A08D21EA16F5490C7BF2D62951EE8577FD66B
ffprobe.exe SHA-256:
87CB47D6BF8E3DE2D13DB89EF6148003ED08FA82F4B0D9479839243E0D827135

Fonte correspondente e condições de substituição em THIRD_PARTY_SOURCE_INFORMATION.txt.
O pacote de fontes inclui as receitas e instruções de religação, também para as dependências estáticas.
Os arquivos abaixo pertencem à mesma compilação compartilhada.
avcodec-62.dll  ADC6B9665E887449A7CC84FB642AD3BF7EE680DA3BD6A833271936CDBD0DA8EC
avdevice-62.dll  D26351F2C07883D427008A334FB67E17ABDC67839A858F31AF99BC36D0DA67C7
avfilter-11.dll  C826BB1E03375784E7E192A5CB920497F0276E5C1027AAEB648C885BA03AFF38
avformat-62.dll  DA2227416616AFB46B1476F4258B82A47D1695D3D4DDCF0E874A668FD36847A5
avutil-60.dll  678914A90836640BEB41C308C592AA747530A9CA22A41E2DAEB60202CB9FC198
swresample-6.dll  68A1756DABA1736EEBDCD6A7E26BB2D9E6A0CFFD5383F6373F87C0FD808CBD74
swscale-9.dll  CDFCA8A057CD571C1CB738BB837CAB3A343CA5DE8CAE6809CF21B25A934D6829
"""
    _write(license_root / "FFMPEG_BTBN_NOTICE.txt", ffmpeg.encode("utf-8"))

    source_information = """INFORMAÇÃO DE FONTE DE TERCEIROS — EDUDOWNLOADER

O código próprio é MIT. Os componentes têm licenças próprias.
Confira abaixo as versões, os hashes e o estado das fontes de cada componente.
Confira se as versões coincidem antes de utilizar o índice público em
https://github.com/John-Harrison291/EduDownloader/blob/main/THIRD_PARTY_SOURCES.md
Confira os hashes. A entrega deve preservar acesso às fontes correspondentes
a cada versão efetivamente distribuída, inclusive em canais futuros.

YT-DLP
Versão: 2026.12.12, win_exe
yt-dlp.exe SHA-256: 4ECF269CF8D492DF9A1E5C8B52658A2B531BB18CB7739045229707FA3D8C76B6
Licença: executável combinado GPLv3+; código principal The Unlicense;
demais termos em yt-dlp/THIRD_PARTY_LICENSES.txt.
Fonte principal da versão distribuída
https://github.com/yt-dlp/yt-dlp/releases/download/2026.12.12/yt-dlp.tar.gz
SHA-256 da fonte principal 8376E3B29D340851A8E17FE1D061DC78C9E9FF137F0E3BC21581105039ACEC25
Revisão funcional 0a046790f7f0bbf3b8e8e5d518ed3e1d4f7beb2e
Fontes do executável combinado
EduDownloader-ThirdParty-Source-yt-dlp-2026.12.12.zip
SHA-256 do pacote D7ECF4AEEAF59F3185B7F9E8C4D52A59005C559B803EF0048AA518498C86A3E8
SHA-256 do inventário 1A6711AC9CD870F9DFDF463C710C01E49B7B334AE221C7BEF22AF80A3E829F03
Conserve o aviso do c-ares no texto de terceiros desta mesma versão.
O arquivo histórico de agosto não corresponde ao executável atual.

DENO
Versão: 2.9.5, x86_64-pc-windows-msvc
deno.exe SHA-256: 98F8C2A2D470E4CCB04C935C86FF8050817D877762AEC5EAEEB9E409CCB3B9FD
Licenças: DENO_LICENSE.txt e deno/DENO_THIRD_PARTY_NOTICES.txt; componentes
MPL-2.0 identificados no inventário de fonte. Textos upstream ausentes ou
parciais continuam distintos das referências canônicas SPDX.
Pacote de fontes do Deno 2.9.5
EduDownloader-ThirdParty-Source-Deno-2.9.5-COMPLETE.zip
Tamanho: 268052753 bytes
SHA-256: C0A2B121B96AF8E52DE6A01E31DBD5711948F19B3550E57DB4C27A5F558A54C8
Inventário SHA-256: 631B9722D989E073651B928AC79F42B02F4330941D3BBC668FEE8BD19F43ED6F
Correspondência: BUNDLE_MANIFEST.json e SOURCE-BUNDLE-INVENTORY.json no asset;
o relatório DENO_RUNTIME_SOURCE_CORRESPONDENCE.md é evidência do projeto.
O bundle preserva a fonte identificada; não alega reconstrução bit a bit.

FFMPEG / FFPROBE

Componente: FFmpeg / FFprobe
Distribuidor/build: FFmpeg-Builds/FFmpeg-Builds (BtbN), autobuild-2026-12-16-13-58
Versão: n8.1.4-41-gffe6cbcbb3-20261216, win64-lgpl-shared-8.1 x64
Licença declarada: LGPL-3.0-or-later
Commit FFmpeg: ffe6cbcbb34c2e352d18ca16b998e4887354a418

ffmpeg.exe SHA-256: 134BA5D1BB2AD87C2E61FF11F84A08D21EA16F5490C7BF2D62951EE8577FD66B
ffprobe.exe SHA-256: 87CB47D6BF8E3DE2D13DB89EF6148003ED08FA82F4B0D9479839243E0D827135

Pacote com fontes, scripts, opções e bibliotecas de importação
EduDownloader-ThirdParty-Source-FFmpeg-BtbN-8.1.4-41-shared.zip
Tamanho em bytes 709838750
SHA-256 do pacote EF0F2DA9AD3EE091F10F24E40F5DBBA2C3386AF8DEAA4D27C209DF7D2C9E7887
SHA-256 do inventário CA5048893E1120CB2EAC1E53C223B6C952A269D5DAE50BA1726F328A6665A1FE
Siga RECONSTRUCAO.md para substituir as bibliotecas e refazer a ligação.
A versão de agosto tem outra composição.

QT, PYSIDE6 ESSENTIALS E SHIBOKEN6
Qt 6.12.1 com a correção oficial CVE-2026-124650. Windows x64.
EduDownloader-ThirdParty-Source-Qt-6.12.1-CVE-2026-124650.zip
Tamanho em bytes 86958130
SHA-256 do pacote F612396724CD126344F4D3639150AEE7BE00E116F3D2189A12EA27062EE763F4
SHA-256 do inventário 1095E29A1C9B7B5FC4A6C48A431CFB4A712607802561328039AB576527E0E4CE
SHA-256 da correção 812f1e21def071abf5289fb6a117c055bafcbece00c1b7a16426d5a32cae1e40
Consulte Qt/AVISOS.txt, o guia RECONSTRUCAO.md do acervo e a LGPLv3.
O aplicativo usa bibliotecas compartilhadas substituíveis em cópia de estudo.

VERIFICADOR DE ATUALIZAÇÕES DO YT-DLP
GnuPG/MSYS, pefile e leitores do PyInstaller. Consulte YT_VERIFIER_NOTICES.txt.
Pacote de fontes que acompanha a distribuição de binários
EduDownloader-ThirdParty-Source-GnuPG-MSYS-2.4.9.zip
SHA-256 do pacote F4FF23E85DDE5E8627F5A0BB332257DFA096D446ED8DE647909ACB5F9D4A07E9
SHA-256 do inventário F2F9E6E643DA75126A752E0CD5C3E29916C97E78FD2521C751B686E0CC8ADAF1
Confira a chave e os hashes conforme as instruções de reconstrução.
"""
    _write(
        license_root / "THIRD_PARTY_SOURCE_INFORMATION.txt",
        source_information.encode("utf-8"),
    )

    index = """AVISOS E LICENÇAS DE COMPONENTES DE TERCEIROS

O código próprio do EduDownloader usa a licença MIT. Os textos abaixo
identificam os termos e os avisos dos componentes que acompanham o programa.

Microsoft Visual C++ Runtime x64 (pré-requisito externo)
  MICROSOFT_RUNTIME_NOTICE.txt — nenhuma DLL Microsoft app-local incluída;
  material transitivo upstream permanece risco registrado.

CPython 3.14.11
  CPYTHON_RUNTIME_NOTICES.txt.

PyInstaller 6.21.0 e pyinstaller-hooks-contrib 2026.6
  PyInstaller/ e pyinstaller-hooks-contrib/. O conjunto preserva a associação
  da Bootloader Exception, zlib e hooks sem duplicar textos.

cffi 2.1.1, cryptography 51.0.1, OpenSSL 4.1.1 e Rust 1.100.1
  CRYPTOGRAPHY_CFFI_THIRD_PARTY_NOTICES.txt.

Deno 2.9.5
  DENO_LICENSE.txt e deno/DENO_THIRD_PARTY_NOTICES.txt. O notice mantém
  explicitamente a diferença entre texto upstream e referência canônica SPDX.
  O complemento inclui 15 fichas, créditos disponíveis e quatro textos SPDX.
  Consulte a identificação da fonte e os limites da revisão em
  THIRD_PARTY_SOURCE_INFORMATION.txt.

Qt 6.12.1 com a correção CVE-2026-124650, PySide6 Essentials e Shiboken6 6.12.1
  Qt/AVISOS.txt, Qt/LGPL-3.0.txt, yt-dlp/GPL-3.0.txt e Qt/Nunito-Sans-OFL.txt.

Pillow 13.0.0 e pypdfium2/PDFium 5.12.1
  PILLOW_LICENSE.txt, PILLOW_COMPOSITION.md, PILLOW_SBOM.cdx.json e
  PYPDFIUM2_LICENSES/.
  Este software utiliza FreeType por meio do Pillow e do PDFium.
  This software is based in part of the work of the FreeType Team.
  Os textos de licença correspondentes estão em PILLOW_LICENSE.txt e
  PYPDFIUM2_LICENSES/.

yt-dlp 2026.12.12
  yt-dlp/YT-DLP-UNLICENSE.txt, THIRD_PARTY_LICENSES.txt, GPL-3.0.txt e
  RUNTIME_SOURCE_NOTICES.md. A identificação das fontes consta
  em THIRD_PARTY_SOURCE_INFORMATION.txt.

FFmpeg/FFprobe BtbN n8.1.4-41-gffe6cbcbb3-20261216
  FFMPEG_BTBN_NOTICE.txt, FFMPEG_BTBN_LICENSE.txt e
  THIRD_PARTY_SOURCE_INFORMATION.txt. Consulte o acervo de fontes para a variante compartilhada.

Verificador de atualizações do yt-dlp
  YT_VERIFIER_NOTICES.txt e PyInstaller/COPYING.txt. Os componentes
  do leitor estão incluídos no aplicativo.

Outros módulos runtime
  PACKAGING_LICENSES.txt e PYPDF_LICENSE.txt.

Consulte THIRD_PARTY_SOURCE_INFORMATION.txt para localizar os arquivos de fontes.
"""
    _write(license_root / "THIRD_PARTY_NOTICES.txt", index.encode("utf-8"))


def prepare(project_root: Path = PROJECT_ROOT) -> None:
    _check_runtime_notices(project_root)
    _prepare_packaging(project_root)
    _prepare_static_notices(project_root)
    deno_target = project_root / "Licencas" / "deno" / "DENO_THIRD_PARTY_NOTICES.txt"
    deno_target.parent.mkdir(parents=True, exist_ok=True)
    _write(
        deno_target,
        _render_deno_delivery(
            project_root
            / "docs"
            / "compliance"
            / "deno"
            / "DENO_THIRD_PARTY_NOTICES.txt"
        ),
    )
    inventory_path = (
        project_root
        / "docs"
        / "compliance"
        / "notices"
        / "NOTICE_DELIVERY_INVENTORY.json"
    )
    _write(inventory_path, canonical_json_bytes(build_inventory(project_root)))


def _parse_args(arguments: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "command", choices=("prepare", "stage", "validate", "validate-candidate")
    )
    parser.add_argument("--candidate", type=Path)
    return parser.parse_args(arguments)


def main(arguments: Sequence[str] | None = None) -> int:
    args = _parse_args(arguments)
    if args.command == "prepare":
        prepare()
        print("Notice delivery tree and inventory prepared.")
    if args.command in {"stage", "validate-candidate"} and args.candidate is None:
        print("--candidate is required for this command")
        return 2
    if args.command == "stage":
        try:
            stage_candidate_delivery(args.candidate)
        except ValueError as error:
            print(f"Notice delivery staging rejected: {error}")
            return 1
        print("Candidate notice delivery staged from the exact D14A allowlist.")
    if args.command == "validate-candidate":
        issues = find_candidate_delivery_issues(args.candidate)
        if issues:
            print("Candidate notice delivery rejected:")
            for issue in issues:
                print(f"- {issue}")
            return 1
        print("Candidate notice delivery matches the exact D14A allowlist.")
        return 0
    issues = find_issues()
    if issues:
        print("Notice delivery rejected:")
        for issue in issues:
            print(f"- {issue}")
        return 1
    print("Notice delivery tree and inventory validated.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
