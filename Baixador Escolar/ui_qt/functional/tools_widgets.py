"""Estrutura das fichas de preparação e cartões de navegação."""

from PySide6.QtCore import QEvent, QPoint, QRect, Qt
from PySide6.QtGui import QPainter, QPalette
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from ..components import label
from ..components import FormPage
from .tools_config import GROUPS, TOOLS
from .widgets import AdaptiveGrid, Badge, Panel, heading, icon


class ToolPanel(Panel):
    """Atualiza a altura da coluna quando um estado assíncrono passa a ocupar mais linhas."""

    def event(self, event):
        result = super().event(event)
        if event.type() in (QEvent.Type.LayoutRequest, QEvent.Type.Resize) and hasattr(
            self, "body"
        ):
            height = self.body.heightForWidth(self.width())
            if height >= 0 and self.minimumHeight() != height:
                self.setMinimumHeight(height)
        return result


class MaterialPage(FormPage):
    def __init__(self, appearance, title):
        super().__init__()
        self.appearance = appearance
        self.setAccessibleName(title)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.widget().setBackgroundRole(QPalette.ColorRole.Window)
        self.content.setContentsMargins(0, 0, 0, 0)
        self.panel = QWidget()
        self.panel.setMaximumWidth(1320)
        self.panel.setSizePolicy(
            QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred
        )
        wrap = QHBoxLayout()
        wrap.addStretch(1)
        wrap.addWidget(self.panel, 1000)
        wrap.addStretch(1)
        self.content.addLayout(wrap)
        self.content.addStretch()
        self.column = QVBoxLayout(self.panel)
        self.column.setSpacing(16)
        appearance.scaleChanged.connect(self.reflow)
        QApplication.instance().focusChanged.connect(self.follow_focus)

    def follow_focus(self, previous, current):
        if current and self.isVisible() and self.widget().isAncestorOf(current):
            viewport = self.viewport()
            top = current.mapTo(viewport, QPoint()).y()
            bottom = top + current.height()
            caption = getattr(current, "field_label", None)
            if caption is not None and caption.isVisibleTo(self):
                label_top = caption.mapTo(viewport, QPoint()).y()
                if bottom - label_top + 12 <= viewport.height():
                    top = min(top, label_top)
            scroll = self.verticalScrollBar()
            if top < 6 or current.height() + 12 > viewport.height():
                scroll.setValue(scroll.value() + top - 6)
            elif bottom > viewport.height() - 6:
                scroll.setValue(scroll.value() + bottom - viewport.height() + 6)

    def focusNextPrevChild(self, forward):
        moved = super().focusNextPrevChild(forward)
        if moved:
            self.follow_focus(None, QApplication.focusWidget())
        return moved

    def reflow(self):
        width = self.viewport().width()
        inset = 14 if width < 600 else max(22, min(52, round(width * 0.04)))
        self.column.setContentsMargins(inset, 18 if width < 600 else 30, inset, 24)
        self.arrange((width - 2 * inset) * 10.5 / self.appearance.font().pointSizeF())
        self.follow_focus(None, QApplication.focusWidget())

    def arrange(self, width):
        pass

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.reflow()


class ToolTile(QPushButton):
    def __init__(self, appearance, spec):
        super().__init__()
        self.setAccessibleName(spec.title)
        self.setAccessibleDescription(spec.description)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setProperty("buttonRole", "tile")
        policy = QSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        policy.setHeightForWidth(True)
        self.setSizePolicy(policy)
        self.arrow = icon("forward")
        self.row = QHBoxLayout(self)
        self.row.setSpacing(11)
        self.row.setContentsMargins(14, 15, 28, 15)
        self.row.addWidget(Badge(spec.symbol, 39), 0, Qt.AlignmentFlag.AlignTop)
        copy = QVBoxLayout()
        copy.setSpacing(4)
        self.title = label(spec.title, appearance, "strong")
        self.detail = label(spec.description, appearance, "small", muted=True)
        copy.addWidget(self.title)
        copy.addWidget(self.detail)
        copy.addStretch()
        self.row.addLayout(copy, 1)
        appearance.scaleChanged.connect(self.fit_text)
        self.setMinimumHeight(104)

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            event.accept()
            if not event.isAutoRepeat():
                self.click()
            return
        super().keyPressEvent(event)

    def heightForWidth(self, width):
        if not hasattr(self, "detail"):
            return 104
        text_width = max(1, width - 14 - 28 - 11 - 39)
        return max(
            104,
            34
            + self.title.heightForWidth(text_width)
            + self.detail.heightForWidth(text_width),
        )

    def fit_text(self):
        if self.width() >= 130:
            self.setMinimumHeight(self.heightForWidth(self.width()))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.fit_text()

    def paintEvent(self, event):
        super().paintEvent(event)
        with QPainter(self) as painter:
            painter.setOpacity(1.0 if self.underMouse() or self.hasFocus() else 0.65)
            self.arrow.paint(
                painter, QRect(self.width() - 28, self.height() - 29, 17, 17)
            )


class ToolCatalog(MaterialPage):
    def __init__(self, appearance, navigate):
        super().__init__(appearance, "Ferramentas")
        self.column.addWidget(
            heading(
                appearance,
                "Ferramentas",
                "Escolha o que deseja fazer com seus materiais.",
                role="hero",
            )
        )
        self.grids = []
        self.buttons = {}
        for title, routes in GROUPS:
            line = QHBoxLayout()
            line.addWidget(label(title.upper(), appearance, "eyebrow", muted=True), 1)
            count = len(routes)
            counter = label(
                f"{count} ferramenta" + ("s" if count != 1 else ""),
                appearance,
                "label",
                muted=True,
            )
            line.addWidget(counter)
            self.column.addLayout(line)
            tiles = []
            for route in routes:
                tile = ToolTile(appearance, TOOLS[route])
                tile.clicked.connect(lambda checked=False, name=route: navigate(name))
                self.buttons[route] = tile
                tiles.append(tile)
            grid = AdaptiveGrid(tiles)
            self.grids.append(grid)
            self.column.addLayout(grid)
        self.initial_focus = self.buttons["pdf_word"]
        self.reflow()

    def arrange(self, width):
        for grid in getattr(self, "grids", ()):
            grid.arrange(4 if width >= 810 else 2 if width >= 455 else 1)
