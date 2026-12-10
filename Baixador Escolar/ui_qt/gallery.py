"""Abrir com python -m ui_qt.gallery no ambiente Qt experimental."""

import sys
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path


def main():
    if getattr(sys, "frozen", False):
        raise SystemExit("A galeria está disponível apenas pelo código-fonte.")
    from PySide6.QtGui import QPixmap
    from .appearance import DESIGN, create_application
    from .gallery_window import GalleryWindow

    parser = ArgumentParser(description="Galeria do Design System Qt.")
    parser.add_argument(
        "--marca-local",
        type=Path,
        metavar="PNG",
        help="Exibir o PNG aprovado do laboratório local.",
    )
    args = parser.parse_args()
    app = create_application(sys.argv[:1])
    app.setApplicationName("GaleriaQt")
    logo = None
    if args.marca_local:
        asset = DESIGN["ativos_originais"]["src/assets/edudownloader-logo.png"]
        try:
            with args.marca_local.open("rb") as source:
                data = source.read(asset["bytes"] + 1)
        except OSError:
            parser.error("O PNG local está indisponível.")
        if sha256(data).hexdigest() != asset["sha256"]:
            parser.error("O PNG difere do logotipo aprovado.")
        logo = QPixmap()
        if not logo.loadFromData(data, "PNG"):
            parser.error("Não foi possível abrir o PNG aprovado.")
    window = GalleryWindow(logo=logo)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
