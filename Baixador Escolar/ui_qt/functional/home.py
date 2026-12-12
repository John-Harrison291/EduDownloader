"""Recepção e encaminhamento de um rascunho para Downloads."""

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPalette
from PySide6.QtWidgets import QHBoxLayout, QPushButton, QSizePolicy, QVBoxLayout

from ..components import label
from .session import validated_link
from .widgets import (
    AdaptiveGrid,
    Badge,
    LinkPage,
    MaterialBadge,
    Panel,
    action,
    direction,
    heading,
)

TOOLS = (
    (
        "pdf_word",
        "document",
        "PDF para Word",
        "Transforme PDFs em documentos editáveis.",
    ),
    ("merge", "copies", "Juntar PDFs", "Reúna vários PDFs em um único arquivo."),
    (
        "images_pdf",
        "image",
        "Imagens para PDF",
        "Organize imagens em folhas prontas para imprimir.",
    ),
    (
        "poster",
        "poster",
        "Criar pôster ou painel",
        "Divida uma imagem em várias folhas para impressão.",
    ),
)


class Shortcut(QPushButton):
    def __init__(self, appearance, symbol, title, detail):
        super().__init__()
        self.setAccessibleName(title)
        self.setAccessibleDescription(detail)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setProperty("buttonRole", "tile")
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self.setMinimumHeight(114)
        column = QVBoxLayout(self)
        column.setContentsMargins(16, 14, 16, 14)
        column.setSpacing(3)
        column.addWidget(Badge(symbol, 37))
        column.addSpacing(4)
        column.addWidget(label(title, appearance, "strong"))
        column.addWidget(label(detail, appearance, "small", muted=True))
        column.addStretch()


class HomePage(LinkPage):
    forward = Signal(str)
    navigate = Signal(str)

    def __init__(self, appearance):
        super().__init__(appearance, "Início")
        welcome = QVBoxLayout()
        welcome.setSpacing(4)
        greeting = label("OLÁ, PROFESSOR", appearance, "eyebrow")
        greeting.setForegroundRole(QPalette.ColorRole.Link)
        welcome.addWidget(greeting)
        welcome.addWidget(
            heading(
                appearance,
                "O que vamos preparar hoje?",
                "Encontre as ferramentas para preparar seus materiais de aula.",
                role="hero",
            )
        )
        self.column.addLayout(welcome)

        quick = Panel(padding=20)
        quick.body.setContentsMargins(22, 18, 22, 10)
        quick.body.addWidget(
            heading(
                appearance,
                "Download rápido",
                "Cole o link do material que deseja baixar",
                "downloads",
            )
        )
        self.form = QHBoxLayout()
        self.entry.setPlaceholderText("Cole um link aqui...")
        self.continue_button = action("Continuar", "forward", primary=True)
        self.continue_button.setMinimumSize(124, 44)
        self.form.addWidget(self.entry, 1)
        self.form.addWidget(self.paste_button)
        self.form.addWidget(self.continue_button)
        quick.body.addLayout(self.form)
        quick.body.addWidget(self.feedback)
        self.column.addWidget(quick)
        self.entry.returnPressed.connect(self.submit)
        self.continue_button.clicked.connect(self.submit)

        tools = QVBoxLayout()
        tools.setSpacing(10)
        self.tools_header = QHBoxLayout()
        self.tools_header.addWidget(
            heading(
                appearance,
                "Acesso rápido",
                "Atalhos para preparar seus materiais de aula",
            ),
            1,
        )
        catalog = action("Todas as ferramentas", "forward", quiet=True)
        catalog.clicked.connect(lambda: self.navigate.emit("tools"))
        self.tools_header.addWidget(catalog)
        tools.addLayout(self.tools_header)
        shortcuts = []
        for route, symbol, title, description in TOOLS:
            tile = Shortcut(appearance, symbol, title, description)
            tile.clicked.connect(
                lambda checked=False, route=route: self.navigate.emit(route)
            )
            shortcuts.append(tile)
        self.grid = AdaptiveGrid(shortcuts)
        tools.addLayout(self.grid)
        self.column.addLayout(tools)

        materials = Panel(padding=14, tone=QPalette.ColorRole.AlternateBase)
        materials.setMinimumHeight(79)
        self.materials = QHBoxLayout()
        materials_heading = QHBoxLayout()
        materials_heading.addWidget(MaterialBadge())
        materials_heading.addWidget(
            heading(
                appearance,
                "Encontre seus materiais",
                "Acesse rapidamente os arquivos que você já baixou ou criou.",
            ),
            1,
        )
        self.materials.addLayout(materials_heading, 1)
        files = action("Abrir meus arquivos", "files")
        files.clicked.connect(lambda: self.navigate.emit("files"))
        self.materials.addWidget(files)
        materials.body.addLayout(self.materials)
        self.column.addWidget(materials)
        self.reflow()

    def arrange(self, width):
        self.grid.arrange(4 if width >= 790 else 2 if width >= 455 else 1)
        direction(self.form, width < 465)
        direction(self.tools_header, width < 480)
        direction(self.materials, width < 570)

    def submit(self):
        try:
            link = validated_link(self.entry.text())
        except ValueError as error:
            self.feedback.setText(str(error))
            self.entry.setFocus()
            return
        self.forward.emit(link)
