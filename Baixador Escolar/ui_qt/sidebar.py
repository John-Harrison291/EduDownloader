"""Menu lateral responsivo da janela Qt. Os botões conservam a semântica nativa."""

from PySide6.QtCore import QEasingCurve, QRect, QSize, Qt, Signal, QVariantAnimation
from PySide6.QtGui import QColor, QFontMetrics, QIcon, QPainter, QPalette, QPen
from PySide6.QtWidgets import (
    QButtonGroup,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from .appearance import CSS, DESIGN, TOKENS, windows_allows_motion
from .icons import ActionIcon


DESTINATIONS = {
    "home": "Início",
    "downloads": "Downloads",
    "files": "Meus arquivos",
    "tools": "Ferramentas",
    "settings": "Configurações",
}


class RailButton(QPushButton):
    def __init__(self, key, title, appearance):
        super().__init__(title)
        self.appearance = appearance
        self.expanded = True
        self.reveal = 1.0
        self.setCheckable(key != "menu")
        self.setAccessibleName(title)
        self.setToolTip(title)
        self.setIcon(QIcon(ActionIcon(key, ink="#B9CCDA")))
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    def paintEvent(self, event):
        colors = self.appearance.colors
        checked = self.isChecked()
        ink = QColor(colors["sobre_primaria"] if checked else "#B9CCDA")
        dark = colors == DESIGN["aprovado"]["escuro"]
        hover = DESIGN["observado_css"]["sobrescritas_escuras"] if dark else CSS
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            box = self.rect().adjusted(1, 1, -1, -1)
            if checked or self.underMouse() or self.isDown():
                fill = QColor(
                    colors["primaria"] if checked else hover["--sidebar-hover"]
                )
                if self.isDown():
                    fill = fill.lighter(116) if dark else fill.darker(120)
                elif checked and self.underMouse():
                    fill = QColor(hover["--primary-hover"])
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(fill)
                painter.drawRoundedRect(
                    box, TOKENS.control_radius, TOKENS.control_radius
                )
            if checked:
                # Um traço distingue a seleção mesmo com cores semelhantes.
                painter.fillRect(4, self.height() // 2 - 8, 3, 16, ink)
            if self.hasFocus():
                painter.setPen(QPen(ink, 2))
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.drawRoundedRect(box.adjusted(2, 2, -2, -2), 7, 7)
            x = round(17 - 3 * self.reveal)
            icon_rect = QRect(x, (self.height() - 20) // 2, 20, 20)
            self.icon().paint(
                painter,
                icon_rect,
                Qt.AlignmentFlag.AlignCenter,
                QIcon.Mode.Normal,
                QIcon.State.On if checked else QIcon.State.Off,
            )
            if self.expanded:
                painter.setPen(ink)
                painter.drawText(
                    self.rect().adjusted(47 + round(8 * (1 - self.reveal)), 0, -8, 0),
                    Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
                    self.text(),
                )


class Sidebar(QWidget):
    requested = Signal(str)
    toggled = Signal()

    def __init__(self, appearance):
        super().__init__()
        self.appearance = appearance
        self.setAccessibleName("Navegação principal")
        self.setAutoFillBackground(True)
        self.column = QVBoxLayout(self)
        self.column.setContentsMargins(14, 22, 14, 16)
        self.column.setSpacing(6)
        self.identity = QWidget()
        row = QHBoxLayout(self.identity)
        self.identity_inset = 7
        row.setContentsMargins(self.identity_inset, 0, 0, 0)
        row.setSpacing(11)
        self.mark = QLabel("E")
        self.mark.setFixedSize(45, 45)
        self.mark.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.mark.setAccessibleName("EduDownloader")
        self.mark.setToolTip("EduDownloader")
        self.mark.hide()
        self.logo = QIcon()
        self.brand = QLabel("EduDownloader")
        row.addWidget(self.mark)
        row.addWidget(self.brand)
        row.addStretch()
        self.column.addWidget(self.identity)
        self.column.addSpacing(23)
        self.toggle = RailButton("menu", "Expandir menu", appearance)
        self.toggle.clicked.connect(self.toggled)
        self.column.addWidget(self.toggle)
        self.group = QButtonGroup(self)
        self.buttons = {}
        for key, title in DESTINATIONS.items():
            if key == "settings":
                self.column.addStretch()
            control = RailButton(key, title, appearance)
            control.clicked.connect(
                lambda checked=False, route=key: self.requested.emit(route)
            )
            self.group.addButton(control)
            self.column.addWidget(control)
            self.buttons[key] = control
        self.mode = None
        self.motion = False
        self.slide = QVariantAnimation(self)
        self.slide.setDuration(TOKENS.motion_ms)
        self.slide.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.slide.valueChanged.connect(self._reveal)
        appearance.colorsChanged.connect(self._colors)
        appearance.scaleChanged.connect(self._metrics)
        self._colors()
        self._metrics()

    def _colors(self):
        palette = QPalette()
        palette.setColor(
            QPalette.ColorRole.Window, QColor(self.appearance.colors["menu"])
        )
        palette.setColor(QPalette.ColorRole.WindowText, QColor("#F3F8FC"))
        self.setPalette(palette)
        for item in (*self.buttons.values(), self.toggle):
            item.update()

    def _metrics(self):
        self.brand.setFont(self.appearance.font("section"))
        self.mark.setFont(self.appearance.font("title"))
        self.identity.setMinimumHeight(max(56, self.brand.fontMetrics().height()))
        metrics = QFontMetrics(self.appearance.font())
        height = max(46, metrics.height() + 16)
        for control in self.buttons.values():
            control.setFixedHeight(height)
        self.toggle.setFixedHeight(max(36, metrics.height() + 10))
        margins = self.column.contentsMargins()
        self.expanded_width = max(
            224,
            margins.left()
            + margins.right()
            + self.identity_inset
            + self.mark.width()
            + self.identity.layout().spacing()
            + self.brand.sizeHint().width(),
        )
        self.rail_height = 22 + 56 + 18 + self.toggle.height() + 5 * height + 7 * 6 + 16

    def set_logo(self, icon):
        self.logo = icon
        self.refresh_logo()
        self.mark.show()

    def refresh_logo(self):
        if not self.logo.isNull():
            self.mark.setPixmap(
                self.logo.pixmap(QSize(45, 45), self.devicePixelRatioF())
            )

    def set_motion(self, enabled):
        self.motion = enabled and windows_allows_motion()
        if not self.motion and self.mode is not None:
            self.slide.stop()
            self._reveal(0.0 if self.mode == "rail" else 1.0)

    def _reveal(self, fraction):
        for control in (*self.buttons.values(), self.toggle):
            control.reveal = fraction
            control.update()

    def present(self, mode, *, animate=False):
        full = mode != "rail"
        width = self.expanded_width if full else 82
        if self.width() != width or self.minimumWidth() != width:
            self.setFixedWidth(width)
        if mode == self.mode:
            return
        self.slide.stop()
        target = 1.0 if full else 0.0
        if (
            animate
            and self.motion
            and self.isVisible()
            and self.toggle.reveal != target
        ):
            self.slide.setStartValue(self.toggle.reveal)
            self.slide.setEndValue(target)
            self.slide.start()
        else:
            self._reveal(target)
        self.mode = mode
        self.brand.setVisible(full)
        self.identity.layout().setContentsMargins(
            self.identity_inset if full else 4, 0, 0, 0
        )
        self.mark.setVisible(not full or not self.logo.isNull())
        self.toggle.setVisible(mode != "wide")
        title = "Recolher menu" if full else "Expandir menu"
        self.toggle.setText(title)
        self.toggle.setAccessibleName(title)
        self.toggle.setToolTip(title)
        for control in (*self.buttons.values(), self.toggle):
            control.expanded = full
            control.update()
