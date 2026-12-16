"""Regressões do Design System, inclusive a pintura final após trocas em sequência."""

from hashlib import sha256
from importlib.util import find_spec
from pathlib import Path
from time import monotonic
import unittest
from unittest.mock import patch

from ui_qt import gallery

HAS_QT = find_spec("PySide6") is not None
if HAS_QT:
    from PySide6.QtCore import QCoreApplication, QEvent, Qt
    from PySide6.QtGui import QAccessible, QColor, QPalette, QRawFont
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QWidget
    from ui_qt.appearance import (
        APPROVED,
        DEFAULT_SCALE,
        FONT_PATH,
        SCALES,
        TOKENS,
        create_application,
        load_family,
    )
    from ui_qt.components import TextLabel
    from ui_qt.gallery_window import GalleryWindow


def luminance(color):
    channels = [v / 255 for v in color.getRgb()[:3]]
    linear = [
        v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in channels
    ]
    return sum(a * b for a, b in zip(linear, (0.2126, 0.7152, 0.0722)))


def contrast(a, b):
    low, high = sorted((luminance(a), luminance(b)))
    return (high + 0.05) / (low + 0.05)


def layout_ready(predicate):
    deadline = monotonic() + 2
    while not predicate() and monotonic() < deadline:
        QTest.qWait(10)
    return predicate()


class EntryTests(unittest.TestCase):
    def test_gallery_rejects_frozen_before_toolkit(self):
        with patch("sys.frozen", True, create=True):
            with self.assertRaisesRegex(SystemExit, "código-fonte"):
                gallery.main()


