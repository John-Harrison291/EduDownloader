"""Prepara o leitor OpenPGP do laboratório a partir de insumos já conferidos.

Sem rede e sem instalação. Não executar na árvore de uma entrega pública.
"""

import argparse
import base64
from pathlib import Path
import sys

APP = Path(__file__).resolve().parents[1] / "Baixador Escolar"
sys.path.insert(0, str(APP))


def stage(folder, key, dest):
    from component_transactions import ordinary_component_path
    from yt_vendor_proof import PUBLIC_KEY_SHA256, VERIFIER, sha, check_verifier

    def read(path, limit):
        if (
            not ordinary_component_path(path)
            or not path.is_file()
            or path.stat().st_size > limit
        ):
            raise ValueError("Insumo inválido")
        return path.read_bytes()

    armored = read(key, 65536)
    if sha(armored) != PUBLIC_KEY_SHA256:
        raise ValueError("A chave difere da referência autenticada.")
    contents = {
        "keyring.gpg": base64.b64decode(
            b"".join(armored.splitlines()[2:-2]), validate=True
        )
    }
    for name, digest in VERIFIER.items():
        if name not in contents:
            contents[name] = read(folder / name, 8 * 1024 * 1024)
        if sha(contents[name]) != digest:
            raise ValueError(f"Insumo divergente {name}")
    if dest.name != "yt-verifier" or not ordinary_component_path(dest):
        raise ValueError("Use um novo diretório yt-verifier.")
    if not dest.exists():
        dest.mkdir()
        for name, raw in contents.items():
            with (dest / name).open("xb") as output:
                output.write(raw)
    check_verifier(dest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bin", type=Path)
    parser.add_argument("key", type=Path)
    parser.add_argument("dest", type=Path)
    args = parser.parse_args()
    stage(args.bin, args.key, args.dest)
