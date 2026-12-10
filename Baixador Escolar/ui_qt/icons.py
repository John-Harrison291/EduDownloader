"""Pictogramas locais de ações desenhados em uma grade lógica de 20 unidades."""

from math import cos, pi, sin

from PySide6.QtCore import QPoint, QPointF, QRect, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QGuiApplication,
    QIcon,
    QIconEngine,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
)
from PySide6.QtWidgets import QStyle


class ActionIcon(QIconEngine):
    def __init__(self, symbol, primary=False, *, ink=None):
        super().__init__()
        self.symbol = symbol
        self.primary = primary
        self.ink = ink
        path = QPainterPath()
        if symbol == "home":
            path.moveTo(1.5, 9.5)
            path.lineTo(10, 2.5)
            path.lineTo(18.5, 9.5)
            path.moveTo(4, 8)
            for point in (
                (4, 17.5),
                (8, 17.5),
                (8, 12),
                (12, 12),
                (12, 17.5),
                (16, 17.5),
                (16, 8),
            ):
                path.lineTo(*point)
        elif symbol == "downloads":
            path.moveTo(10, 2)
            path.lineTo(10, 12)
            path.moveTo(6, 8)
            path.lineTo(10, 12)
            path.lineTo(14, 8)
            path.moveTo(3, 13)
            path.lineTo(3, 17)
            path.lineTo(17, 17)
            path.lineTo(17, 13)
        elif symbol == "tools":
            for x in (2.5, 11.5):
                for y in (2.5, 11.5):
                    path.addRoundedRect(QRectF(x, y, 6, 6), 1, 1)
        elif symbol == "settings":
            for tooth in range(8):
                for offset, radius in ((0, 6.2), (0.22, 8), (0.55, 8), (0.78, 6.2)):
                    angle = (tooth + offset) * pi / 4
                    point = QPointF(10 + radius * cos(angle), 10 + radius * sin(angle))
                    if tooth == 0 and offset == 0:
                        path.moveTo(point)
                    else:
                        path.lineTo(point)
            path.closeSubpath()
            path.addEllipse(QPointF(10, 10), 2.7, 2.7)
        elif symbol == "menu":
            path.addRoundedRect(QRectF(2, 3, 16, 14), 2, 2)
            path.moveTo(7.5, 3)
            path.lineTo(7.5, 17)
        elif symbol == "back":
            path.moveTo(10, 4)
            path.lineTo(4, 10)
            path.lineTo(10, 16)
            path.moveTo(4, 10)
            path.lineTo(17, 10)
        elif symbol == "theme":
            path.addEllipse(QRectF(2, 2, 16, 16))
            path.moveTo(10, 2)
            path.lineTo(10, 18)
        elif symbol == QStyle.StandardPixmap.SP_MessageBoxInformation:
            path.addEllipse(QRectF(2, 2, 16, 16))
            path.moveTo(8.5, 9)
            path.lineTo(10, 9)
            path.lineTo(10, 14)
            path.lineTo(11.5, 14)
        elif symbol == QStyle.StandardPixmap.SP_FileIcon:
            path.moveTo(4.5, 2)
            for point in ((11, 2), (15.5, 6.5), (15.5, 18), (4.5, 18)):
                path.lineTo(*point)
            path.closeSubpath()
            path.moveTo(11, 2)
            path.lineTo(11, 6.5)
            path.lineTo(15.5, 6.5)
            path.moveTo(7.5, 12.5)
            path.lineTo(12.5, 12.5)
        elif symbol in ("files", QStyle.StandardPixmap.SP_DialogOpenButton):
            path.moveTo(2, 15.5)
            for point in ((2, 4.5), (7.5, 4.5), (9.5, 6.5), (15, 6.5), (15, 9)):
                path.lineTo(*point)
            path.moveTo(2, 15.5)
            for point in ((5.2, 9), (18, 9), (15, 15.5)):
                path.lineTo(*point)
            path.closeSubpath()
        else:
            raise ValueError("Pictograma de ação desconhecido")
        self.path = path

    def clone(self):
        return ActionIcon(self.symbol, self.primary, ink=self.ink)

    def pixmap(self, size, mode, state):
        return self.scaledPixmap(size, mode, state, 1.0)

    def scaledPixmap(self, size, mode, state, scale):
        image = QPixmap(size * scale)
        image.setDevicePixelRatio(scale)
        image.fill(Qt.GlobalColor.transparent)
        if not image.isNull():
            with QPainter(image) as painter:
                self.paint(painter, QRect(QPoint(), size), mode, state)
        return image

    def paint(self, painter, rect, mode, state):
        palette = QGuiApplication.palette()
        solid = self.primary or state == QIcon.State.On
        color = (
            palette.highlightedText().color() if solid else palette.highlight().color()
        )
        if self.ink and not solid:
            color = QColor(self.ink)
        if mode == QIcon.Mode.Disabled:
            color = palette.mid().color()
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        side = min(rect.width(), rect.height())
        painter.translate(
            rect.x() + (rect.width() - side) / 2, rect.y() + (rect.height() - side) / 2
        )
        painter.scale(side / 20, side / 20)
        pen = QPen(color, 1.7)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPath(self.path)
        if self.symbol == QStyle.StandardPixmap.SP_MessageBoxInformation:
            painter.drawPoint(QPointF(10, 6))
        painter.restore()
