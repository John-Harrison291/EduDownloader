"""Quatro páginas provisórias. Os comandos expostos atendem apenas ao demonstrador."""

from PySide6.QtCore import QPropertyAnimation, Qt, Signal, QSize
from PySide6.QtWidgets import (
    QApplication,
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListView,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
    QHeaderView,
)
from .appearance import DEFAULT_SCALE, SCALES, TOKENS, THEMES, windows_allows_motion
from .catalog import FileModel, KINDS

STATES = {
    "queued": "Na fila",
    "running": "Processando",
    "done": "Concluído",
    "cancelled": "Cancelado",
    "error": "Falhou",
}
DOCUMENTS = ("Amostra.pdf", "Caderno.pdf")


def combo(items):
    control = QComboBox()
    control.addItems(items)
    return control


def form(parent):
    layout = QFormLayout()
    layout.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
    layout.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
    parent.addLayout(layout)
    return layout


def field(layout, name, control):
    label = QLabel(name)
    label.setBuddy(control)
    control.setAccessibleName(name.replace("&", ""))
    layout.addRow(label, control)


class FormPage(QScrollArea):
    def __init__(self):
        super().__init__()
        self.setWidgetResizable(True)
        self.setFrameShape(QScrollArea.Shape.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        body = QWidget()
        body.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.content = QVBoxLayout(body)
        self.content.setContentsMargins(
            TOKENS.margin, TOKENS.margin, TOKENS.margin, TOKENS.margin
        )
        self.content.setSpacing(TOKENS.spacing)
        self.setWidget(body)


class DownloadsPage(FormPage):
    requested = Signal(str)
    cancelled = Signal(int)

    def __init__(self):
        super().__init__()
        fields = form(self.content)
        self.entry = QLineEdit()
        self.entry.setPlaceholderText("Ex.: Aula de história")
        self.entry.setMaxLength(120)
        field(fields, "&Nome da amostra", self.entry)
        self.quality = combo(["720p", "1080p"])
        field(fields, "&Qualidade", self.quality)
        self.start_button = QPushButton("Adicionar à fila")
        self.start_button.clicked.connect(
            lambda: self.requested.emit(self.entry.text().strip())
        )
        self.content.addWidget(self.start_button)
        self.queue = QTableWidget(0, 3)
        self.queue.setHorizontalHeaderLabels(["Amostra", "Andamento", "Estado"])
        self.queue.horizontalHeader().setSectionResizeMode(
            0, QHeaderView.ResizeMode.Stretch
        )
        self.queue.verticalHeader().hide()
        self.queue.setAccessibleName("Fila de downloads simulados")
        self.queue.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.queue.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.queue.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.content.addWidget(self.queue, 1)
        self.cancel_button = QPushButton("Cancelar tarefa selecionada")
        self.cancel_button.setEnabled(False)
        self.cancel_button.clicked.connect(self.cancel_selected)
        self.queue.itemSelectionChanged.connect(self.sync_cancel)
        self.content.addWidget(self.cancel_button)
        self._items = {}
        self.progress = QProgressBar()
        self.progress.setAccessibleName("Progresso da tarefa selecionada")
        self.content.addWidget(self.progress)

    def cancel_selected(self):
        item = self.queue.item(self.queue.currentRow(), 0)
        if item:
            self.cancelled.emit(item.data(Qt.ItemDataRole.UserRole))

    def sync_cancel(self):
        state = self.queue.item(self.queue.currentRow(), 2)
        self.cancel_button.setEnabled(
            bool(state and state.text() in ("Na fila", "Processando"))
        )
        value = self.queue.item(self.queue.currentRow(), 1)
        percent = value.data(Qt.ItemDataRole.UserRole) if value else None
        self.progress.setValue(percent or 0)

    def discard(self, key):
        cell = self._items.pop(key, None)
        if cell is not None:
            self.queue.removeRow(self.queue.row(cell))

    def update_job(self, event):
        if event.id not in self._items:
            row = self.queue.rowCount()
            self.queue.insertRow(row)
            item = QTableWidgetItem(event.label)
            item.setData(Qt.ItemDataRole.UserRole, event.id)
            self._items[event.id] = item
            self.queue.setItem(row, 0, item)
            self.queue.setItem(row, 1, QTableWidgetItem())
            self.queue.setItem(row, 2, QTableWidgetItem())
            if self.queue.currentRow() < 0:
                self.queue.selectRow(row)
        row = self.queue.row(self._items[event.id])
        self.queue.item(row, 1).setData(Qt.ItemDataRole.UserRole, event.percent)
        self.queue.item(row, 1).setText(f"{event.percent}%")
        self.queue.item(row, 2).setToolTip(event.result)
        self.queue.item(row, 2).setText(STATES[event.state])
        self.sync_cancel()


class FilesPage(FormPage):
    def __init__(self, artwork):
        super().__init__()
        self.artwork = artwork
        self.selected_key = None
        self._preview_key = None
        layout = self.content
        fields = form(layout)
        self.search = QLineEdit()
        self.search.setMaxLength(120)
        self.kind = combo(["Todos", *KINDS])
        self.volume = combo(["100", "1000", "10000"])
        self.volume.setCurrentText("1000")
        field(fields, "&Pesquisar", self.search)
        field(fields, "&Tipo de arquivo", self.kind)
        field(fields, "&Quantidade", self.volume)
        self.view = QListView()
        self.view.setAccessibleName("Arquivos de exemplo")
        self.view.setUniformItemSizes(True)
        self.view.setIconSize(
            QSize(TOKENS.thumbnail_size, TOKENS.thumbnail_size * 2 // 3)
        )
        self.view.setTextElideMode(Qt.TextElideMode.ElideMiddle)
        self.view.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.model = FileModel(artwork, self)
        self.view.setModel(self.model)
        layout.addWidget(self.view, 1)
        self.empty = QLabel("Nenhum arquivo encontrado.")
        self.empty.setVisible(False)
        layout.addWidget(self.empty)
        line = QHBoxLayout()
        self.preview = QLabel()
        self.preview.setAccessibleName("Prévia do arquivo")
        self.caption = QLabel("Selecione um arquivo")
        self.caption.setWordWrap(True)
        line.addWidget(self.preview)
        line.addWidget(self.caption, 1)
        layout.addLayout(line)
        self.view.selectionModel().currentChanged.connect(self.display)
        self.search.textChanged.connect(self.filter)
        self.kind.currentTextChanged.connect(self.filter)
        self.volume.currentTextChanged.connect(self.filter)
        self.view.setCurrentIndex(self.model.index(0, 0))

    def display(self, index):
        if not index.isValid():
            self._preview_key = None
            self.preview.clear()
            self.caption.setText("Selecione um arquivo")
            return
        self.selected_key = index.data(Qt.ItemDataRole.UserRole)
        key = (
            self.selected_key,
            self.artwork.icon(self.selected_key).cacheKey(),
            self.devicePixelRatioF(),
        )
        if key != self._preview_key:
            self._preview_key = key
            self.caption.setText(index.data())
            self.preview.setPixmap(
                self.artwork.preview(self.selected_key, self.devicePixelRatioF())
            )

    def filter(self):
        keep = self.selected_key
        scrollbar = self.view.verticalScrollBar()
        position = scrollbar.value()
        self.model.project(
            int(self.volume.currentText()), self.search.text(), self.kind.currentText()
        )
        row = self.model.row_for(keep)
        self.view.setCurrentIndex(self.model.index(row, 0))
        self.selected_key = keep
        scrollbar.setValue(min(position, scrollbar.maximum()))
        self.empty.setVisible(not self.model.rowCount())


class DocumentsPage(FormPage):
    requested = Signal(str)
    cancelled = Signal(int)

    def __init__(self, artwork, motion_allowed):
        super().__init__()
        self.artwork = artwork
        self.motion_allowed = motion_allowed
        self.document = ""
        self._preview_key = None
        self.current_job = None
        self.choose_button = QPushButton("Escolher documento de exemplo…")
        self.choose_button.setIcon(QApplication.style().standardIcon(TOKENS.file_icon))
        self.choose_button.clicked.connect(self.choose)
        self.content.addWidget(self.choose_button)
        self.name = QLabel("Nenhum documento selecionado")
        self.content.addWidget(self.name)
        self.preview = QLabel()
        self.preview.setAccessibleName("Prévia do documento de exemplo")
        self.content.addWidget(self.preview)
        fields = form(self.content)
        self.operation = combo(["Converter", "Extrair páginas"])
        field(fields, "&Operação", self.operation)
        self.advanced = QCheckBox("Mostrar opções avançadas")
        self.content.addWidget(self.advanced)
        self.options = QWidget()
        options_layout = QVBoxLayout(self.options)
        self.keep_order = QCheckBox("Manter ordem das páginas")
        self.keep_order.setChecked(True)
        options_layout.addWidget(self.keep_order)
        self.content.addWidget(self.options)
        self._animation = QPropertyAnimation(self.options, b"maximumHeight", self)
        self._animation.setDuration(TOKENS.motion_ms)
        self._animation.finished.connect(self.finish_expansion)
        self.advanced.toggled.connect(self.expand)
        self.options.hide()
        self.start_button = QPushButton("Processar exemplo")
        self.start_button.clicked.connect(lambda: self.requested.emit(self.document))
        self.cancel_button = QPushButton("Cancelar processamento")
        self.cancel_button.setEnabled(False)
        self.cancel_button.clicked.connect(
            lambda: (
                self.cancelled.emit(self.current_job)
                if self.current_job is not None
                else None
            )
        )
        self.progress = QProgressBar()
        self.progress.setAccessibleName("Progresso do documento")
        self.status = QLabel("Pronto")
        for w in (self.start_button, self.cancel_button, self.progress, self.status):
            self.content.addWidget(w)
        self.content.addStretch()
        self.picker = QDialog(self)
        self.picker.setWindowTitle("Escolher documento de exemplo")
        chooser = QVBoxLayout(self.picker)
        self.choices = combo(DOCUMENTS)
        field(form(chooser), "&Documento", self.choices)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText("Escolher")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Cancelar")
        chooser.addWidget(buttons)
        buttons.accepted.connect(self.picker.accept)
        buttons.rejected.connect(self.picker.reject)
        self.picker.accepted.connect(self.pick)
        self.picker.finished.connect(self.return_from_picker)

    def return_from_picker(self):
        if self.isVisible() and QApplication.activeWindow() in (
            self.picker,
            self.window(),
        ):
            self.window().activateWindow()
            self.choose_button.setFocus(Qt.FocusReason.PopupFocusReason)

    def choose(self):
        if self.document:
            self.choices.setCurrentText(self.document)
        self.picker.open()

    def pick(self):
        self.document = self.choices.currentText()
        self.name.setText(self.document)
        self.refresh_preview()

    def refresh_preview(self):
        index = DOCUMENTS.index(self.document)
        key = index, self.artwork.icon(index).cacheKey(), self.devicePixelRatioF()
        if key != self._preview_key:
            self._preview_key = key
            self.preview.setPixmap(
                self.artwork.preview(index, self.devicePixelRatioF())
            )

    def expand(self, opened):
        self._animation.stop()
        start = self.options.height() if self.options.isVisible() else 0
        focus = self.focusWidget()
        if not opened and focus and self.options.isAncestorOf(focus):
            self.advanced.setFocus()
        if self.motion_allowed() and windows_allows_motion() and self.isVisible():
            self.options.setMaximumHeight(start)
            self.options.show()
            self._animation.setStartValue(start)
            self._animation.setEndValue(
                self.options.sizeHint().height() if opened else 0
            )
            self._animation.start()
        else:
            self.finish_expansion()

    def finish_expansion(self):
        self._animation.stop()
        self.options.setVisible(self.advanced.isChecked())
        self.options.setMaximumHeight(16777215)

    def update_job(self, event):
        if event.id != self.current_job:
            return
        self.progress.setValue(event.percent)
        self.status.setText(event.result or STATES[event.state])
        active = event.state in ("queued", "running")
        self.cancel_button.setEnabled(active)
        self.start_button.setEnabled(not active)


class SettingsPage(FormPage):
    def __init__(self):
        super().__init__()
        group = QGroupBox("Aparência e movimento")
        self.content.addWidget(group)
        fields = form(QVBoxLayout(group))
        self.theme = combo(THEMES.keys())
        self.text_scale = combo([f"{percent}%" for percent in SCALES])
        self.text_scale.setCurrentText(f"{DEFAULT_SCALE}%")
        field(fields, "&Tema", self.theme)
        field(fields, "Tamanho do &texto", self.text_scale)
        self.animations = QCheckBox("Permitir animações discretas")
        self.animations.setChecked(True)
        fields.addRow(self.animations)
        self.notifications = QCheckBox("Mostrar avisos de conclusão")
        self.notifications.setChecked(True)
        self.content.addWidget(self.notifications)
        self.content.addStretch()
