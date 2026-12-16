"""Ensaio local do PE intermediário do Inno. Nunca assina ou instala."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

from check_signed import digest, signing
import build_community_installer as build

ISCC_SHA = "e0f9f1dc32032650c6629f6dee41eb6d20ba140e4e3c07c25d8a24f9ba781644"
STUB_NAME = "uninst-7.1.1-1711383bdb.e64"
STUB_SHA = "1711383bdb8ba0cf723639eaa9bea85f6e59916fcf14cbb726ff8807c2a7f72e"


def probe_script(raw: str, sources: Path, stubdir: Path) -> str:
    if raw.count("[Setup]\n") != 1 or any(
        token in raw.lower()
        for token in ("signtool", "signeduninstaller", "sourcedir=")
    ):
        raise ValueError("Diretivas inesperadas no script do Inno")
    if any(c in str(path) for path in (sources, stubdir) for c in "\r\n{}"):
        raise ValueError("Caminho incompatível com o script temporário")
    return raw.replace(
        "[Setup]\n",
        f"[Setup]\nSourceDir={sources}\nSignedUninstaller=yes\nSignedUninstallerDir={stubdir}\n",
    )


def probe(iscc, portable, receipt_hash):
    compiler = signing._regular_file(iscc)
    if digest(compiler) != ISCC_SHA:
        raise ValueError("Compilador fora da captura de QA")
    sig = signing.inspect_signature(compiler)
    if sig["status"] != "Valid" or sig["simple_publisher"] != "Pyrsys B.V.":
        raise ValueError("Assinatura do Inno inválida")
    version = subprocess.check_output(
        [compiler, "--version"], text=True, timeout=15
    ).strip()
    if version != "7.1.1" or version != build.COMPILER_VERSION:
        raise ValueError("Versão do Inno divergente")
    payload = build._safe_path(portable)
    receipt = signing._regular_file(payload.parent.parent / "evidence/composition.json")
    if digest(receipt) != receipt_hash.lower():
        raise ValueError("Recibo de build divergente")
    source = signing._regular_file(build.SOURCE / "community.iss")
    raw = source.read_bytes()
    source_hash = json.loads(receipt.read_bytes())["source_inputs"][
        "installer/community.iss"
    ]
    if hashlib.sha256(raw).hexdigest() != source_hash:
        raise ValueError("Script do Inno não corresponde ao build")
    identity, size = build.verify_payload(payload)
    with tempfile.TemporaryDirectory(
        prefix="edu-inno-", dir=payload.parent.parent
    ) as work:
        folder = build._safe_path(Path(work))
        stubs = folder / "stub"
        stubs.mkdir()
        script = folder / "probe.iss"
        script.write_text(
            probe_script(
                raw.decode("utf-8-sig").replace("\r\n", "\n"), build.SOURCE, stubs
            ),
            encoding="utf-8-sig",
        )
        logo, panel = folder / "wizard.bmp", folder / "panel.bmp"
        build._wizard_brand(logo, panel)
        definitions = build.prerequisites()
        definitions.update(
            Payload=str(payload),
            PayloadID=identity[:24],
            PayloadSize=str(size),
            LogoFile=str(logo),
            WizardPanel=str(panel),
            InstallMarkerSHA=digest(build.SOURCE / "EduDownloader.Community.installed"),
            AppExecutableSHA=digest(payload / "EduDownloader.exe"),
        )
        # -ni impede que perfis definidos na IDE invoquem um assinador.
        completed = subprocess.run(
            [
                compiler,
                "-ni",
                f"--output-dir={folder}",
                *(f"--define={k}={v}" for k, v in definitions.items()),
                script,
            ],
            cwd=build.SOURCE,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=300,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
        messages = completed.stdout + completed.stderr
        stub = stubs / STUB_NAME
        if (
            completed.returncode != 2
            or b"Signed uninstaller mode is enabled." not in messages
            or b"and compile again." not in messages
            or b"Compile aborted." not in messages
            or list(stubs.iterdir()) != [stub]
            or any(folder.glob("*.exe"))
        ):
            raise ValueError("A pausa para o intermediário não ocorreu como esperado")
        signing._regular_file(stub)
        info = signing.inspect_signature(stub)
        if (
            digest(stub) != STUB_SHA
            or stub.name in signing.OWN_EXECUTABLES
            or info["status"] != "NotSigned"
            or info["product"].rstrip(" ") != "EduDownloader"
            or info["product_version"].rstrip(" ") != signing.APP_VERSION + ".0"
            or info["file_version"].rstrip(" ") != "51.1056.0.0"
        ):
            raise ValueError("Intermediário diferente da captura aprovada para ensaio")
        if (
            build.payload_identity(payload) != (identity, size)
            or digest(source) != source_hash
            or digest(receipt) != receipt_hash.lower()
            or digest(compiler) != ISCC_SHA
        ):
            raise ValueError("Entradas alteradas durante o ensaio")
        return {
            "compiler": version,
            "compiler_sha256": ISCC_SHA,
            "script_sha256": source_hash,
            "payload_sha256": identity,
            "receipt_sha256": receipt_hash,
            "exit": completed.returncode,
            "stub": stub.name,
            "stub_sha256": STUB_SHA,
            "metadata": {
                k: info[k].strip()
                for k in ("status", "product", "product_version", "file_version")
            },
            "signing_allowed": False,
            "setup_created": False,
        }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--portable", required=True, type=Path)
    cli.add_argument("--iscc", required=True, type=Path)
    cli.add_argument("--receipt-hash", required=True)
    print(json.dumps(probe(**vars(cli.parse_args())), indent=2))
