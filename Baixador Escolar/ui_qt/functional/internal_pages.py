"""Apresentação das fichas de preferências, manutenção, diagnóstico e créditos."""

from PySide6.QtCore import QPoint, QRect, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QPalette
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QCheckBox,
    QComboBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QProgressBar,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from ..appearance import SCALES, THEMES
from ..components import Notice, announce, label
from ..components import FormPage
from .internal_services import APP_NAME, APP_VERSION, PURPOSE, ComponentId
from .widgets import AdaptiveGrid, Panel, action, direction, group, heading


class InternalPage(FormPage):
    def __init__(self, appearance, title, detail, back=None):
        super().__init__()
        self.appearance = appearance
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setAccessibleName(title)
        self.widget().setBackgroundRole(QPalette.ColorRole.Window)
        self.content.setContentsMargins(0, 0, 0, 0)
        host = QWidget()
        host.setMaximumWidth(1320)
        self.column = QVBoxLayout(host)
        self.column.setSpacing(16)
        center = QHBoxLayout()
        center.addStretch(1)
        center.addWidget(host, 1000)
        center.addStretch(1)
        self.content.addLayout(center)
        self.content.addStretch()
        self.adapt = []
        self.grids = []
        if back:
            self.return_button = action("Voltar", "back", quiet=True)
            self.return_button.clicked.connect(back)
            self.column.addWidget(self.return_button, 0, Qt.AlignmentFlag.AlignLeft)
        self.column.addWidget(heading(appearance, title, detail, role="hero"))
        self.feedback = label("", appearance, "small")
        self.feedback.setAccessibleName("Aviso da página")
        self.feedback.hide()
        appearance.scaleChanged.connect(self.reflow)
        self.focus_scroll = QTimer(self, singleShot=True)
        self.focus_scroll.timeout.connect(self.reveal_focus)

    def message(self, text):
        changed = self.feedback.text() != text
        self.feedback.setText(text)
        self.feedback.setVisible(bool(text))
        if changed:
            announce(self.feedback, text)

    def panel(self, title, description="", symbol=None):
        card = Panel()
        card.body.addWidget(heading(self.appearance, title, description, symbol))
        return card

    def add_row(self, layout, *controls, threshold=520):
        row = QHBoxLayout()
        for widget in controls:
            row.addWidget(widget)
        self.adapt.append((row, threshold))
        layout.addLayout(row)
        return row

    def reflow(self):
        width = self.viewport().width()
        self.widget().setMaximumWidth(width)
        margin = 14 if width < 600 else max(20, min(48, width // 22))
        self.column.setContentsMargins(margin, 20, margin, 26)
        logical = (width - margin * 2) * 10.5 / self.appearance.font().pointSizeF()
        for row, limit in self.adapt:
            direction(row, logical < limit)
        for grid in self.grids:
            grid.arrange(2 if logical >= 740 else 1)
        self.focus_scroll.start(0)

    def reveal_focus(self):
        focus = QApplication.focusWidget()
        if focus and self.widget().isAncestorOf(focus):
            bounds = QRect(focus.mapTo(self.viewport(), QPoint()), focus.size())
            if not self.viewport().rect().contains(bounds):
                self.ensureWidgetVisible(focus, 2, 2)

    def showEvent(self, event):
        super().showEvent(event)
        self.reflow()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "focus_scroll"):
            self.reflow()


class AppearanceChoices(QWidget):
    """Opções exclusivas de aparência, com estado selecionado exposto pelo Qt."""

    currentTextChanged = Signal(str)

    def __init__(self, choices, name):
        super().__init__()
        self.setAccessibleName(name)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.buttons = QButtonGroup(self)
        self.options = {}
        items = []
        for title, symbol in choices:
            control = action(title, symbol)
            control.setCheckable(True)
            control.setMinimumHeight(42)
            control.setAccessibleName(f"{name} · {title}")
            self.buttons.addButton(control)
            self.options[title] = control
            items.append(control)
            control.toggled.connect(
                lambda checked, value=title: (
                    self.currentTextChanged.emit(value) if checked else None
                )
            )
        self.grid = AdaptiveGrid(items)
        self.grid.setContentsMargins(0, 0, 0, 0)
        self.grid.arrange(3)
        self.setLayout(self.grid)
        items[0].setChecked(True)

    def currentText(self):
        return self.buttons.checkedButton().text()

    def setCurrentText(self, value):
        if value in self.options:
            self.options[value].setChecked(True)

    def count(self):
        return len(self.options)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        widest = max(btn.minimumSizeHint().width() for btn in self.options.values())
        self.grid.arrange(max(1, min(3, (self.width() + 12) // (widest + 12))))


class PreferencesPage(InternalPage):
    def __init__(self, appearance, navigate):
        super().__init__(
            appearance,
            "Configurações",
            "Personalize a aparência e o destino dos seus materiais.",
        )
        look = self.panel(
            "Aparência", "Ajuste a leitura e o movimento da interface.", "theme"
        )
        self.theme = AppearanceChoices(
            zip(THEMES, ("theme", "sun", "moon"), strict=True), "Tema"
        )
        self.initial_focus = self.theme.options["Sistema"]
        self.scale = AppearanceChoices(
            ((f"{size}%", None) for size in SCALES), "Tamanho do texto"
        )
        look.body.addWidget(label("Tema", appearance, "label"))
        look.body.addWidget(self.theme)
        look.body.addWidget(label("Tamanho do texto", appearance, "label"))
        look.body.addWidget(self.scale)
        self.reduced = QCheckBox("Reduzir movimento")
        self.notices = QCheckBox("Mostrar avisos de conclusão")
        look.body.addWidget(self.reduced)
        look.body.addWidget(self.notices)
        self.restore = action("Restaurar aparência")
        look.body.addWidget(self.restore)
        right = QWidget()
        side = QVBoxLayout(right)
        side.setContentsMargins(0, 0, 0, 0)
        side.setSpacing(14)
        files = self.panel("Arquivos e downloads", symbol="files")
        self.folder = QLineEdit()
        self.folder.setReadOnly(True)
        self.folder.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        files.body.addWidget(group(appearance, "Pasta de downloads", self.folder))
        self.choose = action("Alterar pasta…")
        files.body.addWidget(self.choose)
        side.addWidget(files)
        application = self.panel("Aplicativo", symbol="settings")
        self.links = {}
        for route, title, symbol in (
            ("components", "Componentes e atualizações", "tools"),
            ("diagnostics", "Diagnóstico e suporte", "tips"),
            ("about", "Sobre o EduDownloader", "home"),
        ):
            control = action(title, symbol)
            control.clicked.connect(lambda checked=False, route=route: navigate(route))
            self.links[route] = control
            application.body.addWidget(control)
        side.addWidget(application)
        side.addStretch()
        row = self.add_row(self.column, look, right, threshold=800)
        row.setAlignment(look, Qt.AlignmentFlag.AlignTop)
        row.setStretch(0, 1)
        row.setStretch(1, 1)
        self.column.addWidget(self.feedback)


class ComponentsPage(InternalPage):
    firstVisit = Signal()

    def __init__(self, appearance, back):
        super().__init__(
            appearance,
            "Componentes e atualizações",
            "Verifique os recursos que dão suporte aos seus materiais.",
            back,
        )
        self.refresh = action("Verificar componentes", "search", primary=True)
        self.initial_focus = self.return_button
        self.column.addWidget(self.refresh, 0, Qt.AlignmentFlag.AlignLeft)
        self.column.addWidget(self.feedback)
        self.progress = QProgressBar()
        self.progress.setAccessibleName("Progresso da manutenção")
        self.progress.hide()
        self.column.addWidget(self.progress)
        self.cancel = action("Cancelar operação")
        self.cancel.hide()
        self.column.addWidget(self.cancel, 0, Qt.AlignmentFlag.AlignLeft)
        self.rows = {}
        self.visited = False
        self.queries = {}
        self.updates = {}
        self.sources = {}
        cards = []
        for key, (name, use) in PURPOSE.items():
            symbol = {
                ComponentId.YT_DLP: "downloads",
                ComponentId.DENO: "tools",
                ComponentId.FFMPEG_FFPROBE: "video",
                ComponentId.LIBREOFFICE: "document",
                ComponentId.OCR: "search",
            }[key]
            card = self.panel(name, use, symbol)
            state = Notice(appearance, "primaria", "Ainda não verificado", compact=True)
            self.rows[key] = state
            card.body.addWidget(state, 0, Qt.AlignmentFlag.AlignLeft)
            details = action("Detalhes", quiet=True)
            details.setAccessibleName(f"Detalhes de {name}")
            details.setCheckable(True)
            card.body.addWidget(details)
            extra = QWidget()
            inside = QVBoxLayout(extra)
            inside.setContentsMargins(0, 0, 0, 0)
            self.sources[key] = label("", appearance, "small", muted=True)
            inside.addWidget(self.sources[key])
            self.queries[key] = action("Consultar versão online")
            self.queries[key].setAccessibleName(f"Consultar versão online de {name}")
            inside.addWidget(self.queries[key])
            self.updates[key] = action("Aplicar atualização")
            inside.addWidget(self.updates[key])
            self.updates[key].hide()
            if key is ComponentId.YT_DLP:
                self.repair = action("Reparar yt-dlp")
                inside.addWidget(self.repair)
                self.repair.hide()
            if key is ComponentId.LIBREOFFICE:
                self.select = action("Selecionar instalação existente…")
                self.install = action("Preparar instalador oficial")
                self.choose_install_folder = action("Escolher pasta de instalação…")
                self.target = label("", appearance, "small")
                self.copy = action("Copiar destino")
                self.launch = action("Abrir instalador oficial")
                self.verify = action("Verificar instalação")
                for btn in (
                    self.select,
                    self.choose_install_folder,
                    self.install,
                    self.target,
                    self.copy,
                    self.launch,
                    self.verify,
                ):
                    inside.addWidget(btn)
                self.show_installer(False)
                self.verify.hide()
            extra.hide()
            details.toggled.connect(extra.setVisible)
            card.body.addWidget(extra)
            card.body.addStretch()
            cards.append(card)
        grid = AdaptiveGrid(cards)
        self.grids.append(grid)
        self.column.addLayout(grid)

    def showEvent(self, event):
        super().showEvent(event)
        if not self.visited:
            self.visited = True
            self.firstVisit.emit()

    def show_installer(self, show):
        for w in (self.target, self.copy, self.launch):
            w.setVisible(show)


class DiagnosticsPage(InternalPage):
    def __init__(self, appearance, back):
        super().__init__(
            appearance,
            "Diagnóstico e suporte",
            "Confira localmente as pastas e os recursos do aplicativo.",
            back,
        )
        self.run = action("Executar diagnóstico", "search", primary=True)
        self.initial_focus = self.run
        self.column.addWidget(self.run, 0, Qt.AlignmentFlag.AlignLeft)
        self.column.addWidget(self.feedback)
        self.progress = QProgressBar()
        self.progress.setAccessibleName("Executando diagnóstico local")
        self.progress.setRange(0, 0)
        self.progress.hide()
        self.column.addWidget(self.progress)
        self.time = label(
            "Nenhuma verificação nesta sessão.", appearance, "small", muted=True
        )
        self.column.addWidget(self.time)
        self.rows = []
        cards = []
        for name in (
            "Perfil do aplicativo",
            "Pasta de downloads",
            *(title for title, _ in PURPOSE.values()),
        ):
            card = self.panel(name)
            status = Notice(
                appearance, "primaria", "Aguardando diagnóstico", compact=True
            )
            detail = label("", appearance, "small", muted=True)
            self.rows.append((status, detail))
            card.body.addWidget(status, 0, Qt.AlignmentFlag.AlignLeft)
            card.body.addWidget(detail)
            cards.append(card)
        grid = AdaptiveGrid(cards)
        self.grids.append(grid)
        self.column.addLayout(grid)


class AboutPage(InternalPage):
    def __init__(self, appearance, back):
        super().__init__(
            appearance,
            "Sobre o EduDownloader",
            "Ferramentas locais para preparar materiais educacionais.",
            back,
        )
        self.initial_focus = self.return_button
        identity = self.panel(APP_NAME, f"Versão {APP_VERSION}")
        self.logo = QLabel()
        self.logo.setAccessibleName("Logotipo do EduDownloader")
        self.logo.hide()
        identity.body.insertWidget(0, self.logo)
        identity.body.addWidget(
            label("© 2026 John-Harrison291 · Licença MIT", appearance)
        )
        self.column.addWidget(identity)
        info = self.panel(
            "Licenças e avisos",
            "Consulte os documentos disponíveis nesta cópia do aplicativo.",
        )
        self.licenses = QComboBox()
        self.licenses.addItems(
            [
                "EduDownloader",
                "Avisos de terceiros",
                "Fontes e componentes",
                "Nunito Sans",
            ]
        )
        info.body.addWidget(group(appearance, "Documento", self.licenses))
        self.read = action("Ler documento")
        info.body.addWidget(self.read, 0, Qt.AlignmentFlag.AlignLeft)
        self.open_folder = action("Abrir pasta de licenças", "files", quiet=True)
        info.body.addWidget(self.open_folder, 0, Qt.AlignmentFlag.AlignLeft)
        self.viewer = QPlainTextEdit()
        self.viewer.setReadOnly(True)
        self.viewer.setAccessibleName("Conteúdo do documento local")
        self.viewer.setMinimumHeight(200)
        self.viewer.hide()
        info.body.addWidget(self.viewer)
        self.column.addWidget(info)
        self.column.addWidget(self.feedback)

    def set_logo(self, icon):
        self.logo.setPixmap(icon.pixmap(QSize(64, 64), self.devicePixelRatioF()))
        self.logo.setVisible(not icon.isNull())
