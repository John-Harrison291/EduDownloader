"""Composição do demonstrador: navegação, preferências, feedback e ciclo de vida."""

from collections import OrderedDict
from PySide6.QtCore import QEvent, QTimer, Signal
from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QComboBox,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QStackedWidget,
    QStatusBar,
    QVBoxLayout,
    QWidget,
)
from .appearance import Appearance, TOKENS, create_application as create_application
from .catalog import Artwork
from .navigation import Navigator
from .pages import DocumentsPage, DownloadsPage, FilesPage, SettingsPage, STATES
from .tasks import Tasks

ROUTES = {
    "downloads": "Downloads",
    "files": "Arquivos",
    "documents": "PDF e documentos",
    "settings": "Configurações",
}
TERMINAL = frozenset(("done", "cancelled", "error"))


class LaboratoryWindow(QMainWindow):
    """Composição comum dos ensaios, independente da apresentação das rotas."""

    ready = Signal()

    def __init__(self, *, settings_store=None, brand_path=None):
        super().__init__()
        self.setMinimumSize(420, 320)
        self._store = settings_store
        self._closing = False
        self._shown = False
        self.tasks = Tasks()
        self._document_event = None
        self._active = set()
        self._downloads_history = OrderedDict()
        self._dirty = {}
        self.artwork = Artwork(self, brand_path=brand_path)
        self.appearance = Appearance(QApplication.instance(), self)
        self.settings = SettingsPage()
        self.downloads = DownloadsPage()
        self.files = FilesPage(self.artwork)
        self.documents = DocumentsPage(self.artwork, self.settings.animations.isChecked)
        self._poller = QTimer(self, interval=40)
        self._poller.timeout.connect(self._poll)
        self.stack = QStackedWidget()
        self.stack.setAccessibleName("Conteúdo da página")
        self.navigator = Navigator(self.stack)
        self.navigator.activated.connect(self._refresh_page)
        shortcuts = [
            (QKeySequence("Alt+Left"), self.navigator.back),
            (QKeySequence("Ctrl+Tab"), lambda: self._step(1)),
            (QKeySequence("Ctrl+Shift+Tab"), lambda: self._step(-1)),
        ]
        for sequence, callback in shortcuts:
            action = QAction(self)
            action.setShortcut(sequence)
            action.triggered.connect(callback)
            self.addAction(action)
        status = QStatusBar()
        status.setSizeGripEnabled(True)
        status.setAccessibleName("Avisos da demonstração")
        self.setStatusBar(status)
        self.artwork.changed.connect(self._show_previews)
        self.artwork.unavailable.connect(
            lambda: self.statusBar().showMessage(
                "Não foi possível carregar uma das prévias de exemplo."
            )
        )
        self._read_preferences()
        self.settings.theme.currentTextChanged.connect(self.appearance.theme)
        self.settings.text_scale.currentTextChanged.connect(self._scale)
        self.settings.animations.toggled.connect(self.documents.finish_expansion)
        self.downloads.requested.connect(self._download)
        self.documents.requested.connect(self._document)
        self.downloads.cancelled.connect(self.tasks.cancel)
        self.documents.cancelled.connect(self.tasks.cancel)
        self.appearance.theme(self.settings.theme.currentText())
        self._scale(self.settings.text_scale.currentText())

    def showEvent(self, event):
        super().showEvent(event)
        if not self._shown:
            self._shown = True
            self.artwork.start()
            self._announce_ready()

    def _announce_ready(self):
        self.ready.emit()

    def _show_previews(self):
        if self._closing:
            return
        if self.stack.currentWidget() is self.files:
            self.files.display(self.files.view.currentIndex())
        if self.stack.currentWidget() is self.documents and self.documents.document:
            self.documents.refresh_preview()

    def event(self, event):
        reply = super().event(event)
        if event.type() == QEvent.Type.DevicePixelRatioChange and getattr(
            self, "_shown", False
        ):
            self._show_previews()
        return reply

    def _read_preferences(self):
        if self._store is None:
            return
        for key, widget in (
            ("theme", self.settings.theme),
            ("scale", self.settings.text_scale),
        ):
            text = self._store.value(key, widget.currentText(), type=str)
            if widget.findText(text) >= 0:
                widget.setCurrentText(text)
        for key, widget in (
            ("motion", self.settings.animations),
            ("notices", self.settings.notifications),
        ):
            widget.setChecked(self._store.value(key, True, type=bool))

    def _save_preferences(self):
        if self._store is not None:
            for key, value in (
                ("theme", self.settings.theme.currentText()),
                ("scale", self.settings.text_scale.currentText()),
                ("motion", self.settings.animations.isChecked()),
                ("notices", self.settings.notifications.isChecked()),
            ):
                self._store.setValue(key, value)
            self._store.sync()

    def _scale(self, text):
        self.appearance.text_scale(int(text.rstrip("%")))

    def primary_route(self):
        return self.navigator.current

    def _step(self, offset):
        keys = tuple(self.buttons)
        if not self._closing:
            self.navigate(keys[(keys.index(self.primary_route()) + offset) % len(keys)])

    def navigate(self, name):
        return self.navigator.open(name)

    def _refresh_page(self, name):
        self._show_previews()
        if self.stack.currentWidget() is self.downloads:
            for event in self._dirty.values():
                self.downloads.update_job(event)
            self._dirty.clear()
        elif (
            self.stack.currentWidget() is self.documents
            and self._document_event is not None
        ):
            self.documents.update_job(self._document_event)

    def _download(self, label):
        if not label:
            self.statusBar().showMessage("Informe um nome para a amostra.")
            self.downloads.entry.setFocus()
            return
        self._submit("download", f"{label} · {self.downloads.quality.currentText()}")

    def _document(self, label):
        if not label:
            self.statusBar().showMessage("Escolha um documento de exemplo.")
            self.documents.choose_button.setFocus()
            return
        if self.documents.current_job in self._active:
            return
        description = f"{label} · {self.documents.operation.currentText()}"
        if self.documents.keep_order.isChecked():
            description += " · ordem original"
        job = self._submit("pdf", description, document=label)
        if job is not None:
            self.documents.current_job = job
            self.documents.start_button.setEnabled(False)
            self.documents.cancel_button.setEnabled(True)

    def _submit(self, kind, label, **options):
        if self._closing:
            return None
        try:
            job = self.tasks.submit(kind, label, **options)
        except ValueError as error:
            self.statusBar().showMessage(str(error))
            return None
        self._active.add(job)
        if not self._poller.isActive():
            self._poller.start()
        self.statusBar().showMessage("Tarefa adicionada à fila.")
        return job

    def _poll(self):
        waiting = self.tasks.drain()
        for event in waiting:
            if event.state in TERMINAL:
                self._active.discard(event.id)
            if self._closing:
                continue
            if event.kind == "download":
                self._downloads_history[event.id] = event
                if len(self._downloads_history) > 64:
                    oldest = next(
                        k
                        for k, v in self._downloads_history.items()
                        if v.state in TERMINAL
                    )
                    del self._downloads_history[oldest]
                    self._dirty.pop(oldest, None)
                    self.downloads.discard(oldest)
                if self.stack.currentWidget() is self.downloads:
                    self.downloads.update_job(event)
                else:
                    self._dirty[event.id] = event
            elif event.id == self.documents.current_job:
                self._document_event = event
                if self.stack.currentWidget() is self.documents:
                    self.documents.update_job(event)
            if event.state == "error" or (
                event.state in TERMINAL and self.settings.notifications.isChecked()
            ):
                detail = event.result if event.state == "error" else STATES[event.state]
                self.statusBar().showMessage(f"{event.label} — {detail}")
        if self._closing:
            if self.workers_closed():
                self.close()
        elif not self._active:
            self._poller.stop()

    def prepare_shutdown(self):
        if not self._closing:
            self._closing = True
            self.navigator.close()
            self.appearance.close()
            self.documents.picker.reject()
            self.documents.finish_expansion()
            self.artwork.close()
            self.tasks.begin_close()

    def workers_closed(self):
        return self.tasks.stopped and not self.artwork.reader.isRunning()

    def wait_closed(self):
        self.tasks.wait_closed()
        self.artwork.reader.wait()

    def closeEvent(self, event):
        self.prepare_shutdown()
        if not self.workers_closed():
            self.centralWidget().setEnabled(False)
            self.statusBar().showMessage("Encerrando as tarefas…")
            self._poller.start()
            event.ignore()
            return
        self._poller.stop()
        self.tasks.drain()
        self._save_preferences()
        super().closeEvent(event)


