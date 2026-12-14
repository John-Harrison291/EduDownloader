"""Projeção incremental de snapshots por UUID. As ações sempre conservam o ID."""

from urllib.parse import urlsplit

from PySide6.QtCore import QEvent, Qt, Signal
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QHBoxLayout, QMenu, QSizePolicy, QVBoxLayout, QWidget

from ..appearance import windows_allows_motion
from ..components import Progress, TextLabel, label
from .session import AUDIO, QueueState, TERMINAL, transfer_details
from .widgets import Badge, Panel, action, direction, heading, icon

STATES = {
    QueueState.WAITING: "Na fila",
    QueueState.PREPARING: "Preparando",
    QueueState.DOWNLOADING: "Baixando",
    QueueState.PROCESSING: "Processando",
    QueueState.VERIFYING: "Verificando",
    QueueState.COMPLETED: "Concluído",
    QueueState.CANCELLED: "Cancelado",
    QueueState.ERROR: "Não foi possível baixar",
}


class MaterialName(TextLabel):
    """Elisão central conserva nome e extensão. O nome integral acompanha o foco."""

    def set_name(self, title):
        self.setAccessibleName(title)
        self.setToolTip(title)
        self.elide()

    def elide(self):
        self.setText(
            self.fontMetrics().elidedText(
                self.accessibleName(), Qt.TextElideMode.ElideMiddle, self.width()
            )
        )

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.elide()


class QueueRow(Panel):
    requested = Signal(str, str)
    chosen = Signal(str)

    def __init__(self, appearance, item, motion):
        super().__init__(padding=10, tone=QPalette.ColorRole.Window)
        self.item = None
        self.item_id = item.id
        self.motion = motion
        self.appearance = appearance
        self.body.setSpacing(3)
        self.top = QHBoxLayout()
        self.body.addLayout(self.top)
        header = QHBoxLayout()
        self.badge = Badge(
            "audio" if item.request.content_type == AUDIO else "video", 34
        )
        header.addWidget(self.badge)
        copy = QVBoxLayout()
        copy.setSpacing(0)
        self.title = MaterialName("", appearance, "strong")
        self.title.setWordWrap(False)
        self.title.setSizePolicy(
            QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred
        )
        copy.addWidget(self.title)
        self.detail = label("", appearance, "small", muted=True)
        copy.addWidget(self.detail)
        header.addLayout(copy, 1)
        self.top.addLayout(header, 1)
        self.status = label("", appearance, "label")
        self.top.addWidget(self.status)
        self.menu_button = action("Cancelar", quiet=True)
        self.menu = QMenu(self.menu_button)
        self.menu.aboutToShow.connect(self._menu)
        self.menu_button.clicked.connect(self._primary_action)
        self.menu_button.installEventFilter(self)
        self.top.addWidget(self.menu_button)
        self.progress = Progress("Progresso do download")
        self.progress.setFixedHeight(6)
        self.progress.setTextVisible(False)
        self.progress.setAccessibleName("Progresso do download")
        self.body.addWidget(self.progress)
        self.error = label("", appearance, "small")
        self.error.setForegroundRole(QPalette.ColorRole.BrightText)
        self.body.addWidget(self.error)
        appearance.colorsChanged.connect(self.state_color)
        appearance.scaleChanged.connect(self.title.elide)
        self.refresh(item)

    def eventFilter(self, obj, event):
        if obj is self.menu_button and event.type() == QEvent.Type.FocusIn:
            self.chosen.emit(self.item_id)
        return super().eventFilter(obj, event)

    def mousePressEvent(self, event):
        self.chosen.emit(self.item_id)
        self.menu_button.setFocus(Qt.FocusReason.MouseFocusReason)
        super().mousePressEvent(event)

    def _menu(self):
        self.chosen.emit(self.item_id)
        self.menu.clear()
        item = self.item
        actions = []
        if item.state == QueueState.COMPLETED:
            actions.extend((("open", "Abrir arquivo"), ("folder", "Abrir pasta")))
        if item.state in (QueueState.ERROR, QueueState.CANCELLED):
            actions.append(("repeat", "Tentar novamente"))
        if item.state == QueueState.ERROR:
            actions.append(("review", "Revisar link"))
        actions.append(
            ("remove", "Remover da lista")
            if item.state in TERMINAL
            else ("cancel", "Cancelar")
        )
        for key, text in actions:
            command = self.menu.addAction(text)
            command.setEnabled(key != "cancel" or not item.cancel_requested)
            command.triggered.connect(
                lambda checked=False, k=key, uid=item.id: self.requested.emit(uid, k)
            )

    def _primary_action(self):
        if self.menu_button.menu() is None and self.item.state not in TERMINAL:
            self.chosen.emit(self.item_id)
            self.requested.emit(self.item_id, "cancel")

    def _describe(self, item):
        title = (
            item.result.final_output_path.name
            if item.result
            else urlsplit(item.request.url).hostname or "Material"
        )
        self.title.set_name(title)
        profile = (
            item.request.mp3_quality.display_label
            if item.request.content_type == AUDIO
            else item.request.quality
        )
        self.detail.setText(f"{item.request.content_type} · {profile}")
        terminal = item.state in TERMINAL
        command = "Ações" if terminal else "Cancelar"
        self.menu_button.setText(command)
        self.menu_button.setMenu(self.menu if terminal else None)
        self.menu_button.setAccessibleName(
            f"{command} · {title} · {self.detail.text()}"
        )
        self.menu_button.setEnabled(terminal or not item.cancel_requested)
        self.error.setText(item.error or "")
        self.error.setVisible(bool(item.error))
        self.state_color()

    def refresh(self, item):
        previous = self.item
        if self.item_id != item.id:
            self.menu.clear()
            self.item_id = item.id
            if previous.request.content_type != item.request.content_type:
                self.badge.glyph = icon(
                    "audio" if item.request.content_type == AUDIO else "video"
                )
                self.badge.update()
            previous = None
        self.item = item
        if (
            previous is None
            or previous.state != item.state
            or previous.cancel_requested != item.cancel_requested
        ):
            self._describe(item)
        state = STATES[item.state]
        pending_cancel = item.cancel_requested and item.state not in TERMINAL
        if pending_cancel:
            state = "Cancelando…"
        active = item.state not in TERMINAL and item.state != QueueState.WAITING
        percent = (
            item.progress.percent
            if item.progress and item.state == QueueState.DOWNLOADING
            else None
        )
        if percent is not None and active and not pending_cancel:
            state += f" · {percent:.1f}%".replace(".", ",")
            self.progress.setRange(0, 1000)
            self.progress.setValue(round(percent * 10))
            self.progress.show()
        elif active and not pending_cancel:
            self.progress.set_busy(True, motion=self.motion)
        else:
            self.progress.hide()
        self.status.setText(state)
        if item.progress and item.state == QueueState.DOWNLOADING:
            metrics = transfer_details(item.progress)
            self.status.setAccessibleDescription(metrics)
            self.status.setToolTip(metrics)
        else:
            self.status.setAccessibleDescription("")
            self.status.setToolTip("")

    def state_color(self):
        key = {
            QueueState.COMPLETED: "sucesso",
            QueueState.ERROR: "erro",
            QueueState.WAITING: "atencao",
        }.get(self.item.state, "primaria")
        palette = self.status.palette()
        palette.setColor(
            QPalette.ColorRole.WindowText, QColor(self.appearance.colors[key])
        )
        self.status.setPalette(palette)


