"""Formulário persistente e comandos da fila, independentes da página visível."""

from pathlib import Path

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import (
    QButtonGroup,
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QLineEdit,
    QSizePolicy,
    QWidget,
)

from ..components import announce, label
from .queue_view import QueuePanel
from .session import (
    AUDIO,
    AUDIO_OPTIONS,
    DEFAULT_AUDIO,
    DownloadQueueError,
    QueueState,
    TERMINAL,
    VIDEO,
    VIDEO_OPTIONS,
    request_for,
)
from .widgets import LinkPage, Panel, action, confirm, direction, group, heading


class DownloadsPage(LinkPage):
    completed = Signal(str)
    reload_preferences = Signal()

    def __init__(self, appearance):
        super().__init__(appearance, "Downloads")
        self.session = None
        self.destination = None
        self.preferences_ready = False
        self.destination_required = False
        self._last = None
        self.picker = None
        self.timer = QTimer(self, interval=100)
        self.timer.timeout.connect(self.refresh)
        self.pending_notices = set()
        self.notice_timer = QTimer(self, interval=400)
        self.notice_timer.timeout.connect(self._collect_notices)
        self.column.addWidget(
            heading(
                appearance,
                "Downloads",
                "Baixe vídeos e áudios para usar em suas aulas.",
                role="hero",
            )
        )
        setup = Panel()
        setup.body.setContentsMargins(20, 16, 20, 10)
        setup.body.addWidget(
            heading(
                appearance,
                "Adicionar novo download",
                "A fila começa automaticamente. Baixe apenas materiais autorizados.",
                "downloads",
            )
        )
        self.entry.setPlaceholderText("https://...")
        self.entry.setClearButtonEnabled(True)
        self.url_row = QHBoxLayout()
        self.url_row.addWidget(self.entry, 1)
        self.url_row.addWidget(self.paste_button)
        urls = QWidget()
        urls.setLayout(self.url_row)
        self.url_row.setContentsMargins(0, 0, 0, 0)
        setup.body.addWidget(
            group(appearance, "Cole o link do vídeo ou áudio", urls, self.entry)
        )

        self.types = QButtonGroup(self)
        switches = QWidget()
        switch = QHBoxLayout(switches)
        switch.setContentsMargins(0, 0, 0, 0)
        switch.setSpacing(3)
        self.video = action(VIDEO, "video")
        self.audio = action(AUDIO, "audio")
        for control in (self.video, self.audio):
            self.types.addButton(control)
            control.setCheckable(True)
            switch.addWidget(control)
        self.video.setChecked(True)
        self.type_field = group(appearance, "Tipo", switches, self.video)
        self.video.setAccessibleName(VIDEO)
        self.quality = QComboBox()
        self.quality.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToContents)
        self.video_quality = VIDEO_OPTIONS[0]
        self.audio_quality = DEFAULT_AUDIO
        self.quality.addItems(VIDEO_OPTIONS)
        self.video.toggled.connect(self.change_type)
        self.quality.currentTextChanged.connect(self.remember_quality)
        self.quality_field = group(appearance, "Qualidade", self.quality)
        dest = QWidget()
        path_row = QHBoxLayout(dest)
        path_row.setContentsMargins(0, 0, 0, 0)
        path_row.setSpacing(4)
        self.path = QLineEdit("Pasta de downloads")
        self.path.setReadOnly(True)
        self.path.setAccessibleName("Pasta de destino")
        self.path.setMinimumWidth(60)
        self.path.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        path_row.addWidget(self.path, 1)
        self.change = action("Alterar")
        self.change.clicked.connect(self.choose_folder)
        path_row.addWidget(self.change)
        self.destination_field = group(appearance, "Destino", dest, self.path)
        self.add = action("Adicionar à fila", "downloads", primary=True)
        self.add.setAccessibleDescription(
            "A fila começa automaticamente. Baixe apenas materiais autorizados."
        )
        self.add.setMinimumHeight(40)
        self.add.clicked.connect(self.admit)
        self.add.setEnabled(False)
        self.options = QHBoxLayout()
        for control in (
            self.type_field,
            self.quality_field,
            self.destination_field,
            self.add,
        ):
            self.options.addWidget(control)
        self.options.setStretch(2, 1)
        setup.body.addLayout(self.options)
        setup.body.addWidget(self.feedback)
        self.retry_preferences = action("Reler preferências")
        self.retry_preferences.clicked.connect(self.reload_preferences)
        self.retry_preferences.hide()
        setup.body.addWidget(self.retry_preferences)
        self.column.addWidget(setup)

        self.queue_panel = QueuePanel(appearance)
        self.queue_panel.requested.connect(self.item_action)
        self.queue_panel.resume.connect(self.resume)
        self.tips = Panel(padding=16)
        self.tips.body.addWidget(heading(appearance, "Dicas rápidas", symbol="tips"))
        for tip in (
            "Use links válidos de vídeo ou áudio.",
            "Você pode continuar usando o aplicativo durante o download.",
            "Os arquivos baixados ficam salvos na pasta escolhida.",
        ):
            self.tips.body.addWidget(
                label("•  " + tip, appearance, "small", muted=True)
            )
        self.open_default = action("Abrir pasta Downloads", "files", quiet=True)
        self.open_default.clicked.connect(lambda: self.open_material(None))
        self.tips.body.addWidget(self.open_default)
        self.lower = QHBoxLayout()
        self.lower.setSpacing(16)
        self.lower.addWidget(self.queue_panel, 1, Qt.AlignmentFlag.AlignTop)
        self.lower.addWidget(self.tips, 0, Qt.AlignmentFlag.AlignTop)
        self.column.addLayout(self.lower)
        self.reflow()

    def arrange(self, width):
        small = width < 845
        direction(self.options, small)
        direction(self.url_row, width < 390)
        self.options.setAlignment(
            self.add, Qt.AlignmentFlag.AlignBottom if not small else Qt.AlignmentFlag(0)
        )
        side_by_side = width >= 760
        direction(self.lower, not side_by_side)
        self.tips.setMaximumWidth(
            round(255 * self.appearance.font().pointSizeF() / 10.5)
            if side_by_side
            else 16777215
        )
        self.queue_panel.compact(width < 370)

    def bind(self, session):
        self.session = session
        self.path.setToolTip(str(session.destination))
        self.refresh()

    def remember_quality(self, choice):
        if self.video.isChecked():
            self.video_quality = choice
        else:
            self.audio_quality = choice

    def change_type(self, video):
        self.quality.blockSignals(True)
        self.quality.clear()
        self.quality.addItems(VIDEO_OPTIONS if video else AUDIO_OPTIONS)
        self.quality.setCurrentText(self.video_quality if video else self.audio_quality)
        self.quality.blockSignals(False)

    def choose_folder(self):
        if self.picker is not None:
            self.picker.raise_()
            return
        picker = QFileDialog(self, "Escolher pasta de destino")
        self.picker = picker
        # O seletor Widgets tem o mesmo ciclo de vida do diálogo assíncrono.
        picker.setOption(QFileDialog.Option.DontUseNativeDialog)
        picker.setFileMode(QFileDialog.FileMode.Directory)
        picker.setOption(QFileDialog.Option.ShowDirsOnly)
        picker.setLabelText(QFileDialog.DialogLabel.Accept, "Escolher pasta")
        picker.setLabelText(QFileDialog.DialogLabel.Reject, "Cancelar")
        picker.setDirectory(str(self.destination or self.session.profile))
        picker.fileSelected.connect(self.set_destination)
        picker.finished.connect(self._picker_closed)
        picker.open()

    def _picker_closed(self):
        self.picker.deleteLater()
        self.picker = None
        self.change.setFocus()

    def set_destination(self, value):
        if value:
            self.destination_required = False
            self.destination = Path(value)
            self.path.setText(str(self.destination))
            self.path.setToolTip(str(self.destination))

    def prepare_link(self, link):
        old = self.entry.text().strip()
        if old and old != link:
            if not confirm(
                self,
                "Substituir link?",
                "Há outro link em preparação em Downloads. Deseja substituí-lo?",
                "Substituir link",
                "Manter preparação",
            ):
                return False
        self.entry.setText(link)
        self.feedback.setText(
            "Confira o tipo, a qualidade e a pasta antes de adicionar à fila."
        )
        return True

    def admit(self):
        queue = self.session.queue if self.session else None
        if (
            not self.preferences_ready
            or self.destination_required
            or queue is None
            or self.session.closing is not None
        ):
            return
        try:
            request = request_for(
                self.entry.text(),
                VIDEO if self.video.isChecked() else AUDIO,
                self.video_quality,
                self.audio_quality,
                self.destination,
            )
            self.pending_notices.add(queue.add(request))
            self.notice_timer.start()
        except ValueError as error:
            self.feedback.setText(str(error))
            self.entry.setFocus()
            announce(
                self.entry,
                "Não foi possível adicionar o material. Confira o link e as opções de download.",
            )
        else:
            self.entry.clear()
            self.feedback.setText("Material adicionado à fila.")
        self.entry.setFocus()
        self.refresh()

    def item_action(self, key, command):
        queue = self.session.queue
        if command in ("repeat", "remove"):
            self._collect_notices()
        try:
            if command == "review":
                item = queue.get(key)
                if item.state == QueueState.ERROR and self.prepare_link(
                    item.request.url
                ):
                    self.entry.setFocus()
            elif command in ("open", "folder"):
                self.open_material(key, folder=command == "folder")
            elif command == "repeat":
                queue.retry_item(key)
                self.pending_notices.add(key)
                self.notice_timer.start()
            elif command == "remove":
                queue.remove(key)
            elif command == "cancel":
                queue.cancel(key)
        except (KeyError, DownloadQueueError):
            self.feedback.setText(
                "A ação está indisponível. Aguarde a liberação do material."
            )
        self.refresh()

    def _collect_notices(self):
        queue = self.session.queue
        messages = []
        if queue and self.session.closing is None:
            for key in tuple(self.pending_notices):
                try:
                    item = queue.get(key)
                    state = item.state
                except KeyError:
                    self.pending_notices.discard(key)
                    continue
                if state in TERMINAL:
                    self.pending_notices.discard(key)
                    if state == QueueState.COMPLETED:
                        message = (
                            "Arquivo já existente."
                            if item.result and item.result.already_existed
                            else "Download concluído."
                        )
                    elif state == QueueState.CANCELLED:
                        message = "Download cancelado."
                    else:
                        message = "Falha no download. Confira o item na fila."
                    messages.append(message)
        if len(messages) == 1:
            self.completed.emit(messages[0])
        elif messages:
            kinds = (
                ("Download concluído.", "concluídos"),
                ("Arquivo já existente.", "já existentes"),
                ("Download cancelado.", "cancelados"),
                ("Falha no download. Confira o item na fila.", "com falha"),
            )
            counts = [
                f"{title}: {messages.count(text)}"
                for text, title in kinds
                if text in messages
            ]
            self.completed.emit("Downloads · " + " · ".join(counts))
        if not self.pending_notices or self.session.closing is not None:
            self.notice_timer.stop()

    def open_material(self, key, *, folder=False):
        if self.session and self.session.queue:
            try:
                self.session.open(key, folder=folder)
            except (KeyError, DownloadQueueError):
                self.feedback.setText("Aguarde a abertura do material.")
            self.refresh()

    def resume(self):
        self.session.queue.retry()
        self.refresh()

    def refresh(self):
        session = self.session
        if not session or session.closing is not None:
            self.timer.stop()
            return
        visible = self.isVisible()
        ready = session.startup.done()
        queue = session.queue if ready else None
        working = not ready
        if ready and session.startup.exception():
            self.feedback.setText("Não foi possível abrir o perfil de downloads.")
        self.add.setEnabled(
            queue is not None
            and self.preferences_ready
            and not self.destination_required
        )
        if session.opening is not None:
            if session.opening.done():
                if session.opening.exception():
                    self.feedback.setText(
                        "Não foi possível abrir o material ou a pasta. Verifique o destino."
                    )
                session.opening = None
            else:
                working = True
        if queue is not None and visible:
            items, blocked = queue.items(), queue.blocked
            snapshot = (items, blocked)
            if self._last != snapshot:
                self.queue_panel.display(items, blocked)
                self._last = snapshot
            working |= not blocked and any(i.state not in TERMINAL for i in items)
        if visible and working:
            if not self.timer.isActive():
                self.timer.start()
        else:
            self.timer.stop()

    def showEvent(self, event):
        super().showEvent(event)
        self.refresh()

    def hideEvent(self, event):
        self.timer.stop()
        super().hideEvent(event)
