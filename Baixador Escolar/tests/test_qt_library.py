"""Biblioteca Qt com pastas descartáveis e projeções de até 10 mil materiais."""

from importlib.util import find_spec
from pathlib import Path
from threading import Event, get_ident
import tempfile
import unittest
from unittest.mock import patch

from local_files import LocalFileCategory, LocalFileEntry

HAS_QT = find_spec("PySide6") is not None
if HAS_QT:
    from PySide6.QtCore import QEvent, QEventLoop, Qt, QTimer
    from PySide6.QtGui import QImage
    from PySide6.QtWidgets import QStackedWidget, QWidget
    from ui_qt.appearance import Appearance, create_application
    from ui_qt.functional import library_services as service
    from ui_qt.functional.library import LibraryPage
    from ui_qt.navigation import Navigator


@unittest.skipUnless(HAS_QT, "Requer o ambiente separado de Qt")
class LibraryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_application([])
        cls.app.setQuitOnLastWindowClosed(False)

    def setUp(self):
        temp = self.enterContext(tempfile.TemporaryDirectory())
        self.root = Path(temp)
        self.folder = self.root / "Atividades de verão"
        self.folder.mkdir()
        self.profile = self.root / "perfil"
        self.win = QStackedWidget()
        self.win.resize(1190, 745)
        self.appearance = Appearance(self.app, self.win)
        self.forwarded = []
        self.page = LibraryPage(
            self.appearance,
            self.profile,
            self.folder,
            lambda route, path: self.forwarded.append((route, path)),
        )
        self.navigator = Navigator(self.win)
        self.navigator.register("files", self.page, self.page.initial_focus)
        other = QWidget()
        child = QWidget(other)
        self.navigator.register("other", other, child)
        self.addCleanup(self.dispose)

    def show(self):
        self.navigator.open("files")
        self.win.show()
        self.win.activateWindow()
        self.assertTrue(
            self.wait_for(lambda: self.win.windowHandle().isExposed(), 8000)
        )
        self.until_idle()

    def until_idle(self):
        self.assertTrue(
            self.wait_for(lambda: not self.page.jobs.active, 30000),
            f"Tarefas ainda ativas: {tuple(self.page.jobs.active)}",
        )

    @staticmethod
    def wait_for(condition, timeout):
        if not condition():
            loop = QEventLoop()
            timer = QTimer(loop, interval=8)
            timer.timeout.connect(lambda: loop.quit() if condition() else None)
            deadline = QTimer(loop, interval=timeout, singleShot=True)
            deadline.timeout.connect(loop.quit)
            deadline.start()
            timer.start()
            loop.exec()
            timer.stop()
            deadline.stop()
            timer.timeout.disconnect()
        return condition()

    def dispose(self):
        self.page.wait_closed()
        self.appearance.close()
        self.win.close()
        self.win.deleteLater()
        self.app.sendPostedEvents(None, QEvent.Type.DeferredDelete)

    def test_size_filter_sort_state_and_model_view(self):
        p = self.page
        main_thread = get_ident()
        threads = set()
        project = service.project

        def measure(*args):
            threads.add(get_ident())
            return project(*args)

        with patch.object(service, "project", measure):
            self.show()
            for n in (100, 1000, 10000):
                with self.subTest(total=n):
                    entries = tuple(
                        LocalFileEntry(
                            self.folder / f"Aula {i}.txt",
                            LocalFileCategory.DOCUMENT,
                            i,
                            1700000000 + i,
                        )
                        for i in range(n)
                    )
                    with patch.object(service, "scan", return_value=entries):
                        p.refresh()
                        self.until_idle()
                    self.assertEqual(p.model.rowCount(), n)
                    self.assertIsNone(p.view.indexWidget(p.model.index(0, 0)))
                    self.assertEqual(p.model.index(0, 0).data(), f"Aula {n - 1}.txt")
                    self.assertEqual(p.selected.name, "Aula 99.txt")
            p.order.setCurrentText("Nome")
            p.search.setText("AULA 3")
            self.until_idle()
            self.assertEqual(p.model.index(0, 0).data(), "Aula 3.txt")
            p.view.setCurrentIndex(p.model.index(40, 0))
            self.until_idle()
            scroll = p.view.verticalScrollBar()
            scroll.setValue(35)
            position = scroll.value()
            selected = p.selected
            before = (
                p.directory,
                p.search.text(),
                p.kind.currentText(),
                p.order.currentText(),
            )
            p.set_directory(self.root / "Pasta inacessível")
            self.until_idle()
            self.assertIn("disponível", p.status.text())
            self.assertEqual(
                (
                    p.directory,
                    p.search.text(),
                    p.kind.currentText(),
                    p.order.currentText(),
                ),
                before,
            )
            self.assertEqual((p.selected, scroll.value()), (selected, position))
            p.view.setFocus()
            self.navigator.open("other")
            self.navigator.back()
            self.assertEqual(p.selected, selected)
            self.assertTrue(p.view.hasFocus())
            self.assertEqual(scroll.value(), position)
            self.assertEqual(p.search.text(), "AULA 3")
            p.kind.setCurrentText("Imagens")
            self.until_idle()
            self.assertEqual(p.model.rowCount(), 0)
            self.assertIsNone(p.selected)
        self.assertTrue(threads)
        self.assertNotIn(main_thread, threads)

    @unittest.skipUnless(
        find_spec("pypdfium2") and find_spec("PIL") and find_spec("pypdf"),
        "Requer os serviços reais de prévia",
    )
    def test_real_preview_routing_favorites_failed_action_and_missing_folder(self):
        p = self.page
        source = self.folder / (
            "Material com espaços & acentuação " + "ç" * 70 + ".png"
        )
        image = QImage(40, 25, QImage.Format.Format_RGB32)
        image.fill(Qt.GlobalColor.darkCyan)
        self.assertTrue(image.save(str(source)))
        self.show()
        self.assertFalse(p.preview.source.isNull())
        self.assertEqual(p.preview.source.size(), image.size())
        self.assertTrue(p.tool_buttons["images_pdf"].isVisible())
        self.assertFalse(p.tool_buttons["pdf_word"].isVisible())
        p.favorite_button.click()
        self.until_idle()
        self.assertIn(str(self.folder), service.read_favorites(self.profile))
        p.tool_buttons["images_pdf"].click()
        self.until_idle()
        self.assertEqual(self.forwarded, [("images_pdf", source)])
        source.unlink()
        p.run_action("poster")
        self.until_idle()
        self.assertEqual(len(self.forwarded), 1)
        self.assertIn("disponível", p.status.text())
        p.refresh()
        self.until_idle()
        self.assertIsNone(p.selected)
        self.assertTrue(p.preview.source.isNull())
        p.set_directory(self.root / "Pasta removida")
        self.until_idle()
        self.assertIn("disponível", p.status.text())
        p.favorites.activated.emit(1)
        self.until_idle()
        self.assertEqual(p.directory, self.folder)
        p.favorite_button.click()
        self.until_idle()
        self.assertEqual(service.read_favorites(self.profile), ())

    @unittest.skipUnless(
        find_spec("pypdfium2") and find_spec("PIL") and find_spec("pypdf"),
        "Requer os serviços reais de prévia",
    )
    def test_corrupt_preview_unavailable_but_retains_file_actions(self):
        source = self.folder / "Material.pdf"
        source.write_bytes(b"PDF de teste invalido")
        self.show()
        self.assertTrue(self.page.preview.source.isNull())
        self.assertNotIn("Carregando", self.page.preview.text())
        self.assertTrue(self.page.open_file.isEnabled())
        self.assertEqual(self.page.selected.path, source)
        self.assertEqual(source.read_bytes(), b"PDF de teste invalido")

    def test_obsolete_preview_after_folder_and_selection_changes(self):
        from types import SimpleNamespace

        p = self.page
        first = self.folder / "Antigo.txt"
        first.touch()
        second = self.root / "Outra pasta"
        second.mkdir()
        for i in range(6):
            (second / f"Novo {i}.txt").touch()
        started, release = Event(), Event()
        reads = []

        def preview(entry, directory, cancel):
            reads.append(entry.name)
            if directory == self.folder:
                p.preview_text.emit(cancel, SimpleNamespace(text="Texto inicial"))
                started.set()
                release.wait(8)
                p.preview_text.emit(cancel, SimpleNamespace(text="Texto antigo"))
            return SimpleNamespace(rgba=b"", text=entry.name, message="")

        with patch.object(p.previews, "read", preview):
            self.navigator.open("files")
            self.win.show()
            try:
                self.assertTrue(self.wait_for(started.is_set, 3000))
                self.assertTrue(
                    self.wait_for(lambda: "Texto inicial" in p.preview.text(), 3000)
                )
                p.set_directory(second)
                self.assertTrue(self.wait_for(lambda: p.model.rowCount() == 6, 3000))
                for i in range(6):
                    p.view.setCurrentIndex(p.model.index(i, 0))
                selected = p.selected
                self.assertNotEqual(p.preview.text(), first.name)
            finally:
                release.set()
            self.until_idle()
        self.assertEqual(p.preview.text(), selected.name)
        self.assertEqual(reads, [first.name, selected.name])
        self.assertFalse(any(widget.hasFocus() for widget in p.tool_buttons.values()))

    def test_ordenacao_preserva_previa_e_atualizacao_revalida(self):
        (self.folder / "Mapa.txt").touch()
        with patch.object(
            self.page.previews, "read", wraps=self.page.previews.read
        ) as read:
            self.show()
            self.assertEqual(read.call_count, 1)
            self.page.order.setCurrentText("Nome")
            self.until_idle()
            self.assertEqual(read.call_count, 1)
            self.page.refresh()
            self.until_idle()
            self.assertEqual(read.call_count, 2)

    @unittest.skipUnless(
        find_spec("PIL") and find_spec("pypdf") and find_spec("pypdfium2"),
        "Requer as prévias reais de PDF e imagem",
    )
    def test_new_image_and_shutdown_while_another_worker_owns_pdfium(self):
        from contextlib import contextmanager
        import file_preview
        from pdfium_access import PDFIUM_LOCK
        from tests.pdf_word_fixtures import make_pdf

        p = self.page
        (self.folder / "Inicial.txt").touch()
        self.show()
        pdf = self.folder / "Pendente.pdf"
        make_pdf(pdf, count=1)
        source = self.folder / "Imagem.png"
        image = QImage(40, 25, QImage.Format.Format_RGB32)
        image.fill(Qt.GlobalColor.darkCyan)
        self.assertTrue(image.save(str(source)))
        p.refresh()
        self.until_idle()
        waiting = Event()
        access = file_preview.preview_pdfium_access

        @contextmanager
        def observed(checkpoint):
            waiting.set()
            with access(checkpoint):
                yield

        def select(path):
            p.view.setCurrentIndex(p.model.index(p.model.rows_by_path[path], 0))

        with PDFIUM_LOCK, patch.object(file_preview, "preview_pdfium_access", observed):
            select(pdf)
            self.assertTrue(self.wait_for(waiting.is_set, 10000))
            select(source)
            self.until_idle()
            self.assertEqual(p.selected.path, source)
            self.assertEqual(p.preview.source.size(), image.size())
            waiting.clear()
            select(pdf)
            self.assertTrue(self.wait_for(waiting.is_set, 10000))
            p.begin_close()
            self.assertTrue(self.wait_for(lambda: p.stopped, 10000))
            p.wait_closed()

    def test_close_cancels_preview_and_reaps_worker(self):
        p = self.page
        (self.folder / "Cancelar.txt").touch()
        started, exited = Event(), Event()

        def preview(entry, directory, cancel):
            started.set()
            cancel.wait(5)
            exited.set()

        with patch.object(p.previews, "read", preview):
            self.navigator.open("files")
            self.win.show()
            self.assertTrue(self.wait_for(started.is_set, 3000))
            p.begin_close()
            self.assertTrue(self.wait_for(lambda: p.stopped, 3000))
            p.wait_closed()
        self.assertTrue(exited.is_set())
        self.assertFalse(p.jobs.timer.isActive())
