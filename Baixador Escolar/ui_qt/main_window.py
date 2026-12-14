"""Janela experimental de fontes, com serviços de sessão e páginas persistentes."""

from pathlib import Path

from PySide6.QtCore import QEvent, QObject, QSize, QStandardPaths, Qt, QTimer, Signal
from PySide6.QtGui import (
    QColor,
    QFontMetrics,
    QIcon,
    QKeySequence,
    QPainter,
    QPalette,
    QPixmap,
    QShortcut,
)
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QHBoxLayout,
    QMainWindow,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from .appearance import Appearance, DEFAULT_SCALE, TOKENS
from .brand import BrandReader
from .components import announce, button, label
from .functional.downloads import DownloadsPage
from .functional.home import HomePage
from .functional.library import LibraryPage
from .functional.tools import ToolsWorkspace
from .functional.internal import InternalWorkspace, read_appearance
from .functional.session import DownloadSession, TERMINAL
from .functional.startup import StartupPage
from .functional.widgets import LinkPage, confirm
from .icons import ActionIcon
from .functional.internal_pages import PreferencesPage
from .navigation import Navigator
from .sidebar import DESTINATIONS, Sidebar


class TrailIcon(QWidget):
    def __init__(self):
        super().__init__()
        self.icon = QIcon()
        self.setFixedSize(18, 18)

    def paintEvent(self, event):
        with QPainter(self) as painter:
            self.icon.paint(painter, self.rect())


class MotionSetting(QObject):
    toggled = Signal(bool)

    def __init__(self, reduced):
        super().__init__(reduced)
        self.reduced = reduced
        reduced.toggled.connect(lambda value: self.toggled.emit(not value))

    def isChecked(self):
        return not self.reduced.isChecked()

    def setChecked(self, value):
        self.reduced.setChecked(not value)


class WindowSettings:
    def __init__(self, page):
        self.page = page
        self.theme = page.theme
        self.text_scale = page.scale
        self.text_scale.setCurrentText(f"{DEFAULT_SCALE}%")
        self.notifications = page.notices
        self.notifications.setChecked(True)
        self.animations = MotionSetting(page.reduced)


