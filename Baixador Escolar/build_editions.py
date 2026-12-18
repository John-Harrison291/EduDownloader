"""Compila e valida um candidato local do EduDownloader."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile

from constants import APP_NAME, ProductEdition
from edition_profiles import select_build_profile
from edition_staging import stage_sources
from ocr_component_delivery import stage_ocr_component, validate_ocr_component


ROOT = Path(__file__).resolve().parent
SOURCE_DIRECTORIES = ("Licencas", "branding", "docs", "installer", "tests", "ui_qt")


def source_inventory(root: Path) -> dict[str, str]:
    """Hash the local source and build configuration before validation."""
    paths = [
        p
        for p in root.iterdir()
        if p.is_file()
        and p.name != "settings.json"
        and (
            p.suffix in {".py", ".json", ".txt", ".lock", ".spec"}
            or p.name in {".gitattributes", ".gitignore"}
        )
    ]
    for directory in SOURCE_DIRECTORIES:
        paths.extend(
            p
            for p in (root / directory).rglob("*")
            if p.is_file() and "__pycache__" not in p.parts
        )
    inventory = {}
    for path in paths:
        if path.is_symlink() or path.is_junction():
            raise RuntimeError(f"Unexpected linked source: {path.relative_to(root)}")
        inventory[path.relative_to(root).as_posix()] = hashlib.sha256(
            path.read_bytes()
        ).hexdigest()
    inventory["../LICENSE"] = hashlib.sha256(
        (root.parent / "LICENSE").read_bytes()
    ).hexdigest()
    return inventory


def verify_offline_inputs(wheelhouse: Path, manifest: Path) -> None:
    """Confere os bytes antes de iniciar o pip, sem importar as dependências alvo."""
    packages = json.loads(manifest.read_bytes())["packages"]
    expected = {item["filename"]: item for item in packages}
    if (
        not packages
        or len(expected) != len(packages)
        or any(
            p.is_symlink() or p.is_junction() for p in (wheelhouse, *wheelhouse.parents)
        )
    ):
        raise ValueError("Origem dos wheels inválida")
    files = {p.name: p for p in wheelhouse.iterdir()}
    if files.keys() != expected.keys():
        raise ValueError("Conjunto de wheels divergente")
    for name, path in files.items():
        item = expected[name]
        if (
            not name.endswith(".whl")
            or path.is_symlink()
            or path.is_junction()
            or not path.is_file()
            or path.stat().st_size != item["size"]
        ):
            raise ValueError("Arquivo de entrada inválido")
        with path.open("rb") as stream:
            if (
                hashlib.file_digest(stream, "sha256").hexdigest().upper()
                != item["sha256"]
            ):
                raise ValueError("SHA-256 do wheel divergente")


def _production_test_root(destination: Path, production: dict) -> Path:
    """Isola inclusive os locks de OCR criados pelos testes de PDF para Word."""
    from production_contract import directory, fingerprint, ordinary, require

    checkout = ROOT.parent
    names = subprocess.check_output(
        ["git", "ls-tree", "-rz", "--name-only", production["commit"]],
        cwd=checkout,
        env={k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")},
    )
    destination.mkdir()
    for name in names.decode("utf-8").split("\0"):
        if not name:
            continue
        path = Path(name)
        require(not path.anchor and ".." not in path.parts, "Caminho de teste inválido")
        target = destination / path
        target.parent.mkdir(parents=True, exist_ok=True)
        with ordinary(checkout / path).open("rb") as src, target.open("xb") as out:
            shutil.copyfileobj(src, out)
    require(
        fingerprint(directory(destination)) == production["files_sha256"],
        "Cópia de testes divergente da árvore de produção",
    )
    return destination / ROOT.name


def run_build(
    edition: str,
    *,
    expected_version: str | None = None,
    inputs_root: Path = ROOT,
    output_root: Path | None = None,
    production_review=None,
) -> Path:
    profile = select_build_profile(edition)
    version = profile.app_version
    expected_version = version if expected_version is None else expected_version
    if (
        expected_version != version
        or platform.python_version() != "3.14.11"
        or os.name != "nt"
        or sys.maxsize <= 2**32
    ):
        raise RuntimeError(
            f"Requires Windows x64 CPython 3.14.11 and requested version {version}"
        )
    production = None
    if production_review is not None:
        from production_contract import (
            BUILD_CLASS,
            PRODUCTION_NOTE,
            permit,
            production_profile,
            validate_record,
        )

        if output_root is None or output_root.exists() or edition != "community":
            raise ValueError("Produção exige uma nova saída Community")
        production = permit(production_review, inputs_root)
    inputs_root = inputs_root.resolve(strict=True)
    verify_offline_inputs(
        inputs_root / "build-compliance-wheels/wheelhouse",
        ROOT / "docs/compliance/python/PYTHON_WHEEL_PROVENANCE.json",
    )
    ocr_source = inputs_root / "Componentes/OCR-Community"
    validate_ocr_component(ROOT, source=ocr_source)
    from yt_vendor_proof import check_verifier

    check_verifier(inputs_root / "yt-verifier")
    inputs = source_inventory(ROOT)
    parent = output_root or ROOT / ("build-editions-" + version.rsplit(".", 1)[0])
    parent.mkdir(exist_ok=True)
    if parent.is_symlink() or parent.is_junction():
        raise RuntimeError("Unsafe build parent")
    run_root = Path(tempfile.mkdtemp(prefix=edition + "-", dir=parent))
    print(f"INTERNAL_BUILD_ROOT={run_root}", flush=True)
    evidence = run_root / "evidence"
    evidence.mkdir()
    env = {
        **{k: v for k, v in os.environ.items() if not k.upper().startswith("PIP_")},
        "PIP_CONFIG_FILE": os.devnull,
        "PYTHONIOENCODING": "utf-8",
        "PIP_NO_INDEX": "1",
        "EDUDOWNLOADER_WHEELHOUSE": str(
            inputs_root / "build-compliance-wheels/wheelhouse"
        ),
        "PIP_DISABLE_PIP_VERSION_CHECK": "1",
        "PYTHONNOUSERSITE": "1",
    }
    for key in ("PYTHONPATH", "PYTHONHOME"):
        env.pop(key, None)
    if production is not None:
        for key in tuple(env):
            if (
                key.upper().startswith(("QT_", "QML", "PYSIDE", "SHIBOKEN"))
                or key.upper() == "QTDIR"
            ):
                env.pop(key)
        env["PYINSTALLER_CONFIG_DIR"] = str(run_root / "pyinstaller-cache")
        env["PATH"] = os.pathsep.join(
            part
            for part in env.get("PATH", "").split(os.pathsep)
            if part and not (Path(part) / "Qt6Core.dll").exists()
        )
        env["PYTHONPYCACHEPREFIX"] = str(run_root / "pycache")
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        env["RUFF_CACHE_DIR"] = str(run_root / "ruff-cache")
    steps = []

    def run(label, command, cwd=ROOT):
        print(f"STEP {label}", flush=True)
        with (evidence / f"{label}.log").open("wb") as log:
            completed = subprocess.run(
                [str(v) for v in command],
                cwd=cwd,
                env=env,
                stdout=log,
                stderr=subprocess.STDOUT,
                check=False,
            )
        steps.append({"step": label, "exit_code": completed.returncode})
        (evidence / "steps.json").write_text(
            json.dumps(steps, indent=2) + "\n", encoding="utf-8"
        )
        if completed.returncode:
            raise RuntimeError(f"Gate failed: {label}; see isolated evidence log")

    run("create-environment", [sys.executable, "-I", "-m", "venv", run_root / "venv"])
    python = run_root / "venv/Scripts/python.exe"
    run(
        "offline-install",
        [
            python,
            "-I",
            "-m",
            "pip",
            "--isolated",
            "install",
            "--no-cache-dir",
            "--only-binary=:all:",
            "--force-reinstall",
            "--no-index",
            "--find-links",
            inputs_root / "build-compliance-wheels/wheelhouse",
            "--require-hashes",
            "-r",
            ROOT / "requirements-build-hashes.lock",
        ],
    )
    run(
        "wheel-integrity",
        [
            python,
            "validate_python_wheels.py",
            "--lock",
            "requirements-build.lock",
            "--hashed-lock",
            "requirements-build-hashes.lock",
            "--manifest",
            "docs/compliance/python/PYTHON_WHEEL_PROVENANCE.json",
            "--wheelhouse",
            inputs_root / "build-compliance-wheels/wheelhouse",
        ],
    )
    if production is not None:
        from production_qt import verify_environment, verify_payload

        run("qt-runtime", [python, "production_qt.py", inputs_root, run_root / "venv"])
    run("pip-check", [python, "-m", "pip", "check"])
    run(
        "environment",
        [python, "validate_build_environment.py", "--lock", "requirements-build.lock"],
    )
    run(
        "externals",
        [
            python,
            "validate_frozen_candidate.py",
            "validate-externals",
            "--root",
            inputs_root,
        ],
    )
    run("notices-source", [python, "notice_delivery.py", "validate"])
    test_root = ROOT
    if production is not None:
        test_root = _production_test_root(run_root / "suite", production)
    run("full-suite", [python, "run_test_suite.py"], cwd=test_root)
    # The checks run from ROOT. Relative paths keep the Windows command line
    # within its length limit when the checkout is nested in a QA directory.
    python_paths = [p for p in inputs if p.endswith(".py")]
    run("ruff", [python, "-m", "ruff", "check", *python_paths])
    run("format", [python, "-m", "ruff", "format", "--check", *python_paths])
    run("compileall", [python, "-m", "compileall", "-q", *python_paths])
    if inputs != source_inventory(ROOT):
        raise RuntimeError(
            "Source inputs changed during validation; refusing to freeze"
        )
    stage = run_root / "source"
    stage_sources(ROOT, stage, profile)
    # Hash every staged input, including immutable edition composition. Not shipped.
    (evidence / "staging.json").write_text(
        json.dumps(
            {
                p.relative_to(stage).as_posix(): hashlib.sha256(
                    p.read_bytes()
                ).hexdigest()
                for p in sorted(stage.rglob("*"))
                if p.is_file()
            },
            sort_keys=True,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    if production is not None:
        verify_environment(run_root / "venv")
    run(
        "pyinstaller",
        [
            python,
            ROOT / "build_pyinstaller.py",
            "--project-root",
            ROOT,
            "--workpath",
            run_root / "work",
            "--distpath",
            run_root / "dist",
            "--microsoft-runtime-manifest",
            ROOT / "docs/compliance/microsoft/MICROSOFT_EXTERNAL_RUNTIME_POLICY.json",
            stage / "EduDownloader.spec",
        ],
        cwd=stage,
    )
    run(
        "warnings",
        [
            python,
            "validate_pyinstaller_warnings.py",
            "--warnings",
            run_root / "work/EduDownloader/warn-EduDownloader.txt",
            "--baseline",
            "pyinstaller-warnings-baseline.txt",
            "--explained",
            "pyinstaller-warnings-explained.txt",
        ],
    )
    portable = run_root / "dist/EduDownloader-Portable"
    output = run_root / "dist" / profile.output_directory
    # Only rename this freshly-created output, never historical candidates.
    portable.rename(output)
    from validate_frozen_candidate import COMMUNITY_EXTERNAL_BINARY_BASELINE

    (output / "Midia").mkdir()
    for filename in COMMUNITY_EXTERNAL_BINARY_BASELINE:
        shutil.copyfile(inputs_root / filename, output / filename)
    from yt_vendor_proof import VERIFIER

    verifier = inputs_root / "yt-verifier"
    check_verifier(verifier)
    destination = output / "_internal" / "yt-verifier"
    destination.mkdir()
    for name in VERIFIER:
        shutil.copyfile(verifier / name, destination / name)
    check_verifier(destination)
    stage_ocr_component(ROOT, output, source=ocr_source)
    note = (
        PRODUCTION_NOTE
        if production is not None
        else "Cópia de avaliação. Distribuição ainda não autorizada."
    )
    (output / "README.txt").write_text(
        f"{APP_NAME}\nWindows x64 · Versão técnica {version}\n"
        f"{note}\n\n"
        "Extraia o ZIP inteiro antes de abrir EduDownloader.exe no modo portátil.\n"
        "Use apenas materiais próprios ou autorizados.\n"
        "O reconhecimento de texto funciona localmente. Revise números e tabelas.\n"
        "TXT funciona sem o LibreOffice. Para outros documentos, consulte Configurações.\n"
        "O aplicativo e o instalador não têm assinatura digital de produção.\n"
        "O Windows pode exibir um aviso. Na escola, consulte a equipe de TI.\n"
        "Consulte LICENSE e Licencas para licenças, avisos e fontes de terceiros.\n",
        encoding="utf-8",
        newline="\n",
    )
    shutil.copyfile(ROOT.parent / "LICENSE", output / "LICENSE")
    for directory in ("Downloads", "Logs"):
        (output / directory).mkdir()
    run(
        "notices-delivery",
        [python, "notice_delivery.py", "stage", "--candidate", output],
    )
    run(
        "microsoft-runtime",
        [
            python,
            "microsoft_runtime_packaging.py",
            "validate-candidate",
            "--candidate",
            output,
            "--manifest",
            ROOT / "docs/compliance/microsoft/MICROSOFT_EXTERNAL_RUNTIME_POLICY.json",
        ],
    )
    run(
        "frozen-externals",
        [
            python,
            "validate_frozen_candidate.py",
            "validate-externals",
            "--root",
            output,
        ],
    )
    if production is not None:
        verify_payload(output)
    run("distribution", [python, "validate_distribution.py", output])
    guard = [
        python,
        "validate_edition_distribution.py",
        "--edition",
        edition,
        "--dist",
        output,
        "--analysis-toc",
        run_root / "work/EduDownloader/Analysis-00.toc",
    ]
    run("edition-guard", guard)
    from validate_edition_distribution import (
        edition_classification,
        inventory,
        write_portable_zip,
    )
    from validate_distribution import sha256_file

    archive_path = run_root / (profile.output_directory + ".zip")
    write_portable_zip(archive_path, output)
    run("zip-guard", [*guard, "--zip", archive_path])
    if inputs != source_inventory(ROOT):
        raise RuntimeError("Source inputs changed during build; output is not approved")

    manifest = {
        "classification": BUILD_CLASS
        if production is not None
        else edition_classification(profile),
        "profile": production_profile()
        if production is not None
        else profile.as_contract(),
        "source_inputs": inputs,
        "distribution": inventory(output),
        "zip_sha256": sha256_file(archive_path).upper(),
        "zip_size": archive_path.stat().st_size,
        "steps": steps,
        "frozen_smoke": "PENDING",
        "visual_check": "PENDING",
    }
    if production is not None:
        if permit(production_review, inputs_root) != production:
            raise RuntimeError("Entradas de produção alteradas")
        manifest["production"] = production
        validate_record(manifest, production)
    (evidence / "composition.json").write_text(
        json.dumps(manifest, sort_keys=True, indent=2) + "\n", encoding="utf-8"
    )
    print(f"INTERNAL_BUILD_COMPLETE={output}", flush=True)
    return output


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("edition", choices=list(ProductEdition))
    parser.add_argument("--expected-version")
    parser.add_argument("--inputs", type=Path, default=ROOT)
    parser.add_argument("--output-root", type=Path)
    args = parser.parse_args()
    try:
        run_build(
            args.edition,
            expected_version=args.expected_version,
            inputs_root=args.inputs,
            output_root=args.output_root,
        )
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        print(str(error), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
