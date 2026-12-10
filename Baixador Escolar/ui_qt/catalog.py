"""Catálogo sintético com IDs estáveis e recursos gráficos de tamanho limitado."""

from bisect import bisect_left
from pathlib import Path
from PySide6.QtCore import (
    QAbstractListModel,
    QModelIndex,
    QObject,
    QThread,
    Signal,
    Qt,
    QSize,
)
from PySide6.QtGui import QIcon, QImage, QPixmap

from .appearance import TOKENS
from .brand import read_approved_logo

KINDS = ("PDF", "PNG", "DOCX")
SAMPLES = Path(__file__).with_name("samples")


def filename(key):
    return f"Documento {key + 1:05}.{KINDS[key % len(KINDS)].lower()}"


class _ReadSamples(QThread):
    loaded = Signal(object)
    brandLoaded = Signal(QImage)

    def __init__(self, parent, brand_path):
        super().__init__(parent)
        self.brand_path = brand_path

    def run(self):
        frames = []
        for index in range(6):
            if self.isInterruptionRequested():
                return
            frames.append(QImage(str(SAMPLES / f"thumb{index}.png")))
        self.loaded.emit(tuple(frames))
        if self.brand_path is not None and not self.isInterruptionRequested():
            try:
                image = read_approved_logo(self.brand_path)
            except (OSError, ValueError):
                return  # A identificação textual já está visível na janela.
            self.brandLoaded.emit(image)


class Artwork(QObject):
    """Um lote fixo de QImage no worker. QPixmap e QIcon pertencem à thread da UI."""

    changed = Signal()
    unavailable = Signal()
    brandReady = Signal(QIcon)

    def __init__(self, parent, *, brand_path=None):
        super().__init__(parent)
        self.icons = [QIcon() for _ in range(6)]
        self._closed = False
        self.reader = _ReadSamples(self, brand_path)
        self.reader.loaded.connect(self._install, Qt.ConnectionType.QueuedConnection)
        self.reader.brandLoaded.connect(
            self._install_brand, Qt.ConnectionType.QueuedConnection
        )

    def _install_brand(self, image):
        if not self._closed:
            self.brandReady.emit(QIcon(QPixmap.fromImage(image)))

    def start(self):
        self.reader.start()

    def _install(self, images):
        if self._closed:
            return
        self.icons = [
            QIcon() if frame.isNull() else QIcon(QPixmap.fromImage(frame))
            for frame in images
        ]
        self.changed.emit()
        if any(icon.isNull() for icon in self.icons):
            self.unavailable.emit()

    def close(self):
        self._closed = True
        self.reader.requestInterruption()

    def icon(self, key):
        return self.icons[key % len(self.icons)]

    def preview(self, key, ratio):
        return self.icon(key).pixmap(
            QSize(TOKENS.preview_size * 3 // 2, TOKENS.preview_size), ratio
        )


class FileModel(QAbstractListModel):
    """Sem widgets por linha. A elisão fica no delegate nativo para as linhas visíveis."""

    def __init__(self, artwork, parent=None, *, records=None):
        super().__init__(parent)
        self.artwork = artwork
        self.records = records
        self.names = []
        self.ids = []
        self.criteria = None
        artwork.changed.connect(self._art_changed)
        self.project(1000, "", "Todos")

    def _art_changed(self):
        if self.ids:
            self.dataChanged.emit(
                self.index(0, 0),
                self.index(len(self.ids) - 1, 0),
                [Qt.ItemDataRole.DecorationRole],
            )

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.ids)

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid() or not 0 <= index.row() < len(self.ids):
            return None
        key = self.ids[index.row()]
        if role in (Qt.ItemDataRole.DisplayRole, Qt.ItemDataRole.AccessibleTextRole):
            return self.names[key]
        if role == Qt.ItemDataRole.DecorationRole:
            return self.artwork.icon(key)
        if role == Qt.ItemDataRole.UserRole:
            return key
        return None

    def row_for(self, key):
        if key is None:
            return -1
        row = bisect_left(self.ids, key)
        return row if row < len(self.ids) and self.ids[row] == key else -1

    def project(self, count, query, kind):
        if count not in (100, 1000, 10000) or kind not in ("Todos", *KINDS):
            raise ValueError("Filtro inválido")
        criteria = count, query.strip().casefold(), kind
        if self.criteria == criteria:
            return
        if self.records is None:
            self.names.extend(filename(i) for i in range(len(self.names), count))
        else:
            count = min(count, len(self.records))
            self.names.extend(
                self.records[i].name for i in range(len(self.names), count)
            )
        ids = [
            i
            for i in range(count)
            if (
                kind == "Todos"
                or (self.records[i].kind if self.records is not None else KINDS[i % 3])
                == kind
            )
            and (not criteria[1] or criteria[1] in self.names[i].casefold())
        ]
        old = self.ids
        self.criteria = criteria
        if old == ids:
            return
        if len(ids) > len(old) and ids[: len(old)] == old:
            self.beginInsertRows(QModelIndex(), len(old), len(ids) - 1)
            self.ids = ids
            self.endInsertRows()
        elif len(old) > len(ids) and old[: len(ids)] == ids:
            self.beginRemoveRows(QModelIndex(), len(ids), len(old) - 1)
            self.ids = ids
            self.endRemoveRows()
        else:
            self.beginResetModel()
            self.ids = ids
            self.endResetModel()
