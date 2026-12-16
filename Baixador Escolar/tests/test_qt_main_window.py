"""Contratos da janela principal experimental, no backend Qt selecionado."""

from importlib.util import find_spec
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from ui_qt import main

HAS_QT = find_spec("PySide6") is not None
if HAS_QT:
    from PySide6.QtCore import (
        QCoreApplication,
        QEvent,
        QEventLoop,
        QPoint,
        QRect,
        QSettings,
        QSize,
        QTimer,
        Qt,
    )
    from PySide6.QtGui import QAccessible, QIcon
    from PySide6.QtTest import QSignalSpy, QTest
    from PySide6.QtWidgets import QLineEdit, QVBoxLayout, QWidget
    from ui_qt.appearance import SCALES, create_application
    from ui_qt.brand import read_approved_logo
    from ui_qt.main_window import MainWindow
    from ui_qt.sidebar import DESTINATIONS


class EntryTests(unittest.TestCase):
    def test_frozen_entry_rejected_before_qt(self):
        with patch("sys.frozen", True, create=True):
            with self.assertRaisesRegex(SystemExit, "código-fonte"):
                main.main()


@unittest.skipUnless(HAS_QT, "Requer o ambiente separado de PySide6 Essentials")
class ShellTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_application([])
        cls.app.setQuitOnLastWindowClosed(False)

    def setUp(self):
        self.profile = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.w = MainWindow(profile=self.profile)
        self.ready = QSignalSpy(self.w.ready)
        self.w.resize(1280, 720)
        self.w.show()
        self.w.activateWindow()
        self.addCleanup(self.dispose_window)
        self.until(lambda: self.w.windowHandle().isExposed())

    def until(self, predicate):
        if not predicate():
            loop = QEventLoop()
            poll = QTimer(loop, interval=12)
            poll.timeout.connect(lambda: loop.quit() if predicate() else None)
            limit = QTimer(loop, interval=6000, singleShot=True)
            limit.timeout.connect(loop.quit)
            poll.start()
            limit.start()
            loop.exec()
            poll.stop()
            limit.stop()
            poll.timeout.disconnect()
        self.assertTrue(predicate())

    def close_window(self):
        self.w.close()
        self.until(lambda: not self.w.isVisible())

    def dispose_window(self):
        self.close_window()
        self.w.deleteLater()
        QCoreApplication.sendPostedEvents(self.w, QEvent.Type.DeferredDelete)

    def assert_page_title(self, title):
        w = self.w
        if w._mode == "rail" and w.side.logo.isNull():
            title = f"EduDownloader · {title}"
        self.assertEqual(w.header.text(), title)

    def test_routes_and_keyboard_keep_instances_and_history(self):
        w = self.w
        self.assertIs(create_application([]), self.app)
        self.assertEqual(w.windowTitle(), "EduDownloader")
        self.assertFalse(w.windowFlags() & Qt.WindowType.FramelessWindowHint)
        self.assertEqual(self.ready.count(), 1)
        self.assertIsNone(w.theme_button.menu())
        for start in ("Sistema", "Claro", "Escuro"):
            w.settings.theme.setCurrentText(start)
            target = w._opposite_theme()
            self.assertEqual(
                w.theme_button.accessibleName(), f"Ativar tema {target.lower()}"
            )
            w.theme_button.click()
            self.assertEqual(w.settings.theme.currentText(), target)
        registered = dict(w.navigator.pages)
        for i in range(1000):
            key = tuple(DESTINATIONS)[(i + 1) % 5]
            self.assertTrue(w.navigate(key))
            self.assertIs(w.stack.currentWidget(), registered[key][0])
            self.assertTrue(w.buttons[key].isChecked())
            self.assert_page_title(DESTINATIONS[key])
        self.assertEqual(registered, w.navigator.pages)
        self.assertEqual(len(w.navigator._history), 64)
        for _ in range(5):
            for key in DESTINATIONS:
                self.assertEqual(w.navigator.current, key)
                QTest.keyClick(w, Qt.Key.Key_Tab, Qt.KeyboardModifier.ControlModifier)
        QTest.keyClick(w, Qt.Key.Key_Left, Qt.KeyboardModifier.AltModifier)
        self.assertEqual(w.navigator.current, "settings")

    def test_child_registration_keeps_parent_and_returns_to_origin(self):
        w = self.w
        extra = QWidget()
        edit = QLineEdit()
        QVBoxLayout(extra).addWidget(edit)
        w.register_page("tools.fixture", "Ferramenta de ensaio", "tools", extra, edit)
        folder = self.profile / "Biblioteca"
        folder.mkdir()
        for index in range(65):
            (folder / f"00-Aula-{index:02}.txt").touch()
        w.navigate("files")
        w.library.set_directory(folder)
        w.library.search.setText("00")
        self.until(lambda: w.library.model.rowCount() == 65)
        w.library.view.setCurrentIndex(w.library.model.index(27, 0))
        scroll = w.library.view.verticalScrollBar()
        scroll.setValue(40)
        position = scroll.value()
        w.library.view.setFocus()
        w.navigate("tools.fixture")
        self.assertTrue(w.buttons["tools"].isChecked())
        self.assert_page_title("Ferramenta de ensaio")
        w.theme_button.click()
        QTest.keyClick(w, Qt.Key.Key_Left, Qt.KeyboardModifier.AltModifier)
        self.assertIs(self.app.focusWidget(), w.library.view)
        self.assertEqual(w.library.search.text(), "00")
        self.assertEqual(w.library.view.currentIndex().row(), 27)
        self.assertEqual(scroll.value(), position)

    def test_compact_menu_returns_keyboard_focus_and_remains_accessible(self):
        w = self.w
        w.resize(900, 600)
        self.until(lambda: w._mode == "rail")
        self.assertEqual(w.side.width(), 82)
        self.assertTrue(w.side.mark.isVisible())
        self.assertIn("EduDownloader", w.header.text())
        self.assertEqual(w.stack.currentWidget().focusPolicy(), Qt.FocusPolicy.NoFocus)
        for key, title in DESTINATIONS.items():
            btn = w.buttons[key]
            interface = QAccessible.queryAccessibleInterface(btn)
            self.assertEqual(interface.text(QAccessible.Text.Name), title)
            self.assertEqual(btn.toolTip(), title)
            self.assertTrue(btn.isVisibleTo(w))
        w.side.toggle.setFocus()
        QTest.keyClick(w.side.toggle, Qt.Key.Key_Space)
        self.assertEqual(w._mode, "expanded")
        self.assertGreaterEqual(w.side.width(), 224)
        w.buttons["files"].setFocus()
        QTest.keyClick(w, Qt.Key.Key_Escape)
        self.assertIs(self.app.focusWidget(), w.side.toggle)
        self.assertEqual(w._mode, "rail")
        w.resize(420, 320)
        self.until(lambda: w.compact_nav.hasFocus())
        self.assertEqual(w.compact_nav.count(), 5)
        for i, key in enumerate(DESTINATIONS):
            w.compact_nav.activated.emit(i)
            self.assertEqual(w.navigator.current, key)

    def test_rail_icons_at_different_dpr_and_feedback_at_height_limit(self):
        w = self.w
        for theme in ("Claro", "Escuro"):
            w.settings.theme.setCurrentText(theme)
            ink = w.appearance.colors["sobre_primaria"].lower()
            for control in w.buttons.values():
                for ratio in (1.0, 1.5, 2.0):
                    icon = control.icon().pixmap(
                        QSize(20, 20), ratio, QIcon.Mode.Normal, QIcon.State.On
                    )
                    pixels = icon.toImage()
                    self.assertEqual(pixels.width(), round(20 * ratio))
                    self.assertEqual(pixels.pixelColor(0, 0).alpha(), 0)
                    self.assertTrue(
                        any(
                            pixels.pixelColor(x, y).name() == ink
                            and pixels.pixelColor(x, y).alpha() > 220
                            for y in range(pixels.height())
                            for x in range(pixels.width())
                        )
                    )
        w.resize(950, w.side.rail_height + 2)
        self.until(lambda: w._mode == "rail")
        w.statusBar().showMessage("Amostra concluída.")
        self.until(lambda: w._mode == "picker")
        w.statusBar().clearMessage()
        self.until(lambda: w._mode == "rail")

    def test_product_name_fits_beside_logo_at_all_text_scales(self):
        w = self.w
        logo = Path(__file__).resolve().parents[1] / "branding/edudownloader-symbol.ico"
        w.side.set_logo(QIcon(str(logo)))
        self.assertFalse(w.side.logo.isNull())
        w.resize(1920, 1080)
        for percent in SCALES:
            with self.subTest(scale=percent):
                w.settings.text_scale.setCurrentText(f"{percent}%")
                self.until(lambda: w.side.mark.isVisible() and w.side.brand.isVisible())
                self.until(
                    lambda: w.side.brand.width() >= w.side.brand.sizeHint().width()
                )

    def test_scale_resize_maximize_restore_and_visible_focus(self):
        w = self.w
        for percent in SCALES:
            w.settings.text_scale.setCurrentText(f"{percent}%")
            for width, height in (
                (420, 320),
                (1280, 720),
                (1366, 768),
                (1920, 1080),
                (2560, 1440),
            ):
                w.resize(width, height)
                for key in DESTINATIONS:
                    w.navigate(key)
                    page = w.stack.currentWidget()

                    def focus_in_view():
                        focus = self.app.focusWidget()
                        return (
                            focus is not None
                            and page.isAncestorOf(focus)
                            and page.viewport()
                            .rect()
                            .contains(
                                QRect(
                                    focus.mapTo(page.viewport(), QPoint()), focus.size()
                                )
                            )
                        )

                    with self.subTest(percent=percent, size=(width, height), key=key):
                        self.until(focus_in_view)
                        self.assertEqual(page.horizontalScrollBar().maximum(), 0)
        w.resize(1280, 720)
        for percent, mode in ((100, "wide"), (150, "rail"), (100, "wide")):
            w.settings.text_scale.setCurrentText(f"{percent}%")
            self.until(lambda: w._mode == mode)
        for width in range(1279, 440, -9):
            w.resize(width, 680)
            QTest.qWait(1)
        w.resize(900, 600)
        w.showMaximized()
        self.until(w.isMaximized)
        w.showNormal()
        self.until(lambda: not w.isMaximized() and w.size().toTuple() == (900, 600))
        w.showMinimized()
        self.until(w.isMinimized)
        w.showNormal()
        self.until(lambda: not w.isMinimized())

    def test_synthetic_work_while_hidden_and_close_reaps_child(self):
        from ui_qt.shell import FoundationWindow

        self.assertFalse(any(key.startswith("lab.") for key in self.w.routes))
        self.assertFalse(hasattr(self.w, "tasks"))
        self.dispose_window()
        w = self.w = FoundationWindow()
        w.show()
        w.downloads.entry.setText("Geografia")
        w.downloads.start_button.click()
        w.downloads.start_button.click()
        cancelled = max(w._active)
        self.assertTrue(w.tasks.cancel(cancelled))
        w.navigate("files")
        self.until(lambda: not w._active)
        w.navigate("downloads")
        self.assertEqual(
            [w.downloads.queue.item(row, 2).text() for row in (0, 1)],
            ["Concluído", "Cancelado"],
        )
        children = []
        popen = subprocess.Popen

        def observe(*args, **kwargs):
            child = popen(*args, **kwargs)
            children.append(child)
            return child

        with patch("ui_qt.tasks.subprocess.Popen", observe):
            w.downloads.start_button.click()
            w.navigate("files")
            self.until(lambda: bool(children) and children[0].poll() is None)
            self.close_window()
        self.assertIsNotNone(children[0].poll())
        self.assertTrue(w.tasks.stopped)
        self.assertFalse(w.artwork.reader.isRunning())
        self.assertFalse(w.navigate("tools"))

    def test_invalid_logo_falls_back_and_only_lab_preferences_persist(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "marca.png"
            path.write_bytes(b"fixture")
            with self.assertRaisesRegex(ValueError, "difere"):
                read_approved_logo(path)
            store = QSettings(
                str(Path(folder) / "janela.ini"), QSettings.Format.IniFormat
            )
            w = self.w
            w.internal.store = w._store = store
            w.settings.theme.setCurrentText("Escuro")
            w.settings.text_scale.setCurrentText("125%")
            self.dispose_window()
            self.w = MainWindow(
                settings_store=store, brand_path=path, profile=self.profile
            )
            self.w.show()
            self.until(lambda: self.w.windowHandle().isExposed())
            self.until(lambda: self.w.brand_reader.isFinished())
            self.assertTrue(self.w.side.logo.isNull())
            self.assertEqual(self.w.side.brand.text(), "EduDownloader")
            self.assertEqual(self.w.settings.theme.currentText(), "Escuro")
            self.assertEqual(self.w.settings.text_scale.currentText(), "125%")
            self.close_window()
            self.w._store = None
