"""Estado de abertura exibido na própria janela enquanto a sessão é preparada."""

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QPalette
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from ..components import label
from .profile import VERSION
from .widgets import action


class StartupPage(QWidget):
    def __init__(self, appearance):
        super().__init__()
        self.setAccessibleName("Abertura do EduDownloader")
        self.setAutoFillBackground(True)
        self.setBackgroundRole(QPalette.ColorRole.Base)
        column = QVBoxLayout(self)
        column.setAlignment(Qt.AlignmentFlag.AlignVCenter)
        column.setContentsMargins(24, 16, 24, 16)
        column.setSpacing(8)
        self.mark = QLabel()
        self.mark.setFixedSize(104, 104)
        self.mark.setScaledContents(False)
        self.mark.setAlignment(Qt.AlignmentFlag.AlignCenter)
        column.addWidget(self.mark, 0, Qt.AlignmentFlag.AlignHCenter)
        for text, role in (("EduDownloader", "hero"), (f"Versão {VERSION}", "body")):
            column.addWidget(
                label(text, appearance, role), 0, Qt.AlignmentFlag.AlignHCenter
            )
        column.addSpacing(12)
        self.status = label("Preparando a fila de downloads…", appearance, muted=True)
        self.status.setAccessibleName("Etapa de abertura")
        self.status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        column.addWidget(self.status)
        self.proceed = action("Continuar sem a fila")
        column.addWidget(self.proceed, 0, Qt.AlignmentFlag.AlignHCenter)
        self.proceed.hide()

    def set_logo(self, icon):
        self.mark.setPixmap(icon.pixmap(QSize(104, 104), self.devicePixelRatioF()))

    def failed(self):
        self.status.setText(
            "Não foi possível preparar a fila de downloads. As ferramentas locais estão disponíveis."
        )
        self.proceed.show()
        self.proceed.setFocus()
