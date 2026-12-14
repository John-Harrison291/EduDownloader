"""Enquadramento direto no mosaico e controles equivalentes por teclado."""

from PySide6.QtCore import Qt, QRectF, QSignalBlocker
from PySide6.QtGui import QPainter, QColor, QPen
from PySide6.QtWidgets import (
    QWidget,
    QComboBox,
    QSpinBox,
    QDoubleSpinBox,
    QCheckBox,
    QVBoxLayout,
    QSizePolicy,
)
from .tools_preview import pixmap
from .widgets import action, group


class PosterControls:
    def __init__(self, page):
        self.page = page
        body = page.form.body
        self.fields = {}
        self.grid = page.controls["poster_grid"]
        self.overlap = page.controls["poster_overlap"]
        self.pdf = self.spin(body, "pdf", "Página do PDF", 1, 1, 1)
        self.fields["pdf"].hide()
        self.sizing = QWidget()
        self.sizes = self.box(self.sizing)
        body.addWidget(self.sizing)
        row = page._row(self.sizes)
        self.columns = self.spin(row, "columns", "Horizontal", 1, 32, 2)
        self.rows = self.spin(row, "rows", "Vertical", 1, 32, 2)
        self.width = self.spin(row, "width", "Largura (cm)", 1, 600, 60, True)
        self.height = self.spin(row, "height", "Altura (cm)", 1, 600, 40, True)
        self.lock = QCheckBox("Manter proporção da imagem")
        self.lock.setChecked(True)
        self.sizes.addWidget(self.lock)
        self.ratio = None
        self.lock.toggled.connect(lambda _: self.change("width"))
        self.fit = QComboBox()
        self.fit.addItems(
            ("Encaixar imagem inteira", "Preencher com recorte", "Esticar e deformar")
        )
        self.fit.currentIndexChanged.connect(self.fit_changed)
        framing = QWidget()
        layout = self.box(framing)
        controls = page._row(layout, stack_below=452)
        controls.addWidget(self.fit, 1)
        self.toggle = action("Posição e montagem")
        self.toggle.setCheckable(True)
        controls.addWidget(self.toggle)
        body.addWidget(group(page.appearance, "Enquadramento", framing, self.fit))
        self.details = QWidget()
        body.addWidget(self.details)
        self.details.hide()
        self.toggle.toggled.connect(self.details.setVisible)
        options = self.box(self.details)
        options.addWidget(page.crop_marks)
        row = page._row(options)
        self.margin = self.spin(row, "margin", "Margem (mm)", 0, 50, 15, True)
        self.mm = self.spin(row, "mm", "Sobrepor (mm)", 0, 50, 5, True)
        self.numbers = QCheckBox("Numerar as folhas")
        self.numbers.toggled.connect(self.changed)
        options.addWidget(self.numbers)
        self.scale = self.spin(options, "zoom", "Tamanho da arte (%)", 10, 500, 100)
        offsets = page._row(options)
        self.x = self.spin(offsets, "x", "Posição X (%)", -300, 300, 0, True)
        self.y = self.spin(offsets, "y", "Posição Y (%)", -300, 300, 0, True)
        self.sync()

    @staticmethod
    def box(widget):
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        return layout

    def spin(self, layout, key, title, low, high, value, decimal=False):
        control = QDoubleSpinBox() if decimal else QSpinBox()
        if decimal:
            control.setDecimals(1)
        control.setKeyboardTracking(False)
        control.setRange(low, high)
        control.setValue(value)
        self.fields[key] = group(self.page.appearance, title, control)
        layout.addWidget(self.fields[key])
        control.valueChanged.connect(lambda _: self.change(key))
        return control

    def sync(self):
        physical = self.grid.currentText() == "Em centímetros"
        custom = self.grid.currentText() == "Personalizada"
        self.sizing.setVisible(physical or custom)
        for key in ("width", "height"):
            self.fields[key].setVisible(physical)
        for key in ("columns", "rows"):
            self.fields[key].setVisible(custom)
        self.lock.setVisible(physical)
        self.lock.setEnabled(self.fit.currentIndex() != 2)
        self.fields["mm"].setVisible(self.overlap.currentText() == "Em milímetros")
        if self.overlap.currentText() == "Em milímetros":
            self.toggle.setChecked(True)
        if physical:
            self.proportion("width")

    def fit_changed(self):
        self.lock.setEnabled(self.fit.currentIndex() != 2)
        self.proportion("width")
        self.reposition(0, 0, 100)

    def proportion(self, key):
        if (
            self.ratio
            and self.lock.isChecked()
            and self.lock.isEnabled()
            and self.grid.currentText() == "Em centímetros"
        ):
            target = self.width if key == "height" else self.height
            with QSignalBlocker(target):
                target.setValue(
                    self.height.value() * self.ratio
                    if key == "height"
                    else self.width.value() / self.ratio
                )

    def change(self, key):
        if key == "pdf":
            self.ratio = None
        if key in ("width", "height"):
            self.proportion(key)
        self.changed()

    def changed(self):
        if self.page.paths and not self.page.busy:
            self.page.clear_result()
            self.page.preview_index = 0
            self.page.request_preview()

    def reposition(self, x, y, zoom):
        for field, val in ((self.x, x), (self.y, y), (self.scale, round(zoom))):
            with QSignalBlocker(field):
                field.setValue(val)
        self.changed()

    def reset(self):
        with QSignalBlocker(self.fit):
            self.fit.setCurrentIndex(0)
        self.lock.setEnabled(True)
        self.proportion("width")
        self.reposition(0, 0, 100)

    def source(self, path):
        self.ratio = None
        self.fields["pdf"].setVisible(
            path is not None and path.suffix.lower() == ".pdf"
        )
        with QSignalBlocker(self.pdf):
            self.pdf.setRange(1, 1)
        for control, val in ((self.x, 0), (self.y, 0), (self.scale, 100)):
            with QSignalBlocker(control):
                control.setValue(val)

    def options(self):
        return dict(
            columns=self.columns.value(),
            rows=self.rows.value(),
            width=self.width.value(),
            height=self.height.value(),
            fit=("contain", "cover", "stretch")[self.fit.currentIndex()],
            offset_x=self.x.value() / 100,
            offset_y=self.y.value() / 100,
            zoom=self.scale.value() / 100,
            margin=self.margin.value(),
            mm=self.mm.value(),
            numbered=self.numbers.isChecked(),
            pdf_index=self.pdf.value() - 1,
        )


