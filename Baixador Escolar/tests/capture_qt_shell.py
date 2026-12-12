"""Capturas do cliente Qt exposto no backend Windows, com dados de laboratório."""

from argparse import ArgumentParser
from pathlib import Path
from tempfile import TemporaryDirectory

from PySide6.QtCore import QEventLoop, QPoint, Qt, QTimer
from PySide6.QtTest import QTest

from ui_qt.appearance import create_application
from ui_qt.brand import LAB_LOGO
from ui_qt.main_window import MainWindow


def main():
    parser = ArgumentParser()
    parser.add_argument("destino", type=Path)
    parser.add_argument(
        "--com-marca-local",
        action="store_true",
        help="Use somente para capturas privadas de homologação.",
    )
    args = parser.parse_args()
    app = create_application([])
    if app.platformName() != "windows":
        parser.error("A captura requer o backend windows.")
    profile = TemporaryDirectory()
    window = MainWindow(
        brand_path=LAB_LOGO if args.com_marca_local else None,
        profile=Path(profile.name),
    )
    brand_ready = QEventLoop()
    window.artwork.brandReady.connect(brand_ready.quit)
    window.resize(1280, 720)
    window.show()
    window.activateWindow()
    try:
        if not QTest.qWaitForWindowExposed(window):
            raise RuntimeError("Janela indisponível para captura.")
        if args.com_marca_local and window.side.logo.isNull():
            QTimer.singleShot(3000, brand_ready, brand_ready.quit)
            brand_ready.exec()
            if window.side.logo.isNull():
                raise RuntimeError("Marca verificada indisponível.")
        args.destino.mkdir(parents=True, exist_ok=True)
        screen = window.screen()
        print(
            app.platformName(),
            screen.size().toTuple(),
            screen.logicalDotsPerInch(),
            window.devicePixelRatioF(),
        )

        def capture(name):
            QTest.qWait(120)
            frame = screen.grabWindow(window.winId())
            if frame.isNull():
                raise RuntimeError("Captura nativa indisponível.")
            origin = (
                window.side.mapTo(window, QPoint(2, 2))
                if window.side.isVisible()
                else window.header.mapTo(window, QPoint(-2, 0))
            )
            expected = "menu" if window.side.isVisible() else "superficie"
            image = frame.toImage()
            pixel = image.pixelColor(origin * frame.devicePixelRatio()).name().upper()
            if pixel != window.appearance.colors[expected]:
                raise RuntimeError(f"Superfície inesperada em {name}: {pixel}")
            if not frame.save(str(args.destino / f"{name}.png")):
                raise OSError("Falha ao salvar a captura.")
            print(name, window.size().toTuple(), window._mode)

        window.settings.theme.setCurrentText("Claro")
        capture("claro-expandido")
        window.settings.theme.setCurrentText("Escuro")
        window.navigate("files")
        capture("escuro-expandido")
        window.resize(950, 640)
        window.navigate("tools")
        capture("compacto")
        window.settings.text_scale.setCurrentText("150%")
        window._toggle_menu()
        capture("texto-150")
        window.resize(420, 320)
        window.navigate("settings")
        capture("janela-minima")
        window.settings.text_scale.setCurrentText("100%")
        window.settings.theme.setCurrentText("Claro")
        window.resize(1280, 720)
        window.navigate("downloads")
        window.buttons["downloads"].setFocus(Qt.FocusReason.TabFocusReason)
        capture("selecao-e-foco")
    finally:
        window.close()
        window.prepare_shutdown()
        window.wait_closed()
        profile.cleanup()


if __name__ == "__main__":
    main()
