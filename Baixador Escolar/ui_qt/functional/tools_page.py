"""Formulários persistentes das ferramentas locais."""

from dataclasses import dataclass
from pathlib import Path, PureWindowsPath
from pdf_page_selection import InvalidPageSelectionError, page_ranges
from utils import format_size

from PySide6.QtCore import QSignalBlocker, Qt
from PySide6.QtWidgets import (
    QAbstractButton,
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QGridLayout,
    QHBoxLayout,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QProgressBar,
    QSizePolicy,
    QSpinBox,
    QDoubleSpinBox,
    QVBoxLayout,
    QWidget,
)

from ..components import FileArea, Notice, announce, label
from .tools_config import DEFAULT_QUALITY, OPTION_LABELS, OPTIONS, QUALITIES, TOOLS
from .tools_preview import PreviewCanvas, Thumbnails
from .tools_widgets import MaterialPage, ToolPanel
from .widgets import action, confirm, direction, group, heading


@dataclass(frozen=True)
class Job:
    route: str
    paths: tuple
    rotations: tuple
    output: Path
    selection: str
    options: dict


class ToolPage(MaterialPage):
    def __init__(self, workspace, route, appearance, back, navigate):
        self.route = route
        self.spec = TOOLS[route]
        super().__init__(appearance, self.spec.title)
        self.workspace = workspace
        self.navigate = navigate
        self.initial_focus = action("Voltar", "back", quiet=True)
        self.initial_focus.setAccessibleDescription("Voltar à página de origem")
        self.initial_focus.clicked.connect(back)
        self.header = QHBoxLayout()
        self.header.addWidget(self.initial_focus, 0, Qt.AlignmentFlag.AlignLeft)
        self.column.addLayout(self.header)
        self.built = False
        self.paths = []
        self.rotations = []
        self.preview_index = self.total = self.generation = 0
        self.document_pages = 0
        self.result = None
        self.busy = False
        self.multi = route in ("merge", "images_pdf", "organize")
        self.controls = {}
        self.rows = []
        self.picker = None
        self.merge_details = {}

    def build(self):
        if self.built:
            return
        self.built = True
        self.column.setSpacing(12)
        self.header.addWidget(
            heading(
                self.appearance,
                self.spec.title,
                self.spec.description,
                self.spec.symbol,
                role="hero",
            ),
            1,
        )
        self.split = QHBoxLayout()
        self.split.setSpacing(16)
        self.form = ToolPanel(padding=14)
        side = ToolPanel(tone=self.palette().ColorRole.AlternateBase)
        self.side = side
        editor = QWidget()
        editor.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        fields = QVBoxLayout(editor)
        fields.setContentsMargins(0, 0, 0, 0)
        fields.setSpacing(12)
        self.actions_panel = ToolPanel(padding=12)
        self.form.body.setSpacing(7)
        self.actions_panel.body.setSpacing(8)
        fields.addWidget(self.form)
        fields.addWidget(self.actions_panel)
        self.form.setSizePolicy(
            QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred
        )
        side.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.split.addWidget(editor, 11, Qt.AlignmentFlag.AlignTop)
        self.split.addWidget(side, 10, Qt.AlignmentFlag.AlignTop)
        self.column.addLayout(self.split)
        self._build_inputs()
        self._build_options()
        self._build_output()
        self._build_status()
        self._build_preview()
        self.apply_preferences(self.workspace.preferences)
        self.sync_mark()
        self.fit_sources()
        self.reflow()
        if not self.workspace.preferences_ready or self.workspace.failure:
            self.set_preparing(
                self.workspace.failure or "Carregando as preferências da ferramenta…"
            )

    def set_preparing(self, message):
        ready = not message
        self.form.setEnabled(ready)
        for control in self.output_controls:
            control.setEnabled(ready)
        self.run_button.setEnabled(ready)
        if message:
            self.status.set_message(
                "erro" if self.workspace.failure else "primaria", message
            )
            self.status.show()
        else:
            self.status.hide()
            self.sync_mark()

    def _row(self, layout, *, stack_below=384):
        box = QHBoxLayout()
        box.setSpacing(7)
        layout.addLayout(box)
        self.rows.append((box, stack_below))
        return box

    def _build_inputs(self):
        body = self.form.body
        body.addWidget(
            label(
                "Arquivos de origem" if self.multi else "Arquivo de origem",
                self.appearance,
                "section",
            )
        )
        self.choose = FileArea(self.spec.source)
        self.empty_drop_height = self.choose.minimumHeight()
        self.choose.filesDropped.connect(self.set_sources)
        self.choose.clicked.connect(self.pick_sources)
        body.addWidget(self.choose)
        self.selected_name = label(
            "Nenhum arquivo selecionado.", self.appearance, muted=True
        )
        if self.multi:
            body.addWidget(self.selected_name)
        self.list = QListWidget()
        self.list.setAccessibleName("Arquivos na ordem de saída")
        self.list.setTextElideMode(Qt.TextElideMode.ElideMiddle)
        self.list.currentRowChanged.connect(self.row_changed)
        if self.multi and self.route != "organize":
            self.list.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
            self.list.model().rowsMoved.connect(self.reordered)
        body.addWidget(self.list)
        actions = self._row(body)
        self.source_actions = []
        if self.multi and self.route != "organize":
            for title, offset in (("Subir", -1), ("Descer", 1)):
                control = action(title)
                control.clicked.connect(
                    lambda checked=False, delta=offset: self.move(delta)
                )
                actions.addWidget(control)
                self.source_actions.append(control)
        elif not self.multi:
            actions.addWidget(self.selected_name, 1)
        remove = action("Limpar PDFs" if self.route == "organize" else "Remover")
        remove.clicked.connect(self.remove_selected)
        actions.addWidget(remove)
        if self.multi:
            actions.addStretch()
        self.remove = remove
        self.source_actions.append(remove)
        remove.setEnabled(False)
        if self.route == "images_pdf":
            rotation = self._row(body)
            for title, angle in (("Girar à esquerda", -90), ("Girar à direita", 90)):
                turn = action(title)
                turn.clicked.connect(
                    lambda checked=False, degrees=angle: self.rotate(degrees)
                )
                rotation.addWidget(turn)
                self.source_actions.append(turn)
            rotation.addStretch()

    def _build_options(self):
        body = self.form.body
        route = self.route
        if route in ("extract", "pdf_images"):
            if route == "pdf_images":
                self.all_pages = QCheckBox("Todas as páginas")
                self.all_pages.setChecked(True)
                body.addWidget(self.all_pages)
            self.expression = QLineEdit()
            self.expression.setMaxLength(2048)
            self.expression.setPlaceholderText("Ex.: 1-3,5,8")
            body.addWidget(
                group(
                    self.appearance,
                    "Páginas para extrair"
                    if route == "extract"
                    else "Intervalo de páginas",
                    self.expression,
                )
            )
            self.expression.textChanged.connect(self.sync_mark)
            self.selection_summary = label("", self.appearance, "small")
            body.addWidget(self.selection_summary)
            if route == "pdf_images":
                self.expression.setEnabled(False)
                self.all_pages.toggled.connect(
                    lambda all_: self.expression.setEnabled(not all_)
                )
                self.all_pages.toggled.connect(self.sync_mark)
        prefixes = {
            "images_pdf": "images_",
            "poster": "poster_",
            "pdf_images": "pdf_images_",
        }
        self.option_grid = QGridLayout()
        self.option_fields = []
        if route in prefixes:
            body.addLayout(self.option_grid)
            for key, values in OPTIONS.items():
                if key.startswith(prefixes[route]):
                    control = QComboBox()
                    control.addItems(values)
                    self.controls[key] = control
                    self.option_fields.append(
                        group(self.appearance, OPTION_LABELS[key], control)
                    )
                    self.option_grid.addWidget(self.option_fields[-1])
                    control.currentTextChanged.connect(
                        lambda value, name=key: self.option_changed(name, value)
                    )
        if route == "poster":
            from .poster_editor import PosterControls

            self.crop_marks = QCheckBox("Incluir marcas de corte")
            self.controls["poster_crop_marks"] = self.crop_marks
            self.crop_marks.toggled.connect(
                lambda value: self.option_changed("poster_crop_marks", value)
            )
            self.poster = PosterControls(self)
            self.poster_stamp = None
        if route == "organize":
            from .organizer import Organizer

            self.organizer = Organizer(self)
        if route == "audio":
            self.mode = QComboBox()
            self.mode.addItems(("Vídeo inteiro", "Apenas um trecho"))
            body.addWidget(group(self.appearance, "Parte do vídeo", self.mode))
            self.segment_box = QWidget()
            times = QHBoxLayout(self.segment_box)
            times.setContentsMargins(0, 0, 0, 0)
            self.rows.append((times, 384))
            self.start_time, self.end_time = QLineEdit("00:00"), QLineEdit()
            self.end_time.setPlaceholderText("MM:SS")
            for title, field in (("Início", self.start_time), ("Fim", self.end_time)):
                field.setMaxLength(16)
                times.addWidget(group(self.appearance, title, field))
            body.addWidget(self.segment_box)
            self.segment_box.hide()
            self.mode.currentIndexChanged.connect(
                lambda i: self.segment_box.setVisible(i == 1)
            )
            self.quality = QComboBox()
            self.quality.addItems(QUALITIES)
            self.quality.setCurrentText(DEFAULT_QUALITY)
            body.addWidget(group(self.appearance, "Qualidade MP3", self.quality))

    def _build_output(self):
        body = self.actions_panel.body
        compact = self.route in ("poster", "images_pdf", "audio")
        self.destination = self._row(body, stack_below=450 if compact else 660)
        self.output_controls = []
        if self.spec.output_suffix:
            self.name = QLineEdit()
            self.output_controls.append(self.name)
            self.name.setMaxLength(255)
            self.destination.addWidget(
                group(self.appearance, "Nome do arquivo de saída", self.name), 2
            )
        self.folder = QLineEdit()
        self.folder.setPlaceholderText("Escolha a pasta para salvar")
        self.folder.setMinimumWidth(0)
        pick = action("Escolher pasta…", "files")
        self.output_controls.extend((self.folder, pick))
        pick.clicked.connect(self.pick_destination)
        entry = QWidget()
        row = QHBoxLayout(entry)
        row.setContentsMargins(0, 0, 0, 0)
        row.addWidget(self.folder, 1)
        row.addWidget(pick)
        self.rows.append((row, 384))
        self.destination.addWidget(
            group(self.appearance, "Pasta de destino", entry, self.folder), 3
        )
        self.run_button = action(self.spec.command, primary=True)
        self.run_button.clicked.connect(self.submit)
        self.actions_panel.body.addWidget(self.run_button)

    def _build_help(self):
        route = self.route
        body = self.side.body
        body.addWidget(heading(self.appearance, self.spec.help_title, symbol="tips"))
        body.addWidget(label(self.spec.help, self.appearance, "small", muted=True))
        if route in ("documents_pdf", "audio", "pdf_word"):
            self.components_button = action(
                "Componentes e atualizações", "settings", quiet=True
            )
            self.components_button.clicked.connect(lambda: self.navigate("components"))
            body.addWidget(self.components_button)
        if route == "documents_pdf":
            self.capacity = label("", self.appearance, "small")
            body.addWidget(self.capacity)

    def _build_preview(self):
        route = self.route
        body = self.side.body
        body.setSpacing(7)
        if route == "poster":
            from .poster_editor import Mosaic

            self.mosaic = Mosaic(self.poster)
            self.mosaic.hide()
            body.addWidget(self.mosaic)
        if route == "organize":
            body.addWidget(self.organizer)
        self.preview = PreviewCanvas()
        self.preview.zoomRequested.connect(self.wheel_zoom)
        self.preview.hide()
        body.addWidget(self.preview)
        self.preview_info = label("", self.appearance, "small")
        self.preview_info.setTextFormat(Qt.TextFormat.PlainText)
        body.addWidget(self.preview_info)
        self.analysis_info = label("", self.appearance, "small", muted=True)
        self.analysis_info.setVisible(route == "images_pdf")
        body.addWidget(self.analysis_info)
        self.nav_preview = QWidget()
        nav = QHBoxLayout(self.nav_preview)
        nav.setContentsMargins(0, 0, 0, 0)
        self.page_number = QSpinBox()
        self.page_number.setAccessibleName("Ir para a página da prévia")
        self.page_number.setKeyboardTracking(False)
        self.page_number.valueChanged.connect(lambda page: self.goto_preview(page - 1))
        for text, step in (("‹", -1), ("›", 1)):
            control = action(text)
            control.setAccessibleName(
                "Prévia anterior" if step < 0 else "Próxima prévia"
            )
            control.setToolTip(control.accessibleName())
            control.clicked.connect(
                lambda checked=False, delta=step: self.change_preview(delta)
            )
            nav.addWidget(control)
            if step < 0:
                nav.addWidget(self.page_number, 1)
        self.nav_preview.hide()
        body.addWidget(self.nav_preview)
        self.zoom_box = QWidget()
        zoom_row = QHBoxLayout(self.zoom_box)
        zoom_row.setContentsMargins(0, 0, 0, 0)
        zoom_row.addWidget(
            label(
                "Zoom da folha" if route == "poster" else "Prévia",
                self.appearance,
                "section",
            )
        )
        self.zoom = QComboBox()
        self.zoom.setAccessibleName("Ampliação da prévia")
        self.zoom.addItems(
            ("Ajustar", "25%", "50%", "75%", "100%", "125%", "150%", "175%", "200%")
        )
        self.zoom.currentTextChanged.connect(self.zoom_changed)
        zoom_row.addWidget(self.zoom, 1)
        reset = action("Ajustar folha" if route == "poster" else "Restaurar")
        reset.setAccessibleName("Restaurar página e ampliação da prévia")
        reset.clicked.connect(self.reset_preview)
        zoom_row.addWidget(reset)
        self.rows.append((zoom_row, 384))
        self.zoom_box.hide()
        if route == "poster":
            self.reset_art = action("Restaurar enquadramento", quiet=True)
            self.reset_art.clicked.connect(self.poster.reset)
            body.insertWidget(1, self.reset_art)
            body.insertWidget(2, self.preview_info)
            body.insertWidget(3, self.zoom_box)
        else:
            body.insertWidget(0, self.zoom_box)
        self.thumbs = Thumbnails(route in ("extract", "pdf_images"))
        self.thumbs.chosen.connect(self.goto_preview)
        self.thumbs.marked.connect(self.toggle_page)
        self.thumbs.hide()
        body.addWidget(self.thumbs)
        if route in ("extract", "pdf_images"):
            self.mark = QCheckBox("Incluir esta página")
            self.mark.clicked.connect(self.toggle_mark)
            self.mark.setEnabled(False)
            body.addWidget(self.mark)
        self._build_help()

    def _build_status(self):
        body = self.actions_panel.body
        self.status = Notice(
            self.appearance, "primaria", "Selecione os arquivos para começar."
        )
        self.status.hide()
        body.addWidget(self.status)
        self.progress = QProgressBar()
        self.progress.setAccessibleName("Progresso da operação")
        self.progress.hide()
        body.addWidget(self.progress)
        commands = self._row(body, stack_below=420)
        self.authorize = action("Confirmar e continuar", primary=True)
        self.authorize.clicked.connect(lambda: self.workspace.proceed(self))
        self.cancel = action("Cancelar")
        self.cancel.clicked.connect(lambda: self.workspace.cancel(self))
        self.open_file = action("Abrir resultado", "document")
        self.open_folder = action("Mostrar na pasta", "files")
        self.open_file.clicked.connect(lambda: self.workspace.open(self, False))
        self.open_folder.clicked.connect(lambda: self.workspace.open(self, True))
        for control in (self.authorize, self.cancel, self.open_file, self.open_folder):
            control.hide()
            commands.addWidget(control)

    def options(self):
        result = {
            name: ctl.currentText() if isinstance(ctl, QComboBox) else ctl.isChecked()
            for name, ctl in self.controls.items()
        }
        if self.route == "poster":
            result.update(self.poster.options(), preview_stamp=self.poster_stamp)
        if self.route == "organize":
            result.update(
                sources=self.organizer.sources,
                sheets=self.organizer.items.sheets,
                batch=self.organizer.batch,
            )
        if self.route == "audio":
            result.update(
                quality=self.quality.currentText(),
                segment=bool(self.mode.currentIndex()),
                start=self.start_time.text(),
                end=self.end_time.text(),
            )
        return result

    def apply_preferences(self, prefs):
        if self.paths and not self.folder.text():
            self.folder.setText(
                prefs.get("dialog_folders", {}).get(
                    self.dialog_key("output"), str(self.paths[0].parent)
                )
            )
        for key, ctl in self.controls.items():
            if key in prefs.get("pdf_preferences", {}):
                value = prefs["pdf_preferences"][key]
                with QSignalBlocker(ctl):
                    if isinstance(ctl, QComboBox):
                        ctl.setCurrentText(value)
                    else:
                        ctl.setChecked(value)

        if self.route == "poster":
            self.poster.sync()

    def option_changed(self, key, value):
        if self.route == "poster":
            self.poster.sync()
            self.clear_result()
        self.workspace.remember("pdf_preferences", key, value)
        self.row_changed(self.list.currentRow() if self.multi else 0)

    def dialog_key(self, kind):
        prefix = {
            "audio": "media",
            "pdf_word": "pdf_word",
            "documents_pdf": "documents",
        }.get(self.route, "pdf")
        return f"{prefix}.{kind}"

    def pick_sources(self):
        key = self.dialog_key("input")
        folder = self.workspace.preferences.get("dialog_folders", {}).get(key, "")
        filt = (
            "Arquivos compatíveis ("
            + " ".join("*" + suffix for suffix in self.spec.suffixes)
            + ")"
        )

        def selected(paths):
            if paths and self.set_sources(paths):
                self.workspace.remember(
                    "dialog_folders", key, str(Path(paths[0]).parent)
                )

        mode = (
            QFileDialog.FileMode.ExistingFiles
            if self.multi
            else QFileDialog.FileMode.ExistingFile
        )
        self._pick(self.spec.source, folder, mode, selected, filt)

    def pick_destination(self):
        key = self.dialog_key("output")
        initial = self.folder.text() or self.workspace.preferences.get(
            "dialog_folders", {}
        ).get(key, "")

        def selected(paths):
            if paths:
                self.folder.setText(paths[0])
                self.workspace.remember("dialog_folders", key, paths[0])

        self._pick(
            "Escolher pasta de destino",
            initial,
            QFileDialog.FileMode.Directory,
            selected,
        )

    def _pick(self, title, initial, mode, selected, file_filter=""):
        if self.picker:
            self.picker.raise_()
            return
        picker = QFileDialog(self, title)
        self.picker = picker
        picker.setOption(QFileDialog.Option.DontUseNativeDialog)
        picker.setFileMode(mode)
        picker.setOption(
            QFileDialog.Option.ShowDirsOnly, mode == QFileDialog.FileMode.Directory
        )
        picker.setLabelText(QFileDialog.DialogLabel.Accept, "Selecionar")
        picker.setLabelText(QFileDialog.DialogLabel.Reject, "Cancelar")
        if file_filter:
            picker.setNameFilter(file_filter)
        picker.setDirectory(initial or str(self.workspace.profile))
        picker.filesSelected.connect(selected)

        def finished():
            self.picker = None
            picker.deleteLater()

        picker.finished.connect(finished)
        picker.open()

    def accept_source(self, path):
        self.build()
        if Path(path) in self.paths:
            if not self.multi and not self.busy:
                self.request_preview()
            return True
        if (
            not self.multi
            and self.paths
            and not self.busy
            and Path(path) != self.paths[0]
            and not confirm(
                self,
                "Substituir arquivo de origem?",
                f"{self.paths[0].name} está preparado nesta ferramenta. Substituir a origem por {Path(path).name}?",
                "Substituir arquivo",
                "Manter preparação",
            )
        ):
            return False
        return self.set_sources([path])

    def set_sources(self, values):
        self.build()
        if self.busy or self.workspace.closing:
            self.notify("atencao", "Aguarde a conclusão da operação.")
            return False
        paths = tuple(Path(v) for v in values)
        if (
            not paths
            or (not self.multi and len(paths) != 1)
            or any(
                not p.is_absolute() or p.suffix.casefold() not in self.spec.suffixes
                for p in paths
            )
        ):
            self.notify("erro", "Escolha arquivos locais nos formatos indicados.")
            return False
        if self.multi:
            index = len(self.paths)
            known = set(self.paths)
            for path in paths:
                if path not in known:
                    self.paths.append(path)
                    self.rotations.append(0)
                    known.add(path)
            if len(self.paths) == index:
                self.notify("atencao", "O arquivo já está na lista.")
                return False
        else:
            self.paths[:] = paths
            self.rotations[:] = [0]
            index = 0
            if self.route in ("extract", "pdf_images"):
                self.document_pages = 0
                self.expression.clear()
        if self.route == "poster":
            self.poster.source(paths[0])
            self.poster_stamp = None
        self.clear_result()
        self.status.setVisible(not self.workspace.preferences_ready)
        source = self.paths[0]
        if self.spec.output_suffix and not self.name.isModified():
            suffix = {
                "merge": "-unidos",
                "organize": "-organizado",
                "compress": "-comprimido",
                "extract": "-páginas",
                "poster": "-pôster",
            }.get(self.route, "")
            self.name.setText(source.stem + suffix + self.spec.output_suffix)
        if self.workspace.preferences_ready and not self.folder.text():
            self.folder.setText(
                self.workspace.preferences.get("dialog_folders", {}).get(
                    self.dialog_key("output"), str(source.parent)
                )
            )
        if self.route == "organize":
            self.fit_sources()
            self.organizer.import_sources()
        else:
            self.refresh_sources(index)
        return True

    def refresh_sources(self, row):
        self.merge_details = {
            path: self.merge_details[path]
            for path in self.paths
            if path in self.merge_details
        }
        with QSignalBlocker(self.list):
            self.list.clear()
            if self.multi:
                for idx, path in enumerate(self.paths):
                    item = QListWidgetItem(self.row_label(idx))
                    item.setData(Qt.ItemDataRole.UserRole, str(path))
                    self.list.addItem(item)
                self.list.setCurrentRow(row)
        self.selected_name.setText(
            (
                (
                    "1 arquivo na lista."
                    if len(self.paths) == 1
                    else f"{len(self.paths)} arquivos na lista."
                )
                if self.multi
                else self.paths[0].name
            )
            if self.paths
            else "Nenhum arquivo selecionado."
        )
        self.fit_sources()
        self.row_changed(row)

    def fit_sources(self):
        selected = bool(self.paths)
        self.choose.setMinimumHeight(
            self.choose.sizeHint().height() if selected else self.empty_drop_height
        )
        for button in self.source_actions:
            button.setVisible(selected)
        self.remove.setEnabled(selected)
        if self.route == "organize":
            self.list.hide()
            self.selected_name.hide()
            return
        self.list.setVisible(self.multi and selected)
        if self.multi and selected:
            row_height = max(
                self.list.sizeHintForRow(0), self.list.fontMetrics().height()
            )
            self.list.setFixedHeight(
                min(5, len(self.paths)) * row_height + 2 * self.list.frameWidth()
            )

    def row_label(self, index):
        path = self.paths[index]
        details = self.merge_details.get(path, "") if self.route == "merge" else ""
        if self.rotations[index]:
            details = f"{self.rotations[index]}°"
        return f"{index + 1}. {path.name}" + (f" · {details}" if details else "")

    def show_merge_details(self, details):
        for index, (path, count, size) in enumerate(details):
            self.merge_details[path] = (
                f"{count} página{'s' if count != 1 else ''} · {format_size(size)}"
                if count
                else "Leitura indisponível"
            )
            self.list.item(index).setText(self.row_label(index))

    def row_changed(self, row):
        if self.route == "images_pdf":
            count = int(self.controls["images_per_page"].currentText()[0])
            self.preview_index = max(0, row // count)
        else:
            self.preview_index = max(0, row)
        self.request_preview()

    def move(self, delta):
        row = self.list.currentRow()
        new = row + delta
        if row < 0 or not 0 <= new < len(self.paths):
            return
        for values in (self.paths, self.rotations):
            values.insert(new, values.pop(row))
        self.clear_result()
        self.refresh_sources(new)
        self.list.setFocus()

    def reordered(self, _parent, _first, _last, _destination, _row):
        angles = dict(zip(self.paths, self.rotations))
        self.paths = [
            Path(self.list.item(i).data(Qt.ItemDataRole.UserRole))
            for i in range(self.list.count())
        ]
        self.rotations = [angles[p] for p in self.paths]
        for i in range(len(self.paths)):
            self.list.item(i).setText(self.row_label(i))
        self.clear_result()
        self.row_changed(self.list.currentRow())

    def rotate(self, degrees=90):
        row = self.list.currentRow()
        if row >= 0:
            self.rotations[row] = (self.rotations[row] + degrees) % 360
            self.clear_result()
            self.refresh_sources(row)

    def remove_selected(self):
        if self.route == "organize":
            self.organizer.clear_all()
            self.fit_sources()
            return
        row = self.list.currentRow() if self.multi else 0
        if 0 <= row < len(self.paths):
            self.paths.pop(row)
            if self.route == "poster":
                self.poster.source(None)
                self.poster_stamp = None
            self.rotations.pop(row)
            if not self.paths:
                self.document_pages = 0
            self.clear_result()
            self.refresh_sources(min(row, len(self.paths) - 1))
            self.choose.setFocus()

    def request_preview(self):
        self.generation += 1
        self.document_text = ""
        self.total = 0
        if self.route == "poster" and self.paths and self.poster_stamp:
            self.preview_info.setText("Atualizando o enquadramento…")
        else:
            self.clear_preview("Preparando prévia…" if self.paths else "")
        if self.route != "poster" or not self.poster_stamp:
            self.nav_preview.hide()
        self.thumbs.hide()
        self.analysis_info.clear()
        self.sync_mark()
        self.workspace.preview(self)

    def show_document_text(self, text):
        self.document_text = text
        self.clear_preview("Preparando a prévia visual…\n\n" + text)

    def clear_preview(self, message):
        self.preview.clear()
        self.preview.hide()
        self.zoom_box.hide()
        if self.route == "poster":
            self.mosaic.clear()
            self.mosaic.hide()
        self.preview_info.setText(message)
        self.preview.setAccessibleDescription(message)

    def change_preview(self, step):
        self.goto_preview(self.preview_index + step)

    def goto_preview(self, index):
        if index != self.preview_index and 0 <= index < self.total:
            if self.route == "merge":
                self.list.setCurrentRow(index)
                return
            self.preview_index = index
            self.request_preview()

    def wheel_zoom(self, factor):
        levels = tuple(
            int(self.zoom.itemText(i)[:-1]) for i in range(1, self.zoom.count())
        )
        current = round(self.preview.zoom * 100)
        level = (
            next((n for n in levels if n > current), levels[-1])
            if factor > 1
            else next((n for n in reversed(levels) if n < current), levels[0])
        )
        self.zoom.setCurrentText(f"{level}%")

    def zoom_changed(self, text):
        self.preview.zoom = 1 if text == "Ajustar" else int(text[:-1]) / 100
        self.preview.present()
        if self.paths and self.route not in ("documents_pdf", "audio"):
            self.generation += 1
            self.workspace.preview(self)

    def reset_preview(self):
        self.zoom.setCurrentIndex(0)
        self.goto_preview(0)
        self.preview.centerOn(self.preview.picture)

    def render_bounds(self):
        scale = self.preview.zoom * self.devicePixelRatioF()
        return tuple(
            min(1600, max(128, round(n * scale)))
            for n in (max(240, self.side.width() - 38), max(170, self.preview.height()))
        )

    def display_preview(self, bundle):
        if self.route == "organize":
            self.organizer.receive(bundle)
            return
        self.total = bundle.total
        if self.route == "poster" and hasattr(bundle, "source_count"):
            with QSignalBlocker(self.poster.pdf):
                self.poster.pdf.setMaximum(bundle.source_count)
                self.poster.pdf.setSuffix(f" de {bundle.source_count}")
            if bundle.total:
                self.poster_stamp = bundle.stamp
                self.preview_index = bundle.index
                if self.poster.ratio != bundle.ratio:
                    self.poster.ratio = bundle.ratio
                    previous = self.poster.height.value()
                    self.poster.proportion("width")
                    if previous != self.poster.height.value():
                        self.request_preview()
                        return
        if self.route in ("extract", "pdf_images"):
            self.document_pages = bundle.total
        self.nav_preview.setVisible(bundle.total > 1)
        with QSignalBlocker(self.page_number):
            self.page_number.setRange(1, max(1, bundle.total))
            self.page_number.setValue(bundle.index + 1)
        self.thumbs.present(bundle.thumbs, bundle.index, ())
        raster = bundle.main
        if raster is None:
            self.clear_preview(bundle.error or "Prévia indisponível.")
        else:
            self.preview.display(raster)
            self.preview.show()
            self.zoom_box.show()
            desc = f"Página {bundle.index + 1} de {bundle.total}"
            if self.route == "merge":
                desc = f"Documento {bundle.index + 1} de {bundle.total} · {raster.count} página(s)"
            elif self.route == "poster":
                self.mosaic.present(bundle)
                desc = (
                    bundle.overview.caption
                    + f"\nPrévia da folha {bundle.index + 1} de {bundle.total}"
                )
            elif self.route in ("audio", "documents_pdf"):
                desc = raster.caption or self.paths[0].name
            self.preview_info.setText(desc)
            self.preview.setAccessibleDescription(desc)
        self.sync_mark()

    def sync_mark(self):
        if not hasattr(self, "mark"):
            return
        pages, error = self.page_selection()
        all_pages = self.route == "pdf_images" and self.all_pages.isChecked()
        valid = not error and (all_pages or bool(self.expression.text().strip()))
        summary = []
        if self.document_pages:
            unit = "página" if self.document_pages == 1 else "páginas"
            summary.append(f"Documento com {self.document_pages} {unit}.")
        if error:
            summary.append(error)
        elif not valid:
            summary.append("Informe páginas ou faixas.")
        elif self.document_pages:
            count = len(pages)
            if self.route == "pdf_images":
                quality = self.controls["pdf_images_quality"].currentText()
                phrase = (
                    "1 imagem será gerada"
                    if count == 1
                    else f"{count} imagens serão geradas"
                )
                summary.append(f"{phrase} · {quality}.")
            else:
                unit = "página" if count == 1 else "páginas"
                summary.append(f"Seleção válida. {count} {unit} na ordem informada.")
        elif self.paths:
            summary.append("A quantidade de páginas será conferida na preparação.")
        self.selection_summary.setText(" ".join(summary))
        self.expression.setAccessibleDescription(
            error or self.selection_summary.text() or self.expression.placeholderText()
        )
        self.expression.setProperty("invalid", bool(error))
        self.expression.update()
        self.run_button.setEnabled(
            self.workspace.preferences_ready
            and not self.workspace.failure
            and not self.busy
            and valid
        )
        can_mark = self.total > 0 and not self.busy and not error and not all_pages
        self.mark.setEnabled(can_mark)
        with QSignalBlocker(self.mark):
            self.mark.setChecked(self.preview_index + 1 in pages)
        self.thumbs.selection(pages, can_mark)

    def page_selection(self):
        if self.route == "pdf_images" and self.all_pages.isChecked():
            return range(1, self.document_pages + 1), ""
        text = self.expression.text().strip()
        if not text:
            return (), ""
        try:
            pages = page_ranges(
                text, self.document_pages or None, unique=self.route == "pdf_images"
            )
            return pages, ""
        except InvalidPageSelectionError as error:
            return (), f"Seleção inválida. {error}"

    def toggle_mark(self, checked):
        self.toggle_page(self.preview_index, checked)

    def toggle_page(self, index, checked):
        if self.busy or not 0 <= index < self.total or not self.mark.isEnabled():
            return
        current = index + 1
        selection, error = self.page_selection()
        if error:
            return
        text = self.expression.text().strip()
        if checked and current not in selection:
            text = f"{text},{current}" if text else str(current)
        elif not checked and current in selection:
            text = selection.without(current)
        if len(text) <= self.expression.maxLength():
            self.expression.setText(text)
        else:
            self.notify(
                "atencao",
                "A marca excederia o limite do campo. Use uma faixa de páginas.",
            )
            self.sync_mark()

    def submit(self):
        if self.busy or not self.workspace.preferences_ready:
            return
        if not self.paths or (self.route == "merge" and len(self.paths) < 2):
            self.notify(
                "erro",
                "Selecione ao menos dois PDFs."
                if self.route == "merge"
                else "Selecione um arquivo.",
            )
            self.choose.setFocus()
            return
        if self.route == "poster" and not self.total:
            self.notify(
                "atencao",
                "Confira o enquadramento e aguarde a prévia antes de criar o pôster.",
            )
            return
        if self.route == "organize" and (
            self.organizer.loading or not self.organizer.items.sheets
        ):
            self.notify("atencao", "Aguarde a leitura ou adicione páginas para salvar.")
            return
        folder = Path(self.folder.text().strip())
        if not folder.is_absolute():
            self.notify("erro", "Escolha uma pasta de destino local.")
            self.folder.setFocus()
            return
        output = folder
        if self.spec.output_suffix:
            name = self.name.text().strip()
            if (
                not name
                or name in (".", "..")
                or name != PureWindowsPath(name).name
                or any(ch in '<>:"/\\|?*' or ord(ch) < 32 for ch in name)
                or name.endswith((".", " "))
            ):
                self.notify("erro", "Informe um nome de arquivo válido.")
                self.name.setFocus()
                return
            output = folder / (
                name
                if name.casefold().endswith(self.spec.output_suffix)
                else name + self.spec.output_suffix
            )
        selection = ""
        if self.route == "extract" or (
            self.route == "pdf_images" and not self.all_pages.isChecked()
        ):
            selection = self.expression.text().strip()
            _, error = self.page_selection()
            if not selection or error:
                self.notify("erro", error or "Informe as páginas desejadas.")
                self.expression.setFocus()
                return
        self.workspace.start(
            self,
            Job(
                self.route,
                tuple(self.paths),
                tuple(self.rotations),
                output,
                selection,
                self.options(),
            ),
        )

    def clear_result(self):
        if self.result and self.route in ("organize", "poster"):
            self.status.hide()
        self.result = None
        self.open_file.hide()
        self.open_folder.hide()

    def set_busy(self, active):
        self.busy = active
        self.form.setEnabled(not active)
        if self.route in ("poster", "organize"):
            self.side.setEnabled(not active)
        for control in self.output_controls:
            control.setEnabled(not active)
        self.run_button.setEnabled(not active)
        self.cancel.setVisible(active)
        self.cancel.setEnabled(active)
        self.authorize.hide()
        self.progress.setVisible(active and self.workspace.motion)
        self.progress.setRange(0, 0)
        self.sync_mark()

    def notify(self, level, message):
        previous = self.status.text() if self.status.isVisible() else ""
        self.status.set_message(level, message)
        self.status.show()
        if self.status.text() != previous:
            announce(self.status, self.status.text())
        if self.isVisible():
            self.ensureWidgetVisible(self.status, 4, 8)

    def arrange(self, width):
        if not self.built or not hasattr(self, "thumbs"):
            return
        direction(self.header, width < 600)
        direction(self.split, width < 800)
        column_width = width if width < 800 else (width - 16) * 11 / 21
        for row, threshold in self.rows:
            direction(row, column_width < threshold)
        cols = 2 if column_width >= 384 else 1
        if getattr(self, "_option_columns", None) != cols:
            self._option_columns = cols
            for i, widget in enumerate(self.option_fields):
                self.option_grid.addWidget(widget, i // cols, i % cols)
        height = max(260, min(680, self.viewport().height() - 304))
        if self.route == "organize":
            self.organizer.setFixedHeight(max(350, height + 36))
        if self.route == "poster":
            height = max(155, height - 180)
        if self.preview.height() != height:
            self.preview.setFixedHeight(height)
        self.fit_sources()
        if not getattr(self, "_tab_order_set", False):
            self._tab_order_set = True
            widgets = [self.initial_focus]
            for panel in (self.form, self.actions_panel, self.side):
                widgets.extend(self.tab_controls(panel.layout()))
            for previous, current in zip(widgets, widgets[1:]):
                QWidget.setTabOrder(previous, current)

    def tab_controls(self, layout):
        for index in range(layout.count()):
            item = layout.itemAt(index)
            widget = item.widget()
            controls = (
                QAbstractButton,
                QLineEdit,
                QComboBox,
                QSpinBox,
                QDoubleSpinBox,
                QListWidget,
                PreviewCanvas,
            )
            if isinstance(widget, controls) or (
                widget is not None
                and widget
                in (getattr(self, "organizer", None), getattr(self, "mosaic", None))
            ):
                yield widget
            elif widget is not None and widget.layout():
                yield from self.tab_controls(widget.layout())
            elif item.layout():
                yield from self.tab_controls(item.layout())

    def showEvent(self, event):
        self.build()
        super().showEvent(event)
        self.workspace.activate()
        if self.route == "documents_pdf":
            self.workspace.check_office(self)
        elif (
            self.route in self.workspace.requests
            or self.route in self.workspace.pending_previews
        ):
            # Meus arquivos encaminha a origem antes de exibir a ferramenta.
            self.workspace.interrupt_office_preview()
