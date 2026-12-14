"""Viewport de prévia real com ampliação, arraste, miniaturas e teclado."""

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QIcon, QImage, QPainter, QPalette, QPixmap, QTransform
from PySide6.QtWidgets import (
    QCheckBox,
    QGraphicsScene,
    QGraphicsView,
    QGridLayout,
    QSizePolicy,
    QToolButton,
    QWidget,
)


def pixmap(raster):
    if not raster or not raster.rgb:
        return QPixmap()
    image = QImage(
        raster.rgb,
        raster.width,
        raster.height,
        raster.width * 3,
        QImage.Format.Format_RGB888,
    )
    return QPixmap.fromImage(image)


class PreviewCanvas(QGraphicsView):
    zoomRequested = Signal(float)

    def __init__(self):
        super().__init__()
        self.canvas = QGraphicsScene(self)
        self.setScene(self.canvas)
        self.viewport().setBackgroundRole(QPalette.ColorRole.Window)
        self.picture = self.canvas.addPixmap(QPixmap())
        self.picture.setTransformationMode(Qt.TransformationMode.SmoothTransformation)
        self.zoom = 1.0
        self.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        self.setFixedHeight(226)
        self.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        self.setAccessibleName("Prévia do material")
        self.setFrameShape(QGraphicsView.Shape.NoFrame)

    def clear(self):
        self.picture.setPixmap(QPixmap())

    def display(self, raster):
        self.picture.setPixmap(pixmap(raster))
        self.canvas.setSceneRect(self.picture.boundingRect())
        self.present()

    def present(self):
        rect = self.picture.boundingRect()
        if rect.isEmpty():
            return
        size = self.contentsRect().size() - QSize(18, 18)
        factor = (
            min(
                max(1, size.width()) / rect.width(),
                max(1, size.height()) / rect.height(),
            )
            * self.zoom
        )
        if self.transform().m11() != factor:
            self.setTransform(QTransform.fromScale(factor, factor))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.present()

    def wheelEvent(self, event):
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            self.zoomRequested.emit(1.25 if event.angleDelta().y() > 0 else 0.8)
            event.accept()
        else:
            super().wheelEvent(event)


class Thumbnails(QWidget):
    chosen = Signal(int)
    marked = Signal(int, bool)

    def __init__(self, selectable):
        super().__init__()
        self.grid = QGridLayout(self)
        self.grid.setContentsMargins(0, 0, 0, 0)
        self.grid.setSpacing(4)
        self.buttons = []
        self.checks = []
        self.numbers = []
        self.columns = 0
        for i in range(4):
            btn = QToolButton()
            btn.setCheckable(True)
            btn.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
            btn.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
            btn.setIconSize(QSize(50, 45))
            btn.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
            btn.clicked.connect(
                lambda checked=False, slot=i: self.chosen.emit(self.numbers[slot])
            )
            self.buttons.append(btn)
            if selectable:
                box = QCheckBox("Incluir")
                box.clicked.connect(
                    lambda checked, slot=i: self.marked.emit(
                        self.numbers[slot], checked
                    )
                )
                self.checks.append(box)
        self.arrange(2)

    def arrange(self, columns):
        if self.columns == columns:
            return
        self.columns = columns
        for i, btn in enumerate(self.buttons):
            row = i // columns * (2 if self.checks else 1)
            self.grid.addWidget(btn, row, i % columns)
            if self.checks:
                self.grid.addWidget(self.checks[i], row + 1, i % columns)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        cell = max(55, self.fontMetrics().horizontalAdvance("Incluir") + 24)
        self.arrange(4 if self.width() >= cell * 4 + 12 else 2)

    def present(self, thumbs, index, selected):
        self.numbers = [number for number, _ in thumbs]
        for i, btn in enumerate(self.buttons):
            visible = i < len(thumbs)
            btn.setVisible(visible)
            if self.checks:
                self.checks[i].setVisible(visible)
            if not visible:
                continue
            number, raster = thumbs[i]
            btn.setText(str(number + 1))
            btn.setAccessibleName(f"Ver miniatura {number + 1}")
            btn.setToolTip(raster.error or f"Ver página {number + 1}")
            btn.setIcon(QIcon(pixmap(raster)))
            btn.setChecked(number == index)
            if self.checks:
                self.checks[i].setAccessibleName(f"Incluir página {number + 1}")
        self.selection(selected)
        self.setVisible(len(thumbs) > 1)

    def selection(self, selected, enabled=True):
        for number, ctl in zip(self.numbers, self.checks):
            ctl.setChecked(number + 1 in selected)
            ctl.setEnabled(enabled)
