"""Percurso reproduzível da candidata, com dados sintéticos e captura só do cliente Qt."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
from threading import Event
from time import monotonic
from zipfile import ZipFile
from unittest.mock import patch

from PIL import Image, ImageDraw
from pypdf import PdfReader
from PySide6.QtCore import QEventLoop, QPoint, QRect, QTimer, Qt
from PySide6.QtGui import QPainter
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QLabel, QLineEdit

from download_queue import DownloadQueue
from tests.pdf_word_fixtures import make_pdf
from tests.test_download_queue import FakeService
from ui_qt.appearance import create_application
from ui_qt.brand import LAB_LOGO
from ui_qt.functional.session import DownloadSession
from ui_qt.main_window import MainWindow


def until(condition, seconds=60):
    started = monotonic()
    loop = QEventLoop()
    while not condition():
        if monotonic() - started > seconds:
            raise TimeoutError("O estado aguardado não foi alcançado.")
        QTimer.singleShot(15, loop.quit)
        loop.exec()


def verify_media_components(source):
    manifest = json.loads(
        Path("installer/community-components-v1.json").read_text(encoding="utf-8")
    )
    package = next(
        item for item in manifest["approvals"] if item["component"] == "ffmpeg-ffprobe"
    )
    for asset in package["assets"]:
        for item in asset["files"]:
            if item["target"] not in ("ffmpeg.exe", "ffprobe.exe"):
                continue
            file = source / item["target"]
            with file.open("rb") as stream:
                from hashlib import file_digest

                if file_digest(stream, "sha256").hexdigest() != item["sha256"]:
                    raise ValueError("O componente difere do manifesto local.")


def material(folder, ffmpeg):
    folder.mkdir()
    pdf = folder / "Ciências da natureza.pdf"
    maps = folder / "Roteiro de campo.pdf"
    make_pdf(pdf, count=3, landscape=(1,))
    make_pdf(maps)
    txt = folder / "Perguntas para a turma.txt"
    txt.write_text(
        "Ciclo da água\nQuais mudanças de estado você observa durante o dia?",
        encoding="utf-8",
    )
    poster = folder / "Frações em cores.png"
    with Image.new("RGB", (960, 540), "#f1f5f9") as canvas:
        draw = ImageDraw.Draw(canvas)
        for row, count in enumerate((2, 3, 4)):
            y = 60 + row * 150
            for col in range(count):
                left = 50 + col * 860 // count
                right = 50 + (col + 1) * 860 // count
                draw.rounded_rectangle(
                    (left + 4, y, right - 4, y + 108),
                    14,
                    fill=("#266da3", "#50ada2", "#e5ad49")[row]
                    if col == 0
                    else "#c8d9e4",
                )
        canvas.save(poster)
    video = folder / "Experiência com cores.mp4"
    subprocess.run(
        [
            str(ffmpeg),
            "-nostdin",
            "-loglevel",
            "error",
            "-f",
            "lavfi",
            "-i",
            "testsrc2=size=320x180:rate=12",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=330:sample_rate=44100",
            "-t",
            "3",
            "-c:v",
            "mpeg4",
            "-c:a",
            "aac",
            str(video),
        ],
        check=True,
        timeout=35,
    )
    return {
        "merge": (pdf, maps),
        "pdf_word": (pdf,),
        "extract": (pdf,),
        "documents_pdf": (txt,),
        "images_pdf": (poster,),
        "pdf_images": (maps,),
        "poster": (poster,),
        "audio": (video,),
    }


def private_frame(window, root):
    frame = window.grab()
    # Mascarar apenas o prefixo da pasta temporária na imagem entregue.
    with QPainter(frame) as painter:
        for field in (*window.findChildren(QLineEdit), *window.findChildren(QLabel)):
            if (
                not field.isVisibleTo(window)
                or str(root).casefold() not in field.text().casefold()
            ):
                continue
            rect = QRect(field.mapTo(window, QPoint()), field.size()).adjusted(
                3, 2, -3, -2
            )
            suffix = field.text().replace(str(root), "…")
            painter.fillRect(rect, field.palette().base())
            painter.setFont(field.font())
            painter.setPen(field.palette().text().color())
            flags = Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft
            if isinstance(field, QLabel) and field.wordWrap():
                flags |= Qt.TextFlag.TextWordWrap
            painter.drawText(rect, flags, suffix)
    return frame


def validate(path, ffprobe):
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        return f"{len(PdfReader(path).pages)} página(s)"
    if suffix == ".docx":
        with ZipFile(path) as doc:
            assert "Ciências" in doc.read("word/document.xml").decode()
        return "Texto da amostra presente no DOCX"
    if suffix == ".mp3":
        result = subprocess.check_output(
            [
                str(ffprobe),
                "-v",
                "error",
                "-show_entries",
                "stream=codec_name:format=duration",
                "-of",
                "json",
                str(path),
            ],
            timeout=15,
        )
        meta = json.loads(result)
        assert meta["streams"][0]["codec_name"] == "mp3"
        return f"MP3 · {meta['format']['duration']} s"
    with Image.open(path) as image:
        image.load()
        return f"{image.format} · {image.width} × {image.height}"


def run(output, binaries, temp, record):
    from paths import ComponentRoots

    verify_media_components(binaries)
    with patch.object(
        ComponentRoots,
        "for_profile",
        side_effect=lambda profile: ComponentRoots(binaries, profile),
    ):
        return capture_window(output, binaries, temp, record)


def capture_window(output, binaries, temp, record):
    app = create_application([])
    profile = temp / "Oficina"
    profile.mkdir()
    sources = material(profile / "Downloads", binaries / "ffmpeg.exe")
    products = output / "Resultados"
    products.mkdir()
    # As operações usam caminho temporário. As cópias validadas permanecem nas evidências.
    local_results = temp / "Resultados"
    local_results.mkdir()
    allow = Event()
    fake = FakeService()

    def prepare(_):
        allow.wait()
        return DownloadQueue(fake)

    session = DownloadSession(profile, prepare)
    window = MainWindow(session=session, brand_path=LAB_LOGO)
    window.resize(1280, 720)
    window.show()
    window.activateWindow()
    frames = temp / "quadros"
    frames.mkdir()
    stamps = []
    captures = []
    outcomes = []
    clock = QTimer(window, interval=250)

    def timed():
        if not window.isVisible():
            return
        name = f"f{len(stamps):05}.jpg"
        stamp = monotonic()
        if not private_frame(window, temp).save(str(frames / name), "JPG", 83):
            raise OSError("Falha na captura do cliente.")
        stamps.append((name, stamp))

    if record:
        clock.timeout.connect(timed)
        clock.start()

    def capture(route, variant):
        QTest.qWait(80)
        stem = f"{route}-{variant}"
        frame = private_frame(window, temp)
        if not frame.save(str(output / (stem + ".png"))):
            raise OSError("Falha ao gravar a evidência.")
        captures.append(
            dict(
                arquivo=stem + ".png",
                tema=window.settings.theme.currentText(),
                cliente=window.size().toTuple(),
                escala=window.settings.text_scale.currentText(),
                dpr=window.devicePixelRatioF(),
                backend=app.platformName(),
                exposta=window.windowHandle().isExposed(),
            )
        )
        print(stem, flush=True)

    try:
        until(lambda: not window.side.logo.isNull())
        for theme in ("Claro", "Escuro"):
            window.settings.theme.setCurrentText(theme)
            capture("abertura", theme.lower())
        allow.set()
        until(lambda: window._ready_announced)
        flow = (
            "home",
            "downloads",
            "files",
            "tools",
            *window.tools.pages,
            *window.internal.pages,
        )
        for route in flow:
            window.navigate(route)
            page = window.stack.currentWidget()
            if route == "files":
                until(lambda: not page.jobs.active and page.model.rowCount() >= 5)
                page.view.setCurrentIndex(
                    page.model.index(page.model.rows_by_path[sources["poster"][0]], 0)
                )
                until(lambda: not page.preview.source.isNull())
            if route in sources:
                assert page.set_sources(sources[route])
                page.folder.setText(str(local_results))
                if page.spec.output_suffix:
                    page.name.setText(page.spec.title + page.spec.output_suffix)
                if route == "extract":
                    page.expression.setText("3,1")
                if route == "audio":
                    page.mode.setCurrentIndex(1)
                    page.start_time.setText("00:00")
                    page.end_time.setText("00:02")
                if route != "documents_pdf":
                    until(
                        lambda: (
                            page.total > 0
                            or window.tools.failure
                            or (
                                window.tools.services
                                and route not in window.tools.requests
                                and route not in window.tools.pending_previews
                                and page.preview_info.text() != "Preparando prévia…"
                            )
                        )
                    )
                    if not page.total:
                        raise ValueError(
                            f"{route} · {window.tools.failure or page.preview_info.text()}"
                        )
                else:
                    until(
                        lambda: (
                            bool(page.capacity.text())
                            and "Verificando" not in page.capacity.text()
                            and "Preparando" not in page.preview_info.text()
                        )
                    )
            if route == "components":
                until(lambda: not window.internal.busy)
            if route == "diagnostics":
                page.run.click()
                until(lambda: not window.internal.busy)
            page.verticalScrollBar().setValue(0)
            window.settings.theme.setCurrentText("Claro")
            capture(route, "claro")
            window.theme_button.click()
            assert window.settings.theme.currentText() == "Escuro"
            capture(route, "escuro")
            if route in sources:
                page.run_button.click()
                until(lambda: not page.busy)
                if not page.result:
                    raise ValueError(route + " · " + page.status.text())
                capture(route, "resultado")
                for path in page.result.outputs:
                    check = validate(path, binaries / "ffprobe.exe")
                    shutil.copyfile(path, products / path.name)
                    outcomes.append(
                        dict(
                            ferramenta=route,
                            arquivo=path.name,
                            verificacao=check,
                            sha256=sha256(path.read_bytes()).hexdigest(),
                        )
                    )
        library = temp / "Biblioteca extensa"
        library.mkdir()
        for number in range(1000):
            (library / f"Atividade {number:04}.txt").write_text(
                "Geografia", encoding="utf-8"
            )
        window.navigate("files")
        window.library.set_directory(library)
        until(
            lambda: (
                not window.library.jobs.active
                and window.library.model.rowCount() == 1000
            )
        )
        capture("files", "1000")
        window.navigate("tools")
        tile = next(iter(window.tools.catalog.buttons.values()))
        tile.setFocus(Qt.FocusReason.TabFocusReason)
        capture("tools", "teclado")
        QTest.keyClick(tile, Qt.Key.Key_Return)
        assert window.navigator.current in sources
        window.settings.text_scale.setCurrentText("150%")
        for route in ("files", "poster", "settings"):
            window.navigate(route)
            window.resize(1280, 720)
            capture(route, "150")
            window.resize(520, 600)
            page = window.stack.currentWidget()
            page.verticalScrollBar().setValue(0)
            capture(route, "estreita-150")
        from downloader import DownloadEventKind
        from ui_qt.functional.session import (
            DEFAULT_AUDIO,
            VIDEO,
            VIDEO_OPTIONS,
            request_for,
        )

        window.resize(1280, 720)
        window.settings.text_scale.setCurrentText("100%")
        for number in range(100):
            session.queue.add(
                request_for(
                    f"https://example.org/{number}",
                    VIDEO,
                    VIDEO_OPTIONS[0],
                    DEFAULT_AUDIO,
                    None,
                )
            )
        window.navigate("downloads")
        capture("downloads", "100")
        window.prepare_shutdown()
        fake.finish(DownloadEventKind.CANCELLED, None)
        window.close()
        until(lambda: not window.isVisible())
    finally:
        allow.set()
        clock.stop()
        window.prepare_shutdown()
        window.wait_closed()
        window.close()
    manifest = {
        "capturas": captures,
        "resultados": outcomes,
        "encerrada": window.workers_closed(),
    }
    evidence_file = output / "evidencias.json"
    evidence_file.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    if record and len(stamps) > 1:
        # Conservar o tempo entre amostras. O cliente pode ter tamanhos diferentes.
        concat = frames / "tempos.txt"
        from PIL import ImageOps

        for name, _ in stamps:
            path = frames / name
            with Image.open(path) as original:
                still = ImageOps.pad(
                    original.convert("RGB"), (1280, 720), color="#101820"
                )
            still.save(path, quality=87)
        lines = []
        for (name, start), (_, end) in zip(stamps, stamps[1:]):
            lines.extend((f"file '{name}'", f"duration {end - start:.6f}"))
        lines.append(f"file '{stamps[-1][0]}'")
        concat.write_text("\n".join(lines), encoding="ascii")
        movie = output / "Percurso da candidata.mp4"
        subprocess.run(
            [
                str(binaries / "ffmpeg.exe"),
                "-nostdin",
                "-loglevel",
                "error",
                "-f",
                "concat",
                "-safe",
                "1",
                "-i",
                concat.name,
                "-fps_mode",
                "vfr",
                "-c:v",
                "mpeg4",
                "-q:v",
                "3",
                "-pix_fmt",
                "yuv420p",
                "-movflags",
                "+faststart",
                str(movie),
            ],
            cwd=frames,
            check=True,
            timeout=120,
        )
        manifest["video"] = {
            "arquivo": movie.name,
            "quadros": len(stamps),
            "segundos_amostrados": round(stamps[-1][1] - stamps[0][1], 3),
            "metodo": "Amostragem temporizada do cliente Qt por QWidget.grab",
        }
    evidence_file.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"{len(captures)} capturas, {len(outcomes)} resultados verificados.")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("destino", type=Path)
    parser.add_argument("componentes", type=Path)
    parser.add_argument("--video", action="store_true")
    args = parser.parse_args()
    dest = args.destino.resolve()
    if dest.is_relative_to(Path(__file__).resolve().parents[2]) or dest.exists():
        parser.error("Escolha um diretório novo fora do repositório.")
    dest.mkdir(parents=True)
    with tempfile.TemporaryDirectory() as temp:
        run(dest, args.componentes.resolve(), Path(temp), args.video)
