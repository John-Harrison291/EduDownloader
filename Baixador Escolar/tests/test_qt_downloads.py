"""Integração das fichas 01/02. Os ensaios operam sem downloads externos."""

from importlib.util import find_spec
from pathlib import Path
from threading import Event
import sys
import tempfile
import time
import unittest
from unittest.mock import Mock, patch

from constants import CONTENT_TYPE_AUDIO
from download_queue import DownloadQueue, QueueState
from downloader import (
    DownloadBusyError,
    DownloadEventKind,
    DownloadProgress,
    DownloadResult,
    DownloadService,
    DownloadServiceError,
    ToolPaths,
)
from mp3_quality import Mp3Quality
from tests.test_download_queue import FakeService

HAS_QT = find_spec("PySide6") is not None
if HAS_QT:
    from PySide6.QtCore import QCoreApplication, QEvent, QEventLoop, QTimer, Qt
    from PySide6.QtTest import QSignalSpy, QTest
    from PySide6.QtWidgets import QApplication
    from ui_qt.appearance import create_application
    from ui_qt.functional.session import AUDIO_OPTIONS, DownloadSession, VIDEO_OPTIONS
    from ui_qt.main_window import MainWindow


@unittest.skipUnless(HAS_QT, "Requer o ambiente Qt")
class FunctionalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_application([])
        cls.app.setQuitOnLastWindowClosed(False)

    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.service = FakeService()
        self.opener = Mock()

    def start(self, factory=None, *, wait_preferences=True):
        self.session = DownloadSession(
            self.root, factory or (lambda _: DownloadQueue(self.service)), self.opener
        )
        self.w = MainWindow(session=self.session)
        self.addCleanup(self.dispose)
        self.w.resize(1280, 720)
        self.w.show()
        self.w.activateWindow()
        self.until(lambda: self.session.startup.done())
        self.page = self.w.download_page
        self.queue = self.session.queue
        if wait_preferences:
            self.until(lambda: self.page.preferences_ready)

    def dispose(self):
        self.w.prepare_shutdown()
        self.service.finish(DownloadEventKind.CANCELLED, None)
        self.w.wait_closed()
        self.w.close()
        self.w.deleteLater()
        QCoreApplication.sendPostedEvents(self.w, QEvent.Type.DeferredDelete)

    def until(self, condition):
        deadline = time.monotonic() + 6
        # O loop nativo permite que o worker Python progrida entre as sondagens.
        loop = QEventLoop()
        timer = QTimer(loop)
        timer.timeout.connect(loop.quit)
        timer.start(10)
        while time.monotonic() < deadline:
            if condition():
                return
            loop.exec()
        self.assertTrue(condition())

    def add(self, name):
        self.w.navigate("downloads")
        self.page.entry.setText("https://example.org/" + name)
        self.page.add.click()
        return self.queue.items()[-1].id

    def test_admission_notice_is_accessible_without_disclosing_the_address(self):
        self.start()
        self.w.navigate("downloads")
        self.assertIn("automaticamente", self.page.add.accessibleDescription())
        self.page.entry.setText("privado-inválido")
        with patch("ui_qt.functional.downloads.announce") as announcement:
            self.page.add.click()
        announcement.assert_called_once()
        self.assertNotIn("privado", announcement.call_args.args[1])
        self.assertIn("Confira o link", announcement.call_args.args[1])

    def test_clipboard_validation_single_forward_and_preserved_drafts(self):
        with patch.object(QApplication, "clipboard") as clipboard:
            self.start()
            home = self.w.home
            spy = QSignalSpy(home.forward)
            clipboard.assert_not_called()
            clipboard.return_value.text.return_value = ""
            home.paste_button.click()
            self.assertIn("vazia", home.feedback.text())
            home.entry.setText("inválido")
            QTest.keyClick(home.entry, Qt.Key.Key_Return)
            self.assertEqual(spy.count(), 0)
            self.assertIn("link válido", home.feedback.text())
            url = "https://example.org/aula"
            clipboard.return_value.text.return_value = url
            home.paste_button.click()
            QTest.keyClick(home.entry, Qt.Key.Key_Return)
            self.assertEqual((spy.count(), self.w.navigator.current), (1, "downloads"))
            self.assertEqual(self.page.entry.text(), url)
            self.assertEqual(self.queue.items(), ())
            self.page.entry.setText("outro rascunho")
            self.page.add.click()
            self.assertEqual(self.queue.items(), ())
            self.w.navigator.back()
            self.assertEqual(home.entry.text(), url)
            with patch("ui_qt.functional.downloads.confirm", return_value=False):
                home.continue_button.click()
            self.assertEqual(self.w.navigator.current, "home")
            self.assertEqual(self.page.entry.text(), "outro rascunho")
            with patch("ui_qt.functional.downloads.confirm", return_value=True):
                home.continue_button.click()
            self.assertEqual(self.page.entry.text(), url)
            self.page.paste_button.click()
            self.assertEqual(clipboard.call_count, 3)
            self.assertEqual(self.queue.items(), ())

    def test_quality_destination_cancel_and_fifo_admission(self):
        self.start()
        self.w.navigate("downloads")
        page = self.page
        page.quality.setCurrentText("720p")
        page.audio.click()
        self.assertEqual(
            tuple(page.quality.itemText(i) for i in range(page.quality.count())),
            AUDIO_OPTIONS,
        )
        page.quality.setCurrentText(Mp3Quality.HIGH.display_label)
        page.video.click()
        self.assertEqual(
            tuple(page.quality.itemText(i) for i in range(page.quality.count())),
            VIDEO_OPTIONS,
        )
        self.assertEqual(page.quality.currentText(), "720p")
        page.audio.click()
        self.assertEqual(page.quality.currentText(), Mp3Quality.HIGH.display_label)
        page.set_destination(str(self.root))
        page.change.click()
        page.picker.reject()
        self.assertEqual(page.destination, self.root)
        first = self.add("primeiro")
        second = self.add("segundo")
        self.service.wait_started(1)
        self.assertEqual([i.id for i in self.queue.items()], [first, second])
        request = self.service.started[0]
        self.assertEqual(
            (
                request.content_type,
                request.quality,
                request.mp3_quality,
                request.destination_dir,
            ),
            (CONTENT_TYPE_AUDIO, "720p", Mp3Quality.HIGH, self.root),
        )
        self.assertEqual(page.entry.text(), "")
        page.queue_panel.rows[second].menu_button.click()
        self.assertEqual(self.queue.get(second).state, QueueState.CANCELLED)
        page.queue_panel.rows[first].menu_button.click()
        self.service.wait_cancel()
        self.assertTrue(self.queue.get(first).cancel_requested)
        self.service.finish(DownloadEventKind.CANCELLED, None)
        self.until(lambda: self.queue.get(first).state == QueueState.CANCELLED)

    def test_slow_preferences_gate_admission_without_blocking_navigation(self):
        from settings import save_settings
        from ui_qt.functional.internal import _read_preferences

        dest = self.root / "Escolhida"
        dest.mkdir()
        save_settings(
            {
                "ultimo_tipo": CONTENT_TYPE_AUDIO,
                "ultima_qualidade": "720p",
                "dialog_folders": {"downloads.output": str(dest)},
            },
            self.root / "settings.json",
        )
        release = Event()

        def delayed(*args):
            if not release.wait(6):
                raise TimeoutError("O teste não liberou as preferências.")
            return _read_preferences(*args)

        with patch("ui_qt.functional.internal._read_preferences", delayed):
            try:
                self.start(wait_preferences=False)
                self.w.navigate("downloads")
                self.page.entry.setText("https://example.org/inicial")
                self.assertFalse(self.page.add.isEnabled())
                self.page.admit()
                self.assertFalse(self.queue.items())
                self.assertTrue(self.w.navigate("tools"))
            finally:
                release.set()
            self.until(lambda: self.page.preferences_ready)
            self.w.navigate("downloads")
            self.page.add.click()
            request = self.queue.items()[0].request
            self.assertEqual(
                (request.content_type, request.quality, request.destination_dir),
                (CONTENT_TYPE_AUDIO, "720p", dest),
            )

    def test_all_hidden_terminal_states_notify_once(self):
        self.start()
        messages = []
        self.page.completed.connect(messages.append)
        path = self.root / "material.mp4"
        path.touch()
        for index, (kind, payload, expected) in enumerate(
            (
                (
                    DownloadEventKind.COMPLETED,
                    DownloadResult.confirmed(path, False),
                    "Download concluído.",
                ),
                (
                    DownloadEventKind.COMPLETED,
                    DownloadResult.confirmed(path, True),
                    "Arquivo já existente.",
                ),
                (DownloadEventKind.CANCELLED, None, "Download cancelado."),
                (
                    DownloadEventKind.ERROR,
                    DownloadServiceError("Revisar"),
                    "Falha no download. Confira o item na fila.",
                ),
            )
        ):
            self.add(str(index))
            self.service.wait_started(index + 1)
            self.w.navigate("home")
            self.service.finish(kind, payload)
            self.until(lambda: len(messages) == index + 1)
            self.page._collect_notices()
            self.assertEqual(messages.count(expected), 1)
            self.assertEqual(self.w.statusBar().currentMessage(), expected)

    def test_unreadable_preferences_keep_bytes_and_allow_retry(self):
        from settings import save_settings

        path = self.root / "settings.json"
        path.write_bytes(b"incompleto")
        self.start(wait_preferences=False)
        self.w.navigate("downloads")
        self.until(self.page.retry_preferences.isVisible)
        self.assertFalse(self.page.add.isEnabled())
        self.assertEqual(path.read_bytes(), b"incompleto")
        save_settings({"ultimo_tipo": CONTENT_TYPE_AUDIO}, path)
        self.page.retry_preferences.click()
        self.until(self.page.add.isEnabled)
        self.assertTrue(self.page.audio.isChecked())
        self.assertTrue(self.page.retry_preferences.isHidden())

    def test_two_hidden_terminals_share_one_visible_notice(self):
        self.start()
        messages = []
        self.page.completed.connect(messages.append)
        first, second = self.add("um"), self.add("dois")
        self.page.notice_timer.stop()
        self.w.navigate("home")
        self.service.wait_started(1)
        self.service.finish(payload=DownloadResult(self.root / "a.mp4", True))
        self.service.wait_started(2)
        self.service.finish(DownloadEventKind.ERROR, DownloadServiceError("Revisar"))
        self.until(lambda: self.queue.get(second).state == QueueState.ERROR)
        self.assertEqual(self.queue.get(first).state, QueueState.COMPLETED)
        self.page._collect_notices()
        self.page._collect_notices()
        self.assertEqual(messages, ["Downloads · já existentes: 1 · com falha: 1"])
        self.assertEqual(self.w.statusBar().currentMessage(), messages[0])

    def test_explicit_destination_wins_over_unavailable_saved_folder(self):
        from settings import default_settings

        prefs = default_settings()
        prefs["dialog_folders"] = {"downloads.output": str(self.root / "Removida")}
        release = Event()

        def delayed(*_):
            if not release.wait(6):
                raise TimeoutError("O teste não liberou as preferências.")
            return True, prefs, None, {}

        with patch("ui_qt.functional.internal._read_preferences", delayed):
            try:
                self.start(wait_preferences=False)
                self.w.navigate("downloads")
                self.page.set_destination(str(self.root))
            finally:
                release.set()
            self.until(self.page.add.isEnabled)
            item_id = self.add("nova")
            self.assertEqual(self.queue.get(item_id).request.destination_dir, self.root)

    def test_blocked_retry_review_reorder_and_results_by_id(self):
        self.start()
        self.service.failures.append(DownloadBusyError("Ocupado"))
        self.page.set_destination(str(self.root))
        first = self.add("um")
        second = self.add("dois")
        self.until(lambda: self.page.queue_panel.retry.isVisible())
        self.page.queue_panel.retry.click()
        self.service.wait_started(1)
        self.service.finish(
            DownloadEventKind.ERROR, DownloadServiceError("Revise o link.")
        )
        self.service.wait_started(2)
        self.until(
            lambda: self.page.queue_panel.rows[first].item.state == QueueState.ERROR
        )
        row = self.page.queue_panel.rows[first]
        row.menu.aboutToShow.emit()
        next(a for a in row.menu.actions() if a.text() == "Revisar link").trigger()
        self.assertEqual(self.page.entry.text(), "https://example.org/um")
        self.page.item_action(first, "repeat")
        self.assertEqual(self.page.queue_panel.order, (second, first))
        self.assertIs(self.page.queue_panel.rows[first], row)
        self.assertEqual(self.page.queue_panel.selected_id, first)
        paths = [self.root / name for name in ("segundo.mp4", "primeiro.mp4")]
        for path in paths:
            path.touch()
        self.service.finish(payload=DownloadResult.confirmed(paths[0], False))
        self.service.wait_started(3)
        self.service.finish(payload=DownloadResult.confirmed(paths[1], False))
        self.until(lambda: self.queue.get(first).state == QueueState.COMPLETED)
        for key, path in zip((second, first), paths):
            self.page.item_action(key, "open")
            self.until(lambda: self.session.opening is None)
            self.opener.assert_called_with(path)
        self.page.item_action(second, "folder")
        self.until(lambda: self.session.opening is None)
        self.opener.assert_called_with(self.root)
        paths[0].unlink()
        self.page.item_action(second, "open")
        self.until(lambda: self.session.opening is None)
        self.assertEqual(self.opener.call_count, 3)
        self.assertIn("Verifique", self.page.feedback.text())
        self.page.item_action(second, "remove")
        self.assertEqual(self.page.queue_panel.order, (first,))

    def test_hidden_progress_selection_motion_and_long_names(self):
        self.start()
        key = self.add("atividade")
        panel = self.page.queue_panel
        self.service.wait_started(1)
        row = panel.rows[key]
        panel.select(key)
        self.w.navigate("files")
        self.assertFalse(self.page.timer.isActive())
        self.service.publish(
            DownloadEventKind.PROGRESS, DownloadProgress(52, 52, 100, 1, 48)
        )
        self.until(lambda: self.queue.get(key).progress is not None)
        self.w.navigate("downloads")
        self.assertIs(row, panel.rows[key])
        self.assertEqual(panel.selected_id, key)
        self.assertEqual(row.progress.value(), 520)
        self.w.settings.animations.setChecked(False)
        self.service.publish(
            DownloadEventKind.PROGRESS, DownloadProgress(None, 53, None, 1, None)
        )
        self.until(lambda: row.item.progress.percent is None)
        self.assertFalse(row.progress.isVisible())
        self.assertIn("Baixando", row.status.text())
        name = "Material" * 25 + ".mp4"
        self.service.finish(payload=DownloadResult(self.root / name, False))
        self.until(lambda: row.item.state == QueueState.COMPLETED)
        self.w.resize(420, 320)
        self.w.settings.text_scale.setCurrentText("150%")
        QTest.qWait(20)
        self.assertEqual(row.title.toolTip(), name)
        self.assertTrue(row.title.text().endswith(".mp4"))
        self.assertEqual(self.page.horizontalScrollBar().maximum(), 0)

    def test_large_queue_shows_latest_snapshot_and_actions_by_uuid(self):
        from dataclasses import replace
        from tests.test_download_queue import REQUEST

        self.start()
        keys = [
            self.queue.add(replace(REQUEST, url=f"https://example.invalid/{i}"))
            for i in range(100)
        ]
        self.w.navigate("downloads")
        panel = self.page.queue_panel
        self.assertEqual(panel.count.text(), "100 itens")
        self.assertEqual(panel.order, tuple(keys))
        self.assertEqual(tuple(panel.rows), tuple(keys[: panel.PAGE_SIZE]))
        first_page_rows = tuple(panel.rows.values())
        key = keys[panel.PAGE_SIZE]
        self.queue.cancel(key)
        self.page.refresh()
        self.assertNotIn(key, panel.rows)
        panel.next.setFocus()
        self.until(panel.next.hasFocus)
        QTest.keyClick(panel.next, Qt.Key.Key_Space)
        row = panel.rows[key]
        self.assertEqual(tuple(panel.rows.values()), first_page_rows)
        self.assertEqual(row.item_id, key)
        self.assertEqual(row.item.state, QueueState.CANCELLED)
        self.assertTrue(row.menu_button.hasFocus())
        self.assertEqual(panel.selected_id, key)
        self.assertLessEqual(len(panel.rows), panel.PAGE_SIZE)
        row.menu.aboutToShow.emit()
        next(a for a in row.menu.actions() if a.text() == "Remover da lista").trigger()
        self.assertNotIn(key, panel.order)
        self.assertNotIn(key, panel.rows)
        self.assertEqual(panel.order, tuple(k for k in keys if k != key))
        visible = panel.order[panel.PAGE_SIZE : 2 * panel.PAGE_SIZE]
        self.assertTrue(panel.rows[visible[0]].menu_button.hasFocus())
        QTest.keyClick(panel.rows[visible[0]].menu_button, Qt.Key.Key_Tab)
        self.assertTrue(panel.rows[visible[1]].menu_button.hasFocus())
        panel.previous.click()
        self.assertEqual(tuple(panel.rows), tuple(keys[: panel.PAGE_SIZE]))
        self.assertEqual(panel.rows[keys[0]].menu_button.text(), "Cancelar")
        self.assertIsNone(panel.rows[keys[0]].menu_button.menu())
        self.w.resize(420, 320)
        self.w.settings.text_scale.setCurrentText("150%")
        QTest.qWait(20)
        self.assertEqual(self.page.horizontalScrollBar().maximum(), 0)

    def test_real_component_failure_in_private_profile(self):
        from ui_qt.functional.session import create_queue

        self.start(create_queue)
        self.until(lambda: self.w.internal.current is not None)
        preferences = self.root / "settings.json"
        before = preferences.read_bytes()
        key = self.add("faltando")
        self.until(lambda: self.queue.get(key).state == QueueState.ERROR)
        self.assertIn("ffmpeg.exe", self.queue.get(key).error)
        self.assertTrue((self.root / "Logs").is_dir())
        self.assertEqual(preferences.read_bytes(), before)

    def test_hidden_completion_notice_obeys_preference(self):
        self.start()
        for index, enabled in enumerate((True, False), start=1):
            self.w.settings.notifications.setChecked(enabled)
            key = self.add(str(index))
            self.service.wait_started(index)
            self.w.navigate("home")
            self.w.statusBar().clearMessage()
            self.service.finish(payload=DownloadResult(self.root / "Aula.mp4", False))
            self.until(lambda: key not in self.page.pending_notices)
            self.assertEqual(
                self.w.statusBar().currentMessage(),
                "Download concluído." if enabled else "",
            )
            self.assertEqual(self.w.navigator.current, "home")

    @unittest.skipUnless(sys.platform == "win32", "Job Object do Windows")
    def test_close_confirmation_waits_for_real_owned_process_and_pipe(self):
        real = DownloadService(self.root)
        self.start(lambda _: DownloadQueue(real))
        code = "import time; print('[download] ready', flush=True); time.sleep(30)"
        tools = ToolPaths(
            *(self.root / name for name in ("yt-dlp", "ffmpeg", "ffprobe", "deno"))
        )
        command = [
            sys.executable,
            "-u",
            "-c",
            code,
            "--paths",
            str(self.root),
            "--format",
            "b",
            "fixture",
        ]
        with (
            patch("downloader.validate_external_tools", return_value=tools),
            patch("download_network.check_media_destination"),
            patch("downloader.build_download_command", return_value=command),
        ):
            key = self.add("processo-local")
            self.until(
                lambda: (
                    self.queue.get(key).state
                    in (QueueState.DOWNLOADING, QueueState.ERROR)
                )
            )
            snapshot = self.queue.get(key)
            self.assertEqual(snapshot.state, QueueState.DOWNLOADING, snapshot.error)
            child, worker = real._process, real._worker
            self.assertIsNone(child.poll())
            self.w.navigate("home")
            with patch("ui_qt.main_window.confirm", return_value=False):
                self.w.close()
            self.assertTrue(self.w.isVisible())
            self.assertFalse(self.w._closing)
            # Callback do event loop durante a coleta da sessão.
            ticks = []
            QTimer.singleShot(0, lambda: ticks.append(True))
            with patch("ui_qt.main_window.confirm", return_value=True):
                self.w.close()
            self.until(lambda: not self.w.isVisible())
            self.assertTrue(ticks)
            self.assertTrue(self.queue.is_closed)
            self.assertFalse(worker.is_alive())
            self.assertIsNotNone(child.poll())
            self.assertTrue(child.stdout.closed)
            self.assertTrue(real._process_tree_stopped.is_set())
            self.assertEqual(self.queue.get(key).state, QueueState.CANCELLED)
