"""Galeria em memória com controles e exemplos que pertencem ao Design System."""

from pathlib import Path
from PySide6.QtCore import QMimeData, Qt, QUrl
from PySide6.QtGui import QColor, QIcon, QPalette
from PySide6.QtWidgets import (
    QApplication,
    QBoxLayout,
    QButtonGroup,
    QCheckBox,
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QInputDialog,
    QLabel,
    QLineEdit,
    QListWidget,
    QMainWindow,
    QRadioButton,
    QScrollArea,
    QStyle,
    QTabBar,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from .appearance import (
    Appearance,
    DEFAULT_SCALE,
    SCALES,
    THEMES,
    TOKENS,
    windows_allows_motion,
)
from .tasks import DOCUMENTS
from .components import (
    Card,
    EmptyState,
    FileArea,
    Notice,
    Progress,
    ResultPanel,
    action_card,
    button,
    field,
    label,
    style_view,
)

SAMPLE_DIR = Path(__file__).with_name("samples")
ICON = QStyle.StandardPixmap


class SampleList(QListWidget):
    def mimeData(self, items):
        data = QMimeData()
        data.setUrls(
            [QUrl.fromLocalFile(str(SAMPLE_DIR / item.text())) for item in items]
        )
        return data


def column():
    host = QWidget()
    layout = QVBoxLayout(host)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(TOKENS.margin)
    layout.setAlignment(Qt.AlignmentFlag.AlignTop)
    return host, layout


class GalleryWindow(QMainWindow):
    def __init__(self, *, logo=None):
        super().__init__()
        self.setWindowTitle("Galeria de componentes · EduDownloader")
        self.setMinimumSize(420, 320)
        self.resize(1080, 740)
        self.appearance = Appearance(QApplication.instance(), self)
        self.pairs = []
        self.scroll = QScrollArea()
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setWidgetResizable(True)
        self.setCentralWidget(self.scroll)
        body, layout = column()
        self.scroll.setWidget(body)
        self.banner = QFrame()
        self.banner.setAutoFillBackground(True)
        header = QBoxLayout(QBoxLayout.Direction.LeftToRight, self.banner)
        header.setContentsMargins(24, 12, 24, 12)
        self.brand = label("EduDownloader", self.appearance, "section")
        identity = QHBoxLayout()
        if logo is not None:
            self.setWindowIcon(QIcon(logo))
            mark = QLabel()
            mark.setAccessibleName("Marca EduDownloader")
            ratio = self.devicePixelRatioF()
            image = logo.scaledToHeight(
                round(36 * ratio), Qt.TransformationMode.SmoothTransformation
            )
            image.setDevicePixelRatio(ratio)
            mark.setPixmap(image)
            identity.addWidget(mark)
        identity.addWidget(self.brand, 1)
        header.addLayout(identity, 1)
        settings = QHBoxLayout()
        self.theme = QComboBox()
        self.theme.addItems(THEMES.keys())
        self.scale = QComboBox()
        self.scale.addItems([f"{percent}%" for percent in SCALES])
        self.scale.setCurrentText(f"{DEFAULT_SCALE}%")
        for name, control in (("&Tema", self.theme), ("Te&xto", self.scale)):
            caption = label(name, self.appearance, "label")
            caption.setBuddy(control)
            control.setAccessibleName(name.replace("&", ""))
            control.setProperty("onBanner", True)
            settings.addWidget(caption)
            settings.addWidget(control)
        settings.addStretch(0)
        header.addLayout(settings)
        self.header = header
        layout.addWidget(self.banner)
        center, content = column()
        content.setContentsMargins(24, 12, 24, 24)
        layout.addWidget(center)
        content.addWidget(label("Galeria de componentes", self.appearance, "title"))
        content.addWidget(
            label(
                "Experimente o tema, o tamanho do texto e os estados dos controles.",
                self.appearance,
                muted=True,
            )
        )
        self.tabs = QTabBar()
        self.tabs.setAccessibleName("Grupos de componentes")
        self.tabs.setExpanding(False)
        self.tabs.setDrawBase(False)
        for name in ("Controles", "Arquivos", "Feedback"):
            self.tabs.addTab(name)
        content.addWidget(self.tabs)
        self.panels = [self._controls(), self._files(), self._feedback()]
        for panel in self.panels:
            content.addWidget(panel)
        layout.addStretch(1)
        self.tabs.currentChanged.connect(self._tab)
        self._tab(0)
        self.theme.currentTextChanged.connect(self.appearance.theme)
        self.scale.currentTextChanged.connect(
            lambda text: self.appearance.text_scale(int(text.rstrip("%")))
        )
        self.appearance.colorsChanged.connect(self._banner_colors)
        self.appearance.scaleChanged.connect(self._scaled)
        self._banner_colors()
        self._reflow()
        QApplication.instance().focusChanged.connect(self._show_focus)

    def _show_focus(self, previous, current):
        if current and self.scroll.widget().isAncestorOf(current):
            self.scroll.ensureWidgetVisible(current, 8, 12)
            if current in (self.listing, self.table):
                self._show_row(current)

    def _show_row(self, view):
        if view.hasFocus() and view.currentIndex().isValid():
            point = view.viewport().mapTo(
                self.scroll.widget(), view.visualRect(view.currentIndex()).center()
            )
            self.scroll.ensureVisible(
                point.x(), point.y(), 8, view.fontMetrics().height()
            )

    def _banner_colors(self):
        palette = QPalette(QApplication.palette())
        palette.setColor(
            QPalette.ColorRole.Window, QColor(self.appearance.colors["menu"])
        )
        palette.setColor(QPalette.ColorRole.WindowText, QColor("#ffffff"))
        self.banner.setPalette(palette)

    def _tab(self, current):
        for index, panel in enumerate(self.panels):
            panel.setVisible(index == current)

    def _pair(self):
        host = QWidget()
        row = QBoxLayout(QBoxLayout.Direction.LeftToRight, host)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(TOKENS.card_padding)
        columns = []
        for stretch in (6, 5):
            pane, stack = column()
            row.addWidget(pane, stretch)
            columns.append(stack)
        self.pairs.append(row)
        return host, *columns

    def _reflow(self):
        wide = self.width() >= max(760, self.fontMetrics().horizontalAdvance("M") * 64)
        direction = (
            QBoxLayout.Direction.LeftToRight
            if wide
            else QBoxLayout.Direction.TopToBottom
        )
        if direction != self.header.direction():
            for row in self.pairs:
                row.setDirection(direction)
            self.header.setDirection(direction)

    def _scaled(self):
        self._reflow()
        self._show_focus(None, self.focusWidget())

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "header"):
            self._reflow()

    def _controls(self):
        a = self.appearance
        host, left, right = self._pair()
        card = Card(a, "Campos e seletores", "Prepare um material de exemplo.")
        left.addWidget(card)
        self.entry = QLineEdit("Plano de aula")
        self.entry.setTextMargins(8, 0, 8, 0)
        self.entry.setPlaceholderText("Ex.: Revisão de história")
        self.entry.setMaxLength(120)
        field(card.content, "&Nome do material", self.entry, a)
        self.format = QComboBox()
        self.format.addItems(("Documento PDF", "Documento de texto", "Imagem PNG"))
        field(card.content, "&Formato", self.format, a)
        self.validation = Notice(a, "erro", "Informe um nome para continuar.")
        self.validation.hide()
        card.content.addWidget(self.validation)
        actions = QHBoxLayout()
        self.save = button("Salvar exemplo", primary=True)
        self.clear = button("Limpar")
        actions.addWidget(self.save)
        actions.addWidget(self.clear)
        actions.addStretch()
        card.content.addLayout(actions)
        self.save.clicked.connect(self._save)
        self.clear.clicked.connect(self.entry.clear)
        self.entry.textChanged.connect(self._editing)
        self.entry.returnPressed.connect(self._save)
        colors = Card(a, "Cores do tema")
        left.addWidget(colors)
        swatches = QGridLayout()
        self.swatches = []
        for index, (key, name) in enumerate(
            (
                ("primaria", "Primária"),
                ("sucesso", "Sucesso"),
                ("atencao", "Atenção"),
                ("erro", "Erro"),
            )
        ):
            line = QHBoxLayout()
            sample = QFrame()
            sample.setAutoFillBackground(True)
            sample.setFixedSize(16, 16)
            caption = label(name, a, "label")
            self.swatches.append((key, sample, caption))
            line.addWidget(sample)
            line.addWidget(caption, 1)
            swatches.addLayout(line, index // 2, index % 2)
        colors.content.addLayout(swatches)
        self._swatch_colors()
        a.colorsChanged.connect(self._swatch_colors)
        options = Card(a, "Opções de seleção")
        right.addWidget(options)
        self.checkbox = QCheckBox("Incluir capa")
        self.checkbox.setChecked(True)
        options.content.addWidget(self.checkbox)
        options.content.addWidget(label("Orientação da página", a, "label"))
        self.radios = QButtonGroup(self)
        for i, title in enumerate(("Retrato", "Paisagem")):
            radio = QRadioButton(title)
            self.radios.addButton(radio, i)
            radio.setChecked(i == 0)
            options.content.addWidget(radio)
        cmd = Card(
            a, "Ações", "Teste a dica do botão de ícone e o estado desabilitado."
        )
        right.addWidget(cmd)
        commands = QHBoxLayout()
        self.info = button(
            "Mostrar ajuda", icon=ICON.SP_MessageBoxInformation, icon_only=True
        )
        self.help = label(
            "Use Tab para avançar e Shift+Tab para voltar.", a, muted=True
        )
        self.help.hide()
        self.info.clicked.connect(
            lambda: self.help.setVisible(not self.help.isVisible())
        )
        self.disabled = button("Indisponível")
        self.disabled.setEnabled(False)
        commands.addWidget(self.info)
        commands.addWidget(self.disabled)
        commands.addStretch()
        cmd.content.addLayout(commands)
        cmd.content.addWidget(self.help)
        return host

    def _swatch_colors(self):
        for key, sample, caption in self.swatches:
            value = self.appearance.colors[key]
            palette = QPalette()
            palette.setColor(QPalette.ColorRole.Window, QColor(value))
            sample.setPalette(palette)
            caption.setToolTip(value)
            caption.setAccessibleDescription(value)

    def _editing(self):
        self.validation.hide()
        self.entry.setProperty("invalid", False)
        self.entry.setAccessibleDescription("")
        self.entry.update()

    def _save(self):
        valid = bool(self.entry.text().strip())
        message = (
            "Exemplo salvo nesta sessão."
            if valid
            else "Informe um nome para continuar."
        )
        self.validation.set_message("sucesso" if valid else "erro", message)
        self.validation.show()
        self.entry.setProperty("invalid", not valid)
        self.entry.setAccessibleDescription("" if valid else message)
        self.entry.update()
        if not valid:
            self.entry.setFocus()

    def _files(self):
        a = self.appearance
        host, left, right = self._pair()
        choose = Card(
            a, "Seleção de arquivos", "Escolha um dos documentos sintéticos da galeria."
        )
        left.addWidget(choose)
        self.file_area = FileArea("Escolher amostra…")
        choose.content.addWidget(self.file_area)
        self.file_status = label("Nenhuma amostra escolhida.", a, muted=True)
        self.file_status.hide()
        choose.content.addWidget(self.file_status)
        self.drop_error = Notice(a, "erro", "Solte um único PDF da lista de materiais.")
        self.drop_error.hide()
        choose.content.addWidget(self.drop_error)
        self.file_area.clicked.connect(self._choose)
        self.file_area.setToolTip(
            "Escolha uma amostra ou arraste um PDF da lista de materiais."
        )
        self.file_area.filesDropped.connect(self._drop_sample)
        listing = Card(a, "Lista de materiais")
        right.addWidget(listing)
        self.listing = SampleList()
        self.listing.addItems(DOCUMENTS)
        self.listing.setDragEnabled(True)
        style_view(self.listing, "Lista de materiais sintéticos")
        self.listing.setCurrentRow(0)
        self.listing.currentRowChanged.connect(lambda: self._show_row(self.listing))
        listing.content.addWidget(self.listing)
        shortcut = action_card("Usar material selecionado", ICON.SP_FileIcon)
        shortcut.clicked.connect(
            lambda: self._select_sample(self.listing.currentItem().text())
        )
        listing.content.addWidget(shortcut)
        self.empty = EmptyState(
            a,
            "Nenhum material escolhido",
            "Arraste um PDF da lista para a área de seleção ou use Escolher amostra.",
        )
        left.addWidget(self.empty)
        return host

    def _choose(self):
        dialog = QInputDialog(self)
        dialog.setWindowTitle("Escolher amostra")
        dialog.setLabelText("Documento de exemplo")
        dialog.setComboBoxItems(DOCUMENTS)
        dialog.setTextValue(self.listing.currentItem().text())
        dialog.setOkButtonText("Escolher")
        dialog.setCancelButtonText("Cancelar")
        dialog.textValueSelected.connect(self._select_sample)
        dialog.finished.connect(self._picker_finished)
        dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        dialog.open()

    def _picker_finished(self):
        self.activateWindow()
        self.file_area.setFocus(Qt.FocusReason.PopupFocusReason)

    def _select_sample(self, value):
        self.listing.setCurrentRow(DOCUMENTS.index(value))
        self.empty.hide()
        self.drop_error.hide()
        self.file_status.setText(value)
        self.file_status.show()

    def _drop_sample(self, paths):
        if len(paths) == 1:
            for name in DOCUMENTS:
                if Path(paths[0]) == SAMPLE_DIR / name:
                    self._select_sample(name)
                    return
        self.drop_error.show()

    def _feedback(self):
        a = self.appearance
        host, left, right = self._pair()
        notices = Card(a, "Mensagens e status")
        left.addWidget(notices)
        for kind, message in (
            ("primaria", "Material disponível para revisão."),
            ("sucesso", "Arquivo preparado."),
            ("atencao", "Revise a ordem das páginas."),
            ("erro", "Escolha um documento válido."),
        ):
            notices.content.addWidget(Notice(a, kind, message))
        progress = Card(a, "Andamento")
        right.addWidget(progress)
        self.status = Notice(a, "primaria", "Em andamento · 65%", compact=True)
        self.progress = Progress("Progresso do exemplo")
        self.progress.setValue(65)
        self.busy = QCheckBox("Progresso indeterminado")
        progress.content.addWidget(self.status)
        progress.content.addWidget(self.progress)
        progress.content.addWidget(self.busy)
        self.busy.toggled.connect(self._progress_state)
        self.result = ResultPanel(
            a, "Resultado", "Plano de aula.pdf está pronto.", "Ver detalhes"
        )
        right.addWidget(self.result)
        self.details = label("Documento PDF · 4 páginas de exemplo", a, muted=True)
        self.details.hide()
        self.result.content.addWidget(self.details)
        self.result.action.clicked.connect(self._details)
        table_card = Card(a, "Tabela de atividades")
        left.addWidget(table_card)
        self.table = QTableWidget(2, 2)
        self.table.setHorizontalHeaderLabels(("Material", "Estado"))
        for i, values in enumerate(
            (("Plano de aula", "Concluído"), ("Atividades", "Na fila"))
        ):
            for j, value in enumerate(values):
                self.table.setItem(i, j, QTableWidgetItem(value))
        style_view(self.table, "Atividades de exemplo")
        self.table.currentCellChanged.connect(lambda: self._show_row(self.table))
        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        table_card.content.addWidget(self.table)
        return host

    def _details(self):
        visible = not self.details.isVisible()
        self.details.setVisible(visible)
        self.result.action.setText("Ocultar detalhes" if visible else "Ver detalhes")
        self.result.action.setAccessibleName(self.result.action.text())

    def _progress_state(self, busy):
        self.progress.set_busy(busy, motion=windows_allows_motion())
        if not busy:
            self.progress.setValue(65)
        self.status.set_message(
            "primaria", "Aguardando o total…" if busy else "Em andamento · 65%"
        )
