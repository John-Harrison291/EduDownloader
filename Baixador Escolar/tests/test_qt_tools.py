"""Integração das fichas Qt com arquivos de aula gerados em perfil temporário."""

from importlib.util import find_spec
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
from threading import Event
from time import monotonic, sleep
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from zipfile import ZipFile

HAS_TOOLS = all(
    find_spec(name) for name in ("PySide6", "PIL", "pypdf", "pypdfium2", "cryptography")
)
if HAS_TOOLS:
    from PIL import Image
    from pypdf import PdfReader
    from PySide6.QtCore import QEventLoop, QTimer
    from PySide6.QtWidgets import QLabel, QStackedWidget
    from ui_qt.appearance import Appearance, create_application
    from ui_qt.functional.tools import ToolsWorkspace
    from tests.pdf_word_fixtures import make_pdf


@unittest.skipUnless(HAS_TOOLS, "Requer as dependências da candidata funcional.")
class QtToolsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_application([])
        cls.app.setQuitOnLastWindowClosed(False)

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="edu-qt-ferramentas-")
        self.root = Path(temporary.name)
        self.addCleanup(self.release_temporary, temporary)
        self.stack = QStackedWidget()
        self.appearance = Appearance(self.app, self.stack)
        self.workspace = ToolsWorkspace(
            self.appearance, self.root, self.visit, lambda: self.visit("tools")
        )
        self.stack.addWidget(self.workspace.catalog)
        for page in self.workspace.pages.values():
            self.stack.addWidget(page)
        self.stack.resize(1100, 700)
        self.stack.show()
        self.addCleanup(self.dispose)

    @staticmethod
    def release_temporary(temporary):
        # No Windows o executável pode permanecer mapeado brevemente após o wait.
        # Toda a árvore de workers já foi coletada pela limpeza anterior.
        limit = monotonic() + 12
        while True:
            try:
                temporary.cleanup()
                return
            except PermissionError as error:
                if getattr(error, "winerror", None) != 32 or monotonic() >= limit:
                    raise
                sleep(0.1)

    def dispose(self):
        self.workspace.begin_close()
        self.workspace.wait_closed()
        self.assertTrue(self.workspace.stopped)
        self.appearance.close()
        self.stack.close()
        self.stack.deleteLater()

    def wait(self, condition, timeout=30000):
        if not condition():
            loop = QEventLoop()
            timer = QTimer(loop, interval=25)
            timer.timeout.connect(lambda: loop.quit() if condition() else None)
            limit = QTimer(loop, singleShot=True, interval=timeout)
            limit.timeout.connect(loop.quit)
            timer.start()
            limit.start()
            loop.exec()
            timer.stop()
            limit.stop()
            timer.timeout.disconnect()
        self.assertTrue(condition(), "Condição Qt não alcançada")

    def visit(self, route):
        page = (
            self.workspace.catalog if route == "tools" else self.workspace.pages[route]
        )
        self.stack.setCurrentWidget(page)
        if route != "tools":
            self.wait(
                lambda: self.workspace.services is not None or self.workspace.failure
            )
        return page

    def execute(self, page, filename=None):
        if filename:
            page.name.setText(filename)
        page.run_button.click()
        self.wait(lambda: not page.busy)
        self.assertIsNotNone(page.result, page.status.text())
        return page.result.outputs

    def test_real_pdf_routes_and_ordered_repeated_selection(self):
        first = self.root / "Ciências com acentuação.pdf"
        second = self.root / "Geografia.pdf"
        make_pdf(first, count=2, landscape=(1,))
        make_pdf(second, count=1)
        preserved = first.read_bytes()
        self.workspace.catalog.buttons["merge"].click()
        page = self.workspace.pages["merge"]
        page.set_sources([second, first, first])
        self.assertFalse(page.set_sources([first]))
        self.assertTrue(page.accept_source(first))
        page.list.setCurrentRow(1)
        page.move(-1)
        (output,) = self.execute(page, "reunião.pdf")
        merged = PdfReader(output)
        self.assertEqual(len(merged.pages), 3)
        self.assertGreater(
            float(merged.pages[1].mediabox.width),
            float(merged.pages[1].mediabox.height),
        )

        page = self.visit("extract")
        page.accept_source(first)
        self.wait(lambda: page.total == 2)
        page.mark.click()
        self.assertEqual(page.expression.text(), "1")
        page.thumbs.checks[1].click()
        self.assertEqual(page.expression.text(), "1,2")
        page.thumbs.buttons[1].click()
        self.wait(lambda: page.total == 2)
        page.zoom.setCurrentText("200%")
        self.assertEqual(page.preview.zoom, 2)
        page.expression.setText("2,2,1")
        self.assertTrue(page.mark.isChecked())
        self.visit("tools")
        self.visit("extract")
        (output,) = self.execute(page, "seleção.pdf")
        self.assertEqual(
            [int(p.mediabox.width) for p in PdfReader(output).pages], [842, 842, 595]
        )

        page = self.visit("pdf_word")
        page.accept_source(first)
        (output,) = self.execute(page)
        with ZipFile(output) as archive:
            self.assertIn("Ciências", archive.read("word/document.xml").decode())
        page = self.visit("pdf_images")
        page.accept_source(second)
        outputs = self.execute(page)
        self.assertEqual(len(outputs), 1)
        with Image.open(outputs[0]) as image:
            self.assertEqual(image.format, "PNG")
            self.assertAlmostEqual(image.width, 595 * 150 / 72, delta=1)
            self.assertAlmostEqual(image.height, 842 * 150 / 72, delta=1)
        self.assertEqual(first.read_bytes(), preserved)

    def test_txt_images_and_poster_result_geometry_and_conflicts(self):
        txt = self.root / "Roteiro de aula.txt"
        txt.write_text("Atividade de leitura\nQuestão 1", encoding="utf-8")
        page = self.visit("documents_pdf")
        page.accept_source(txt)
        (output,) = self.execute(page)
        self.assertGreater(len(PdfReader(output).pages), 0)
        prior = output.read_bytes()
        page.run_button.click()
        self.wait(lambda: page.authorize.isVisible())
        page.cancel.click()
        self.assertEqual(output.read_bytes(), prior)
        self.assertFalse(page.busy)
        img = self.root / "Arte.png"
        with Image.new("RGB", (180, 90), "blue") as sample:
            sample.save(img)
        page = self.visit("images_pdf")
        page.accept_source(img)
        page.rotate()
        page.controls["images_per_page"].setCurrentText("2 por página")
        self.wait(lambda: page.total == 1)
        (output,) = self.execute(page, "Folha.pdf")
        self.assertEqual(len(PdfReader(output).pages), 1)
        page = self.visit("poster")
        page.accept_source(img)
        page.controls["poster_grid"].setCurrentText("2 × 2")
        self.wait(lambda: page.total == 4)
        (output,) = self.execute(page, "Painel.pdf")
        self.assertEqual(len(PdfReader(output).pages), 4)
        self.assertEqual(
            txt.read_text(encoding="utf-8"), "Atividade de leitura\nQuestão 1"
        )

    def test_changed_input_and_overwrite_refused(self):
        path = self.root / "Documento.pdf"
        make_pdf(path)
        page = self.visit("extract")
        page.accept_source(path)
        page.expression.setText("1")
        page.name.setText("Existente.pdf")
        target = self.root / "Existente.pdf"
        target.write_bytes(b"arquivo anterior")
        page.run_button.click()
        self.wait(lambda: page.authorize.isVisible())
        target.write_bytes(b"outro arquivo")
        page.authorize.click()
        self.wait(lambda: not page.busy)
        self.assertIsNone(page.result)
        self.assertIn("mudaram", page.status.text())
        self.assertEqual(target.read_bytes(), b"outro arquivo")

    def test_unavailable_media_and_corrupt_pdf(self):
        page = self.visit("audio")
        video = self.root / "Vídeo local.mkv"
        video.write_bytes(b"amostra sintetica")
        page.accept_source(video)
        page.mode.setCurrentIndex(1)
        page.start_time.setText("00:10")
        page.end_time.setText("00:05")
        page.run_button.click()
        self.wait(lambda: not page.busy)
        self.assertIn("fim", page.status.text())
        page.mode.setCurrentIndex(0)
        page.run_button.click()
        self.wait(lambda: not page.busy)
        self.assertIsNone(page.result)
        self.assertFalse(video.with_suffix(".mp3").exists())
        corrupt = self.root / "inválido.pdf"
        corrupt.write_bytes(b"teste local")
        page = self.visit("pdf_word")
        page.accept_source(corrupt)
        page.run_button.click()
        self.wait(lambda: not page.busy)
        self.assertIsNone(page.result)
        self.assertFalse(corrupt.with_suffix(".docx").exists())

    def test_audio_real_duracao_integral_e_trecho(self):
        project = Path(__file__).resolve().parents[1]
        components = project.parent / ".qt-lab" / "goal05-componentes"
        media = components / "Midia"
        if not all((media / n).is_file() for n in ("ffmpeg.exe", "ffprobe.exe")):
            self.skipTest("Par homologado ausente do laboratório isolado.")
        self.enterContext(patch("paths.get_app_dir", return_value=components))
        manifest = json.loads(
            (project / "installer/community-components-v1.json").read_text(
                encoding="utf-8"
            )
        )
        package = next(
            p for p in manifest["approvals"] if p["component"] == "ffmpeg-ffprobe"
        )
        for asset in package["assets"]:
            for file in asset["files"]:
                if file["target"].endswith((".exe", ".dll")):
                    path = media / file["target"]
                    with path.open("rb") as stream:
                        self.assertEqual(
                            hashlib.file_digest(stream, "sha256").hexdigest(),
                            file["sha256"],
                        )
        source = self.root / "Aula de música.mkv"
        subprocess.run(
            [
                str(media / "ffmpeg.exe"),
                "-loglevel",
                "error",
                "-nostdin",
                "-f",
                "lavfi",
                "-i",
                "color=blue:s=160x90:r=10",
                "-f",
                "lavfi",
                "-i",
                "sine=frequency=440:sample_rate=44100",
                "-t",
                "3",
                "-c:v",
                "mpeg4",
                "-c:a",
                "aac",
                str(source),
            ],
            capture_output=True,
            timeout=30,
            check=True,
        )
        page = self.visit("audio")
        self.assertTrue(page.accept_source(source))
        self.wait(lambda: "160 × 90" in page.preview_info.text())
        self.assertIn("00:00:03", page.preview_info.text())
        (full,) = self.execute(page, "Faixa integral.mp3")
        page.mode.setCurrentIndex(1)
        page.start_time.setText("00:01")
        page.end_time.setText("00:00:02")
        page.quality.setCurrentIndex(2)
        (cut,) = self.execute(page, "Trecho.mp3")
        for path, expected in ((full, 3), (cut, 1)):
            probe = subprocess.run(
                [
                    str(media / "ffprobe.exe"),
                    "-v",
                    "error",
                    "-show_entries",
                    "stream=codec_name:format=duration",
                    "-of",
                    "json",
                    str(path),
                ],
                capture_output=True,
                check=True,
                timeout=15,
            )
            metadata = json.loads(probe.stdout)
            self.assertEqual(metadata["streams"][0]["codec_name"], "mp3")
            self.assertAlmostEqual(
                float(metadata["format"]["duration"]), expected, delta=0.25
            )

    def test_recusar_encaminhamento_preserva_preparacao(self):
        first, other = (self.root / name for name in ("Matemática.pdf", "Línguas.pdf"))
        make_pdf(first)
        make_pdf(other)
        page = self.visit("extract")
        page.accept_source(first)
        page.expression.setText("1,1")
        page.name.setText("Caderno.pdf")
        self.assertTrue(page.accept_source(first))
        self.assertEqual(page.expression.text(), "1,1")
        with patch("ui_qt.functional.tools_page.confirm", return_value=False):
            self.assertFalse(page.accept_source(other))
        self.assertEqual(page.paths, [first])
        self.assertEqual(page.name.text(), "Caderno.pdf")
        self.assertEqual(page.expression.text(), "1,1")

    def test_destino_alterado_durante_a_conversao(self):
        source = self.root / "Atividade.txt"
        source.write_text("Leitura", encoding="utf-8")
        output = self.root / "Atividade.pdf"
        output.write_bytes(b"anterior")
        page = self.visit("documents_pdf")
        page.accept_source(source)
        page.run_button.click()
        self.wait(lambda: page.authorize.isVisible())
        original = self.workspace.services._convert

        def concurrent_edit(job, cancel, progress):
            result = original(job, cancel, progress)
            output.write_bytes(b"edicao concorrente")
            return result

        with patch.object(
            self.workspace.services, "_convert", side_effect=concurrent_edit
        ):
            page.authorize.click()
            self.wait(lambda: not page.busy)
        self.assertEqual(output.read_bytes(), b"edicao concorrente")
        self.assertIsNone(page.result)
        self.assertEqual(list(self.root.glob(".edudownloader-materiais-*")), [])

    def test_lote_preserva_edicao_posterior_e_backup_recuperavel(self):
        from file_publication import publish_new_file
        from pdf_results import result_identity
        from ui_qt.functional.tools_publication import Publication, ToolError

        first, second = self.root / "folha-1.png", self.root / "folha-2.png"
        first.write_bytes(b"original")
        plan = SimpleNamespace(
            outputs=(first, second), existing=((first, result_identity(first)),)
        )

        def competing_writer(source, target, **kwargs):
            if target == second:
                first.write_bytes(b"nova edicao")
                second.write_bytes(b"novo material")
            return publish_new_file(source, target, **kwargs)

        with self.assertRaisesRegex(ToolError, "arquivos preservados"):
            with Publication(self.root) as stage:
                made = tuple(stage.results / target.name for target in plan.outputs)
                for item in made:
                    item.write_bytes(b"produzido")
                with patch(
                    "ui_qt.functional.tools_publication.publish_new_file",
                    side_effect=competing_writer,
                ):
                    stage.publish(made, plan, Event())
        self.assertEqual(first.read_bytes(), b"nova edicao")
        self.assertEqual(second.read_bytes(), b"novo material")
        self.assertEqual((stage.originals / first.name).read_bytes(), b"original")

    def test_lock_do_conversor_usa_exclusivamente_o_perfil(self):
        from documents_tools import DocumentsConversionService, _ProcessOutcome
        from paths import get_managed_components_dir

        service = DocumentsConversionService(component_base_dir=self.root)
        with (
            patch(
                "libreoffice_managed.documents_data_root",
                side_effect=AssertionError("perfil oficial"),
            ),
            patch("component_transactions.component_lock") as lock,
            patch("documents_tools._WindowsJobProcess.start") as process,
            patch("documents_tools._read_limited_text", return_value=""),
        ):
            process.return_value.__enter__.return_value.wait.return_value = (
                _ProcessOutcome(0)
            )
            service._process_runner(
                [], {}, self.root, self.root / "out", self.root / "err", Event(), 2
            )
        lock.assert_called_once_with(
            get_managed_components_dir(self.root), "libreoffice", shared=True
        )

    def test_cancelamento_ativo_apos_navegar_e_fechamento_coordenado(self):
        from ui_qt.functional.tools_publication import Cancelled

        source = self.root / "Aula.txt"
        source.write_text("Página de leitura", encoding="utf-8")
        page = self.visit("documents_pdf")
        page.accept_source(source)
        self.wait(lambda: self.workspace.services is not None)
        entered = Event()

        def operation(_job, cancel, _progress):
            entered.set()
            if cancel.wait(10):
                raise Cancelled("Operação cancelada.")
            raise AssertionError("Cancelamento não recebido pela operação")

        with patch.object(self.workspace.services, "_convert", side_effect=operation):
            page.run_button.click()
            self.wait(entered.is_set)
            self.visit("tools")
            self.assertTrue(self.workspace.busy)
            self.visit("documents_pdf")
            page.cancel.click()
            self.wait(lambda: not page.busy)
            self.assertIn("cancelada", page.status.text())
            entered.clear()
            page.run_button.click()
            self.wait(entered.is_set)
            self.visit("tools")
            self.workspace.begin_close()
            self.wait(lambda: self.workspace.stopped)
        self.assertFalse(source.with_suffix(".pdf").exists())
        self.assertEqual(list(self.root.glob(".edudownloader-materiais-*")), [])

    def test_estado_do_conversor_cabe_na_coluna_e_na_janela_minima(self):
        page = self.visit("documents_pdf")
        source = self.root / "Roteiro.txt"
        source.write_text("Formulário sintético", encoding="utf-8")
        page.accept_source(source)
        self.wait(
            lambda: (
                self.workspace.services is not None
                and self.workspace.office is None
                and page.preview_info.text()
                and "Preparando" not in page.preview_info.text()
            )
        )
        for dims, scale in (((1010, 650), 100), ((420, 320), 150)):
            self.stack.resize(*dims)
            self.appearance.text_scale(scale)

            def fits():
                return (
                    all(
                        item.height() >= item.heightForWidth(item.width())
                        for item in page.side.findChildren(QLabel)
                        if item.isVisible() and item.wordWrap()
                    )
                    and page.horizontalScrollBar().maximum() == 0
                )

            self.wait(fits, 3000)

    def test_cartoes_do_catalogo_acompanham_as_colunas_e_o_texto(self):
        catalog = self.visit("tools")
        for width, scale, columns in ((1100, 100, 4), (920, 150, 2), (420, 150, 1)):
            self.stack.resize(width, 650)
            self.appearance.text_scale(scale)

            def fits():
                return all(grid.columns == columns for grid in catalog.grids) and all(
                    label.height() >= label.heightForWidth(label.width())
                    for tile in catalog.buttons.values()
                    for label in (tile.title, tile.detail)
                )

            self.wait(fits, 3000)
