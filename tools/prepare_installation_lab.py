"""Monta o ensaio privado de duas composições locais. Não inicia instaladores."""

import argparse
import json
from pathlib import Path
import re
import shutil
import sys

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS.parent / "Baixador Escolar"))
from build_community_installer import (  # noqa: E402
    COMPILER_SHA256,
    COMPILER_VERSION,
    FILENAME,
    payload_identity,
    sha256_file,
)
from validate_edition_distribution import inventory, zip_issues  # noqa: E402

# The archived GOAL 09 baseline predates the two empty ZIP directory entries.
LEGACY_ZIP_SHA256 = "cdb4b9713ef63498b6ad76faf284760ae4d9cd51f59168974aca5ddec667b9a6"


def physical(path):
    if any(p.is_symlink() or p.is_junction() for p in (path, *path.parents)):
        raise ValueError("Origem ou destino redirecionado")
    return path.resolve(strict=True)


def read_record(path):
    data = physical(path).read_bytes()
    if re.search(
        rb"(?i)[a-z]:[\\/]+users[\\/]+|/home/|BEGIN (?:\w+ )*PRIVATE KEY|github_pat_|ghp_\w{24}",
        data,
    ):
        raise ValueError("Metadados privados no recibo")
    return json.loads(data)


def setup_version(stage):
    return {"old": "3.0.0", "new": "3.1.0"}[stage]


def setup_filename(stage):
    if stage == "old":
        return "EduDownloader-3.0.0-Setup-Windows-x64.exe"
    if stage == "new":
        return FILENAME
    raise ValueError("Etapa desconhecida")


def measure(stage, portable, setup):
    portable = physical(portable)
    setup = physical(setup)
    receipt = setup.parent / "instalador-qa.json"
    build = portable.parent.parent
    composition = build / "evidence/composition.json"
    archive = physical(build / (portable.name + ".zip"))
    proof = read_record(composition)
    record = read_record(receipt)
    digest, size = payload_identity(portable)
    archive_hash = sha256_file(archive)
    if (
        setup.name != setup_filename(stage)
        or record["edition"] != "community"
        or record["version"] != setup_version(stage)
        or record["classification"] != "QA_LOCAL"
        or record["compiler"] != COMPILER_VERSION
        or record["installer_sha256"] != sha256_file(setup)
        or record["installer_bytes"] != setup.stat().st_size
        or record["payload_sha256"] != digest
        or record["payload_bytes"] != size
        or proof["distribution"] != inventory(portable)
        or proof["zip_size"] != archive.stat().st_size
        or proof["zip_sha256"].lower() != archive_hash
        or zip_issues(
            archive,
            portable,
            legacy_file_only=stage == "old" and archive_hash == LEGACY_ZIP_SHA256,
        )
    ):
        raise ValueError(f"Artefatos divergentes em {stage}")
    if stage == "new" and (
        record["composition_sha256"] != sha256_file(composition)
        or record["compiler_sha256"] != COMPILER_SHA256
        or record["script_sha256"] != proof["source_inputs"]["installer/community.iss"]
    ):
        raise ValueError("Origem da nova composição divergente")
    return {
        "stage": stage,
        "id": digest[:24],
        "sha256": digest,
        "files": proof["distribution"]["files"],
        "setup": record["installer_sha256"],
        "receipt": sha256_file(receipt),
        "composition": sha256_file(composition),
    }, (setup, receipt, composition)


def prepare(output, old, new):
    if old == new:
        raise ValueError("Use revisões distintas")
    plan = {}
    inputs = {}
    for stage, pair in (("old", old), ("new", new)):
        entry, files = measure(stage, *pair)
        plan[stage] = entry
        for key, path in zip(("setup", "receipt", "composition"), files, strict=True):
            inputs[f"{stage}/{path.name}"] = (path, entry[key])
    if plan["old"]["id"] == plan["new"]["id"]:
        raise ValueError("Use revisões distintas")
    for name in (
        "Confirm-InstallationPlan.ps1",
        "Test-Installation.ps1",
        "HOMOLOGACAO_WINDOWS.md",
    ):
        path = physical(TOOLS / name)
        inputs[name] = (path, sha256_file(path))
    plan["validator"] = inputs["Confirm-InstallationPlan.ps1"][1]
    output = physical(output.parent) / output.name
    if any(output.is_relative_to(physical(p)) for p in (old[0], new[0])):
        raise ValueError("Separe o kit dos portáteis")
    output.mkdir()
    for name, (path, expected) in inputs.items():
        dest = output / name
        dest.parent.mkdir(exist_ok=True)
        with path.open("rb") as src, dest.open("xb") as dst:
            shutil.copyfileobj(src, dst)
        if sha256_file(dest) != expected:
            raise ValueError("A origem mudou durante a cópia")
    target = output / "installation-plan.json"
    target.write_text(
        json.dumps(plan, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    sums = output / "SHA256SUMS.txt"
    with sums.open("x", encoding="utf-8") as stream:
        for name in sorted([*inputs, target.name]):
            stream.write(f"{sha256_file(output / name)}  {name}\n")
    for path in (sums, target, output / "Test-Installation.ps1"):
        print(sha256_file(path), path.name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("output", "old-portable", "old-setup", "new-portable", "new-setup"):
        parser.add_argument("--" + name, required=True, type=Path)
    args = parser.parse_args()
    prepare(
        args.output,
        (args.old_portable, args.old_setup),
        (args.new_portable, args.new_setup),
    )