class FoundationWindow(LaboratoryWindow):
    """Janela original de quatro páginas para a suíte da fundação."""

    def __init__(self, *, settings_store=None):
        super().__init__(settings_store=settings_store)
        self.setWindowTitle("EduDownloader — Demonstração Qt")
        self.resize(960, 640)
        host = QWidget()
        self.setCentralWidget(host)
        outer = QVBoxLayout(host)
        outer.setContentsMargins(
            TOKENS.margin, TOKENS.margin, TOKENS.margin, TOKENS.margin
        )
        outer.setSpacing(TOKENS.spacing)
        top = QHBoxLayout()
        self.back_button = QPushButton("Voltar")
        self.back_button.setAccessibleName("Voltar à página anterior")
        self.header = QLabel()
        top.addWidget(self.back_button)
        top.addWidget(self.header, 1)
        outer.addLayout(top)
        self.compact_nav = QComboBox()
        self.compact_nav.setAccessibleName("Ir para página")
        outer.addWidget(self.compact_nav)
        row = QHBoxLayout()
        self.side = QWidget()
        side_layout = QVBoxLayout(self.side)
        side_layout.setContentsMargins(0, 0, 0, 0)
        self.group = QButtonGroup(self)
        self.buttons = {}
        for name, title in ROUTES.items():
            btn = QPushButton(title)
            btn.setCheckable(True)
            btn.setAccessibleName(title)
            btn.clicked.connect(lambda checked=False, key=name: self.navigate(key))
            self.group.addButton(btn)
            side_layout.addWidget(btn)
            self.buttons[name] = btn
            self.compact_nav.addItem(title, name)
        side_layout.addStretch()
        row.addWidget(self.side)
        row.addWidget(self.stack, 1)
        outer.addLayout(row, 1)
        for name, page, focus in (
            ("downloads", self.downloads, self.downloads.entry),
            ("files", self.files, self.files.search),
            ("documents", self.documents, self.documents.choose_button),
            ("settings", self.settings, self.settings.theme),
        ):
            self.navigator.register(name, page, focus)
        self.navigator.activated.connect(self._activated)
        self.back_button.clicked.connect(self.navigator.back)
        self.compact_nav.activated.connect(
            lambda index: self.navigate(self.compact_nav.itemData(index))
        )
        self.appearance.scaleChanged.connect(self._layout_navigation)
        self._layout_navigation()
        self.navigate("downloads")

    def _activated(self, name):
        self.header.setText(ROUTES[name])
        self.buttons[name].setChecked(True)
        self.compact_nav.setCurrentIndex(self.compact_nav.findData(name))
        self.back_button.setEnabled(self.navigator.can_go_back)

    def _layout_navigation(self):
        compact = self.width() < max(
            680, self.fontMetrics().horizontalAdvance("M") * 62
        )
        self.centralWidget().layout().setSpacing(
            TOKENS.compact_spacing if compact else TOKENS.spacing
        )
        self.side.setVisible(not compact)
        self.compact_nav.setVisible(compact)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "compact_nav") and hasattr(self, "side"):
            self._layout_navigation()
