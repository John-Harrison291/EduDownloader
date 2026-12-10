"""Captura o cliente da janela nativa com dados sintéticos e imprime os hashes."""

from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path

from PySide6.QtCore import QPoint, QRect
from PySide6.QtTest import QTest

from ui_qt.appearance import create_application
from ui_qt.gallery_window import GalleryWindow


def main():
    parser = ArgumentParser()
    parser.add_argument("destino", type=Path)
    parser.add_argument(
        "--refinamentos",
        action="store_true",
        help="Capturar somente os componentes refinados.",
    )
    args = parser.parse_args()
    app = create_application([])
    if app.platformName() != "windows":
        parser.error("Use QT_QPA_PLATFORM=windows para a captura nativa.")
    app.setQuitOnLastWindowClosed(False)
    window = GalleryWindow()
    window.resize(1280, 720)
    window.show()
    window.activateWindow()
    if not QTest.qWaitForWindowExposed(window):
        raise RuntimeError("A janela da galeria não ficou exposta.")
    args.destino.mkdir(parents=True, exist_ok=True)
    screen = window.screen()
    print(
        "Windows QPA",
        window.size().toTuple(),
        "DPR",
        window.devicePixelRatioF(),
        "DPI",
        screen.logicalDotsPerInch(),
        "tela",
        screen.size().toTuple(),
    )

    def capture(name, widget=None):
        if widget is None:
            window.scroll.verticalScrollBar().setValue(0)
        else:
            QTest.qWait(100)
            bar = window.scroll.verticalScrollBar()
            bar.setValue(
                bar.value() + widget.mapTo(window.scroll.viewport(), QPoint()).y() - 8
            )
        QTest.qWait(150)
        frame = screen.grabWindow(window.winId())
        if frame.isNull():
            raise RuntimeError("O Windows não forneceu a captura da janela.")
        # Rejeita captura vazia, ocluída ou com a paleta anterior.
        banner = window.banner.mapTo(window, QPoint(5, 5))
        ratio = frame.devicePixelRatio()
        if window.rect().contains(banner):
            color = frame.toImage().pixelColor(
                round(banner.x() * ratio), round(banner.y() * ratio)
            )
            if color.name().upper() != window.appearance.colors["menu"]:
                raise RuntimeError("O cabeçalho capturado não corresponde à janela.")
        if widget is not None:
            origin = widget.mapTo(window, QPoint())
            region = QRect(origin, widget.size())
            if not window.rect().contains(region):
                raise RuntimeError("O componente ficou fora da janela de captura.")
            frame = frame.copy(QRect(origin * ratio, region.size() * ratio))
        path = args.destino / f"{name}.png"
        if not frame.save(str(path)):
            raise OSError("Não foi possível salvar a captura.")
        print(path.name, sha256(path.read_bytes()).hexdigest())

    try:
        if args.refinamentos:
            window.theme.setCurrentText("Claro")
            window.scale.setCurrentText("150%")
            window.checkbox.setFocus()
            capture("opcoes-150", window.checkbox.parentWidget())
            capture("icone-ajuda", window.info)
            window.tabs.setCurrentIndex(1)
            window.scale.setCurrentText("100%")
            window.listing.setFocus()
            capture("lista-clara", window.listing.parentWidget())
            capture("icone-pasta", window.file_area)
            window.tabs.setCurrentIndex(2)
            window.theme.setCurrentText("Escuro")
            window.scale.setCurrentText("125%")
            window.table.setCurrentCell(0, 0)
            window.table.setFocus()
            capture("tabela-escura", window.table)
            capture("andamento-escuro", window.progress.parentWidget())
            return
        window.entry.setFocus()
        for theme in ("Claro", "Escuro"):
            window.theme.setCurrentText(theme)
            for scale in (100, 150):
                window.scale.setCurrentText(f"{scale}%")
                capture(f"{theme.lower()}-{scale}")
        window.scale.setCurrentText("100%")
        window.tabs.setCurrentIndex(2)
        capture("feedback-escuro")
        window.theme.setCurrentText("Claro")
        window.tabs.setCurrentIndex(1)
        window.listing.setFocus()
        capture("arquivos-claro")
    finally:
        window.close()


if __name__ == "__main__":
    main()
