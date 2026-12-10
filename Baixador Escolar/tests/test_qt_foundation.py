"""Regressões do shell fonte. Rode com o ambiente opcional Qt da demonstração."""

from importlib.util import find_spec
import tempfile
from pathlib import Path
import unittest
from types import SimpleNamespace
from unittest.mock import patch

HAS_QT = find_spec("PySide6") is not None
if HAS_QT:
    from PySide6.QtCore import QEventLoop, QSettings, QTimer, Qt
    from PySide6.QtGui import QAccessible
    from PySide6.QtTest import QSignalSpy, QTest
    from PySide6.QtWidgets import QLineEdit
    from ui_qt.catalog import FileModel
    from ui_qt.file_rows import file_rows
    from ui_qt.shell import FoundationWindow, create_application


@unittest.skipUnless(HAS_QT, "Requer o ambiente separado de PySide6 Essentials")
class FoundationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_application([])
        cls.app.setQuitOnLastWindowClosed(False)

    def setUp(self):
        self.win = FoundationWindow()
        self.ready = QSignalSpy(self.win.ready)
        self.win.show()
        self.win.activateWindow()
        self.assertTrue(QTest.qWaitForWindowExposed(self.win))
        self.addCleanup(self.close_window)

    def wait_for(self, predicate, timeout=8000):
        if predicate():
            return
        loop = QEventLoop()
        timer = QTimer(interval=10)
        timer.timeout.connect(lambda: loop.quit() if predicate() else None)
        limit = QTimer(singleShot=True, interval=timeout)
        limit.timeout.connect(loop.quit)
        timer.start()
        limit.start()
        loop.exec()
        timer.stop()
        limit.stop()
        self.assertTrue(predicate())

    def close_window(self):
        self.win.close()
        self.wait_for(lambda: not self.win.isVisible())

    def test_single_application_immediate_readiness_and_registration(self):
        self.assertIs(create_application([]), self.app)
        self.assertEqual(self.ready.count(), 1)
        self.assertEqual(self.win.stack.count(), 4)
        with self.assertRaises(ValueError):
            self.win.navigator.register(
                "downloads", self.win.downloads, self.win.downloads.entry
            )
        with self.assertRaises(KeyError):
            self.win.navigate("inexistente")
        self.win.hide()
        self.win.show()
        self.assertEqual(self.ready.count(), 1)

    def test_consecutive_navigation_history_and_keyboard_focus(self):
        w = self.win
        w.downloads.entry.setText("Aula")
        w.downloads.quality.setCurrentIndex(1)
        w.downloads.quality.setFocus()
        QTest.mouseClick(w.buttons["files"], Qt.MouseButton.LeftButton)
        self.assertIs(self.app.focusWidget(), w.files.search)
        self.assertTrue(w.navigator.back())
        self.assertIs(self.app.focusWidget(), w.downloads.quality)
        QTest.keyClick(w, Qt.Key.Key_Tab, Qt.KeyboardModifier.ControlModifier)
        self.assertEqual(w.navigator.current, "files")
        self.assertFalse(w.downloads.isVisible())
        for i in range(1000):
            route = ("downloads", "files", "documents", "settings")[i % 4]
            w.navigate(route)
            self.assertTrue(
                w.stack.currentWidget().isAncestorOf(self.app.focusWidget())
            )
        self.assertEqual(w.downloads.entry.text(), "Aula")
        self.assertEqual(w.downloads.quality.currentText(), "1080p")
        self.assertLessEqual(len(w.navigator._history), 64)

    def test_file_filters_remain_readable_at_minimum_window_size(self):
        w = self.win
        w.resize(w.minimumSize())
        w.navigate("files")
        controls = (w.files.search, w.files.kind, w.files.volume)
        for percent in ("125%", "150%"):
            with self.subTest(scale=percent):
                w.settings.text_scale.setCurrentText(percent)
                self.wait_for(
                    lambda: (
                        w.files.verticalScrollBar().maximum() > 0
                        and all(
                            c.height()
                            >= max(
                                c.minimumSizeHint().height(), c.fontMetrics().height()
                            )
                            for c in controls
                        )
                    )
                )
                self.assertEqual(w.files.horizontalScrollBar().maximum(), 0)
                self.assertGreater(
                    w.files.view.height(), w.files.view.fontMetrics().height()
                )

    def test_filter_volume_selection_scroll_and_theme(self):
        w = self.win
        w.navigate("files")
        for size in (100, 1000, 10000):
            w.files.volume.setCurrentText(str(size))
            self.assertEqual(w.files.model.rowCount(), size)
        w.files.kind.setCurrentText("PDF")
        w.files.search.setText("00")
        idx = w.files.model.index(18, 0)
        w.files.view.setCurrentIndex(idx)
        w.files.view.verticalScrollBar().setValue(36)
        state = (
            idx.data(),
            w.files.view.verticalScrollBar().value(),
            w.files.model.rowCount(),
        )
        w.navigate("settings")
        w.settings.theme.setCurrentText("Escuro")
        self.wait_for(lambda: self.app.palette().window().color().lightness() < 128)
        w.settings.theme.setCurrentText("Claro")
        self.wait_for(lambda: self.app.palette().window().color().lightness() > 128)
        w.navigate("files")
        self.assertEqual(
            (
                w.files.view.currentIndex().data(),
                w.files.view.verticalScrollBar().value(),
                w.files.model.rowCount(),
            ),
            state,
        )
        self.wait_for(lambda: not w.files.preview.pixmap().isNull())
        w.files.search.setText("não existe arquivo assim")
        self.assertTrue(w.files.empty.isVisible())
        w.files.search.setText("00")
        self.assertEqual(w.files.view.currentIndex().data(), state[0])

    def test_synthetic_picker_reduced_motion_and_interrupted_expansion(self):
        w = self.win
        w.navigate("documents")
        d = w.documents
        d.choose_button.click()
        d.choices.setCurrentIndex(1)
        d.picker.accept()
        self.assertEqual(d.document, "Caderno.pdf")
        self.wait_for(lambda: not d.preview.pixmap().isNull())
        for enabled in (True, False):
            w.settings.animations.setChecked(enabled)
            with patch("ui_qt.pages.windows_allows_motion", return_value=True):
                for active in (True, False, True):
                    d.advanced.setChecked(active)
                self.wait_for(
                    lambda: d._animation.state() == d._animation.State.Stopped
                )
                self.assertTrue(d.keep_order.isVisible())
                d.keep_order.setFocus()
                d.advanced.setChecked(False)
                self.wait_for(lambda: not d.options.isVisible())
                self.assertIs(self.app.focusWidget(), d.advanced)
        w.settings.animations.setChecked(True)
        with patch("ui_qt.pages.windows_allows_motion", return_value=False):
            d.advanced.setChecked(True)
            self.assertEqual(d._animation.state(), d._animation.State.Stopped)

    def test_hidden_work_terminal_failure_and_shutdown(self):
        w = self.win
        self.assertEqual(w.downloads.queue.rowCount(), 0)
        w.downloads.start_button.click()
        self.assertIn("Informe", w.statusBar().currentMessage())
        w.downloads.entry.setText("Aula")
        w.downloads.start_button.click()
        w.downloads.start_button.click()
        w.navigate("documents")
        w.documents.pick()
        w.documents.start_button.click()
        jobs = sorted(w._active)
        self.assertEqual(len(jobs), 3)
        self.assertTrue(w.tasks.cancel(jobs[1]))
        self.wait_for(lambda: not w._active)
        self.assertEqual(w.documents.progress.value(), 100)
        self.assertIn("Amostra processada", w.documents.status.text())
        w.navigate("downloads")
        self.assertEqual(
            [w.downloads.queue.item(i, 2).text() for i in range(2)],
            ["Concluído", "Cancelado"],
        )
        with patch("ui_qt.tasks._sample_operation", side_effect=OSError("fixture")):
            w.downloads.start_button.click()
            self.wait_for(lambda: not w._active)
        self.assertEqual(w.downloads.queue.item(2, 2).text(), "Falhou")
        w.downloads.start_button.click()
        w.close()
        self.wait_for(lambda: not w.isVisible())
        self.assertTrue(w.tasks.stopped)
        self.assertFalse(w._poller.isActive())
        self.assertFalse(w.navigate("settings"))

    def test_preferences_accessibility_and_compact_form(self):
        w = self.win
        label = QAccessible.queryAccessibleInterface(w.downloads.entry)
        self.assertEqual(label.text(QAccessible.Text.Name), "Nome da amostra")
        self.assertIsInstance(w.downloads.entry, QLineEdit)
        self.assertTrue(
            QAccessible.queryAccessibleInterface(w.settings.animations).text(
                QAccessible.Text.Name
            )
        )
        with tempfile.TemporaryDirectory() as folder:
            store = QSettings(
                str(Path(folder) / "demo.ini"), QSettings.Format.IniFormat
            )
            w._store = store
            w.navigate("settings")
            w.settings.text_scale.setCurrentText("150%")
            w.settings.theme.setCurrentText("Escuro")
            w.settings.animations.setChecked(False)
            w.settings.notifications.setChecked(False)
            w.resize(500, 400)
            self.assertTrue(w.compact_nav.isVisible())
            self.assertEqual(w.settings.horizontalScrollBar().maximum(), 0)
            w.close()
            self.wait_for(lambda: not w.isVisible())
            self.win = FoundationWindow(settings_store=store)
            self.win.show()
            self.assertEqual(self.win.settings.theme.currentText(), "Escuro")
            self.assertEqual(self.win.settings.text_scale.currentText(), "150%")
            self.assertFalse(self.win.settings.animations.isChecked())
            self.assertFalse(self.win.settings.notifications.isChecked())
            self.win.close()
            self.wait_for(lambda: not self.win.isVisible())

    def test_synthetic_metadata_adapter_can_feed_model_without_disk_access(self):
        rows = file_rows([SimpleNamespace(name="Amostra.pdf", suffix=".pdf")])
        model = FileModel(self.win.artwork, records=rows)
        self.assertEqual(model.rowCount(), 1)
        self.assertEqual(model.index(0, 0).data(), "Amostra.pdf")
        model.project(100, "", "PNG")
        self.assertEqual(model.rowCount(), 0)