class QueuePanel(Panel):
    requested = Signal(str, str)
    resume = Signal()
    PAGE_SIZE = 5

    def __init__(self, appearance):
        super().__init__(padding=16)
        self.appearance = appearance
        self.rows = {}
        self.selected_id = None
        self.order = ()
        self.items = ()
        self.page = 0
        header = QHBoxLayout()
        header.addWidget(
            heading(
                appearance,
                "Fila de downloads",
                "Os materiais são processados em ordem. Você pode continuar usando o aplicativo.",
            ),
            1,
        )
        self.count = label("0 itens", appearance, "label", muted=True)
        header.addWidget(self.count)
        self.body.addLayout(header)
        self.retry = action("Fila em espera · Retomar")
        self.retry.clicked.connect(self.resume)
        self.retry.hide()
        self.body.addWidget(self.retry)
        self.empty = Panel(padding=16, tone=QPalette.ColorRole.Window)
        self.empty.body.addWidget(
            heading(
                appearance,
                "Sua fila está vazia",
                "Cole um link acima e escolha Adicionar à fila.",
                "downloads",
            )
        )
        self.body.addWidget(self.empty)
        self.list_layout = QVBoxLayout()
        self.list_layout.setSpacing(7)
        self.body.addLayout(self.list_layout)
        self.pager = QWidget()
        controls = QHBoxLayout(self.pager)
        controls.setContentsMargins(0, 0, 0, 0)
        self.previous = action("Anterior", quiet=True)
        self.previous.setAccessibleName("Página anterior da fila")
        self.previous.clicked.connect(lambda: self.change_page(-1))
        controls.addWidget(self.previous)
        self.range_label = label("", appearance, "small")
        self.range_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        controls.addWidget(self.range_label, 1)
        self.next = action("Próxima", quiet=True)
        self.next.setAccessibleName("Próxima página da fila")
        self.next.clicked.connect(lambda: self.change_page(1))
        controls.addWidget(self.next)
        self.pager.hide()
        self.body.addWidget(self.pager)
        self.small = False
        self.motion = True

    def set_motion(self, enabled):
        self.motion = enabled and windows_allows_motion()
        for row in self.rows.values():
            row.motion = self.motion
            row.refresh(row.item)

    def select(self, key):
        if self.selected_id == key:
            return
        for item_id in (self.selected_id, key):
            if item_id in self.rows:
                row = self.rows[item_id]
                row.selected = item_id == key
                row.update()
        self.selected_id = key

    def display(self, items, blocked):
        order = tuple(item.id for item in items)
        self.items = items
        if order != self.order:
            if self.selected_id not in order:
                self.selected_id = None
            elif self.selected_id in self.rows:
                self.page = order.index(self.selected_id) // self.PAGE_SIZE
            self.count.setText(f"{len(order)} {'item' if len(order) == 1 else 'itens'}")
            self.empty.setVisible(not items)
        self.order = order
        self._display_page()
        self.retry.setVisible(blocked)

    def change_page(self, step):
        self.page += step
        self._display_page(turning=True)
        for index in range(self.list_layout.count()):
            button = self.list_layout.itemAt(index).widget().menu_button
            if button.isEnabled():
                button.setFocus(Qt.FocusReason.TabFocusReason)
                if button.hasFocus():
                    self.select(self.list_layout.itemAt(index).widget().item_id)
                break

    def _display_page(self, *, turning=False):
        total = len(self.order)
        last = max(0, (total - 1) // self.PAGE_SIZE)
        self.page = max(0, min(self.page, last))
        start = self.page * self.PAGE_SIZE
        visible = self.items[start : start + self.PAGE_SIZE]
        ids = {item.id for item in visible}
        # Páginas disjuntas podem ocupar as mesmas linhas. Uma atualização
        # da fila na página atual continua acompanhando os itens pelo UUID.
        if (
            turning
            and len(visible) == len(self.rows)
            and ids.isdisjoint(self.rows)
            and not any(
                row.menu.isVisible() or row.menu_button.isDown()
                for row in self.rows.values()
            )
        ):
            self.rows = {
                item.id: self.list_layout.itemAt(index).widget()
                for index, item in enumerate(visible)
            }
            for item in visible:
                row = self.rows[item.id]
                row.selected = self.selected_id == item.id
                row.refresh(item)
                row.update()
        reordered = False
        restore_index = None
        for key in self.rows.keys() - ids:
            row = self.rows.pop(key)
            if row.menu_button.hasFocus() or row.menu.isVisible():
                restore_index = self.list_layout.indexOf(row)
            self.list_layout.removeWidget(row)
            row.hide()
            row.deleteLater()
        for index, item in enumerate(visible):
            row = self.rows.get(item.id)
            if row is None:
                row = self.rows[item.id] = QueueRow(self.appearance, item, self.motion)
                row.chosen.connect(self.select)
                row.requested.connect(self.requested)
                direction(row.top, self.small)
                row.selected = item.id == self.selected_id
            elif row.item is not item:
                row.refresh(item)
            if self.list_layout.indexOf(row) != index:
                self.list_layout.insertWidget(index, row)
                row.show()
                reordered = True
        if reordered:
            buttons = [self.rows[item.id].menu_button for item in visible]
            buttons.extend((self.previous, self.next))
            for first, second in zip(buttons, buttons[1:]):
                QWidget.setTabOrder(first, second)
        self.pager.setVisible(last > 0)
        if last:
            self.previous.setEnabled(self.page > 0)
            self.next.setEnabled(self.page < last)
            self.range_label.setText(f"{start + 1}–{start + len(visible)} de {total}")
        if restore_index is not None:
            replacement = self.count
            if visible:
                item = visible[min(restore_index, len(visible) - 1)]
                replacement = self.rows[item.id].menu_button
            replacement.setFocus(Qt.FocusReason.OtherFocusReason)

    def compact(self, small):
        if small != self.small:
            self.small = small
            direction(self.pager.layout(), small)
            for row in self.rows.values():
                direction(row.top, small)
