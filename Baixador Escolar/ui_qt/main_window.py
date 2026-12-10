"""Janela experimental do EduDownloader e registro das páginas de demonstração."""

from PySide6.QtCore import QEvent, QPoint, QRect, QSize, Qt
from PySide6.QtGui import (
    QActionGroup,
    QFontMetrics,
    QIcon,
    QKeySequence,
    QPainter,
    QPalette,
    QShortcut,
)
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QHBoxLayout,
    QMenu,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from .appearance import THEMES, TOKENS
from .components import Card, button, label
from .icons import ActionIcon
from .pages import FormPage
from .shell import LaboratoryWindow
from .sidebar import DESTINATIONS, Sidebar


class TrailIcon(QWidget):
    def __init__(self):
        super().__init__()
        self.icon = QIcon()
        self.setFixedSize(18, 18)

    def paintEvent(self, event):
        with QPainter(self) as painter:
            self.icon.paint(painter, self.rect())


class DestinationPage(FormPage):
    """Conteúdo provisório com acesso explícito aos ensaios da fundação."""

    def __init__(self, appearance, title, description):
        super().__init__()
        self.setAccessibleName(title)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.content.setContentsMargins(0, 0, 0, 0)
        self.content.setSpacing(0)
        self.widget().setBackgroundRole(QPalette.ColorRole.Window)
        self.panel = QWidget()
        self.panel.setMaximumWidth(1320)
        self.panel.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred
        )
        center = QHBoxLayout()
        center.setContentsMargins(0, 0, 0, 0)
        center.addStretch(1)
        center.addWidget(self.panel, 1000)
        center.addStretch(1)
        self.content.addLayout(center)
        self.content.addStretch()
        self.column = QVBoxLayout(self.panel)
        self.column.setSpacing(TOKENS.spacing)
        self.column.addWidget(label(title, appearance, "title"))
        self.column.addWidget(label(description, appearance, muted=True))
        self.column.addSpacing(TOKENS.margin)
        self.initial_focus = None
        self.widget().installEventFilter(self)

    def add_example(self, appearance, title, description, action_text, callback):
        card = Card(appearance, title, description)
        action = button(action_text, primary=self.initial_focus is None)
        action.clicked.connect(callback)
        card.content.addWidget(action, 0, Qt.AlignmentFlag.AlignLeft)
        self.column.addWidget(card)
        if self.initial_focus is None:
            self.initial_focus = action

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "column"):
            margin = min(58, max(12, self.viewport().width() // 25))
            self.column.setContentsMargins(margin, 28, margin, 32)
            self.reveal_focus()

    def eventFilter(self, watched, event):
        result = super().eventFilter(watched, event)
        if watched is self.widget() and event.type() in (
            QEvent.Type.Resize,
            QEvent.Type.LayoutRequest,
        ):
            self.reveal_focus()
        return result

    def reveal_focus(self):
        focus = QApplication.focusWidget()
        if focus is not None and self.widget().isAncestorOf(focus):
            bounds = QRect(focus.mapTo(self.viewport(), QPoint()), focus.size())
            if not self.viewport().rect().contains(bounds):
                self.ensureWidgetVisible(focus, 4, 8)


class MainWindow(LaboratoryWindow):
    def __init__(self, *, settings_store=None, brand_path=None):
        super().__init__(settings_store=settings_store, brand_path=brand_path)
        self.setWindowTitle("EduDownloader")
        area = self.screen().availableGeometry()
        self.resize(min(1280, area.width() - 24), min(720, area.height() - 64))
        self.routes = {}
        self._expanded = False
        self._mode = ""
        self._trail_icons = {key: QIcon(ActionIcon(key)) for key in DESTINATIONS}
        host = QWidget()
        self.setCentralWidget(host)
        outer = QHBoxLayout(host)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        self.side = Sidebar(self.appearance)
        self.buttons = self.side.buttons
        self.side.requested.connect(self.navigate)
        self.side.toggled.connect(self._toggle_menu)
        outer.addWidget(self.side)
        main = QVBoxLayout()
        main.setSpacing(0)
        outer.addLayout(main, 1)
        self._make_header(main)
        self.compact_nav = QComboBox()
        self.compact_nav.setAccessibleName("Ir para página")
        for key, title in DESTINATIONS.items():
            self.compact_nav.addItem(title, key)
        self.compact_nav.activated.connect(
            lambda i: self.navigate(self.compact_nav.itemData(i))
        )
        main.addWidget(self.compact_nav)
        main.addWidget(self.stack, 1)
        self.escape = QShortcut(QKeySequence(Qt.Key.Key_Escape), self)
        self.escape.activated.connect(self._toggle_menu)
        self._make_pages()
        self.navigator.activated.connect(self._activated)
        QApplication.instance().focusChanged.connect(self._focus_changed)
        self.artwork.brandReady.connect(self.side.set_logo)
        self.artwork.brandReady.connect(self.setWindowIcon)
        self.artwork.brandReady.connect(self._update_title)
        self.appearance.scaleChanged.connect(self._reflow)
        self.appearance.colorsChanged.connect(self.trail.update)
        status = self.statusBar()
        status.setSizeGripEnabled(False)
        status.hide()
        status.messageChanged.connect(lambda message: status.setVisible(bool(message)))
        host.installEventFilter(self)
        self._reflow()
        self.navigate("home")

    def _make_header(self, main):
        bar = QWidget()
        bar.setAutoFillBackground(True)
        bar.setBackgroundRole(QPalette.ColorRole.Base)
        bar.setMinimumHeight(64)
        self.header_layout = QHBoxLayout(bar)
        self.header_layout.setSpacing(TOKENS.spacing)
        self.back_button = button("Voltar à página anterior", icon_only=True)
        self.back_button.setIcon(QIcon(ActionIcon("back")))
        self.back_button.clicked.connect(self.navigator.back)
        self.header_layout.addWidget(self.back_button)
        self.trail = TrailIcon()
        self.header_layout.addWidget(self.trail)
        self.header = label("", self.appearance, "section")
        self.header_layout.addWidget(self.header, 1)
        self.theme_button = button("Escolher tema", icon_only=True)
        self.theme_button.setIcon(QIcon(ActionIcon("theme")))
        self.theme_button.setIconSize(QSize(20, 20))
        menu = QMenu(self.theme_button)
        group = QActionGroup(menu)
        self.theme_actions = {}
        for choice in THEMES:
            action = menu.addAction(choice)
            action.setCheckable(True)
            group.addAction(action)
            action.triggered.connect(
                lambda checked=False, text=choice: self.settings.theme.setCurrentText(
                    text
                )
            )
            self.theme_actions[choice] = action
        self.theme_button.setMenu(menu)
        self.settings.theme.currentTextChanged.connect(self._theme_label)
        self._theme_label(self.settings.theme.currentText())
        self.header_layout.addWidget(self.theme_button)
        main.addWidget(bar)

    def _theme_label(self, choice):
        self.theme_actions[choice].setChecked(True)
        text = f"Escolher tema · Atual: {choice}"
        self.theme_button.setAccessibleName(text)
        self.theme_button.setToolTip(text)

    def register_page(self, key, title, parent_route, page, focus):
        """Rotas internas apontam para um dos cinco destinos do menu."""
        if parent_route not in DESTINATIONS:
            raise ValueError("Destino principal desconhecido")
        self.navigator.register(key, page, focus)
        self.routes[key] = (parent_route, title)

    def _make_pages(self):
        a = self.appearance
        home = DestinationPage(
            a, "Início", "Explore os destinos desta janela experimental."
        )
        home.add_example(
            a,
            "Downloads de exemplo",
            "Experimente a fila sintética e acompanhe uma tarefa enquanto navega.",
            "Ir para Downloads",
            lambda: self.navigate("downloads"),
        )
        home.add_example(
            a,
            "Arquivos de exemplo",
            "Experimente a busca e retome a seleção ao voltar à lista.",
            "Ir para Meus arquivos",
            lambda: self.navigate("files"),
        )
        self.register_page("home", "Início", "home", home, home.initial_focus)
        for key, heading, description, action, sample, focus in (
            (
                "downloads",
                "Fila de exemplo",
                "Adicione e cancele tarefas locais com um nome de amostra.",
                "Abrir fila de exemplo",
                self.downloads,
                self.downloads.entry,
            ),
            (
                "files",
                "Biblioteca de exemplo",
                "Busque, selecione e percorra uma lista de materiais sintéticos.",
                "Explorar amostras",
                self.files,
                self.files.search,
            ),
            (
                "tools",
                "Processamento de exemplo",
                "Escolha um dos dois documentos de amostra para acompanhar o processamento local.",
                "Abrir ensaio de documento",
                self.documents,
                self.documents.choose_button,
            ),
            (
                "settings",
                "Aparência e avisos",
                "Ajuste o tema, a escala do texto, as animações e os avisos deste laboratório.",
                "Ajustar a janela",
                self.settings,
                self.settings.theme,
            ),
        ):
            title = DESTINATIONS[key]
            child = f"lab.{key}"
            page = DestinationPage(
                a, title, "Página provisória para homologação da navegação."
            )
            page.add_example(
                a,
                heading,
                description,
                action,
                lambda checked=False, route=child: self.navigate(route),
            )
            self.register_page(key, title, key, page, page.initial_focus)
            self.register_page(child, heading, key, sample, focus)

    def primary_route(self):
        return self.routes[self.navigator.current][0]

    def _focus_changed(self, previous, current):
        page = self.stack.currentWidget()
        if isinstance(page, DestinationPage):
            page.reveal_focus()

    def _activated(self, route):
        parent = self.routes[route][0]
        self._update_title()
        self.buttons[parent].setChecked(True)
        self.compact_nav.setCurrentIndex(self.compact_nav.findData(parent))
        self.back_button.setVisible(self.navigator.can_go_back)
        self.trail.icon = self._trail_icons[parent]
        self.trail.update()

    def _update_title(self):
        if self.navigator.current:
            title = self.routes[self.navigator.current][1]
            if self._mode == "rail" and self.side.logo.isNull():
                title = f"EduDownloader · {title}"
            self.header.setText(title)

    def _toggle_menu(self):
        if self._mode not in ("rail", "expanded"):
            return
        self._expanded = not self._expanded
        self._reflow()
        self.side.toggle.setFocus(Qt.FocusReason.ShortcutFocusReason)

    def _reflow(self):
        width, height = self.centralWidget().width(), self.centralWidget().height()
        if (
            width < max(620, self.side.expanded_width + 360)
            or height < self.side.rail_height
        ):
            mode = "picker"
        elif width > max(
            1100, QFontMetrics(self.appearance.font()).horizontalAdvance("M") * 80
        ):
            mode = "wide"
        else:
            mode = "expanded" if self._expanded else "rail"
        if mode in ("wide", "picker"):
            self._expanded = False
        if mode != self._mode:
            focus = QApplication.focusWidget()
            on_side = focus is not None and self.side.isAncestorOf(focus)
            self.side.setVisible(mode != "picker")
            self.compact_nav.setVisible(mode == "picker")
            self.side.present(mode)
            if mode == "picker" and on_side:
                self.compact_nav.setFocus()
            elif focus is self.compact_nav or (
                focus is self.side.toggle and mode == "wide"
            ):
                if self.navigator.current:
                    self.buttons[self.primary_route()].setFocus()
            self.escape.setEnabled(mode == "expanded")
            self._mode = mode
            self._update_title()
        else:
            self.side.present(mode)
        inset = 12 if mode == "picker" else 32
        self.header_layout.setContentsMargins(inset, 8, inset, 8)

    def eventFilter(self, watched, event):
        if (
            watched is self.centralWidget()
            and event.type() == QEvent.Type.Resize
            and hasattr(self, "escape")
        ):
            self._reflow()
        return super().eventFilter(watched, event)

    def event(self, event):
        result = super().event(event)
        if event.type() == QEvent.Type.DevicePixelRatioChange and hasattr(
            self, "escape"
        ):
            self.side.refresh_logo()
        return result
