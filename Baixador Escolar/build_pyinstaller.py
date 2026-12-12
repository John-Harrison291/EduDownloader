"""Executa o PyInstaller com a política do runtime Microsoft no Windows."""

from __future__ import annotations

import argparse
import os
import sys
from sysconfig import get_path
from pathlib import Path

from microsoft_runtime_packaging import (
    EXTERNAL_DISTRIBUTION_MODEL,
    EXTERNAL_POLICY_MANIFEST,
    isolated_search_path,
    load_manifest,
    validate_analysis_toc,
    validate_manifest,
    validate_candidate_runtime,
)


def _parse_arguments(arguments: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Executa o PyInstaller para a distribuição Qt."
    )
    parser.add_argument("spec", type=Path)
    parser.add_argument("--workpath", type=Path)
    parser.add_argument("--distpath", type=Path)
    parser.add_argument("--project-root", type=Path)
    parser.add_argument(
        "--microsoft-runtime-manifest",
        type=Path,
        default=EXTERNAL_POLICY_MANIFEST,
    )
    return parser.parse_args(arguments)


def main(arguments: list[str] | None = None) -> int:
    """Valida os argumentos, confere o runtime e inicia a compilação."""
    args = _parse_arguments(arguments)
    spec_path = args.spec.resolve()
    if not spec_path.is_file():
        print(f"Arquivo .spec não encontrado: {spec_path}")
        return 2
    if args.workpath is None:
        print("O workpath isolado é obrigatório para validar o Analysis TOC.")
        return 2

    project_root = (args.project_root or spec_path.parent).resolve()
    manifest_path = args.microsoft_runtime_manifest.resolve()
    try:
        manifest = load_manifest(manifest_path)
    except (OSError, UnicodeError, ValueError):
        print("Manifest do Microsoft runtime ausente ou inválido.")
        return 2
    policy_issues = validate_manifest(manifest)
    if manifest.get("distribution_model") != EXTERNAL_DISTRIBUTION_MODEL:
        policy_issues.append("microsoft-external-policy-model-mismatch")
    if policy_issues:
        print("Microsoft external runtime policy rejected:")
        for issue in policy_issues:
            print(f"- {issue}")
        return 2

    os.environ["PATH"] = isolated_search_path(project_root)

    from PyInstaller.__main__ import run as run_pyinstaller

    pyinstaller_arguments = ["--noconfirm", "--clean"]
    if args.workpath is not None:
        pyinstaller_arguments.extend(["--workpath", str(args.workpath.resolve())])
    if args.distpath is not None:
        pyinstaller_arguments.extend(["--distpath", str(args.distpath.resolve())])
    pyinstaller_arguments.append(str(spec_path))
    run_pyinstaller(pyinstaller_arguments)

    analysis_toc = args.workpath.resolve() / spec_path.stem / "Analysis-00.toc"
    system_root = Path(os.environ.get("SystemRoot", r"C:\Windows"))
    analysis_issues = validate_analysis_toc(
        analysis_toc,
        manifest,
        allowed_roots=(
            project_root,
            Path(sys.base_prefix),
            Path(get_path("platlib")),
            system_root,
        ),
    )
    if analysis_issues:
        print("Microsoft runtime PyInstaller analysis rejected:")
        for issue in analysis_issues:
            print(f"- {issue}")
        return 2
    candidate = (args.distpath or spec_path.parent / "dist") / "EduDownloader-Portable"
    candidate_issues = validate_candidate_runtime(candidate, manifest)
    if candidate_issues:
        print("Microsoft external runtime candidate rejected:")
        for issue in candidate_issues:
            print(f"- {issue}")
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
