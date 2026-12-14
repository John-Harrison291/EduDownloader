"""Fluxos integrados das ferramentas educacionais com perfil descartável."""

from unittest import TestCase, skipUnless
from tests import test_qt_tools as support

if support.HAS_TOOLS:
    from PySide6.QtCore import Qt, QItemSelectionModel
    from PySide6.QtTest import QTest
    from pypdf import PdfReader, PdfWriter
    from tests.pdf_word_fixtures import make_pdf
    from ui_qt.functional.tools_config import TOOLS
    from ui_qt.functional.library_services import compatible_tools
    from pdf_previews import PreviewWorker, PreviewSpec
    from threading import Event


@skipUnless(support.HAS_TOOLS, "Requer a composição Qt.")
class EducationalTools(TestCase):
    setUpClass = classmethod(support.QtToolsTests.setUpClass.__func__)
    setUp = support.QtToolsTests.setUp
    dispose = support.QtToolsTests.dispose
    wait = support.QtToolsTests.wait
    visit = support.QtToolsTests.visit
    execute = support.QtToolsTests.execute
    release_temporary = staticmethod(support.QtToolsTests.release_temporary)

    def test_organize_multi_and_state(self):
        first = self.root / "A.pdf"
        other = self.root / "B.pdf"
        make_pdf(first, count=4, landscape=(2,))
        make_pdf(other, text_lines=[(30, 400, 15, "Outro PDF")])
        page = self.visit("organize")
        view = page.organizer
        page.set_sources([first, other])
        self.wait(lambda: not view.loading)
        self.assertEqual(view.items.rowCount(), 5, page.preview_info.text())
        self.wait(lambda: len(view.items.cache) >= 2)
        self.assertTrue(all(view.items.cache.values()))
        view.setCurrentIndex(view.items.index(1))
        view.selectionModel().select(
            view.items.index(2), QItemSelectionModel.SelectionFlag.Select
        )
        view.apply_action("rotate")
        view.apply_action("duplicate")
        self.assertEqual(len(set(s.uid for s in view.items.sheets)), 7)
        view.apply_action("delete")
        view.apply_action("undo")
        self.assertEqual(view.items.rowCount(), 7)
        view.apply_action("redo")
        view.setCurrentIndex(view.items.index(4))
        view.scrollToTop()
        box = view.visualRect(view.items.index(0))
        self.assertGreaterEqual(
            box.height(), view.iconSize().height() + view.fontMetrics().height()
        )
        self.assertIn("PDF 1", view.items.index(0).data())
        point = box.center()
        point.setX(box.left() + 3)
        self.assertEqual(view.insertion_at(point)[0], 0)
        from unittest.mock import Mock
        from PySide6.QtCore import QPointF

        event = Mock()
        event.source.return_value = view
        event.position.return_value = QPointF(point)
        view.dragMoveEvent(event)
        self.assertEqual(view.insertion[0], 0)
        view.dropEvent(event)
        event.setDropAction.assert_called_once_with(Qt.DropAction.MoveAction)
        event.accept.assert_called_once()
        self.assertIsNone(view.insertion)
        self.visit("tools")
        self.visit("organize")
        self.assertEqual(view.items.rowCount(), 5)
        (output,) = self.execute(page)
        with PdfReader(output) as reader:
            self.assertEqual([p.rotation for p in reader.pages], [0, 0, 90, 90, 0])
            self.assertEqual(
                [p.extract_text().splitlines()[0] for p in reader.pages],
                ["Outro PDF"] + [f"Ciências página {n}" for n in range(1, 5)],
            )
        page.remove.click()
        self.assertFalse(view.items.sheets)
        self.assertFalse(view.undo_stack)

    def test_discontinuous_selection_and_reorder(self):
        path = self.root / "C.pdf"
        make_pdf(path, count=5)
        page = self.visit("organize")
        page.set_sources([path])
        view = page.organizer
        self.wait(lambda: not view.loading)
        view.setCurrentIndex(view.items.index(1))
        view.selectionModel().select(
            view.items.index(3), QItemSelectionModel.SelectionFlag.Select
        )
        view.apply_action("right")
        self.assertEqual([s.index for s in view.items.sheets], [0, 2, 1, 4, 3])
        view.apply_action("left")
        self.assertEqual([s.index for s in view.items.sheets], list(range(5)))

    def test_undo_import_restores_sources(self):
        first = self.root / "A.pdf"
        second = self.root / "B.pdf"
        make_pdf(first)
        make_pdf(second)
        page = self.visit("organize")
        for path in (first, second):
            page.set_sources([path])
            self.wait(lambda: not page.organizer.loading)
        page.organizer.apply_action("undo")
        self.assertEqual(page.paths, [first])
        second.unlink()
        self.execute(page)
        page.organizer.apply_action("undo")
        self.assertFalse(page.paths)
        self.assertTrue(page.set_sources([first]))
        self.wait(lambda: not page.organizer.loading)
        self.assertEqual(page.paths, [first])

    def test_organize_pages_lazy_and_identity(self):
        source = self.root / "Grade.pdf"
        writer = PdfWriter()
        for _ in range(1001):
            writer.add_blank_page(140, 180)
        writer.write(source)
        page = self.visit("organize")
        page.set_sources([source])
        view = page.organizer
        self.wait(lambda: bool(view.items.cache))
        self.assertEqual(len(view.items.sheets), 1001)
        self.assertLess(self.workspace.services.previews.renderer.renders, 50)
        view.scrollToBottom()
        self.wait(lambda: any(i >= 990 for _, i in view.items.cache))
        self.assertLessEqual(len(view.items.cache), 64)
        self.appearance.text_scale(150)
        from PySide6.QtGui import QFontMetrics

        metrics = QFontMetrics(self.appearance.font(), view)
        self.assertGreaterEqual(
            view.gridSize().width(),
            metrics.horizontalAdvance("5000 · PDF 64 · 5000") + 18,
        )
        view.selectAll()
        view.apply_action("rotate")
        self.assertEqual(len(view.selectedIndexes()), 1001)
        self.assertTrue(all(sheet.rotation == 90 for sheet in view.items.sheets))
        make_pdf(source, count=1)
        page.run_button.click()
        self.wait(lambda: not page.busy)
        self.assertIsNone(page.result)
        self.assertIn("mudou", page.status.text())

    def test_poster_pdf_custom_size_and_large_confirmation(self):
        path = self.root / "origem.pdf"
        make_pdf(path, count=2, landscape=(1,))
        page = self.visit("poster")
        page.accept_source(path)
        self.wait(lambda: page.total == 4)
        controls = page.poster
        self.assertEqual(controls.pdf.maximum(), 2)
        controls.pdf.setValue(2)
        controls.grid.setCurrentText("Personalizada")
        controls.columns.setValue(5)
        controls.rows.setValue(3)
        self.wait(lambda: page.total == 15)
        self.assertIn("página 2 de 2", page.preview_info.text())
        QTest.keyClick(page.mosaic, Qt.Key.Key_Plus)
        self.assertEqual(controls.scale.value(), 105)
        controls.reset()
        self.assertEqual(controls.scale.value(), 100)
        controls.rows.setValue(8)
        self.wait(lambda: page.total == 40)
        page.run_button.click()
        self.wait(lambda: page.authorize.isVisible())
        self.assertIn("40 folhas", page.status.text())
        page.cancel.click()
        self.assertFalse(page.busy)
        controls.grid.setCurrentText("Em centímetros")
        controls.width.setValue(58)
        self.wait(lambda: page.total > 0)
        self.assertAlmostEqual(controls.height.value() / 58, 595 / 842, places=2)
        (output,) = self.execute(page)
        self.assertIn("página 2", PdfReader(output).pages[0].extract_text())

    def test_poster_skip_annotated_first_page(self):
        from pypdf.generic import ArrayObject, NameObject, DictionaryObject

        source = self.root / "duas.pdf"
        with PdfWriter() as writer:
            page = writer.add_blank_page(200, 300)
            page[NameObject("/Annots")] = ArrayObject([DictionaryObject()])
            writer.add_blank_page(300, 200)
            writer.write(source)
        page = self.visit("poster")
        page.set_sources([source])
        self.wait(lambda: page.poster.pdf.maximum() == 2)
        self.assertEqual(page.total, 0)
        self.assertIn("anotações", page.preview_info.text())
        page.poster.pdf.setValue(2)
        page.run_button.click()
        self.assertFalse(page.busy)
        self.wait(lambda: page.total == 4)
        self.assertEqual(page.poster.ratio, 1.5)
        self.assertIn("página 2 de 2", page.preview_info.text())

    def test_poster_skip_oversized_first_page(self):
        from print_layout import MAX_PDF_PAGE_POINTS

        source = self.root / "dimensoes.pdf"
        with PdfWriter() as writer:
            writer.add_blank_page(MAX_PDF_PAGE_POINTS + 1, 500)
            writer.add_blank_page(300, 200)
            writer.write(source)
        page = self.visit("poster")
        page.set_sources([source])
        self.wait(lambda: "limite físico" in page.preview_info.text())
        self.assertEqual(page.total, 0)
        self.assertEqual(page.poster.pdf.maximum(), 2)
        page.poster.pdf.setValue(2)
        self.wait(lambda: page.total == 4)
        self.assertIn("página 2 de 2", page.preview_info.text())

    def test_poster_without_bitmap_keeps_geometry_and_export(self):
        from unittest.mock import patch
        from PIL import Image

        source = self.root / "painel.png"
        with Image.new("RGB", (400, 200), "green") as art:
            art.save(source)
        page = self.visit("poster")
        with patch("pdf_previews.MAX_DECODE_PIXELS", 100):
            page.set_sources([source])
            self.wait(lambda: page.total == 4)
            self.assertIn("exportação está disponível", page.preview_info.text())
            self.assertEqual(page.poster.ratio, 2)
            self.assertFalse(page.mosaic.isVisible())
            (output,) = self.execute(page)
            with PdfReader(output) as reader:
                self.assertEqual(len(reader.pages), 4)

    def test_compression_and_no_saving(self):
        page = self.visit("compress")
        source = self.root / "aula.pdf"
        make_pdf(source, image=True, count=4)
        page.set_sources([source])
        (output,) = self.execute(page)
        self.assertLess(output.stat().st_size, source.stat().st_size)
        self.assertIn("Economia", page.status.text())
        self.assertTrue(page.open_folder.isVisible())
        small = self.root / "otimizado.pdf"
        writer = PdfWriter()
        writer.add_blank_page(140, 180)
        writer.write(small)
        page.set_sources([small])
        page.run_button.click()
        self.wait(lambda: not page.busy)
        self.assertIn("Nenhum arquivo", page.status.text())
        self.assertFalse(page.open_file.isVisible())
        self.assertFalse(page.open_folder.isVisible())
        self.assertIsNone(page.result)

    def test_catalog_and_library(self):
        self.assertEqual(len(TOOLS), 10)
        self.assertEqual(tuple(self.workspace.catalog.buttons), tuple(TOOLS))
        for suffix, expected in (
            (".pdf", ("organize", "compress", "poster")),
            (".pptx", ("documents_pdf",)),
            (".doc", ()),
        ):
            routes = compatible_tools(type("Entry", (), {"suffix": suffix})())
            for route in expected:
                self.assertIn(route, routes)
            if not expected:
                self.assertFalse(routes)

    def test_ten_previews_have_terminal(self):
        release = Event()

        class Reader:
            def bundle(self, spec, index, bounds, cancel):
                release.wait(3)
                return index

            def close(self):
                pass

        worker = PreviewWorker(Reader(), owners=len(TOOLS))
        try:
            for i, name in enumerate(TOOLS):
                worker.submit(name, 0, PreviewSpec("pdf", ()), i, (50, 50))
            release.set()
            self.wait(lambda: len(worker.results) == 10)
            for i, name in enumerate(TOOLS):
                self.assertEqual(worker.take(name), (0, i))
        finally:
            release.set()
            worker.close()
            worker.thread.join()