class Mosaic(QWidget):
    def __init__(self, controls):
        super().__init__()
        self.controls = controls
        self.plan = None
        self.drag = None
        self.setAccessibleName("Mosaico do pôster")
        hint = "Arraste ou use as setas para mover. Use + e − para redimensionar e Início para restaurar."
        self.setAccessibleDescription(hint)
        self.setToolTip(hint)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        self.setFixedHeight(278)
        self.setCursor(Qt.CursorShape.OpenHandCursor)

    def present(self, bundle):
        self.art = pixmap(bundle.overview)
        self.plan = bundle.plan
        self.selected = bundle.index
        self.show()
        self.update()

    def clear(self):
        self.plan = None
        self.drag = None
        self.art = None

    def paintEvent(self, event):
        if not self.plan:
            return
        plan = self.plan
        panel = plan.panel_size
        scale = min(
            max(1, self.width() - 30) / panel.width, (self.height() - 28) / panel.height
        )
        w, h = panel.width * scale, panel.height * scale
        self.panel = QRectF((self.width() - w) / 2, (self.height() - h) / 2, w, h)

        def rect(r):
            return QRectF(r.x * scale, r.y * scale, r.width * scale, r.height * scale)

        with QPainter(self) as p:
            p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            if self.hasFocus():
                p.setPen(QPen(self.palette().highlight().color(), 3))
                p.drawRect(self.rect().adjusted(2, 2, -2, -2))
            p.translate(self.panel.topLeft())
            p.fillRect(QRectF(0, 0, w, h), Qt.GlobalColor.white)
            p.save()
            p.setClipRect(rect(plan.frame))
            art = rect(plan.image_placement)
            art.moveTo(
                (w - art.width()) / 2 + w * self.controls.x.value() / 100,
                (h - art.height()) / 2 + h * self.controls.y.value() / 100,
            )
            p.drawPixmap(art, self.art, QRectF(self.art.rect()))
            p.restore()
            blue = QColor("#246FA8")
            p.setPen(QPen(blue, 1, Qt.PenStyle.DashLine))
            p.drawRect(rect(plan.frame))
            for tile in plan.tiles:
                r = rect(tile.panel_viewport)
                if tile.column:
                    prev = rect(plan.tiles[tile.page_index - 1].panel_viewport)
                    p.fillRect(r.intersected(prev), QColor(255, 188, 47, 140))
                if tile.row:
                    above = rect(
                        plan.tiles[
                            tile.page_index - plan.tiles[-1].column - 1
                        ].panel_viewport
                    )
                    p.fillRect(r.intersected(above), QColor(255, 188, 47, 140))
                p.setPen(QPen(QColor("#536B82"), 1))
                p.drawRect(r)
                fm = p.fontMetrics()
                bw = fm.horizontalAdvance(str(tile.page_index + 1)) + 12
                bh = fm.height() + 3
                if r.width() > bw + 12 and r.height() > bh + 12:
                    box = QRectF(r.x() + 2, r.y() + 2, bw, bh)
                    p.fillRect(box, blue)
                    p.setPen(Qt.GlobalColor.white)
                    p.drawText(
                        box, Qt.AlignmentFlag.AlignCenter, str(tile.page_index + 1)
                    )
            p.setPen(QPen(blue, 2.5))
            p.drawRect(rect(plan.tiles[self.selected].panel_viewport))

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self.plan:
            c = self.controls
            self.drag = event.position(), c.x.value(), c.y.value()
            self.setCursor(Qt.CursorShape.ClosedHandCursor)

    def mouseMoveEvent(self, event):
        if self.drag and self.plan:
            start, x, y = self.drag
            delta = event.position() - start
            c = self.controls
            with QSignalBlocker(c.x), QSignalBlocker(c.y):
                c.x.setValue(x + 100 * delta.x() / max(1, self.panel.width()))
                c.y.setValue(y + 100 * delta.y() / max(1, self.panel.height()))
            self.update()

    def mouseReleaseEvent(self, event):
        if self.drag:
            self.controls.changed()
        self.drag = None
        self.setCursor(Qt.CursorShape.OpenHandCursor)

    def wheelEvent(self, event):
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            self.controls.scale.stepBy(5 if event.angleDelta().y() > 0 else -5)
            event.accept()
        else:
            event.ignore()

    def keyPressEvent(self, event):
        c = self.controls
        key = Qt.Key
        actions = {
            key.Key_Left: (c.x, -1),
            key.Key_Right: (c.x, 1),
            key.Key_Up: (c.y, -1),
            key.Key_Down: (c.y, 1),
            key.Key_Plus: (c.scale, 5),
            key.Key_Equal: (c.scale, 5),
            key.Key_Minus: (c.scale, -5),
        }
        if event.key() == key.Key_Home:
            c.reset()
        elif event.key() in actions:
            control, step = actions[event.key()]
            control.stepBy(step)
        else:
            super().keyPressEvent(event)
