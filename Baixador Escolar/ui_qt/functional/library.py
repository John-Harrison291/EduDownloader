"""Biblioteca persistente de materiais locais, com tabela virtual e prévia."""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from functools import partial
from pathlib import Path
from threading import Event

from PySide6.QtCore import QAbstractTableModel, QModelIndex, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QImage, QPalette, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QComboBox,
    QFileDialog,
    QHeaderView,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QSizePolicy,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from ..components import label, style_view
from ..components import FormPage
from . import library_services as service
from .widgets import Badge, Panel, action, direction, heading, icon


def modified(entry):
    try:
        return datetime.fromtimestamp(entry.modified_timestamp).strftime(
            "%d/%m/%Y %H:%M"
        )
    except (OSError, ValueError, OverflowError):
        return "Data indisponível"


class LibraryModel(QAbstractTableModel):
    columns = ("Nome", "Tipo", "Tamanho", "Modificado")

    def __init__(self, parent=None):
        super().__init__(parent)
        self.entries = ()
        self.rows_by_path = {}
        self.icons = {
            category: icon(symbol) for category, symbol in service.FILE_ICONS.items()
        }

    def replace(self, projection):
        self.beginResetModel()
        self.entries, self.rows_by_path = projection
        self.endResetModel()

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.entries)

    def columnCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.columns)

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if (
            role == Qt.ItemDataRole.DisplayRole
            and orientation == Qt.Orientation.Horizontal
            and 0 <= section < len(self.columns)
        ):
            return self.columns[section]
        return None

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid() or index.row() >= len(self.entries):
            return None
        entry = self.entries[index.row()]
        if role == Qt.ItemDataRole.ToolTipRole:
            return entry.name
        if role == Qt.ItemDataRole.DecorationRole and index.column() == 0:
            return self.icons[entry.category]
        if role in (Qt.ItemDataRole.DisplayRole, Qt.ItemDataRole.AccessibleTextRole):
            if index.column() == 0:
                return entry.name
            if index.column() == 1:
                return entry.suffix[1:].upper()
            if index.column() == 2:
                return service.size_text(entry)
            return modified(entry)
        return None


class LibraryJobs:
    """Uma tarefa ativa e uma substituta por tipo, sem widgets nos workers."""

    def __init__(self, parent):
        self.pool = ThreadPoolExecutor(
            max_workers=3, thread_name_prefix="biblioteca-qt"
        )
        self.active = {}
        self.pending = {}
        self.closed = False
        self.timer = QTimer(parent, interval=16)
        self.timer.timeout.connect(self.collect)

    def cancel(self, key):
        self.pending.pop(key, None)
        if key in self.active:
            future, event, _, _ = self.active[key]
            event.set()
            future.cancel()

    def request(self, key, run, accept, fail):
        if self.closed:
            return
        self.cancel(key)
        self.pending[key] = (run, accept, fail)
        if key not in self.active:
            self.start(key)
        self.timer.start()

    def start(self, key):
        run, accept, fail = self.pending.pop(key)
        event = Event()
        self.active[key] = (self.pool.submit(run, event), event, accept, fail)

    def collect(self):
        for key, (future, event, accept, fail) in tuple(self.active.items()):
            if not future.done():
                continue
            del self.active[key]
            if not event.is_set():
                try:
                    value = future.result()
                except Exception as exc:
                    fail(str(exc) if isinstance(exc, service.LocalFilesError) else "")
                else:
                    accept(value)
            if key in self.pending and key not in self.active:
                self.start(key)
        if not self.active:
            self.timer.stop()

    def begin_close(self):
        if not self.closed:
            self.closed = True
            self.timer.stop()
            for key in tuple(self.active):
                self.cancel(key)
            self.pool.shutdown(wait=False, cancel_futures=True)

    @property
    def stopped(self):
        return self.closed and all(task[0].done() for task in self.active.values())


