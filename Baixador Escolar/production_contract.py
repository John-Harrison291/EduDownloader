"""Preparação offline da edição de produção. Nunca autoriza envio ao GitHub."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
from typing import Any

from constants import APP_VERSION

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent
BUILD_CLASS = "PRODUCTION_PENDING_ACCEPTANCE"
PRODUCTS = ["portable", "installer"]
DOCUMENTS = ("titular", "direitos", "seguranca", "fontes", "religacao", "avisos")
STEPS = (
    "create-environment offline-install wheel-integrity qt-runtime pip-check environment "
    "externals notices-source full-suite ruff format compileall pyinstaller warnings "
    "notices-delivery microsoft-runtime frozen-externals distribution edition-guard zip-guard"
).split()
PRODUCTION_NOTE = "EduDownloader para Windows x64. Distribuição sujeita aos termos de licença incluídos."
HEX = re.compile("[0-9a-f]{64}")


def require(ok: object, reason: str) -> None:
    if not ok:
        raise ValueError(reason)


def ordinary(path: Path) -> Path:
    path = path.absolute()
    require(".." not in path.parts, "Travessia de caminho")
    for p in (*reversed(path.parents), path):
        require(
            not (
                p.is_symlink()
                or p.is_junction()
                or getattr(p.lstat(), "st_file_attributes", 0) & 1024
            ),
            "Redirecionamento de caminho",
        )
    return path


def digest(path: Path) -> str:
    require(ordinary(path).is_file(), "Arquivo regular obrigatório")
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def canonical(value: object) -> bytes:
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode()


def fingerprint(value: object) -> str:
    return hashlib.sha256(canonical(value)).hexdigest()


def strict(raw: bytes) -> dict:
    def unique(pairs):
        obj = dict(pairs)
        require(len(obj) == len(pairs), "Campo JSON duplicado")
        return obj

    def invalid(token):
        raise ValueError("Número JSON inválido")

    value = json.loads(raw, object_pairs_hook=unique, parse_constant=invalid)
    require(isinstance(value, dict), "Objeto JSON obrigatório")
    return value


def directory(path: Path) -> dict[str, str]:
    base = ordinary(path)
    require(base.is_dir(), "Pasta obrigatória")
    result = {}
    pending = [base]
    while pending:
        for entry in pending.pop().iterdir():
            ordinary(entry)
            if entry.is_dir():
                pending.append(entry)
            else:
                result[entry.relative_to(base).as_posix()] = digest(entry)
    return result


def source_identity() -> dict[str, str]:
    """Não usar o Git de outra pasta nem aceitar arquivos locais invisíveis."""
    require((REPO / ".git").exists(), "Checkout de produção ausente")
    ordinary(REPO / ".git")

    def git(*args):
        env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
        return (
            subprocess.check_output(
                ["git", "--no-optional-locks", "-c", "core.fsmonitor=false", *args],
                cwd=REPO,
                env=env,
            )
            .decode("utf-8")
            .rstrip("\n")
        )

    require(
        Path(git("rev-parse", "--show-toplevel")).resolve() == REPO,
        "Checkout divergente",
    )
    require(
        not git("status", "--porcelain=v1", "-uall", "--ignored=matching"),
        "A produção requer checkout limpo e exclusivo",
    )
    commit = git("rev-parse", "HEAD")
    tree = git("rev-parse", "HEAD^{tree}")
    tracked = {}
    for line in git("ls-tree", "-rz", commit).split("\0"):
        if not line:
            continue
        details, rel = line.split("\t", 1)
        mode, kind, blob = details.split()
        require(
            kind == "blob" and mode in {"100644", "100755"}, "Modo Git incompatível"
        )
        f = ordinary(REPO / rel)
        content = f.read_bytes()
        require(
            hashlib.sha1(
                b"blob " + str(len(content)).encode() + b"\0" + content,
                usedforsecurity=False,
            ).hexdigest()
            == blob,
            "Bytes de trabalho diferentes da árvore Git",
        )
        tracked[rel] = hashlib.sha256(content).hexdigest()
    require(tracked and git("rev-parse", "HEAD") == commit, "Revisão instável")
    return {"commit": commit, "tree": tree, "files_sha256": fingerprint(tracked)}


def evaluate_inputs(inputs: Path) -> dict[str, str]:
    from build_editions import verify_offline_inputs
    from validate_frozen_candidate import (
        COMMUNITY_EXTERNAL_BINARY_BASELINE,
        inspect_external_binaries,
    )
    from ocr_component_delivery import validate_ocr_component
    from component_updates import verify_bundled, builtin_catalogue
    from notice_delivery import find_issues
    from validate_distribution import find_ytdlp_compliance_issues

    from yt_vendor_proof import VERIFIER, check_verifier
    from yt_dlp_update import UpdateError

    from production_qt import input_files

    qt = input_files()
    files = directory(inputs)
    require(
        {k: v for k, v in files.items() if k.startswith("qt-windows/")} == qt,
        "Entrada Qt incompleta ou divergente",
    )
    try:
        check_verifier(inputs / "yt-verifier")
    except (OSError, UpdateError):
        raise ValueError("Leitor OpenPGP ausente ou alterado") from None
    wheels = "build-compliance-wheels/wheelhouse/"
    require(
        len(files)
        == 30 + len(COMMUNITY_EXTERNAL_BINARY_BASELINE) + len(VERIFIER) + len(qt)
        and sum(n.startswith(wheels) for n in files) == 17
        and sum(n.startswith("Componentes/OCR-Community/") for n in files) == 13,
        "Conjunto de insumos e leitor divergente",
    )
    verify_offline_inputs(
        inputs / wheels, ROOT / "docs/compliance/python/PYTHON_WHEEL_PROVENANCE.json"
    )
    validate_ocr_component(ROOT, source=inputs / "Componentes/OCR-Community")
    require(
        not inspect_external_binaries(inputs, COMMUNITY_EXTERNAL_BINARY_BASELINE)[1],
        "Executáveis divergentes",
    )
    require(
        not find_issues(ROOT) and not find_ytdlp_compliance_issues(ROOT / "Licencas"),
        "Avisos ou proveniência divergentes",
    )
    builtin_catalogue.cache_clear()
    catalogue = builtin_catalogue()
    require(
        catalogue.issued <= datetime.now(UTC) < catalogue.expires,
        "Catálogo fora do período de produção",
    )
    for item in ("yt-dlp", "deno", "ffmpeg-ffprobe"):
        verify_bundled(inputs, item)
    return files


def check_assets(files: dict[str, str], assets: tuple, notice: str) -> None:
    # Exigir também a fonte e a receita da variante corrigida de Qt.
    required = {"yt-dlp", "Deno", "FFmpeg/FFprobe BtbN", "Qt", "GnuPG/MSYS"}
    require(
        required <= {row[0] for row in assets},
        "Índice de fontes incompleto, inclusive Qt",
    )
    require(len(assets) == len(files), "Conjunto de materiais divergente")
    require(
        {Path(row[1]).name for row in assets} == files.keys(),
        "Material não declarado ou ausente",
    )
    for component, rel, _, value, inventory in assets:
        name = Path(rel).name
        require(
            HEX.fullmatch(value.lower())
            and HEX.fullmatch(inventory.lower())
            and files.get(name) == value.lower()
            and all(s in notice for s in (name, value, inventory))
            and "parcial" not in name.casefold(),
            f"Identidade de fonte ou aviso divergente para {component}",
        )


def material_identity(supply: Path) -> dict[str, str]:
    from public_source_delivery import find_staged_source_issues, SOURCE_ASSETS

    files = directory(supply)
    license_dir = ROOT / "Licencas"
    manifest = strict((license_dir / "yt-dlp/SOURCE_PROVENANCE.json").read_bytes())
    require(
        manifest.get("source_delivery_complete") is True
        and manifest.get("missing_sources") == [],
        "Fontes do executável yt-dlp incompletas",
    )
    require(
        not find_staged_source_issues(supply),
        "Entrega das fontes externas incompleta ou divergente",
    )
    notice = (license_dir / "THIRD_PARTY_SOURCE_INFORMATION.txt").read_text("utf8")
    check_assets(files, SOURCE_ASSETS, notice)
    return files


def binding(inputs: Path, supply: Path) -> dict:
    from build_community_installer import COMPILER_SHA256

    require(APP_VERSION == "3.1.0", "Versão não coberta por este contrato")
    identity = source_identity()
    inputs_hashes = evaluate_inputs(inputs)
    published = strict((ROOT / "Licencas/yt-dlp/SOURCE_PROVENANCE.json").read_bytes())
    require(
        inputs_hashes["yt-dlp.exe"] == published["executable"]["sha256"].lower(),
        "Fonte de outro executável",
    )
    return {
        "format": "edu-production-1",
        "edition": "community",
        "version": APP_VERSION,
        "arch": "windows-x64",
        **identity,
        "inputs_sha256": fingerprint(inputs_hashes),
        "materials_sha256": fingerprint(material_identity(supply)),
        "notices_sha256": digest(
            ROOT / "docs/compliance/notices/NOTICE_DELIVERY_INVENTORY.json"
        ),
        "compiler_sha256": COMPILER_SHA256,
        "products": PRODUCTS,
    }


def check_decision(
    folder: Path, pin: str, expected: dict, operation: str, documents: tuple[str, ...]
) -> None:
    """O SHA-256 vem do titular por canal independente. Não prova autoria por si só."""
    require(
        isinstance(pin, str) and HEX.fullmatch(pin), "Referência de aprovação ausente"
    )
    doc = ordinary(folder / "decisao.json")
    require(0 < doc.stat().st_size <= 65536, "Tamanho do documento inválido")
    raw = doc.read_bytes()
    require(
        hashlib.sha256(raw).hexdigest() == pin,
        "Decisão sem correspondência com a referência externa",
    )
    record = strict(raw)
    require(
        set(record) == {"operation", "binding", "reviewer", "documents"}
        and record["operation"] == operation,
        "Operação não autorizada",
    )
    require(
        canonical(record["binding"]) == canonical(expected),
        "Decisão de outra revisão ou composição",
    )
    reviewer = record["reviewer"]
    require(isinstance(reviewer, str) and reviewer.strip(), "Responsável ausente")
    proofs = record["documents"]
    require(
        isinstance(proofs, dict) and set(proofs) == set(documents),
        "Documentação incompleta",
    )
    for label in documents:
        proof = ordinary(folder / (label + ".md"))
        require(
            digest(proof) == proofs[label] and proof.read_text("utf-8-sig").strip(),
            f"Documento ausente ou divergente para {label}",
        )


@dataclass(frozen=True)
class Review:
    inputs: Path
    supply: Path
    decisions: Path
    pin: str

    def verify(self, actual_inputs: Path) -> dict:
        require(
            ordinary(actual_inputs) == ordinary(self.inputs),
            "Insumos de outra compilação",
        )
        state = binding(self.inputs, self.supply)
        check_decision(self.decisions, self.pin, state, "build-only", DOCUMENTS)
        return {**state, "decision_sha256": self.pin}


def permit(review: Review, inputs: Path) -> dict:
    require(type(review) is Review, "Revisão de produção ausente")
    return review.verify(inputs)


def check_readme(payload: Path, production: bool) -> None:
    note = (
        PRODUCTION_NOTE
        if production
        else "Cópia de avaliação. Distribuição ainda não autorizada."
    )
    lines = ordinary(payload / "README.txt").read_text("utf8").splitlines()
    require(
        len(lines) > 2
        and lines[2] == note
        and not any(
            x in lines
            for x in (
                {"Cópia de avaliação. Distribuição ainda não autorizada."}
                if production
                else {PRODUCTION_NOTE}
            )
        ),
        "README incompatível com a modalidade",
    )


def validate_qa_record(proof: dict, payload: Path) -> None:
    from edition_profiles import select_build_profile
    from validate_edition_distribution import edition_classification

    profile = select_build_profile("community")
    require(
        "production" not in proof
        and proof.get("classification") == edition_classification(profile)
        and canonical(proof.get("profile")) == canonical(profile.as_contract()),
        "Recibo incompatível com QA",
    )
    check_readme(payload, False)


def validate_record(manifest: dict, identity: dict) -> None:
    from build_editions import source_inventory

    require(
        set(manifest)
        == {
            "classification",
            "profile",
            "source_inputs",
            "distribution",
            "zip_sha256",
            "zip_size",
            "steps",
            "frozen_smoke",
            "visual_check",
            "production",
        },
        "Esquema de produção divergente",
    )
    require(
        manifest["visual_check"] == manifest["frozen_smoke"] == "PENDING",
        "Aceite deve ser externo ao recibo",
    )
    require(
        manifest["source_inputs"] == source_inventory(ROOT),
        "Fontes diferentes da composição",
    )
    require(
        manifest.get("classification") == BUILD_CLASS
        and canonical(manifest.get("production")) == canonical(identity),
        "Composição de QA ou de outra produção",
    )
    require(
        canonical(manifest.get("profile")) == canonical(production_profile())
        and "approved_app" not in manifest,
        "Identidade de perfil divergente",
    )
    require(
        canonical(manifest.get("steps"))
        == canonical([{"step": k, "exit_code": 0} for k in STEPS]),
        "Etapas ausentes ou incompletas",
    )


def production_profile() -> dict[str, Any]:
    return {
        "edition": "community",
        "app_version": APP_VERSION,
        "purpose": "production",
        "public_release_allowed": False,
        "acceptance": "pending",
    }
