"""Pictogramas locais de ações desenhados em uma grade lógica de 20 unidades."""

from PySide6.QtCore import QPoint, QPointF, QRect, QRectF, Qt
from PySide6.QtGui import (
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
    def __init__(self, symbol, primary=False):
        super().__init__()
        self.symbol = symbol
        self.primary = primary
        path = QPainterPath()
        if symbol == QStyle.StandardPixmap.SP_MessageBoxInformation:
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
        elif symbol == QStyle.StandardPixmap.SP_DialogOpenButton:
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
        return ActionIcon(self.symbol, self.primary)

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
        color = palette.highlightedText() if solid else palette.highlight()
        if mode == QIcon.Mode.Disabled:
            color = palette.mid()
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        side = min(rect.width(), rect.height())
        painter.translate(
            rect.x() + (rect.width() - side) / 2, rect.y() + (rect.height() - side) / 2
        )
        painter.scale(side / 20, side / 20)
        pen = QPen(color.color(), 1.7)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPath(self.path)
        if self.symbol == QStyle.StandardPixmap.SP_MessageBoxInformation:
            painter.drawPoint(QPointF(10, 6))
        painter.restore()
