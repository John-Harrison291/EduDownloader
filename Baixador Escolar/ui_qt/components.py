"""Primitivas visuais e regiões de feedback. A aplicação conecta as intenções."""

from PySide6.QtCore import QRectF, QSize, Qt, Signal
from PySide6.QtGui import (
    QAccessible,
    QAccessibleAnnouncementEvent,
    QColor,
    QFont,
    QIcon,
    QPainter,
    QPainterPath,
    QPalette,
)
from PySide6.QtWidgets import (
    QAbstractItemView,
    QFrame,
    QLabel,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QStyle,
    QStyleOptionProgressBar,
    QStyleOptionViewItem,
    QStyledItemDelegate,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from .appearance import TOKENS
from .icons import ActionIcon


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


class TextLabel(QLabel):
    def __init__(self, text, appearance, role="body", *, muted=False):
        super().__init__(text)
        self.appearance = appearance
        self.role = role
        self.setTextFormat(Qt.TextFormat.PlainText)
        self.setWordWrap(True)
        self._set_font()
        appearance.scaleChanged.connect(self._set_font)
        if muted:
            self.setForegroundRole(QPalette.ColorRole.Mid)

    def _set_font(self):
        self.setFont(self.appearance.font(self.role))


label = TextLabel


def button(text, *, primary=False, icon=None, icon_only=False):
    item = QPushButton("" if icon_only else text)
    item.setAccessibleName(text.replace("&", ""))
    item.setProperty("buttonRole", "primary" if primary else "secondary")
    if icon is not None:
        if icon in (
            QStyle.StandardPixmap.SP_FileIcon,
            QStyle.StandardPixmap.SP_MessageBoxInformation,
            QStyle.StandardPixmap.SP_DialogOpenButton,
        ):
            item.setIcon(QIcon(ActionIcon(icon, primary)))
        else:
            item.setIcon(item.style().standardIcon(icon))
        item.setIconSize(QSize(20, 20))
    if icon_only:
        item.setToolTip(text)
        item.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
    return item


def field(layout, title, widget, appearance):
    name = label(title, appearance, "label")
    name.setBuddy(widget)
    widget.setAccessibleName(title.replace("&", ""))
    layout.addWidget(name)
    layout.addWidget(widget)


class Card(QFrame):
    def __init__(self, appearance, title, description=""):
        super().__init__()
        self.content = QVBoxLayout(self)
        self.content.setContentsMargins(*(TOKENS.card_padding,) * 4)
        self.content.setSpacing(TOKENS.spacing)
        self.content.addWidget(label(title, appearance, "section"))
        if description:
            self.content.addWidget(label(description, appearance, muted=True))
        self.content.addSpacing(4)

    def paintEvent(self, event):
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setPen(self.palette().midlight().color())
            painter.setBrush(self.palette().base())
            painter.drawRoundedRect(
                self.rect().adjusted(0, 0, -1, -1),
                TOKENS.card_radius,
                TOKENS.card_radius,
            )


def action_card(text, icon):
    control = button(text, icon=icon)
    control.setProperty("buttonRole", "card")
    control.setMinimumHeight(114)
    control.setCursor(Qt.CursorShape.PointingHandCursor)
    return control


class FileArea(QPushButton):
    """Clique/teclado solicitam um seletor. O controlador valida cada entrada."""

    filesDropped = Signal(list)

    def __init__(self, text="Escolher arquivos…"):
        super().__init__(text)
        self.setAcceptDrops(True)
        self.setAccessibleName(text)
        self.setToolTip("Escolha um arquivo ou solte arquivos locais nesta área.")
        self.setIcon(QIcon(ActionIcon(QStyle.StandardPixmap.SP_DialogOpenButton)))
        self.setIconSize(QSize(20, 20))
        self.setProperty("buttonRole", "file")
        self.setMinimumHeight(TOKENS.row_height * 2)

    @staticmethod
    def _paths(mime):
        urls = mime.urls()
        if not urls or any(not url.isLocalFile() for url in urls):
            return []
        return [url.toLocalFile() for url in urls]

    def dragEnterEvent(self, event):
        if self._paths(event.mimeData()):
            event.acceptProposedAction()

    def dropEvent(self, event):
        paths = self._paths(event.mimeData())
        if paths:
            self.filesDropped.emit(paths)
            event.acceptProposedAction()


def announce(widget, message):
    if message and widget.isVisible() and QAccessible.isActive():
        QAccessible.updateAccessibility(QAccessibleAnnouncementEvent(widget, message))


class Notice(QLabel):
    """Estado em texto, cor semântica e contorno. Não toma foco."""

    NAMES = {
        "primaria": "Informação",
        "sucesso": "Sucesso",
        "atencao": "Atenção",
        "erro": "Erro",
    }

    def __init__(self, appearance, kind, message, *, compact=False):
        super().__init__()
        self.appearance = appearance
        self.compact = compact
        self.setTextFormat(Qt.TextFormat.PlainText)
        self.setWordWrap(True)
        self.setSizePolicy(
            QSizePolicy.Policy.Maximum if compact else QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Preferred,
        )
        margins = (9, 4, 9, 4) if compact else (11, 8, 8, 8)
        self.setContentsMargins(*margins)
        self.kind = None
        self.set_message(kind, message)
        self.setFont(appearance.font("label" if compact else "body"))
        appearance.scaleChanged.connect(self._font_changed)
        appearance.colorsChanged.connect(self._colors_changed)

    def _font_changed(self):
        self.setFont(self.appearance.font("label" if self.compact else "body"))

    def set_message(self, kind, message):
        changed = kind != self.kind
        self.kind = kind
        self.setText(message if self.compact else f"{self.NAMES[kind]} · {message}")
        self.setAccessibleName(self.text())
        if changed:
            self._colors_changed()

    def _colors_changed(self):
        colors = self.appearance.colors
        ink = QColor(colors[self.kind])
        base = QColor(colors["superficie"])
        rgb = [
            round(a * 0.07 + b * 0.93)
            for a, b in zip(ink.getRgb()[:3], base.getRgb()[:3])
        ]
        self.surface = QColor(*rgb)
        palette = QPalette()
        palette.setColor(QPalette.ColorRole.WindowText, ink)
        self.setPalette(palette)
        self.update()

    def paintEvent(self, event):
        radius = 6 if self.compact else 4
        shape = QPainterPath()
        shape.addRoundedRect(QRectF(self.rect()), radius, radius)
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.fillPath(shape, self.surface)
            if not self.compact:
                painter.setClipPath(shape)
                painter.fillRect(0, 0, 3, self.height(), self.palette().windowText())
        super().paintEvent(event)


class Progress(QProgressBar):
    """Andamento acompanhado por rótulo. Ocupado estático em movimento reduzido."""

    def __init__(self, name):
        super().__init__()
        self.setAccessibleName(name)
        self.setTextVisible(False)
        self.setFixedHeight(8)

    def paintEvent(self, event):
        option = QStyleOptionProgressBar()
        self.initStyleOption(option)
        if option.textVisible or self.orientation() == Qt.Orientation.Vertical:
            super().paintEvent(event)
            return
        track = QRectF(self.rect())
        radius = track.height() / 2
        outline = QPainterPath()
        outline.addRoundedRect(track, radius, radius)
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.fillPath(outline, option.palette.alternateBase())
            painter.setPen(option.palette.mid().color())
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRoundedRect(
                track.adjusted(0.5, 0.5, -0.5, -0.5), radius, radius
            )
            painter.setClipPath(outline)
            if option.minimum == option.maximum == 0:
                # Fusion mantém o relógio nativo do estado indeterminado.
                self.style().drawControl(
                    QStyle.ControlElement.CE_ProgressBarContents, option, painter, self
                )
                return
            if option.progress < option.minimum:
                return
            span = option.maximum - option.minimum
            fraction = (option.progress - option.minimum) / span if span else 1.0
            fill = QRectF(track)
            fill.setWidth(track.width() * fraction)
            if self.invertedAppearance() != (
                self.layoutDirection() == Qt.LayoutDirection.RightToLeft
            ):
                fill.moveRight(track.right())
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(option.palette.highlight())
            painter.drawRoundedRect(fill, min(radius, fill.width() / 2), radius)

    def set_busy(self, busy, *, motion=True):
        self.setRange(0, 0 if busy else 100)
        self.setVisible(not busy or motion)


class MaterialRow(QStyledItemDelegate):
    def sizeHint(self, option, index):
        size = super().sizeHint(option, index)
        size.setHeight(max(size.height(), TOKENS.row_height))
        return size

    def paint(self, painter, option, index):
        cell = QStyleOptionViewItem(option)
        self.initStyleOption(cell, index)
        p = option.palette
        flag = QStyle.StateFlag
        selected = bool(option.state & flag.State_Selected)
        focused = bool(option.state & flag.State_HasFocus)
        view = option.widget
        painter.save()
        if selected or option.state & flag.State_MouseOver:
            painter.fillRect(option.rect, p.alternateBase())
        elif cell.backgroundBrush.style() != Qt.BrushStyle.NoBrush:
            painter.fillRect(option.rect, cell.backgroundBrush)
        painter.setPen(p.midlight().color())
        painter.drawLine(option.rect.bottomLeft(), option.rect.bottomRight())
        rtl = option.direction == Qt.LayoutDirection.RightToLeft
        if selected and (
            not isinstance(view, QTableView)
            or view.horizontalHeader().visualIndex(index.column()) == 0
        ):
            stripe = option.rect.adjusted(0, 0, 0, -1)
            stripe.setWidth(3)
            if rtl:
                stripe.moveRight(option.rect.right())
            painter.fillRect(stripe, p.highlight())
        cell.rect.adjust(TOKENS.margin, 0, -TOKENS.margin, 0)
        cell.state &= ~(
            flag.State_Selected | flag.State_HasFocus | flag.State_MouseOver
        )
        cell.backgroundBrush = Qt.BrushStyle.NoBrush
        view.style().drawControl(
            QStyle.ControlElement.CE_ItemViewItem, cell, painter, view
        )
        if focused:
            painter.setPen(p.highlight().color())
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRect(option.rect.adjusted(1, 1, -2, -2))
        painter.restore()


def style_view(view, name):
    view.setAccessibleName(name)
    view.setAlternatingRowColors(False)
    view.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    view.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    view.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    view.setFrameShape(QFrame.Shape.StyledPanel)
    view.setItemDelegate(MaterialRow(view))
    if isinstance(view, QTableView):
        view.setShowGrid(False)
        view.verticalHeader().setDefaultSectionSize(TOKENS.row_height)
        view.verticalHeader().hide()
        header = view.horizontalHeader()
        header.setProperty("materialHeader", True)
        header.setDefaultAlignment(
            Qt.AlignmentFlag.AlignLeading | Qt.AlignmentFlag.AlignVCenter
        )
        font = QFont()
        font.setWeight(QFont.Weight.Bold)
        header.setFont(font)
        header.setMinimumHeight(31)
        header.setStretchLastSection(True)


class EmptyState(Card):
    def __init__(self, appearance, title, guidance):
        super().__init__(appearance, title, guidance)


class ResultPanel(Card):
    def __init__(self, appearance, title, summary, action):
        super().__init__(appearance, title)
        self.content.addWidget(Notice(appearance, "sucesso", summary))
        self.action = button(action)
        self.content.addWidget(self.action)
