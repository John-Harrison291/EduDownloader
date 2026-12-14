"""Inventários locais do EduDownloader. Execute a partir de Baixador Escolar."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1] / "Baixador Escolar"
sys.path.insert(0, str(ROOT))
from constants import APP_VERSION  # noqa: E402
from validate_edition_distribution import inventory, archive_contents  # noqa: E402
from validate_frozen_candidate import V1_4_RC2_EXTERNAL_BINARY_BASELINE  # noqa: E402
from validate_python_wheels import validate_manifest  # noqa: E402

WHEELS = ROOT / "docs/compliance/python/PYTHON_WHEEL_PROVENANCE.json"
REPOSITORY = "https://github.com/John-Harrison291/EduDownloader"
RUNTIME = {
    "cryptography",
    "pypdf",
    "pypdfium2",
    "pillow",
    "pyside6-essentials",
    "shiboken6",
    "cffi",
    "pycparser",
}
EDGES = {
    "pyinstaller": [
        "altgraph",
        "packaging",
        "pefile",
        "pyinstaller-hooks-contrib",
        "pywin32-ctypes",
        "setuptools",
    ],
    "cryptography": ["cffi"],
    "cffi": ["pycparser"],
    "pypdfium2": ["PDFium"],
    "pyside6-essentials": ["shiboken6", "Qt"],
    "Tesseract": ["Leptonica"],
}


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def component(name, version, role, license_name, url, digest=None, kind="library"):
    item = {
        "name": name,
        "bom-ref": name,
        "version": version,
        "type": kind,
        "properties": [{"name": "edu:role", "value": role}],
        "externalReferences": [{"type": "distribution", "url": url}],
    }
    if license_name:
        item["licenses"] = [{"license": {"name": license_name}}]
    if digest:
        item["hashes"] = [{"alg": "SHA-256", "content": digest.lower()}]
    if role == "optional":
        item["scope"] = "optional"
    return item


def source_components():
    issues = validate_manifest(
        ROOT / "requirements-build.lock",
        ROOT / "requirements-build-hashes.lock",
        WHEELS,
    )
    if issues:
        raise ValueError(issues)
    for entry in json.loads(WHEELS.read_bytes())["packages"]:
        name, version = entry["distribution"], entry["version"]
        role = (
            "runtime dependency"
            if name in RUNTIME
            else "development"
            if name == "ruff"
            else "build"
        )
        licence = {
            "pyinstaller": "GPL-2.0-or-later with PyInstaller exception",
            "pyinstaller-hooks-contrib": "See Licencas/pyinstaller-hooks-contrib/LICENSE",
        }.get(name, entry["declared_license"])
        record = component(
            name,
            version,
            role,
            licence,
            f"https://pypi.org/project/{name}/{version}/",
            entry["sha256"],
        )
        record["purl"] = f"pkg:pypi/{name}@{version}"
        record["properties"].append({"name": "edu:wheel", "value": entry["filename"]})
        yield record
    yield component(
        "CPython",
        "3.14.6",
        "runtime",
        "PSF-2.0 and third-party notices",
        "https://www.python.org/ftp/python/3.14.6/python-3.14.6-amd64.zip",
        "75afa83f93b284d19040e24bc440ab741c09582c0d5310504d607a4e08c3dbaf",
    )
    yield component(
        "Qt",
        "6.12.0",
        "runtime",
        "LGPL-3.0-only and module notices",
        "https://download.qt.io/archive/qt/6.12/6.12.0/submodules/",
    )
    yield component(
        "PDFium",
        "152.0.7947.0",
        "runtime",
        "BSD and PDFium third-party notices",
        "https://pypi.org/project/pypdfium2/5.12.1/",
    )
    yield component(
        "Inno Setup",
        "7.1.1",
        "installer tool",
        "Inno Setup License",
        "https://github.com/jrsoftware/issrc/releases/tag/is-7_1_1",
        "8a5a6711c3766a6e5fb74f280ba0e3551e719ce94538d901fdbd1f8f9920b3f0",
        "application",
    )
    yield component(
        "Nunito Sans",
        "variable",
        "font",
        "OFL-1.1",
        "https://github.com/google/fonts/tree/main/ofl/nunitosans",
        sha(next((ROOT / "ui_qt/fonts").glob("NunitoSans*.ttf"))),
        "file",
    )
    for name, entry in sorted(V1_4_RC2_EXTERNAL_BINARY_BASELINE.items()):
        licence = {
            "deno.exe": "MIT and third-party notices",
            "yt-dlp.exe": "GPL-3.0-or-later (combined binary)",
        }.get(name, "LGPL-3.0-or-later and codec notices")
        yield component(
            name,
            entry["version"],
            "bundled",
            licence,
            REPOSITORY + "/releases/tag/v3.0.0",
            entry["sha256"],
            "application",
        )
    ocr = json.loads((ROOT / "ocr_community_sources.json").read_bytes())
    for entry in ocr["archives"]:
        if "tag" in entry:
            name = entry["name"].split(".")[0].capitalize()
            yield component(
                name,
                entry["tag"],
                "OCR source",
                "Apache-2.0" if name == "Tesseract" else "BSD-2-Clause",
                entry["url"],
                entry["sha256"],
            )
    for entry in ocr["models"]:
        if entry["target"].endswith(".traineddata"):
            yield component(
                entry["target"],
                entry["url"].split("/")[-2],
                "OCR data",
                "Apache-2.0",
                entry["url"],
                entry["sha256"],
                "file",
            )
    for record in json.loads(
        (ROOT / "installer/community-components-v1.json").read_bytes()
    )["approvals"]:
        name = record["component"]
        x = component(
            "catalog/" + name,
            record["version"],
            "optional",
            {
                "libreoffice": "MPL-2.0 and third-party notices",
                "deno": "MIT and third-party notices",
                "yt-dlp": "GPL-3.0-or-later",
                "ffmpeg-ffprobe": "LGPL-3.0-or-later",
                "ocr": "Apache-2.0 and third-party notices",
            }[name],
            record["provenance"],
            kind="application",
        )
        for asset in record["assets"]:
            x["properties"].append(
                {"name": "edu:asset-sha256", "value": asset["sha256"]}
            )
        yield x


def bom(components, scope, edges):
    app = component(
        "EduDownloader",
        APP_VERSION,
        scope,
        "MIT (own code)",
        REPOSITORY,
        kind="application",
    )
    return {
        "bomFormat": "CycloneDX",
        "specVersion": "1.6",
        "version": 1,
        "metadata": {
            "component": app,
            "properties": [{"name": "edu:coverage", "value": scope}],
        },
        "components": components,
        "dependencies": [
            {"ref": key, "dependsOn": values} for key, values in edges.items()
        ],
        "compositions": [{"aggregate": "incomplete", "assemblies": ["EduDownloader"]}],
    }


def sources():
    items = list(source_components())
    return bom(
        items,
        "Source and build inputs. Includes optional approvals. Partial embedded dependency graph.",
        {"EduDownloader": [c["bom-ref"] for c in items], **EDGES},
    )


def artifacts(portable):
    from component_transactions import ordinary_component_path

    if not ordinary_component_path(portable) or any(
        p.is_symlink() or p.is_junction() for p in portable.rglob("*")
    ):
        raise ValueError("Link na composição")
    proof = portable.parent.parent / "evidence/composition.json"
    evidence = json.loads(proof.read_bytes())
    measured = inventory(portable)
    if evidence["distribution"] != measured:
        raise ValueError("O conteúdo difere da composição")
    from build_editions import source_inventory

    if evidence["source_inputs"] != source_inventory(ROOT):
        raise ValueError("Fontes diferentes da composição aprovada")
    entries = []
    for item in measured["files"]:
        path = item["path"]
        row = {
            "type": "file",
            "name": path,
            "bom-ref": "file:" + path,
            "hashes": [{"alg": "SHA-256", "content": item["sha256"].lower()}],
            "properties": [{"name": "edu:bytes", "value": str(item["size"])}],
        }
        entries.append(row)
    modules, scripts = archive_contents(portable / "EduDownloader.exe")
    root = "file:EduDownloader.exe"
    evidence_bom = bom(
        entries,
        "Portable files, exact bytes. Embedded libraries and license coverage partial.",
        {
            "EduDownloader": [root],
            root: [c["bom-ref"] for c in entries if c["bom-ref"] != root],
        },
    )
    evidence_bom["metadata"]["properties"].append(
        {"name": "edu:inventory-sha256", "value": measured["inventory_sha256"]}
    )
    return evidence_bom, {
        "modules": sorted(modules),
        "scripts": sorted(scripts),
        "composition_sha256": sha(proof),
    }


def dump(path, obj):
    path.write_text(
        json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--portable", type=Path)
    parser.add_argument("--installer", type=Path)
    args = parser.parse_args()
    out = args.output
    out.mkdir(parents=True, exist_ok=True)
    dump(out / "sources.cdx.json", sources())
    if args.portable is None:
        return
    portable = args.portable
    actual, pyz = artifacts(portable)
    dump(out / "portable.cdx.json", actual)
    dump(out / "frozen.json", pyz)
    archive = portable.parent.parent / (portable.name + ".zip")
    proof = json.loads(
        (portable.parent.parent / "evidence/composition.json").read_bytes()
    )
    if sha(archive).upper() != proof["zip_sha256"]:
        raise ValueError("ZIP divergente")

    setup = {}
    if args.installer:
        from build_community_installer import FILENAME, payload_identity

        receipt = args.installer.parent / "instalador-qa.json"
        record = json.loads(receipt.read_bytes())
        if (
            args.installer.name != FILENAME
            or sha(args.installer).upper() != record["installer_sha256"].upper()
            or payload_identity(portable)[0] != record["payload_sha256"]
        ):
            raise ValueError("Instalador e portátil não correspondem")
        setup = {"receipt_sha256": sha(receipt), "setup_sha256": sha(args.installer)}

    def git(*args):
        return subprocess.check_output(
            ["git", *args], cwd=ROOT.parent, text=True
        ).strip()

    dump(
        out / "provenance.json",
        {
            "repository": REPOSITORY,
            "checkout_at_verification": git("rev-parse", "HEAD"),
            "installer": setup,
            "dirty": bool(git("status", "--porcelain")),
            "zip_sha256": proof["zip_sha256"],
            "input_sha256": proof["source_inputs"],
            "steps": proof["steps"],
            "python": sys.version,
            "evidence": {
                n: sha(out / n)
                for n in ("sources.cdx.json", "portable.cdx.json", "frozen.json")
            },
            "scope": "Unsigned local statement. No assertion of byte-for-byte reproducibility.",
        },
    )


if __name__ == "__main__":
    main()
