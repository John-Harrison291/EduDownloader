"""Primitivas das fichas 01 e 02, com geometria em unidades lógicas."""

from PySide6.QtCore import QPoint, QRect, QSize, Qt, QTimer
from PySide6.QtGui import QColor, QIcon, QPainter, QPalette
from PySide6.QtWidgets import (
    QApplication,
    QBoxLayout,
    QGridLayout,
    QHBoxLayout,
    QLineEdit,
    QMessageBox,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from ..appearance import TOKENS
from ..components import button, label
from ..icons import ActionIcon
from ..components import FormPage


def icon(symbol, primary=False):
    return QIcon(ActionIcon(symbol, primary))


def action(text, symbol=None, *, primary=False, quiet=False):
    control = button(text, primary=primary)
    if symbol:
        control.setIcon(icon(symbol, primary))
        control.setIconSize(QSize(18, 18))
        if symbol == "forward":
            control.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
    if quiet:
        control.setProperty("buttonRole", "quiet")
    control.setCursor(Qt.CursorShape.PointingHandCursor)
    return control


def confirm(parent, title, message, proceed, keep):
    dialog = QMessageBox(
        QMessageBox.Icon.Question, title, message, parent=parent.window()
    )
    accept = dialog.addButton(proceed, QMessageBox.ButtonRole.AcceptRole)
    cancel = dialog.addButton(keep, QMessageBox.ButtonRole.RejectRole)
    dialog.setDefaultButton(cancel)
    dialog.setEscapeButton(cancel)
    dialog.exec()
    return dialog.clickedButton() is accept


class Badge(QWidget):
    def __init__(self, symbol, side=39):
        super().__init__()
        self.glyph = icon(symbol)
        self.setFixedSize(side, side)

    def paintEvent(self, event):
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(self.palette().alternateBase())
            painter.drawRoundedRect(self.rect(), 9, 9)
            size = self.width() // 2 + 2
            pad = (self.width() - size) // 2
            self.glyph.paint(painter, QRect(pad, pad, size, size))


class MaterialBadge(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedSize(56, 50)
        self.glyph = icon("files")

    def paintEvent(self, event):
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setPen(self.palette().midlight().color())
            painter.setBrush(self.palette().base())
            painter.translate(28, 25)
            painter.rotate(7)
            painter.drawRoundedRect(QRect(-12, -22, 34, 39), 7, 7)
            painter.rotate(-11)
            painter.drawRoundedRect(QRect(-23, -17, 39, 41), 7, 7)
            self.glyph.paint(painter, QRect(-17, -10, 26, 26))


class Panel(QWidget):
    def __init__(self, *, padding=18, tone=QPalette.ColorRole.Base):
        super().__init__()
        self.tone = tone
        self.selected = False
        self.body = QVBoxLayout(self)
        self.body.setContentsMargins(padding, padding, padding, padding)
        self.body.setSpacing(10)

    def paintEvent(self, event):
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            rect = self.rect().adjusted(0, 0, -1, -1)
            radius = TOKENS.card_radius
            if self.palette().window().color().lightness() > 128:
                shade = QColor(self.palette().windowText().color())
                shade.setAlpha(24)
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(shade)
                painter.drawRoundedRect(rect.adjusted(1, 2, -1, 0), radius, radius)
                rect.adjust(0, 0, 0, -2)
            painter.setPen(
                self.palette().highlight().color()
                if self.selected
                else self.palette().midlight().color()
            )
            painter.setBrush(self.palette().brush(self.tone))
            painter.drawRoundedRect(rect, radius, radius)


def heading(appearance, title, description="", symbol=None, *, role="section"):
    host = QWidget()
    row = QHBoxLayout(host)
    row.setContentsMargins(0, 0, 0, 0)
    row.setSpacing(12)
    if symbol:
        row.addWidget(Badge(symbol))
    copy = QVBoxLayout()
    copy.setSpacing(2)
    copy.addWidget(label(title, appearance, role))
    if description:
        copy.addWidget(label(description, appearance, muted=True))
    row.addLayout(copy, 1)
    return host


def group(appearance, title, widget, buddy=None):
    host = QWidget()
    layout = QVBoxLayout(host)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(5)
    caption = label(title, appearance, "label")
    control = buddy or widget
    caption.setBuddy(control)
    control.field_label = caption
    control.setAccessibleName(title)
    layout.addWidget(caption)
    layout.addWidget(widget)
    return host


def direction(layout, vertical):
    layout.setDirection(
        QBoxLayout.Direction.TopToBottom
        if vertical
        else QBoxLayout.Direction.LeftToRight
    )


class AdaptiveGrid(QGridLayout):
    def __init__(self, controls):
        super().__init__()
        self.controls = controls
        self.columns = 0
        self.setSpacing(12)

    def arrange(self, columns):
        if self.columns == columns:
            return
        for i in range(self.columns):
            self.setColumnStretch(i, 0)
        self.columns = columns
        for i, control in enumerate(self.controls):
            self.addWidget(control, i // columns, i % columns)
        for i in range(columns):
            self.setColumnStretch(i, 1)


class LinkPage(FormPage):
    def __init__(self, appearance, name):
        super().__init__()
        self.appearance = appearance
        self.setAccessibleName(name)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.widget().setBackgroundRole(QPalette.ColorRole.Window)
        self.content.setContentsMargins(0, 0, 0, 0)
        self.panel = QWidget()
        self.panel.setMaximumWidth(1320)
        wrap = QHBoxLayout()
        wrap.addStretch(1)
        wrap.addWidget(self.panel, 1000)
        wrap.addStretch(1)
        self.content.addLayout(wrap)
        self.content.addStretch()
        self.column = QVBoxLayout(self.panel)
        self.column.setSpacing(18)
        self.entry = QLineEdit()
        self.entry.setAccessibleName("Link do material")
        self.entry.setMinimumHeight(44)
        self.entry.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        self.entry.addAction(icon("search"), QLineEdit.ActionPosition.LeadingPosition)
        self.paste_button = action("Colar", "clipboard")
        self.paste_button.setMinimumHeight(44)
        self.paste_button.clicked.connect(self.paste)
        self.feedback = label("", appearance, "caption")
        self.feedback.setAccessibleName("Mensagem do formulário")
        self.feedback.setForegroundRole(QPalette.ColorRole.Link)
        self.entry.textChanged.connect(self.feedback.clear)
        self.focus_scroll = QTimer(self, singleShot=True)
        self.focus_scroll.timeout.connect(self.reveal_focus)
        appearance.scaleChanged.connect(self.reflow)

    def paste(self):
        # Este é o único ponto que lê a área de transferência.
        value = QApplication.clipboard().text().strip()
        if value:
            self.entry.setText(value)
        else:
            self.feedback.setText("A área de transferência está vazia. Copie um link.")
        self.entry.setFocus()

    def reflow(self):
        width = self.viewport().width()
        margin = max(12, min(58, round(self.window().width() * 0.037)))
        if width < 600:
            margin = 14
        self.column.setContentsMargins(margin, 30 if width >= 600 else 16, margin, 28)
        unit = self.appearance.font().pointSizeF() / 10.5
        self.arrange((width - 2 * margin) / unit)
        self.focus_scroll.start(0)

    def reveal_focus(self):
        focus = QApplication.focusWidget()
        if focus and self.isAncestorOf(focus):
            bounds = QRect(focus.mapTo(self.viewport(), QPoint()), focus.size())
            scroll = self.verticalScrollBar()
            if bounds.top() < 0:
                scroll.setValue(scroll.value() + bounds.top() - 6)
            elif bounds.bottom() >= self.viewport().height():
                scroll.setValue(
                    scroll.value() + bounds.bottom() - self.viewport().height() + 7
                )

    def showEvent(self, event):
        super().showEvent(event)
        self.focus_scroll.start(0)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.reflow()
