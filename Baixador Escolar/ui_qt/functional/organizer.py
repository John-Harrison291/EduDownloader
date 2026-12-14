"""Páginas em Model/View. A memória gráfica independe da extensão do documento."""

from collections import OrderedDict, deque
from dataclasses import replace
from itertools import count

from PySide6.QtCore import (
    Qt,
    QAbstractListModel,
    QSize,
    QTimer,
    QItemSelectionModel,
    QItemSelection,
    QMimeData,
)
from PySide6.QtGui import (
    QFontMetrics,
    QIcon,
    QTransform,
    QKeySequence,
    QShortcut,
    QPainter,
    QPen,
)
from PySide6.QtWidgets import QListView, QAbstractItemView, QStyledItemDelegate, QStyle

from ..components import label
from .tools_preview import pixmap
from .widgets import action


class Pages(QAbstractListModel):
    def __init__(self, view):
        super().__init__(view)
        self.view = view
        self.sheets = ()
        self.cache = OrderedDict()
        self.document_ids = {}

    def rowCount(self, parent=None):
        return 0 if parent and parent.isValid() else len(self.sheets)

    def data(self, index, role):
        if not index.isValid() or not 0 <= index.row() < len(self.sheets):
            return
        sheet = self.sheets[index.row()]
        key = (sheet.source, sheet.index)
        roles = Qt.ItemDataRole
        if role == roles.DecorationRole:
            if key in self.cache:
                self.cache.move_to_end(key)
                image = self.cache[key]
                if image:
                    return (
                        QIcon(image.transformed(QTransform().rotate(sheet.rotation)))
                        if sheet.rotation
                        else QIcon(image)
                    )
            else:
                self.view.need(index.row())
        if role == roles.DisplayRole:
            suffix = " · !" if key in self.cache and self.cache[key] is None else ""
            return f"{index.row() + 1} · PDF {self.document_ids[sheet.source]} · {sheet.index + 1}{suffix}"
        if role in (roles.ToolTipRole, roles.AccessibleTextRole):
            return f"Posição {index.row() + 1}, {sheet.source.path.name}, página {sheet.index + 1}, giro de {sheet.rotation} graus"

    def flags(self, index):
        return (
            super().flags(index)
            | Qt.ItemFlag.ItemIsDragEnabled
            | Qt.ItemFlag.ItemIsDropEnabled
        )

    def mimeData(self, indexes):
        data = QMimeData()
        data.setData("application/x-edudownloader-pages", b"pages")
        return data

    def supportedDropActions(self):
        return Qt.DropAction.MoveAction


class PageDelegate(QStyledItemDelegate):
    """A célula reserva espaço para a folha e a legenda mesmo antes da imagem."""

    def sizeHint(self, option, index):
        return self.parent().gridSize()

    def paint(self, painter, option, index):
        flags = QStyle.StateFlag
        selected = bool(option.state & flags.State_Selected)
        focus = bool(option.state & flags.State_HasFocus)
        palette = option.palette
        cell = option.rect.adjusted(4, 4, -4, -4)
        painter.save()
        try:
            painter.setClipRect(option.rect)
            painter.fillRect(
                cell, palette.highlight() if selected else palette.alternateBase()
            )
            if focus:
                painter.setPen(
                    QPen(
                        palette.highlightedText() if selected else palette.highlight(),
                        2,
                        Qt.PenStyle.DashLine,
                    )
                )
                painter.drawRect(cell.adjusted(2, 2, -2, -2))
            caption = cell.adjusted(5, 0, -5, -5)
            caption.setTop(caption.bottom() - option.fontMetrics.height() - 1)
            art = cell.adjusted(9, 8, -9, 0)
            art.setBottom(caption.top() - 6)
            icon = index.data(Qt.ItemDataRole.DecorationRole)
            color = (
                palette.highlightedText().color()
                if selected
                else palette.text().color()
            )
            if icon and not icon.isNull():
                image = icon.pixmap(art.size(), painter.device().devicePixelRatioF())
                rect = QStyle.alignedRect(
                    option.direction,
                    Qt.AlignmentFlag.AlignCenter,
                    image.deviceIndependentSize().toSize(),
                    art,
                )
                painter.setPen(palette.mid().color())
                painter.drawRect(rect.adjusted(-1, -1, 0, 0))
                painter.drawPixmap(rect.topLeft(), image)
            else:
                painter.setPen(color)
                painter.drawText(
                    art,
                    Qt.AlignmentFlag.AlignCenter,
                    "Sem prévia" if index.data().endswith("!") else "…",
                )
            painter.setPen(color)
            text = option.fontMetrics.elidedText(
                index.data(), Qt.TextElideMode.ElideMiddle, caption.width()
            )
            painter.drawText(caption, Qt.AlignmentFlag.AlignCenter, text)
        finally:
            painter.restore()