class PreviewImage(QLabel):
    def __init__(self):
        super().__init__()
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setTextFormat(Qt.TextFormat.PlainText)
        self.setWordWrap(True)
        self.setMinimumHeight(124)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.setAccessibleName("Prévia do material")
        self.setBackgroundRole(QPalette.ColorRole.AlternateBase)
        self.setAutoFillBackground(True)
        self.source = QImage()

    def message(self, text):
        self.source = QImage()
        self.setText(text)
        self.setAccessibleDescription(text)

    def display(self, result):
        if not result.rgba:
            self.message(result.text or result.message or "Prévia indisponível.")
            return
        self.source = QImage(
            result.rgba,
            result.width,
            result.height,
            result.width * 4,
            QImage.Format.Format_RGBA8888,
        ).copy()
        self.setAccessibleDescription("Prévia visual do material selecionado")
        self.fit()

    def fit(self):
        if not self.source.isNull():
            ratio = self.devicePixelRatioF()
            size = QSize(max(1, round((self.width() - 12) * ratio)), round(152 * ratio))
            pixmap = QPixmap.fromImage(
                self.source.scaled(
                    size,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
            )
            pixmap.setDevicePixelRatio(ratio)
            self.setPixmap(pixmap)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.fit()


class LibraryPage(FormPage):
    preview_text = Signal(object, object)

    def __init__(self, appearance, profile, destination, forward):
        super().__init__()
        self.setAccessibleName("Meus arquivos")
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.appearance = appearance
        self.profile = Path(profile)
        self.destination = Path(destination)
        self.directory = self.destination
        self.forward = forward
        self.preview_text.connect(
            self._show_text_preview, Qt.ConnectionType.QueuedConnection
        )
        self.previews = service.LibraryPreviews(profile, self.preview_text.emit)
        self.jobs = LibraryJobs(self)
        self.snapshot = ()
        self.selected = None
        self._projecting = False
        self.folders = ()
        self.loaded = False
        self.scanning = False
        self.started = False
        self.picker = None
        self.widget().setBackgroundRole(QPalette.ColorRole.Window)
        self.panel = QWidget()
        self.panel.setMaximumWidth(1320)
        center = QHBoxLayout()
        center.setContentsMargins(0, 0, 0, 0)
        center.addStretch(1)
        center.addWidget(self.panel, 1000)
        center.addStretch(1)
        self.content.setContentsMargins(0, 0, 0, 0)
        self.content.addLayout(center)
        self.content.addStretch()
        self.column = QVBoxLayout(self.panel)
        self.column.setSpacing(12)
        self.column.addWidget(
            heading(
                appearance,
                "Meus arquivos",
                "Encontre, visualize e prepare seus materiais de aula.",
                role="hero",
            )
        )
        self._folder_bar()
        self._toolbar()
        self._browser()
        self._selection()
        appearance.scaleChanged.connect(self.reflow)
        QApplication.instance().focusChanged.connect(self._focus_changed)
        self.reflow()

    def _folder_bar(self):
        bar = Panel(padding=12)
        self.folder_row = QHBoxLayout()
        name = QHBoxLayout()
        name.addWidget(Badge("files", 36))
        copy = QVBoxLayout()
        copy.addWidget(label("Pasta atual", self.appearance, "small", muted=True))
        self.folder_name = label("", self.appearance, "strong")
        self.folder_name.setSizePolicy(
            QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred
        )
        copy.addWidget(self.folder_name)
        name.addLayout(copy, 1)
        self.folder_row.addLayout(name, 1)
        self.change_button = action("Alterar pasta", "files")
        self.initial_focus = self.change_button
        self.change_button.clicked.connect(self.choose_folder)
        self.refresh_button = action("Atualizar arquivos")
        self.refresh_button.clicked.connect(self.refresh)
        self.favorite_button = action("Favoritar")
        self.favorite_button.clicked.connect(self.toggle_favorite)
        for button in (self.favorite_button, self.change_button, self.refresh_button):
            self.folder_row.addWidget(button)
        bar.body.addLayout(self.folder_row)
        self.column.addWidget(bar)
        self.favorites = QComboBox()
        self.favorites.addItem("Pastas favoritas")
        self.favorites.setAccessibleName("Abrir uma pasta favorita")
        self.favorites.setMinimumContentsLength(18)
        self.favorites.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
        )
        self.favorites.activated.connect(self._choose_favorite)
        self.column.addWidget(self.favorites, 0, Qt.AlignmentFlag.AlignLeft)

    def _toolbar(self):
        self.toolbar = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Pesquisar arquivos")
        self.search.setAccessibleName("Pesquisar arquivos")
        self.search.setClearButtonEnabled(True)
        self.search.addAction(icon("search"), QLineEdit.ActionPosition.LeadingPosition)
        self.kind = QComboBox()
        self.kind.addItems(service.CATEGORIES)
        self.kind.setAccessibleName("Filtrar por tipo")
        self.filter_bar = QWidget()
        self.filter_bar.setAccessibleName("Filtrar por tipo")
        filters = QHBoxLayout(self.filter_bar)
        filters.setContentsMargins(0, 0, 0, 0)
        filters.setSpacing(3)
        self.filter_group = QButtonGroup(self)
        for index, title in enumerate(service.CATEGORIES):
            chip = action(title, quiet=True)
            chip.setCheckable(True)
            chip.setChecked(index == 0)
            chip.setAccessibleName(f"Filtrar por tipo · {title}")
            self.filter_group.addButton(chip, index)
            filters.addWidget(chip)
        self.filter_group.idClicked.connect(self.kind.setCurrentIndex)
        self.kind.currentIndexChanged.connect(
            lambda i: self.filter_group.button(i).setChecked(True)
        )
        self.order = QComboBox()
        self.order.addItems(service.SORT)
        self.order.setAccessibleName("Ordenar arquivos")
        self.toolbar.addWidget(self.search, 1)
        self.toolbar.addWidget(self.filter_bar)
        self.toolbar.addWidget(self.kind)
        self.toolbar.addWidget(self.order)
        self.column.addLayout(self.toolbar)
        self.search.textChanged.connect(self.project)
        self.kind.currentIndexChanged.connect(self.project)
        self.order.currentIndexChanged.connect(self.project)
        self.status = label("", self.appearance, "small", muted=True)
        self.status.setAccessibleName("Estado da biblioteca")
        self.column.addWidget(self.status)

    def _browser(self):
        self.browser = QHBoxLayout()
        left = Panel(padding=8)
        self.view = QTableView()
        style_view(self.view, "Lista de arquivos")
        self.view.setMinimumHeight(218)
        self.view.setSizePolicy(
            QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Expanding
        )
        self.model = LibraryModel(self.view)
        self.view.setModel(self.model)
        header = self.view.horizontalHeader()
        header.setStretchLastSection(False)
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.Fixed)
        self.view.selectionModel().currentRowChanged.connect(self._selection)
        self.view.doubleClicked.connect(lambda _: self.run_action("open"))
        left.body.addWidget(self.view)
        self.count = label("", self.appearance, "small", muted=True)
        left.body.addWidget(self.count)
        right = Panel(padding=16)
        self.preview = PreviewImage()
        self.preview_title = label("", self.appearance, "strong")
        self.preview_title.setSizePolicy(
            QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred
        )
        self.details = label("", self.appearance, "small", muted=True)
        for widget in (self.preview, self.preview_title, self.details):
            right.body.addWidget(widget)
        self.tool_buttons = {}
        for key, title in service.ROUTE_LABELS.items():
            button = action(title, "forward")
            button.clicked.connect(partial(self.run_action, key))
            self.tool_buttons[key] = button
            right.body.addWidget(button)
        self.open_actions = QHBoxLayout()
        self.open_file = action("Abrir arquivo", quiet=True)
        self.reveal = action("Abrir pasta", quiet=True)
        self.open_file.clicked.connect(partial(self.run_action, "open"))
        self.reveal.clicked.connect(partial(self.run_action, "reveal"))
        self.open_actions.addWidget(self.open_file)
        self.open_actions.addWidget(self.reveal)
        right.body.addLayout(self.open_actions)
        right.body.addStretch()
        self.browser.addWidget(left, 7)
        self.browser.addWidget(right, 3)
        self.column.addLayout(self.browser)

    def _focus_changed(self, previous, current):
        if current is not None and self.widget().isAncestorOf(current):
            self.ensureWidgetVisible(current, 3, 4)

    def reflow(self):
        unit = self.appearance.font().pointSizeF() / 10.5
        margin = min(48, max(12, self.viewport().width() // 25))
        self.column.setContentsMargins(margin, 18, margin, 24)
        width = (self.viewport().width() - 2 * margin) / unit
        direction(self.folder_row, width < 630)
        direction(self.toolbar, width < 470)
        chips = width >= 855
        previous = QApplication.focusWidget()
        self.kind.setVisible(not chips)
        self.filter_bar.setVisible(chips)
        if previous is self.kind and chips:
            self.filter_group.checkedButton().setFocus()
        elif (
            previous is not None
            and self.filter_bar.isAncestorOf(previous)
            and not chips
        ):
            self.kind.setFocus()
        direction(self.browser, width < 820)
        direction(self.open_actions, width < 360 or 820 <= width < 1000)
        for col, minimum in ((1, 350), (2, 470), (3, 660)):
            self.view.setColumnHidden(col, width < minimum)
        for col, size in ((1, 70), (2, 105), (3, 158)):
            self.view.setColumnWidth(col, round(size * unit))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "browser"):
            self.reflow()

    def showEvent(self, event):
        super().showEvent(event)
        if not self.started:
            self.started = True
            self._load_favorites()
            self.refresh()
        focus = self.focusWidget()
        if focus is not None:
            self.ensureWidgetVisible(focus, 3, 4)

    def choose_folder(self):
        if self.picker is not None or self.jobs.closed:
            return
        dialog = QFileDialog(self, "Escolha uma pasta local", str(self.directory))
        self.picker = dialog
        dialog.setFileMode(QFileDialog.FileMode.Directory)
        dialog.setOption(QFileDialog.Option.ShowDirsOnly)
        dialog.setOption(QFileDialog.Option.DontResolveSymlinks)
        dialog.fileSelected.connect(self.set_directory)
        dialog.finished.connect(self._picker_closed)
        dialog.open()

    def _picker_closed(self, _result):
        self.picker.deleteLater()
        self.picker = None

    def set_directory(self, path):
        self._scan(Path(path))

    def refresh(self):
        self._scan(self.directory)

    def _scan(self, directory):
        self.scanning = True
        default = self.destination
        self._actions_enabled()
        self.status.setText("Atualizando arquivos…")
        self.jobs.request(
            "scan",
            lambda _: service.scan(directory, default),
            partial(self._scanned, directory),
            self._scan_error,
        )

    def _scanned(self, directory, snapshot):
        self.scanning = False
        if directory != self.directory:
            self.jobs.cancel("preview")
            self.jobs.cancel("action")
            self.model.replace(((), {}))
            self._selection()
        self.directory = directory
        self.folder_name.setText(directory.name or str(directory))
        self.folder_name.setToolTip(str(directory))
        self.folder_name.setAccessibleDescription(str(directory))
        self.loaded = True
        self.snapshot = snapshot
        self._update_favorite_button()
        self.project()

    def _scan_error(self, text):
        self.scanning = False
        self._actions_enabled()
        self.status.setText(text or "Não foi possível ler a pasta selecionada.")
        self._update_favorite_button()

    def project(self, *_args):
        if not self.loaded:
            return
        args = (
            self.snapshot,
            self.kind.currentText(),
            self.search.text(),
            self.order.currentText(),
        )
        self.jobs.request(
            "project",
            lambda _: service.project(*args),
            self._projected,
            lambda _: self.status.setText("Não foi possível organizar os arquivos."),
        )

    def _projected(self, projection):
        selected = self.selected
        scroll = self.view.verticalScrollBar()
        position = scroll.value()
        self._projecting = True
        try:
            self.model.replace(projection)
            row = self.model.rows_by_path.get(selected.path, -1) if selected else -1
            if self.model.entries:
                self.view.setCurrentIndex(self.model.index(max(0, row), 0))
                if row >= 0:
                    scroll.setValue(position)
        finally:
            self._projecting = False
        self._selection()
        self.status.setText(
            ""
            if self.model.entries
            else (
                "Nenhum arquivo corresponde aos filtros."
                if self.snapshot
                else "A pasta ainda não contém materiais compatíveis."
            )
        )

    def _selection(self, *_args):
        if self._projecting:
            return
        index = self.view.currentIndex()
        entry = self.model.entries[index.row()] if index.isValid() else None
        n = self.model.rowCount()
        self.count.setText(
            f"{n} {'arquivo' if n == 1 else 'arquivos'} · "
            + ("1 selecionado" if entry else "Nenhum selecionado")
        )
        # Ordenar ou filtrar reutiliza a mesma entrada do snapshot. Uma nova
        # varredura cria entradas novas e revalida a prévia, inclusive em cache.
        if entry is not None and entry is self.selected:
            self._actions_enabled()
            return
        self.jobs.cancel("preview")
        self.jobs.cancel("action")
        self.selected = entry
        self.document_text = ""
        self.preview_title.setText(
            entry.name if entry else "Nenhum arquivo selecionado"
        )
        self.details.setText(
            f"{entry.suffix[1:].upper()} · {service.size_text(entry)}\nModificado em {modified(entry)}"
            if entry
            else ""
        )
        self._actions_enabled()
        if entry is None:
            self.preview.message("Selecione um arquivo para ver a prévia.")
            return
        self.preview.message("Carregando prévia…")
        self.jobs.request(
            "preview",
            partial(self.previews.read, entry, self.directory),
            self.preview.display,
            lambda _: self.preview.message(
                "Prévia indisponível. Tente abrir o arquivo."
            ),
        )

    def _show_text_preview(self, cancel, result):
        active = self.jobs.active.get("preview")
        if active and active[1] is cancel and not cancel.is_set():
            self.document_text = result.text
            self.preview.message(result.text + "\n\nPreparando a prévia visual…")

    def _actions_enabled(self):
        tools = service.compatible_tools(self.selected) if self.selected else ()
        ready = self.selected is not None and self.loaded and not self.scanning
        self.open_file.setEnabled(ready)
        self.reveal.setEnabled(ready)
        for key, button in self.tool_buttons.items():
            button.setVisible(key in tools)
            primary = bool(tools and key == tools[0])
            role = "primary" if primary else "secondary"
            if button.property("buttonRole") != role:
                button.setProperty("buttonRole", role)
                button.setIcon(icon("forward", primary))
            button.setEnabled(ready)

    def run_action(self, key, *_):
        if (
            self.selected is None
            or not self.loaded
            or self.jobs.closed
            or "action" in self.jobs.active
        ):
            return
        entry, directory = self.selected, self.directory

        def applied(path):
            if key in service.ROUTE_LABELS:
                if not self.isVisible():
                    return
                if self.forward(key, path) is False:
                    self.status.setText("A ferramenta está ocupada.")
                elif (
                    key == "documents_pdf"
                    and entry.suffix.casefold() in (".docx", ".odt")
                    and (
                        "preview" in self.jobs.active or "preview" in self.jobs.pending
                    )
                ):
                    self.jobs.cancel("preview")
                    self.preview.message(
                        self.document_text
                        or "Prévia interrompida ao abrir a ferramenta."
                    )
            else:
                self.status.setText(
                    "Material aberto."
                    if key == "open"
                    else "Pasta aberta no Explorador."
                )

        self.jobs.request(
            "action",
            lambda _: service.apply_action(key, entry, directory),
            applied,
            lambda msg: self.status.setText(
                msg or "O material está indisponível. Atualize os arquivos."
            ),
        )

    def _load_favorites(self):
        profile = self.profile
        self.jobs.request(
            "favorites",
            lambda _: service.read_favorites(profile),
            self._favorites_loaded,
            lambda _: self.status.setText("Não foi possível ler as pastas favoritas."),
        )

    def _favorites_loaded(self, folders):
        self.folders = folders
        self.favorites.clear()
        self.favorites.addItem("Pastas favoritas")
        for path in folders:
            self.favorites.addItem(path, path)
        self.favorites.setEnabled(bool(folders))
        self._update_favorite_button()

    def _update_favorite_button(self):
        selected_key = service.favorite_folder_comparison_key(self.directory)
        marked = any(
            service.favorite_folder_comparison_key(f) == selected_key
            for f in self.folders
        )
        self.favorite_button.setText("Remover dos favoritos" if marked else "Favoritar")
        self.favorite_button.setAccessibleName(
            "Remover pasta atual dos favoritos" if marked else "Favoritar pasta atual"
        )
        self.favorite_button.setEnabled(
            (self.loaded or marked) and "favorites" not in self.jobs.active
        )

    def toggle_favorite(self):
        directory, profile = self.directory, self.profile
        self.favorite_button.setEnabled(False)

        def failed(text):
            self.status.setText(
                text or "Não foi possível atualizar as pastas favoritas."
            )
            self._update_favorite_button()

        self.jobs.request(
            "favorites",
            lambda _: service.toggle_favorite(profile, directory),
            self._favorites_loaded,
            failed,
        )

    def _choose_favorite(self, index):
        path = self.favorites.itemData(index)
        if path:
            self.set_directory(path)

    def begin_close(self):
        self.jobs.begin_close()
        if self.picker is not None:
            self.picker.reject()

    @property
    def stopped(self):
        return self.jobs.stopped

    def wait_closed(self):
        self.begin_close()
        self.jobs.pool.shutdown(wait=True)
        self.previews.close()
