"""Contraprovas da auditoria dos formulários em perfil descartável."""

import unittest
from unittest.mock import Mock

from tests import test_qt_tools as support

if support.HAS_TOOLS:
    from PIL import Image
    from PySide6.QtCore import QPoint, Qt
    from PySide6.QtGui import QAccessible
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication
    from tests.pdf_word_fixtures import make_pdf
    from ui_qt.functional.tools_service import word_guidance


@unittest.skipUnless(support.HAS_TOOLS, "Requer as dependências da candidata Qt.")
class QtToolFormTests(unittest.TestCase):
    setUpClass = classmethod(support.QtToolsTests.setUpClass.__func__)
    setUp = support.QtToolsTests.setUp
    dispose = support.QtToolsTests.dispose
    wait = support.QtToolsTests.wait
    visit = support.QtToolsTests.visit
    release_temporary = staticmethod(support.QtToolsTests.release_temporary)

    def test_selecao_incompleta_ordem_marcas_e_duplicatas(self):
        source = self.root / "Aula.pdf"
        make_pdf(source, count=3)
        for route in ("extract", "pdf_images"):
            page = self.visit(route)
            page.accept_source(source)
            self.wait(lambda: page.total == 3)
            if route == "pdf_images":
                self.assertTrue(
                    all(check.isChecked() for check in page.thumbs.checks[:3])
                )
                self.assertIn("3 imagens", page.selection_summary.text())
                page.all_pages.click()
            self.assertFalse(page.run_button.isEnabled())
            self.assertTrue(page.mark.isEnabled())
            page.expression.setText("2-")
            self.assertIn("inválida", page.selection_summary.text())
            accessible = QAccessible.queryAccessibleInterface(page.expression)
            self.assertIn("inválida", accessible.text(QAccessible.Text.Description))
            self.assertTrue(page.expression.property("invalid"))
            self.assertFalse(page.run_button.isEnabled())
            self.assertFalse(page.mark.isEnabled())
            self.assertFalse(page.thumbs.checks[0].isEnabled())
            page.mark.click()
            page.toggle_page(1, True)
            self.assertEqual(page.expression.text(), "2-")
            page.expression.setText("2,2,1")
            if route == "extract":
                self.assertTrue(page.run_button.isEnabled())
                self.assertIn("3 páginas na ordem", page.selection_summary.text())
                page.toggle_page(0, False)
                self.assertEqual(page.expression.text(), "2,2")
            else:
                self.assertFalse(page.run_button.isEnabled())
                self.assertIn("repita", page.selection_summary.text())
            page.expression.setText("2-3")
            self.assertFalse(page.expression.property("invalid"))
            self.assertNotIn("inválida", accessible.text(QAccessible.Text.Description))
            self.assertTrue(page.thumbs.checks[2].isChecked())
            page.toggle_page(0, True)
            self.assertEqual(page.expression.text(), "2-3,1")

    def test_metadados_em_todas_as_linhas_apos_reordenar(self):
        page = self.visit("merge")
        sources = [self.root / f"Parte {index}.pdf" for index in range(6)]
        for index, path in enumerate(sources):
            make_pdf(path, count=index + 1)
        page.set_sources(sources)
        self.wait(lambda: "6 páginas" in page.list.item(5).text())
        for index in range(6):
            self.assertIn(f"{index + 1} página", page.list.item(index).text())
        page.list.setCurrentRow(5)
        page.move(-1)
        self.assertEqual(page.list.currentRow(), 4)
        self.assertIn("6 páginas", page.list.item(4).text())
        self.assertIn("B", page.list.item(4).text())

    def test_exportacao_de_lote_e_imagem_unica_apresenta_as_acoes_corretas(self):
        page = self.visit("pdf_images")
        source = self.root / "Páginas.pdf"
        make_pdf(source, count=2)
        page.accept_source(source)
        page.run_button.click()
        self.wait(lambda: not page.busy)
        self.assertEqual(len(page.result.outputs), 2)
        self.assertEqual(
            page.result.size_bytes,
            sum(path.stat().st_size for path in page.result.outputs),
        )
        self.assertFalse(page.open_file.isVisible())
        self.assertTrue(page.open_folder.isVisible())
        self.assertIn("pasta das imagens", page.open_folder.text())
        self.assertIn(str(self.root), page.status.text())
        second = self.root / "Poucas.pdf"
        make_pdf(second, count=1)
        page.set_sources([second])
        page.run_button.click()
        self.wait(lambda: not page.busy)
        self.assertEqual(len(page.result.outputs), 1)
        self.assertTrue(page.open_file.isVisible())
        self.assertTrue(page.open_folder.isVisible())

    def test_dpi_selecionado_contagem_e_qualidade_do_poster(self):
        small, large = self.root / "Pequena.png", self.root / "Grande.png"
        for path, size in ((small, (40, 40)), (large, (1700, 2100))):
            with Image.new("RGB", size, "blue") as image:
                image.save(path)
        page = self.visit("images_pdf")
        page.set_sources([small, large])
        self.wait(lambda: small.name in page.analysis_info.text())
        self.assertIn("1 imagem pode", page.analysis_info.text())
        page.list.setCurrentRow(1)
        self.wait(lambda: large.name in page.analysis_info.text())
        self.assertIn("150 DPI", page.analysis_info.text())
        page = self.visit("poster")
        page.set_sources([small])
        self.wait(lambda: "pixelada" in page.preview_info.text())
        self.assertIn("DPI", page.preview_info.text())

    def test_teclado_dos_oito_cartoes_sem_repetir_acionamento(self):
        catalog = self.visit("tools")
        for route, button in catalog.buttons.items():
            for key in (Qt.Key.Key_Enter, Qt.Key.Key_Return, Qt.Key.Key_Space):
                spy = Mock()
                button.clicked.connect(spy)
                try:
                    button.setFocus()
                    QTest.keyClick(button, key)
                    self.assertIs(
                        self.stack.currentWidget(), self.workspace.pages[route]
                    )
                    spy.assert_called_once()
                finally:
                    button.clicked.disconnect(spy)
                    self.visit("tools")

    def test_foco_do_poster_segue_a_ordem_dos_campos_e_fica_visivel(self):
        page = self.visit("poster")
        self.stack.resize(520, 430)
        self.appearance.text_scale(150)
        self.stack.activateWindow()
        QTest.qWait(40)
        choices = (
            "poster_paper",
            "poster_orientation",
            "poster_grid",
            "poster_overlap",
        )
        fields = [
            page.choose,
            *(page.controls[key] for key in choices),
            page.crop_marks,
            page.name,
            page.folder,
        ]
        fields[0].setFocus()
        for i in range(1, len(fields)):
            QTest.keyClick(fields[i - 1], Qt.Key.Key_Tab)
            self.assertIs(QApplication.focusWidget(), fields[i])
            point = fields[i].mapTo(page.viewport(), fields[i].rect().center())
            self.assertTrue(page.viewport().rect().contains(point))
        for i in range(len(fields) - 1, 0, -1):
            QTest.keyClick(fields[i], Qt.Key.Key_Backtab)
            self.assertIs(QApplication.focusWidget(), fields[i - 1])
            self.assertGreaterEqual(
                fields[i - 1].mapTo(page.viewport(), QPoint()).y(), 0
            )

    def test_orientacoes_word_indicam_revisao_e_incerteza(self):
        result = Mock(
            non_editable_pages=(2,),
            ocr_pages=(1,),
            review_pages=(1,),
            ocr_unavailable_pages=(2,),
        )
        message = word_guidance(result)
        for detail in (
            "sem texto editável",
            "OCR",
            "incerto",
            "acentos, números e operações",
            "indisponível",
        ):
            self.assertIn(detail, message)