class Organizer(QListView):
    def __init__(self, page):
        super().__init__()
        self.page = page
        self.items = Pages(self)
        self.setModel(self.items)
        self.setItemDelegate(PageDelegate(self))
        self.setAccessibleName(
            "Páginas na ordem de saída. Selecione com Shift ou Ctrl. Arraste ou use os botões para mover."
        )
        self.setViewMode(QListView.ViewMode.IconMode)
        self.setMovement(QListView.Movement.Static)
        self.setResizeMode(QListView.ResizeMode.Adjust)
        self.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self.setDefaultDropAction(Qt.DropAction.MoveAction)
        self.setUniformItemSizes(True)
        self.setLayoutMode(QListView.LayoutMode.Batched)
        self.setBatchSize(100)
        self.setIconSize(QSize(118, 130))
        self.insertion = None
        self.next_source = count(1)
        self.fit_cells()
        page.appearance.scaleChanged.connect(self.fit_cells)
        self.setFixedHeight(354)
        self.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.ids = count()
        self.undo_stack = deque(maxlen=20)
        self.redo_stack = deque(maxlen=20)
        self.sources = ()
        self.pending = set()
        self.batch = ()
        self.loading = False
        self.timer = QTimer(self, singleShot=True, interval=24)
        self.timer.timeout.connect(self.fetch)
        self.verticalScrollBar().valueChanged.connect(self.scrolled)
        self.summary = label("", page.appearance, "small")
        page.form.body.addWidget(self.summary)
        self.buttons = {}
        for pairs in (
            (("Anterior", "left"), ("Posterior", "right"), ("Girar 90°", "rotate")),
            (("Duplicar", "duplicate"), ("Excluir", "delete")),
            (("Desfazer", "undo"), ("Refazer", "redo")),
        ):
            row = page._row(page.form.body, stack_below=460 if len(pairs) == 3 else 320)
            for title, op in pairs:
                button = action(title)
                if op in ("left", "right"):
                    button.setAccessibleName(
                        "Mover seleção para a posição " + title.lower()
                    )
                button.clicked.connect(lambda _=False, name=op: self.apply_action(name))
                row.addWidget(button)
                self.buttons[op] = button
        for key, op in (
            (QKeySequence.StandardKey.Undo, "undo"),
            (QKeySequence.StandardKey.Redo, "redo"),
            (QKeySequence.StandardKey.Delete, "delete"),
        ):
            shortcut = QShortcut(QKeySequence(key), self)
            shortcut.setContext(Qt.ShortcutContext.WidgetShortcut)
            shortcut.activated.connect(lambda name=op: self.apply_action(name))
        self.selectionModel().selectionChanged.connect(self.refresh)
        self.selectionModel().currentChanged.connect(self.refresh)
        self.refresh()

    def fit_cells(self):
        # A mudança de escala pode chegar antes do evento de fonte da vista.
        fm = QFontMetrics(self.page.appearance.font(), self)
        self.setGridSize(
            QSize(
                max(154, fm.horizontalAdvance("5000 · PDF 64 · 5000") + 22),
                max(170, 144 + fm.height()),
            )
        )

    def refresh(self):
        n = len(self.items.sheets)
        selected = len(self.selectedIndexes())
        i = self.currentIndex().row()
        total = len(self.sources)
        line = (
            f"{n} {'página' if n == 1 else 'páginas'} · "
            f"{selected} {'selecionada' if selected == 1 else 'selecionadas'} · "
            f"{total} {'PDF' if total == 1 else 'PDFs'}"
        )
        if 0 <= i < n:
            current = self.items.sheets[i]
            line += f"\nPDF {self.items.document_ids[current.source]} · {current.source.path.name} · página {current.index + 1} · {current.rotation}°"
        self.summary.setTextFormat(Qt.TextFormat.PlainText)
        self.summary.setText(line)
        for key, button in self.buttons.items():
            enabled = {"undo": self.undo_stack, "redo": self.redo_stack}.get(
                key, selected
            )
            button.setEnabled(bool(enabled) and not self.loading)

    def import_sources(self):
        self.batch = ()
        self.loading = True
        self.refresh()
        self.page.preview_info.setText("Lendo as páginas…")
        self.request()

    def request(self):
        self.page.generation += 1
        self.page.workspace.preview(self.page)

    def receive(self, bundle):
        if self.loading:
            self.loading = False
            if bundle.error:
                self.page.paths[:] = [s.path for s in self.sources]
                self.page.rotations[:] = [0] * len(self.sources)
                self.page.fit_sources()
                self.page.preview_info.setText(bundle.error)
                self.page.notify("erro", bundle.error)
                self.refresh()
                return
            added = tuple(replace(s, uid=next(self.ids)) for s in bundle.sheets)
            self.change(self.items.sheets + added, [len(self.items.sheets)])
            self.page.preview_info.setText(
                "Arraste para reordenar. Use Ctrl ou Shift para selecionar várias páginas."
            )
        else:
            for i, (source, number) in enumerate(self.batch):
                image = pixmap(bundle.thumbs[i][1]) if i < len(bundle.thumbs) else None
                self.items.cache[(source, number)] = (
                    image if image and not image.isNull() else None
                )
            while len(self.items.cache) > 64:
                self.items.cache.popitem(last=False)
            self.batch = ()
            if bundle.error:
                self.page.preview_info.setText(bundle.error)
            if self.items.sheets:
                self.items.dataChanged.emit(
                    self.items.index(0),
                    self.items.index(len(self.items.sheets) - 1),
                    [Qt.ItemDataRole.DecorationRole],
                )
            self.viewport().update()
        self.fetch()

    def need(self, row):
        self.pending.add(row)
        if not self.batch and not self.loading and not self.timer.isActive():
            self.timer.start()

    def scrolled(self):
        self.pending.clear()
        self.viewport().update()

    def fetch(self):
        if (
            self.batch
            or self.loading
            or not self.isVisible()
            or self.page.workspace.closing
        ):
            return
        batch = []
        for row in sorted(self.pending):
            self.pending.discard(row)
            if row >= len(self.items.sheets) or not self.visualRect(
                self.items.index(row)
            ).intersects(self.viewport().rect()):
                continue
            item = self.items.sheets[row]
            key = (item.source, item.index)
            if key not in self.items.cache and key not in batch:
                batch.append(key)
                if len(batch) == 6:
                    break
        if batch:
            self.batch = tuple(batch)
            self.request()

    def snapshot(self):
        return self.items.sheets, tuple(sorted(i.row() for i in self.selectedIndexes()))

    def change(self, items, selected, *, record=True):
        if record:
            self.undo_stack.append(self.snapshot())
            self.redo_stack.clear()
        self.page.clear_result()
        self.pending.clear()
        self.items.beginResetModel()
        self.items.sheets = tuple(items)
        for sheet in self.items.sheets:
            if sheet.source not in self.items.document_ids:
                self.items.document_ids[sheet.source] = next(self.next_source)
        self.items.endResetModel()
        if len(self.items.document_ids) > 1400:
            retained = {
                s.source
                for sheets, _ in (*self.undo_stack, *self.redo_stack)
                for s in sheets
            }
            retained.update(s.source for s in self.items.sheets)
            self.items.document_ids = {s: self.items.document_ids[s] for s in retained}
        active = tuple(dict.fromkeys(s.source for s in self.items.sheets))
        if active != self.sources:
            self.sources = active
            self.page.paths[:] = [s.path for s in active]
            self.page.rotations[:] = [0] * len(active)
            self.page.fit_sources()
            if self.batch:
                self.batch = ()
                self.page.generation += 1
                self.page.workspace.stop_preview(self.page.route)
            if not active:
                self.page.preview_info.clear()
        if selected:
            index = self.items.index(selected[0])
            selection = QItemSelection()
            first = last = selected[0]
            for i in selected[1:]:
                if i != last + 1:
                    selection.select(self.items.index(first), self.items.index(last))
                    first = i
                last = i
            selection.select(self.items.index(first), self.items.index(last))
            self.selectionModel().setCurrentIndex(
                index, QItemSelectionModel.SelectionFlag.NoUpdate
            )
            self.selectionModel().select(
                selection, QItemSelectionModel.SelectionFlag.ClearAndSelect
            )
            self.scrollTo(index)
        self.refresh()

    def apply_action(self, op, at=None):
        if self.page.busy or self.loading:
            return
        items, selected = self.snapshot()
        if op in ("undo", "redo"):
            take, save = self.undo_stack, self.redo_stack
            if op == "redo":
                take, save = save, take
            if take:
                save.append((items, selected))
                self.change(*take.pop(), record=False)
            return
        if not selected:
            return
        chosen = set(selected)
        keep = [s for i, s in enumerate(items) if i not in chosen]
        if op == "delete":
            self.change(keep, [min(selected[0], len(keep) - 1)] if keep else [])
        elif op == "rotate":
            self.change(
                [
                    replace(s, rotation=(s.rotation + 90) % 360) if i in chosen else s
                    for i, s in enumerate(items)
                ],
                selected,
            )
        elif op in ("left", "right"):
            delta = -1 if op == "left" else 1
            result = list(items)
            for i in selected if delta < 0 else reversed(selected):
                j = i + delta
                if 0 <= j < len(items) and j not in chosen:
                    result[i], result[j] = result[j], result[i]
                    chosen.remove(i)
                    chosen.add(j)
            self.change(result, sorted(chosen))
        else:
            group = [items[i] for i in selected]
            if op == "duplicate":
                if len(items) + len(group) > 5000:
                    self.page.notify("erro", "Use até 5.000 páginas.")
                    return
                group = [replace(s, uid=next(self.ids)) for s in group]
                keep = list(items)
                at = selected[-1] + 1
            elif op == "move":
                at -= sum(i < at for i in selected)
            else:
                return
            keep[at:at] = group
            self.change(keep, range(at, at + len(group)))
        self.setFocus()

    def clear_all(self):
        if self.page.busy:
            return
        self.batch = ()
        self.loading = False
        self.page.paths.clear()
        self.page.rotations.clear()
        self.items.cache.clear()
        self.change((), (), record=False)
        self.items.document_ids.clear()
        self.next_source = count(1)
        self.undo_stack.clear()
        self.redo_stack.clear()
        self.page.workspace.preview(self.page)
        self.page.preview_info.clear()
        self.refresh()

    def dragEnterEvent(self, event):
        if event.source() is self:
            event.acceptProposedAction()

    def insertion_at(self, point):
        hit = self.indexAt(point)
        if not hit.isValid():
            # No vão entre duas células, use a célula adjacente da mesma linha.
            for step in (8, 20, 40, 64):
                for direction in (-1, 1):
                    near = type(point)(point)
                    near.setX(point.x() + direction * step)
                    hit = self.indexAt(near)
                    if hit.isValid():
                        break
                if hit.isValid():
                    break
        if not hit.isValid():
            return None
        box = self.visualRect(hit)
        after = point.x() > box.center().x()
        return (
            hit.row() + int(after),
            box.right() if after else box.left(),
            box.top(),
            box.bottom(),
        )

    def paintEvent(self, event):
        super().paintEvent(event)
        if self.insertion:
            _, x, top, bottom = self.insertion
            with QPainter(self.viewport()) as painter:
                painter.setPen(QPen(self.palette().highlight().color(), 3))
                painter.drawLine(x, top, x, bottom)

    def dragMoveEvent(self, event):
        if event.source() is self:
            self.insertion = self.insertion_at(event.position().toPoint())
            self.viewport().update()
            if self.insertion:
                event.acceptProposedAction()
            else:
                event.ignore()
            y = event.position().y()
            if min(y, self.viewport().height() - y) < 24:
                bar = self.verticalScrollBar()
                bar.setValue(bar.value() + (-24 if y < 24 else 24))

    def dragLeaveEvent(self, event):
        self.insertion = None
        self.viewport().update()
        super().dragLeaveEvent(event)

    def dropEvent(self, event):
        self.insertion = None
        self.viewport().update()
        if event.source() is self:
            placement = self.insertion_at(event.position().toPoint())
            if placement:
                self.apply_action("move", placement[0])
                event.setDropAction(Qt.DropAction.MoveAction)
                event.accept()
                return
        event.ignore()
