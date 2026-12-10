"""Abrir com python -m ui_qt.gallery no ambiente Qt experimental."""

import sys
from argparse import ArgumentParser
from pathlib import Path


def main():
    if getattr(sys, "frozen", False):
        raise SystemExit("A galeria está disponível apenas pelo código-fonte.")
    from PySide6.QtGui import QPixmap
    from .appearance import create_application
    from .brand import read_approved_logo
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
        try:
            logo = QPixmap.fromImage(read_approved_logo(args.marca_local))
        except OSError:
            parser.error("O PNG local está indisponível.")
        except ValueError as error:
            parser.error(str(error))
    window = GalleryWindow(logo=logo)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
