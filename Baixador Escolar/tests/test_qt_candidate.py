"""Abertura e navegação da composição funcional, em perfil descartável."""

from importlib.util import find_spec
from pathlib import Path
import tempfile
from threading import Event
import unittest

HAS_QT = find_spec("PySide6") is not None
if HAS_QT:
    from PySide6.QtCore import QEvent, QEventLoop, Qt, QTimer
    from PySide6.QtTest import QSignalSpy, QTest
    from download_queue import DownloadQueue
    from tests.test_download_queue import FakeService
    from ui_qt.appearance import create_application
    from ui_qt.functional.session import DownloadSession
    from ui_qt.main_window import MainWindow


@unittest.skipUnless(HAS_QT, "Requer o ambiente da candidata Qt.")
class CandidateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_application([])
        cls.app.setQuitOnLastWindowClosed(False)

    def boot(self, fail=False):
        self.allow = Event()

        def make_queue(_):
            if not self.allow.wait(20) or fail:
                raise OSError("detalhe interno de teste")
            return DownloadQueue(FakeService())

        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.session = DownloadSession(self.root, make_queue)
        self.window = MainWindow(session=self.session)
        self.ready = QSignalSpy(self.window.ready)
        self.addCleanup(self.dispose)
        self.window.show()

    def until(self, predicate):
        if not predicate():
            loop = QEventLoop()
            poll = QTimer(loop, interval=15)
            poll.timeout.connect(lambda: loop.quit() if predicate() else None)
            deadline = QTimer(loop, interval=12000, singleShot=True)
            deadline.timeout.connect(loop.quit)
            deadline.start()
            poll.start()
            loop.exec()
            poll.stop()
            deadline.stop()
            poll.timeout.disconnect()
        self.assertTrue(predicate())

    def dispose(self):
        self.allow.set()
        self.window.prepare_shutdown()
        self.window.wait_closed()
        self.window.close()
        self.window.deleteLater()
        self.app.sendPostedEvents(None, QEvent.Type.DeferredDelete)

    def test_real_readiness_and_routes_from_home_catalog_and_settings(self):
        self.boot()
        w = self.window
        self.assertIs(w.surfaces.currentWidget(), w.startup_page)
        self.assertEqual(self.ready.count(), 0)
        self.allow.set()
        self.until(lambda: self.ready.count() == 1)
        self.assertIs(w.surfaces.currentWidget(), w.workspace)
        w.home.entry.setText("rascunho da turma")
        for tile, route in zip(
            w.home.grid.controls,
            ("pdf_word", "merge", "images_pdf", "poster"),
            strict=True,
        ):
            tile.setFocus()
            tile.click()
            self.assertEqual(w.navigator.current, route)
            w.tools.pages[route].initial_focus.click()
            self.assertEqual(w.navigator.current, "home")
            self.assertEqual(w.home.entry.text(), "rascunho da turma")
        for route, tile in w.tools.catalog.buttons.items():
            w.navigate("tools")
            tile.click()
            self.assertIs(w.stack.currentWidget(), w.tools.pages[route])
        for route, control in w.internal.prefs.links.items():
            w.navigate("settings")
            control.click()
            self.assertEqual(w.navigator.current, route)
            w.navigator.back()
            self.assertEqual(w.navigator.current, "settings")
        self.assertEqual(self.ready.count(), 1)

    def test_escape_closes_expanded_menu_then_returns_to_origin(self):
        self.boot()
        w = self.window
        self.allow.set()
        self.until(lambda: self.ready.count() == 1)
        w.resize(900, 620)
        w.activateWindow()
        self.until(lambda: w._mode == "rail")
        w.navigate("settings")
        w.side.toggle.click()
        w.internal.prefs.links["about"].click()
        w.internal.about.return_button.setFocus()
        QTest.keyClick(w.internal.about.return_button, Qt.Key.Key_Escape)
        self.assertEqual((w._mode, w.navigator.current), ("rail", "about"))
        QTest.keyClick(w, Qt.Key.Key_Escape)
        self.assertEqual(w.navigator.current, "settings")

    def test_failed_queue_has_safe_recovery_and_keeps_tools_available(self):
        self.boot(fail=True)
        w = self.window
        self.allow.set()
        self.until(w.startup_page.proceed.isVisible)
        self.assertNotIn("detalhe interno", w.startup_page.status.text())
        self.assertEqual(self.ready.count(), 0)
        w.startup_page.proceed.click()
        self.assertEqual(self.ready.count(), 1)
        w.navigate("downloads")
        self.assertFalse(w.download_page.add.isEnabled())
        w.navigate("poster")
        self.until(lambda: w.tools.services is not None)
        self.assertTrue(w.tools.pages["poster"].choose.isEnabled())

    def test_early_close_waits_for_owned_session_without_opening_workspace(self):
        self.boot()
        w = self.window
        w.close()
        self.assertTrue(w._closing)
        self.assertFalse(w.navigator.open("settings"))
        self.allow.set()
        self.until(lambda: not w.isVisible())
        self.assertEqual(self.ready.count(), 0)
        self.assertTrue(self.session.stopped)