class MainWindow(QMainWindow):
    ready = Signal()
    session_prepared = Signal()

    def __init__(
        self, *, settings_store=None, brand_path=None, profile=None, session=None
    ):
        super().__init__()
        self.setMinimumSize(420, 320)
        self._store = settings_store
        self._closing = self._shown = False
        self.stack = QStackedWidget()
        self.stack.setAccessibleName("Conteúdo da página")
        self.navigator = Navigator(self.stack)
        self.appearance = Appearance(QApplication.instance(), self)
        self.settings = WindowSettings(PreferencesPage(self.appearance, self.navigate))
        if settings_store is not None:
            values = read_appearance(settings_store)
            for key, widget in (
                ("theme", self.settings.theme),
                ("scale", self.settings.text_scale),
            ):
                if key in values:
                    widget.setCurrentText(values[key])
            for key, widget in (
                ("motion", self.settings.animations),
                ("notices", self.settings.notifications),
            ):
                if key in values:
                    widget.setChecked(values[key])
        self.settings.theme.currentTextChanged.connect(self.appearance.theme)
        self.settings.text_scale.currentTextChanged.connect(
            lambda value: self.appearance.text_scale(int(value[:-1]))
        )
        self.appearance.theme(self.settings.theme.currentText())
        self.appearance.text_scale(int(self.settings.text_scale.currentText()[:-1]))
        self.brand_reader = (
            BrandReader(self, brand_path) if brand_path is not None else None
        )
        if self.brand_reader:
            self.brand_reader.loaded.connect(
                self._apply_brand, Qt.ConnectionType.QueuedConnection
            )
        self._poller = QTimer(self, interval=40)
        self._poller.timeout.connect(self._poll)
        self.setWindowTitle("EduDownloader")
        area = self.screen().availableGeometry()
        self.resize(min(1280, area.width() - 24), min(720, area.height() - 64))
        self.routes = {}
        self._expanded = False
        self._mode = ""
        self._trail_icons = {key: QIcon(ActionIcon(key)) for key in DESTINATIONS}
        self.surfaces = QStackedWidget()
        self.setCentralWidget(self.surfaces)
        host = self.workspace = QWidget()
        self.surfaces.addWidget(host)
        self.startup_page = StartupPage(self.appearance)
        self.surfaces.addWidget(self.startup_page)
        self._ready_announced = False
        self.startup_page.proceed.clicked.connect(self._enter_workspace)
        outer = QHBoxLayout(host)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        self.side = Sidebar(self.appearance)
        self.settings.animations.toggled.connect(self.side.set_motion)
        self.side.set_motion(self.settings.animations.isChecked())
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
        self.escape.activated.connect(self._escape_context)
        self.navigator.activated.connect(self._activated)
        QApplication.instance().focusChanged.connect(self._focus_changed)
        for sequence, callback in (
            ("Alt+Left", self.navigator.back),
            ("Ctrl+Tab", lambda: self._step(1)),
            ("Ctrl+Shift+Tab", lambda: self._step(-1)),
        ):
            shortcut = QShortcut(QKeySequence(sequence), self)
            shortcut.activated.connect(callback)
        self.appearance.scaleChanged.connect(self._reflow)
        self.appearance.colorsChanged.connect(self.trail.update)
        status = self.statusBar()
        status.setSizeGripEnabled(False)
        status.hide()
        status.messageChanged.connect(lambda message: status.setVisible(bool(message)))
        self.surfaces.installEventFilter(self)
        self._reflow()
        if session is not None:
            profile = session.profile
        if profile is None:
            data = QStandardPaths.writableLocation(
                QStandardPaths.StandardLocation.GenericDataLocation
            )
            profile = Path(data) / "EduDownloader-Laboratorio" / "DownloadsQt"
        self.sessions = []
        self.session = session or DownloadSession(profile)
        try:
            self._make_pages()
            self.download_page.bind(self.session)
            self.internal.bind_downloads(self.download_page)
            self.navigate("home")
            self.session_prepared.connect(
                self._announce_ready, Qt.ConnectionType.QueuedConnection
            )
            self.session.startup.add_done_callback(
                lambda _: self.session_prepared.emit()
            )
        except Exception:
            self.prepare_shutdown()
            self.wait_closed()
            raise

    def _announce_ready(self):
        if self._closing or not self._shown or self._ready_announced:
            return
        if not self.session.startup.done() or self.session.startup.exception():
            self.surfaces.setCurrentWidget(self.startup_page)
            if self.session.startup.done():
                self.startup_page.failed()
            return
        self._enter_workspace()

    def _enter_workspace(self):
        if self._closing or self._ready_announced:
            return
        self.surfaces.setCurrentWidget(self.workspace)
        self._ready_announced = True
        if self.navigator.current == "home":
            self.home.entry.setFocus()
        self.ready.emit()

    def _make_header(self, main):
        bar = QWidget()
        bar.setAutoFillBackground(True)
        bar.setBackgroundRole(QPalette.ColorRole.Base)
        bar.setMinimumHeight(64)
        self.header_layout = QHBoxLayout(bar)
        self.header_layout.setSpacing(TOKENS.spacing)
        self.trail = TrailIcon()
        self.header_layout.addWidget(self.trail)
        self.header = label("", self.appearance, "strong", muted=True)
        self.header_layout.addWidget(self.header, 1)
        self.theme_button = button("Alternar tema", icon_only=True)
        self.theme_button.setProperty("buttonRole", "quiet")
        self.theme_button.setFixedSize(44, 44)
        self.theme_button.setIconSize(QSize(20, 20))
        self.theme_button.clicked.connect(
            lambda: self.settings.theme.setCurrentText(self._opposite_theme())
        )
        self.appearance.colorsChanged.connect(self._theme_icon)
        self._theme_icon()
        self.header_layout.addWidget(self.theme_button)
        main.addWidget(bar)

    def _opposite_theme(self):
        return (
            "Claro"
            if QColor(self.appearance.colors["fundo"]).lightness() < 128
            else "Escuro"
        )

    def _theme_icon(self):
        target = self._opposite_theme()
        self.theme_button.setIcon(
            QIcon(ActionIcon("sun" if target == "Claro" else "moon"))
        )
        text = f"Ativar tema {target.lower()}"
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
        self.home = HomePage(a)
        self.download_page = DownloadsPage(a)
        self.settings.animations.toggled.connect(
            self.download_page.queue_panel.set_motion
        )
        self.download_page.queue_panel.set_motion(self.settings.animations.isChecked())
        self.home.navigate.connect(self.navigate)
        self.home.forward.connect(self._forward_link)
        self.register_page("home", "Início", "home", self.home, self.home.entry)
        self.register_page(
            "downloads",
            "Downloads",
            "downloads",
            self.download_page,
            self.download_page.entry,
        )

        profile = self.session.profile
        self.library = LibraryPage(
            a, profile, self.session.destination, self._forward_file
        )
        self.sessions.append(self.library)
        self.register_page(
            "files", "Meus arquivos", "files", self.library, self.library.initial_focus
        )
        self.tools = ToolsWorkspace(a, profile, self.navigate, self.navigator.back)
        self.settings.animations.toggled.connect(self.tools.set_motion)
        self.tools.set_motion(self.settings.animations.isChecked())
        self.tools.on_complete = self._completed
        self.download_page.completed.connect(
            lambda message: self._completed("downloads", message)
        )
        self.sessions.append(self.tools)
        self.register_page(
            "tools",
            "Ferramentas",
            "tools",
            self.tools.catalog,
            self.tools.catalog.initial_focus,
        )
        for route, tool in self.tools.pages.items():
            self.register_page(
                route, tool.accessibleName(), "tools", tool, tool.initial_focus
            )
        self.internal = InternalWorkspace(
            a,
            profile,
            self.settings,
            self.navigate,
            self.navigator.back,
            store=self._store,
        )
        self.sessions.append(self.internal)
        for route, page in self.internal.pages.items():
            self.register_page(
                route, page.accessibleName(), "settings", page, page.initial_focus
            )

    def _apply_brand(self, image):
        if not self._closing:
            icon = QIcon(QPixmap.fromImage(image))
            self.setWindowIcon(icon)
            self.startup_page.set_logo(icon)
            self.side.set_logo(icon)
            self.internal.set_logo(icon)
            self._update_title()

    def showEvent(self, event):
        super().showEvent(event)
        if not self._shown:
            self._shown = True
            if self.brand_reader:
                self.brand_reader.start()
            self._announce_ready()

    def navigate(self, route):
        return self.navigator.open(route)

    def _step(self, offset):
        keys = tuple(self.buttons)
        if not self._closing:
            self.navigate(keys[(keys.index(self.primary_route()) + offset) % len(keys)])

    def _forward_file(self, route, path):
        tool = self.tools.pages[route]
        if tool.accept_source(path):
            self.navigate(route)
            return True
        return False

    def _forward_link(self, link):
        if self.navigator.current == "home" and self.download_page.prepare_link(link):
            self.navigate("downloads")
            self.download_page.entry.setFocus()

    def _completed(self, route, message):
        if (
            not self._closing
            and route != self.navigator.current
            and self.settings.notifications.isChecked()
        ):
            self.statusBar().showMessage(message, 6000)
            announce(self.statusBar(), message)

    def _escape_context(self):
        if self._mode == "expanded":
            self._toggle_menu()
        elif self.navigator.current not in DESTINATIONS:
            self.navigator.back()

    def prepare_shutdown(self):
        if self._closing:
            return
        self._closing = True
        self.navigator.close()
        self.side.slide.stop()
        self.appearance.close()
        if self.brand_reader:
            self.brand_reader.requestInterruption()
        if hasattr(self, "download_page"):
            self.download_page.timer.stop()
            self.download_page.notice_timer.stop()
        if getattr(getattr(self, "download_page", None), "picker", None) is not None:
            self.download_page.picker.reject()
        for service in self.sessions:
            service.begin_close()
        self.session.begin_close()

    def workers_closed(self):
        return (
            self.session.stopped
            and all(service.stopped for service in self.sessions)
            and (self.brand_reader is None or not self.brand_reader.isRunning())
        )

    def _poll(self):
        if self.workers_closed():
            self.close()
        elif self.session.queue and self.session.queue.control_error:
            self.statusBar().showMessage(self.session.queue.control_error)

    def wait_closed(self):
        for service in self.sessions:
            service.wait_closed()
        self.session.wait_closed()
        if self.brand_reader:
            self.brand_reader.wait()

    def closeEvent(self, event):
        queue = self.session.queue
        active = queue and any(i.state not in TERMINAL for i in queue.items())
        if not self._closing and (active or self.tools.busy or self.internal.busy):
            if not confirm(
                self,
                "Encerrar atividades?",
                "Há atividades em andamento. Deseja encerrá-las e sair?",
                "Encerrar e sair",
                "Continuar usando",
            ):
                event.ignore()
                return
        self.prepare_shutdown()
        if not self.workers_closed():
            self.centralWidget().setEnabled(False)
            self.statusBar().showMessage("Encerrando as tarefas…")
            self._poller.start()
            event.ignore()
            return
        self._poller.stop()
        if self._store is not None:
            self._store.sync()
        super().closeEvent(event)

    def primary_route(self):
        return self.routes[self.navigator.current][0]

    def _focus_changed(self, previous, current):
        page = self.stack.currentWidget()
        if isinstance(page, LinkPage):
            page.reveal_focus()

    def _activated(self, route):
        parent = self.routes[route][0]
        self._update_title()
        self.buttons[parent].setChecked(True)
        self.compact_nav.setCurrentIndex(self.compact_nav.findData(parent))
        self.trail.icon = self._trail_icons[parent]
        self.trail.update()
        self.escape.setEnabled(self._mode == "expanded" or route not in DESTINATIONS)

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
        self._reflow(animate_menu=True)
        self.side.toggle.setFocus(Qt.FocusReason.ShortcutFocusReason)

    def _reflow(self, *, animate_menu=False):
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
            self.side.present(mode, animate=animate_menu)
            if mode == "picker" and on_side:
                self.compact_nav.setFocus()
            elif focus is self.compact_nav or (
                focus is self.side.toggle and mode == "wide"
            ):
                if self.navigator.current:
                    self.buttons[self.primary_route()].setFocus()
            self.escape.setEnabled(
                mode == "expanded"
                or bool(
                    self.navigator.current
                    and self.navigator.current not in DESTINATIONS
                )
            )
            self._mode = mode
            self._update_title()
        else:
            self.side.present(mode)
        inset = 12 if mode == "picker" else min(46, max(22, round(width * 0.03)))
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