@unittest.skipUnless(HAS_QT, "Requer o ambiente Qt experimental")
class DesignTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_application([])
        cls.app.setQuitOnLastWindowClosed(False)

    def setUp(self):
        self.w = GalleryWindow()
        self.w.show()
        self.w.activateWindow()
        self.assertTrue(QTest.qWaitForWindowExposed(self.w))
        self.addCleanup(self.dispose)

    def dispose(self):
        self.w.close()
        self.w.deleteLater()
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)

    def test_font_identity_glyphs_weights_and_fallback(self):
        self.assertEqual(
            sha256(FONT_PATH.read_bytes()).hexdigest(),
            "f934d7142fb4784bf828da485b7dcbd90c0c80d514e9d49a5da0ed3a1ae2491d",
        )
        self.assertEqual(
            sha256(FONT_PATH.with_name("OFL.txt").read_bytes()).hexdigest(),
            "efbb0c9e864cef973982d9a17567e6be5c3d1759695574586f3f18c7ecca064b",
        )
        for role, weight in (("body", 500), ("section", 700), ("title", 800)):
            font = QRawFont.fromFont(self.w.appearance.font(role))
            self.assertEqual(font.familyName(), "Nunito Sans")
            self.assertEqual(font.weight(), weight)
            self.assertTrue(
                all(
                    font.supportsCharacter(ord(c)) for c in "ÁÀÂÃÉÊÍÓÔÕÚÜÇáàâãéêíóôõúüç"
                )
            )
        with self.assertLogs("ui_qt.appearance", level="WARNING"):
            self.assertEqual(load_family(Path("sem-fonte.ttf"), "Segoe UI"), "Segoe UI")

    def test_modified_font_never_reaches_qt(self):
        with (
            patch("ui_qt.appearance.QFontDatabase") as database,
            self.assertLogs("ui_qt.appearance", level="WARNING"),
        ):
            self.assertEqual(
                load_family(FONT_PATH.with_name("OFL.txt"), "Segoe UI"), "Segoe UI"
            )
            database.addApplicationFontFromData.assert_not_called()
            database.addApplicationFont.assert_not_called()

    def test_manifest_and_rendered_theme_cycle(self):
        self.assertEqual(
            (
                TOKENS.control_height,
                TOKENS.row_height,
                TOKENS.card_radius,
                TOKENS.control_radius,
            ),
            (36, 44, 14, 9),
        )
        w = self.w
        for name in ("Escuro", "Claro", "Escuro"):
            w.theme.setCurrentText(name)
            QTest.qWait(15)
            colors = {k: QColor(v) for k, v in APPROVED[name.lower()].items()}
            palette = self.app.palette()
            for group in (QPalette.ColorGroup.Active, QPalette.ColorGroup.Inactive):
                for role, key in (
                    ("Window", "fundo"),
                    ("Base", "superficie"),
                    ("Text", "texto"),
                    ("AlternateBase", "superficie_secundaria"),
                    ("Mid", "secundario"),
                    ("Highlight", "primaria"),
                    ("HighlightedText", "sobre_primaria"),
                ):
                    self.assertEqual(
                        palette.color(group, getattr(QPalette.ColorRole, role)),
                        colors[key],
                    )
            for widget, point, key in (
                (w.entry, (12, 5), "superficie"),
                (w.save, (12, 5), "primaria"),
                (w.entry.parentWidget(), (20, 6), "superficie"),
                (w.banner, (5, 5), "menu"),
            ):
                with self.subTest(theme=name, widget=type(widget).__name__):
                    frame = widget.grab()
                    dpr = frame.devicePixelRatio()
                    self.assertEqual(
                        frame.toImage().pixelColor(*(round(x * dpr) for x in point)),
                        colors[key],
                    )
            self.assertGreaterEqual(
                contrast(colors["primaria"], colors["sobre_primaria"]), 4.5
            )
            self.assertGreaterEqual(
                contrast(colors["secundario"], colors["superficie"]), 4.5
            )
            self.assertGreaterEqual(contrast(colors["secundario"], colors["fundo"]), 3)
            for key, sample, caption in w.swatches:
                self.assertEqual(sample.grab().toImage().pixelColor(8, 8), colors[key])

    def test_system_tracks_scheme_and_manual_theme_is_stable(self):
        hints = self.app.styleHints()
        self.addCleanup(hints.unsetColorScheme)
        w = self.w
        for name, scheme in (
            ("Escuro", Qt.ColorScheme.Dark),
            ("Claro", Qt.ColorScheme.Light),
        ):
            hints.setColorScheme(scheme)
            # Offscreen pode anunciar Unknown mesmo após a solicitação.
            if hints.colorScheme() != scheme:
                hints.colorSchemeChanged.emit(scheme)
            QTest.qWait(10)
            self.assertEqual(
                w.entry.palette().base().color(),
                QColor(APPROVED[name.lower()]["superficie"]),
            )
        w.theme.setCurrentText("Escuro")
        hints.colorSchemeChanged.emit(Qt.ColorScheme.Light)
        self.assertEqual(
            self.app.palette().base().color(), QColor(APPROVED["escuro"]["superficie"])
        )

    def test_all_scales_preserve_instances_focus_and_input(self):
        w = self.w
        self.assertEqual(tuple(SCALES), (90, 100, 110, 120, 125, 150))
        self.assertEqual(w.scale.currentText(), f"{DEFAULT_SCALE}%")
        widgets = set(w.findChildren(QWidget))
        w.entry.setText("Ação pedagógica")
        w.entry.setFocus()
        for scale in (*SCALES, 100):
            w.scale.setCurrentText(f"{scale}%")
            QTest.qWait(5)
            for widget in (w.entry, w.checkbox, w.tabs, w.table, w.save):
                self.assertAlmostEqual(widget.font().pointSizeF(), 10.5 * scale / 100)
            self.assertIs(self.app.focusWidget(), w.entry)
            self.assertEqual(w.entry.text(), "Ação pedagógica")
        self.assertEqual(set(w.findChildren(QWidget)), widgets)

    def test_gallery_keyboard_validation_and_feedback(self):
        w = self.w
        self.assertTrue(
            QAccessible.queryAccessibleInterface(w.entry).text(QAccessible.Text.Name)
        )
        self.assertFalse(w.disabled.isEnabled())
        w.clear.click()
        QTest.keyClick(w.entry, Qt.Key.Key_Return)
        self.assertTrue(w.validation.isVisible())
        self.assertTrue(w.entry.property("invalid"))
        self.assertIs(self.app.focusWidget(), w.entry)
        w.entry.setText("Redação")
        w.save.click()
        self.assertEqual(w.validation.kind, "sucesso")
        self.assertFalse(w.entry.property("invalid"))
        w.tabs.setCurrentIndex(1)
        w.file_area.setFocus()
        QTest.keyClick(w.file_area, Qt.Key.Key_Space)
        picker = self.app.activeModalWidget()
        self.assertEqual(picker.cancelButtonText(), "Cancelar")
        picker.reject()
        QTest.qWait(30)
        self.assertIn("Nenhuma", w.file_status.text())
        self.assertIs(self.app.focusWidget(), w.file_area)
        w.tabs.setCurrentIndex(2)
        with patch("ui_qt.gallery_window.windows_allows_motion", return_value=False):
            w.busy.click()
        self.assertEqual(w.progress.maximum(), 0)
        self.assertFalse(w.progress.isVisible())
        self.assertIn("Aguardando", w.status.text())
        w.busy.click()
        self.assertEqual(w.progress.value(), 65)
        w.result.action.click()
        self.assertTrue(w.details.isVisible())

    def test_minimum_keyboard_and_reference_geometries(self):
        w = self.w
        for size in ((420, 320), (1280, 720), (1366, 768), (1920, 1080), (3840, 2160)):
            w.resize(*size)
            for scale in (100, 150):
                w.scale.setCurrentText(f"{scale}%")
                for tab in range(3):
                    w.tabs.setCurrentIndex(tab)
                    QTest.qWait(5)
                    self.assertEqual(
                        w.scroll.horizontalScrollBar().maximum(), 0, (size, scale, tab)
                    )
                    self.assertGreaterEqual(w.tabs.width(), w.tabs.tabRect(2).right())
                w.tabs.setCurrentIndex(0)
                self.assertTrue(
                    layout_ready(
                        lambda: w.entry.height() >= w.entry.fontMetrics().height() + 2
                    )
                )
        w.resize(420, 320)
        w.tabs.setCurrentIndex(0)
        w.theme.setFocus()
        for _ in range(15):
            QTest.keyClick(self.app.focusWidget(), Qt.Key.Key_Tab)
            target = self.app.focusWidget()
            if w.scroll.widget().isAncestorOf(target):
                viewport = w.scroll.viewport()
                center = target.mapTo(viewport, target.rect().center())
                self.assertTrue(
                    viewport.rect().contains(center), target.accessibleName()
                )

    def test_removed_label_disconnects_from_scale(self):
        title = TextLabel("Temporário", self.w.appearance)
        title.deleteLater()
        QCoreApplication.sendPostedEvents(title, QEvent.Type.DeferredDelete)
        with patch("sys.excepthook") as hook:
            self.w.scale.setCurrentText("125%")
            hook.assert_not_called()

    def test_choices_scale_and_accept_mouse_across_the_row(self):
        from PySide6.QtCore import QPoint
        from PySide6.QtWidgets import QStyle, QStyleOptionButton

        w = self.w
        previous = 0
        for scale in SCALES:
            w.scale.setCurrentText(f"{scale}%")
            check = w.checkbox
            radio = w.radios.button(1)
            for widget, element in (
                (check, QStyle.SubElement.SE_CheckBoxIndicator),
                (radio, QStyle.SubElement.SE_RadioButtonIndicator),
            ):
                self.assertTrue(
                    layout_ready(
                        lambda: (
                            abs(widget.font().pointSizeF() - 10.5 * scale / 100) < 0.001
                            and widget.height()
                            >= max(36, widget.fontMetrics().height() + 16)
                        )
                    )
                )
                option = QStyleOptionButton()
                widget.initStyleOption(option)
                side = widget.style().subElementRect(element, option, widget).width()
                self.assertGreaterEqual(side, previous)
                self.assertTrue(
                    widget.hitButton(QPoint(widget.width() - 2, widget.height() // 2))
                )
            previous = side
        self.assertGreater(previous, 20)
        point = QPoint(check.width() - 2, check.height() // 2)
        checked = check.isChecked()
        QTest.mouseClick(check, Qt.MouseButton.LeftButton, pos=point)
        self.assertNotEqual(check.isChecked(), checked)
        QTest.keyClick(check, Qt.Key.Key_Space)
        self.assertEqual(check.isChecked(), checked)
        QTest.mouseClick(
            radio,
            Qt.MouseButton.LeftButton,
            pos=QPoint(radio.width() - 2, radio.height() // 2),
        )
        self.assertTrue(radio.isChecked())
        self.assertFalse(w.radios.button(0).isChecked())

    def test_progress_endpoints_direction_and_native_busy(self):
        w = self.w
        w.tabs.setCurrentIndex(2)
        bar = w.progress
        for theme in ("Claro", "Escuro"):
            w.theme.setCurrentText(theme)
            bar.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
            bar.setInvertedAppearance(False)
            for value in (0, 50, 100):
                bar.setValue(value)
                bitmap = bar.grab().toImage()
                ink = bar.palette().highlight().color()
                middle = bitmap.height() // 2
                self.assertEqual(
                    bitmap.pixelColor(bitmap.width() // 4, middle) == ink, value >= 50
                )
                self.assertEqual(
                    bitmap.pixelColor(3 * bitmap.width() // 4, middle) == ink,
                    value == 100,
                )
            bar.setValue(50)
            bar.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
            bitmap = bar.grab().toImage()
            self.assertEqual(bitmap.pixelColor(3 * bitmap.width() // 4, middle), ink)
            bar.setInvertedAppearance(True)
            self.assertEqual(
                bar.grab().toImage().pixelColor(bitmap.width() // 4, middle), ink
            )
        bar.set_busy(True)
        self.assertTrue(bar.isVisible())
        self.assertEqual(bar.minimum(), bar.maximum())
        bar.set_busy(True, motion=False)
        self.assertFalse(bar.isVisible())

    def test_local_icons_have_transparent_pixels_and_theme_ink(self):
        from PySide6.QtCore import QSize
        from PySide6.QtGui import QIcon
        from ui_qt.components import action_card
        from PySide6.QtWidgets import QStyle

        w = self.w
        document = action_card("Amostra", QStyle.StandardPixmap.SP_FileIcon)
        for theme in ("Claro", "Escuro"):
            w.theme.setCurrentText(theme)
            for widget in (document, w.file_area, w.info):
                for dpr in (1.0, 1.5, 2.0):
                    for state, ink in (
                        (QIcon.State.Off, self.app.palette().highlight()),
                        (QIcon.State.On, self.app.palette().highlightedText()),
                    ):

                        def render():
                            return (
                                widget.icon()
                                .pixmap(QSize(20, 20), dpr, QIcon.Mode.Normal, state)
                                .toImage()
                            )

                        im = render()
                        self.assertEqual(im.width(), round(20 * dpr))
                        self.assertEqual(im.pixelColor(0, 0).alpha(), 0)
                        self.assertTrue(
                            any(
                                im.pixelColor(x, y) == ink.color()
                                for y in range(im.height())
                                for x in range(im.width())
                            )
                        )
                        self.assertEqual(im, render())

    def test_selected_row_uses_surface_and_leading_accent(self):
        w = self.w
        for theme in ("Claro", "Escuro"):
            w.theme.setCurrentText(theme)
            w.tabs.setCurrentIndex(2)
            w.table.selectRow(0)
            w.tabs.setFocus()
            QTest.qWait(10)
            table = w.table
            img = table.viewport().grab().toImage()
            rect = table.visualRect(table.model().index(0, 0))
            dpr = img.devicePixelRatio()

            def pixel(x, y):
                return img.pixelColor(round(x * dpr), round(y * dpr))

            y = rect.center().y()
            self.assertEqual(
                pixel(rect.x() + 1, y), table.palette().highlight().color()
            )
            self.assertEqual(
                pixel(rect.right() - 8, y), table.palette().alternateBase().color()
            )
            self.assertGreaterEqual(table.horizontalHeader().height(), 31)
            self.assertTrue(table.horizontalHeader().font().bold())
            self.assertGreaterEqual(table.rowHeight(0), 44)

    def test_row_focus_resize_and_document_selection(self):
        from ui_qt.gallery_window import DOCUMENTS, SAMPLE_DIR

        w = self.w
        w.resize(420, 320)
        w.scale.setCurrentText("150%")
        w.tabs.setCurrentIndex(1)
        QTest.qWait(20)
        w.listing.setFocus()
        QTest.keyClick(w.listing, Qt.Key.Key_Down)
        viewport = w.scroll.viewport()
        point = w.listing.viewport().mapTo(
            viewport, w.listing.visualRect(w.listing.currentIndex()).center()
        )
        self.assertTrue(viewport.rect().contains(point))
        w.file_area.filesDropped.emit([str(SAMPLE_DIR / DOCUMENTS[0])])
        self.assertEqual(w.file_status.text(), DOCUMENTS[0])
        w.file_area.filesDropped.emit(["arquivo-fora-da-amostra.pdf"])
        self.assertTrue(w.drop_error.isVisible())
        self.assertEqual(w.file_status.text(), DOCUMENTS[0])
        w.file_area.click()
        dialog = self.app.activeModalWidget()
        dialog.setTextValue(DOCUMENTS[1])
        dialog.accept()
        QTest.qWait(30)
        self.assertEqual(w.file_status.text(), DOCUMENTS[1])
        self.assertEqual(w.listing.currentRow(), 1)
        bar = w.scroll.verticalScrollBar()
        for position, width in ((bar.maximum(), 425), (bar.maximum() // 2, 420)):
            bar.setValue(position)
            w.resize(width, 320)
            QTest.qWait(20)
            self.assertAlmostEqual(bar.value(), min(position, bar.maximum()), delta=2)
        w.showMinimized()
        self.assertTrue(w.isMinimized())
        w.showMaximized()
        self.assertTrue(w.isMaximized())
        w.showNormal()
        self.assertEqual(w.file_status.text(), DOCUMENTS[1])

    def test_rendered_feedback_and_button_states(self):
        from ui_qt.components import Notice
        from PySide6.QtCore import QPoint

        w = self.w
        for theme in ("Claro", "Escuro"):
            w.theme.setCurrentText(theme)
            w.tabs.setCurrentIndex(2)
            QTest.qWait(20)
            for notice in w.panels[2].findChildren(Notice):
                image = notice.grab().toImage()
                background = image.pixelColor(image.width() - 8, image.height() // 2)
                foreground = QColor(w.appearance.colors[notice.kind])
                self.assertGreaterEqual(
                    contrast(background, foreground), 4.5, (theme, notice.text())
                )
                self.assertTrue(
                    any(
                        image.pixelColor(x, y) == foreground
                        for y in range(image.height())
                        for x in range(8, image.width() - 8)
                    )
                )
            w.tabs.setCurrentIndex(0)
            w.save.setFocus()
            QTest.mouseMove(w.clear, QPoint(8, 8))
            QTest.qWait(10)
            normal = w.save.grab().toImage()
            fill = normal.pixelColor(12, 6)
            focus = normal.pixelColor(normal.width() // 2, 3)
            self.assertGreaterEqual(contrast(fill, focus), 3)
            QTest.mouseMove(w.save)
            QTest.qWait(10)
            hover = w.save.grab().toImage().pixelColor(12, 6)
            QTest.mousePress(w.save, Qt.MouseButton.LeftButton)
            pressed = w.save.grab().toImage().pixelColor(12, 6)
            QTest.mouseRelease(w.save, Qt.MouseButton.LeftButton)
            self.assertNotEqual(pressed, hover)
            self.assertNotEqual(pressed, fill)
