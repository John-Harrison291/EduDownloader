"""Construção local explícita e conferência dos dois produtos. Não publica."""

from __future__ import annotations

import argparse
from pathlib import Path
import shutil
import sys

sys.dont_write_bytecode = True
TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent / "Baixador Escolar"
sys.path[:0] = [str(ROOT), str(TOOLS)]

import trust_inventory as inventory_tools  # noqa: E402
import build_community_installer as installer  # noqa: E402
from build_editions import run_build  # noqa: E402
from edition_profiles import select_build_profile  # noqa: E402
from validate_edition_distribution import zip_issues  # noqa: E402
from production_contract import (  # noqa: E402
    APP_VERSION,
    BUILD_CLASS,
    REPO,
    check_readme,
    Review,
    binding,
    canonical,
    check_decision,
    digest,
    directory,
    ordinary,
    permit,
    require,
    strict,
    validate_record,
)


def write_new(path, data):
    with path.open("xb") as out:
        out.write(canonical(data) + b"\n")


def external(folder):
    root = ordinary(folder)
    require(
        root.is_dir()
        and not root.is_relative_to(REPO)
        and not REPO.is_relative_to(root),
        "Use pasta externa às fontes",
    )
    return root


def verify_pair(portable, setup, identity):
    profile = select_build_profile("community")
    ordinary(portable)
    require(
        portable.name == profile.output_directory and setup.name == installer.FILENAME,
        "Nomes de produto inesperados",
    )
    proof = ordinary(portable.parent.parent / "evidence/composition.json")
    manifest = strict(proof.read_bytes())
    validate_record(manifest, identity)
    check_readme(portable, True)
    archive = ordinary(portable.parent.parent / (portable.name + ".zip"))
    require(
        archive.stat().st_size == manifest["zip_size"]
        and digest(archive).upper() == manifest["zip_sha256"]
        and not zip_issues(archive, portable),
        "ZIP divergente",
    )
    content, size = installer.verify_payload(portable)
    receipt = ordinary(setup.parent / "instalador-producao.json")
    expected = {
        "classification": BUILD_CLASS,
        "edition": "community",
        "version": APP_VERSION,
        "production": identity,
        "compiler": installer.COMPILER_VERSION,
        "compiler_sha256": installer.COMPILER_SHA256,
        "composition_sha256": digest(proof),
        "script_sha256": digest(installer.SOURCE / "community.iss"),
        "payload_sha256": content,
        "payload_bytes": size,
        "installer_sha256": digest(setup),
        "installer_bytes": setup.stat().st_size,
    }
    require(
        canonical(strict(receipt.read_bytes())) == canonical(expected),
        "Recibo ou instalador divergente",
    )
    bom, frozen = inventory_tools.artifacts(portable)
    require(frozen["composition_sha256"] == digest(proof), "Composição divergente")
    return (
        {
            "production": identity,
            "zip_sha256": digest(archive),
            "application_sha256": digest(portable / "EduDownloader.exe"),
            "installer_sha256": expected["installer_sha256"],
            "composition_sha256": digest(proof),
            "receipt_sha256": digest(receipt),
        },
        {
            "portable.cdx.json": bom,
            "sources.cdx.json": inventory_tools.sources(),
            "frozen.json": frozen,
        },
    )


def results(folder):
    root = external(folder)
    builds = ordinary(root / "build")
    found = list(builds.glob("community-*"))
    require(len(found) == 1, "Exige uma única montagem nova")
    portable = found[0] / "dist" / select_build_profile("community").output_directory
    return portable, root / "setup" / installer.FILENAME


def build(review, folder, compiler):
    state = permit(review, review.inputs)
    compiler = ordinary(compiler)
    require(digest(compiler) == installer.COMPILER_SHA256, "Compilador inesperado")
    require(
        not folder.exists() and not folder.is_symlink() and not folder.is_junction(),
        "Saída já existente",
    )
    parent = external(folder.parent)
    require(
        not any(
            folder.absolute().is_relative_to(x)
            for x in (review.inputs, review.decisions, review.supply)
        ),
        "Saída sobre uma entrada",
    )
    require(
        shutil.disk_usage(parent).free >= 3_000_000_000,
        "Espaço insuficiente para as duas saídas e o ambiente isolado",
    )
    folder.mkdir()
    portable = run_build(
        "community",
        expected_version=APP_VERSION,
        inputs_root=review.inputs,
        output_root=folder / "build",
        production_review=review,
    )
    setup = installer.run(
        compiler, portable, folder / "setup", production_review=review
    )
    pair, boms = verify_pair(portable, setup, state)
    require(permit(review, review.inputs) == state, "A composição mudou")
    inv = folder / "inventario"
    inv.mkdir()
    for name, record in boms.items():
        write_new(inv / name, record)
    pair["inventories"] = directory(inv)
    write_new(folder / "producao-pendente.json", pair)
    return pair


def review_results(review, folder, acceptance, pin):
    state = permit(review, review.inputs)
    pair, boms = verify_pair(*results(folder), state)
    inv = folder / "inventario"
    pair["inventories"] = directory(inv)
    require(set(pair["inventories"]) == set(boms), "Conjunto de inventários divergente")
    for name, obj in boms.items():
        require(
            (inv / name).read_bytes() == canonical(obj) + b"\n", "Inventário divergente"
        )
    require(
        ordinary(folder / "producao-pendente.json").read_bytes()
        == canonical(pair) + b"\n",
        "Lote divergente",
    )
    check_decision(
        external(acceptance),
        pin,
        pair,
        "accept-local-artifacts",
        ("titular", "portatil", "instalador", "validacao", "fontes-publicas"),
    )
    require(permit(review, review.inputs) == state, "Decisão de compilação divergente")
    return {"verified": pair, "publication_performed": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("plan", "build", "verify"))
    for name in ["inputs", "supply", "decisions", "output", "iscc", "acceptance"]:
        parser.add_argument(
            "--" + name, type=Path, required=name in {"inputs", "supply"}
        )
    parser.add_argument("--approval-sha256")
    parser.add_argument("--acceptance-sha256")
    args = parser.parse_args()
    require(Path.cwd() == ROOT, "Execute de Baixador Escolar")
    inputs, supply = external(args.inputs), external(args.supply)
    if args.operation == "plan":
        return binding(inputs, supply)
    require(
        args.decisions and args.approval_sha256 and args.output,
        "Falta a revisão de construção",
    )
    review = Review(inputs, supply, external(args.decisions), args.approval_sha256)
    if args.operation == "build":
        require(args.iscc, "Falta o compilador")
        return build(review, args.output.absolute(), args.iscc)
    require(
        args.acceptance and args.acceptance_sha256, "Falta o aceite dos arquivos finais"
    )
    return review_results(review, args.output, args.acceptance, args.acceptance_sha256)


if __name__ == "__main__":
    try:
        print(canonical(main()).decode())
    except (OSError, ValueError, RuntimeError, KeyError, TypeError) as exc:
        print(f"Produção bloqueada. {exc}", file=sys.stderr)
        sys.exit(1)
