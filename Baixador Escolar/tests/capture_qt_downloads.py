"""Capturas privadas de homologação. Fila real com serviço determinístico sem rede."""

from argparse import ArgumentParser
from pathlib import Path
import tempfile
import time

from PySide6.QtTest import QTest
from download_queue import DownloadQueue, QueueState
from downloader import (
    DownloadEventKind,
    DownloadProgress,
    DownloadResult,
    DownloadServiceError,
)
from tests.test_download_queue import FakeService
from ui_qt.appearance import create_application
from ui_qt.brand import LAB_LOGO
from ui_qt.functional.session import (
    AUDIO,
    DownloadSession,
    VIDEO,
    VIDEO_OPTIONS,
    DEFAULT_AUDIO,
    request_for,
)
from ui_qt.main_window import MainWindow


def until(condition):
    deadline = time.monotonic() + 5
    while not condition() and time.monotonic() < deadline:
        QTest.qWait(15)
    if not condition():
        raise RuntimeError("A janela ou a fila não atingiu o estado da captura.")


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("destino_privado", type=Path)
    args = parser.parse_args()
    output = args.destino_privado.resolve()
    if output.is_relative_to(Path(__file__).resolve().parents[2]):
        parser.error(
            "Escolha uma pasta privada fora do repositório para a marca local."
        )
    output.mkdir(parents=True, exist_ok=True)
    app = create_application([])
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        service = FakeService()
        session = DownloadSession(root, lambda _: DownloadQueue(service))
        window = MainWindow(session=session, brand_path=LAB_LOGO)
        window.resize(1280, 720)
        window.show()
        try:
            until(
                lambda: (
                    window.isVisible()
                    and not window.side.logo.isNull()
                    and session.queue
                )
            )
            page = window.download_page

            def capture(name):
                QTest.qWait(100)
                frame = window.grab()
                if frame.isNull() or not frame.save(str(output / (name + ".png"))):
                    raise RuntimeError("Falha ao gravar o cliente Qt.")
                print(
                    name,
                    window.size().toTuple(),
                    app.platformName(),
                    window.devicePixelRatioF(),
                )

            for theme in ("Claro", "Escuro"):
                window.settings.theme.setCurrentText(theme)
                window.navigate("home")
                capture("inicio-" + theme.lower())
                window.navigate("downloads")
                capture("downloads-vazia-" + theme.lower())

            queue = session.queue

            def add(host, kind=VIDEO):
                return queue.add(
                    request_for(
                        "https://" + host + ".example/aula",
                        kind,
                        VIDEO_OPTIONS[0],
                        DEFAULT_AUDIO,
                        root,
                    )
                )

            complete = add("matematica")
            service.wait_started(1)
            result = root / "Aula de frações com exemplos práticos.mp4"
            service.finish(payload=DownloadResult(result, False))
            failed = add("musica", AUDIO)
            service.wait_started(2)
            service.finish(
                DownloadEventKind.ERROR,
                DownloadServiceError("O material está indisponível. Revise o link."),
            )
            active = add("ciencias")
            service.wait_started(3)
            service.publish(
                DownloadEventKind.PROGRESS, DownloadProgress(62, 620, 1000, 100, 4)
            )
            waiting = add("historia", AUDIO)
            until(
                lambda: (
                    [queue.get(i).state for i in (complete, failed, active, waiting)]
                    == [
                        QueueState.COMPLETED,
                        QueueState.ERROR,
                        QueueState.DOWNLOADING,
                        QueueState.WAITING,
                    ]
                )
            )
            page.refresh()
            for theme in ("Claro", "Escuro"):
                window.settings.theme.setCurrentText(theme)
                capture("downloads-estados-" + theme.lower())
            page.verticalScrollBar().setValue(page.verticalScrollBar().maximum())
            capture("fila-estados-controlados")
            window.setMinimumHeight(1000)
            window.resize(1366, 1000)
            page.verticalScrollBar().setValue(0)
            capture("downloads-fila-completa")
            if page.verticalScrollBar().maximum():
                raise RuntimeError("A captura ampliada deve incluir a fila inteira.")
            window.setMinimumHeight(320)
            window.resize(1280, 720)
            window.settings.text_scale.setCurrentText("150%")
            window.navigate("home")
            capture("inicio-150")
            window.resize(520, 600)
            window.navigate("downloads")
            capture("downloads-reduzida-150")
        finally:
            window.prepare_shutdown()
            service.finish(DownloadEventKind.CANCELLED, None)
            window.wait_closed()
            window.close()


if __name__ == "__main__":
    main()
