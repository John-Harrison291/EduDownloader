"""Política de apresentação compartilhada pelos executores Qt de fontes."""

import ctypes
import hashlib
from dataclasses import dataclass
import json
import logging
from pathlib import Path
import sys

from PySide6.QtCore import QCoreApplication, QObject, Qt, Signal
from PySide6.QtGui import QColor, QFont, QFontDatabase, QPalette
from PySide6.QtWidgets import QApplication, QStyle

from .style import DesignStyle


MANIFEST = Path(__file__).resolve().parents[1] / "docs" / "GOAL_05_DESIGN_TOKENS.json"
DESIGN = json.loads(MANIFEST.read_text(encoding="utf-8"))
APPROVED = DESIGN["aprovado"]
CSS = DESIGN["observado_css"]["raiz"]
THEMES = dict(
    zip(
        APPROVED["temas"],
        (Qt.ColorScheme.Unknown, Qt.ColorScheme.Light, Qt.ColorScheme.Dark),
        strict=True,
    )
)
SCALES = tuple(APPROVED["escalas_texto_percentual"])
DEFAULT_SCALE = APPROVED["escala_texto_padrao_percentual"]
FONT_PATH = Path(__file__).with_name("fonts") / "NunitoSans[YTLC,opsz,wdth,wght].ttf"
FONT_SHA256 = "f934d7142fb4784bf828da485b7dcbd90c0c80d514e9d49a5da0ed3a1ae2491d"
FONT_ROLES = {
    "hero": ("title", "heading"),
    "eyebrow": ("body-sm", "heading"),
    "small": ("body-sm", "regular"),
    "strong": ("body", "strong"),
    "title": ("title", "heading"),
    "section": ("section", "strong"),
    "label": ("label", "strong"),
    "caption": ("caption", "regular"),
    "body": ("body", "regular"),
}


def pixels(token):
    return float(CSS[token].removesuffix("px"))


@dataclass(frozen=True, slots=True)
class Tokens:
    margin: int = 12
    spacing: int = int(pixels("--space-control"))
    compact_spacing: int = 4
    card_padding: int = 16
    card_radius: int = int(pixels("--radius-card"))
    control_radius: int = int(pixels("--radius-control"))
    control_height: int = int(pixels("--control-sm"))
    row_height: int = int(pixels("--control-md"))
    thumbnail_size: int = 32
    preview_size: int = 80
    motion_ms: int = 140
    file_icon: QStyle.StandardPixmap = QStyle.StandardPixmap.SP_FileIcon


TOKENS = Tokens()


def create_application(arguments):
    current = QCoreApplication.instance()
    if current is not None:
        if not isinstance(current, QApplication):
            raise RuntimeError("O processo já tem um loop incompatível com Qt Widgets.")
        return current
    app = QApplication(arguments)
    app.setOrganizationName("EduDownloader-Laboratorio")
    app.setApplicationName("FundacaoQtCommunity")
    return app


def load_family(path, fallback):
    # Entregue ao parser do Qt somente os mesmos bytes conferidos.
    font_id = -1
    path = Path(path)
    try:
        if path.is_file() and not any(
            item.is_symlink() or item.is_junction() for item in (path, *path.parents)
        ):
            with path.open("rb") as stream:
                data = stream.read(1024 * 1024 + 1)
            if hashlib.sha256(data).hexdigest() == FONT_SHA256:
                font_id = QFontDatabase.addApplicationFontFromData(data)
    except OSError:
        pass
    if font_id >= 0 and APPROVED["familia"] in QFontDatabase.applicationFontFamilies(
        font_id
    ):
        return APPROVED["familia"]
    logging.getLogger(__name__).warning(
        "Nunito Sans indisponível. Usando a fonte do sistema."
    )
    return fallback


def windows_allows_motion():
    if sys.platform != "win32":
        return True
    from ctypes import wintypes

    allowed = wintypes.BOOL()
    success = ctypes.windll.user32.SystemParametersInfoW(
        0x1042, 0, ctypes.byref(allowed), 0
    )
    return bool(success and allowed.value)


class Appearance(QObject):
    colorsChanged = Signal()
    scaleChanged = Signal()

    def __init__(self, app: QApplication, parent=None):
        super().__init__(parent)
        self.app = app
        if not isinstance(app.style(), DesignStyle):
            app.setStyle(DesignStyle(TOKENS))
        family = app.property("eduFontFamily")
        if not family:
            family = load_family(
                FONT_PATH,
                QFontDatabase.systemFont(QFontDatabase.SystemFont.GeneralFont).family(),
            )
            app.setProperty("eduFontFamily", family)
        self.family = family
        self._choice = None
        self._scale = DEFAULT_SCALE
        self._fonts = {}
        self.colors = {}
        self.theme("Sistema")
        self.app.setFont(self.font())
        self.app.styleHints().colorSchemeChanged.connect(self._system_changed)

    def theme(self, choice):
        if choice not in THEMES:
            raise ValueError("Tema desconhecido")
        self._choice = choice
        self._apply_palette(self.app.styleHints().colorScheme())

    def _system_changed(self, scheme):
        if self._choice == "Sistema":
            self._apply_palette(scheme)

    def _apply_palette(self, system_scheme):
        dark = (
            system_scheme == Qt.ColorScheme.Dark
            if self._choice == "Sistema"
            else self._choice == "Escuro"
        )
        colors = APPROVED["escuro" if dark else "claro"]
        if colors == self.colors:
            return
        self.colors = colors
        palette = QPalette(self.app.style().standardPalette())
        role = QPalette.ColorRole
        for key, name in {
            role.Window: "fundo",
            role.Base: "superficie",
            role.AlternateBase: "superficie_secundaria",
            role.Button: "superficie",
            role.WindowText: "texto",
            role.Text: "texto",
            role.ButtonText: "texto",
            role.ToolTipBase: "superficie",
            role.ToolTipText: "texto",
            role.Highlight: "primaria",
            role.Accent: "primaria",
            role.Link: "primaria",
            role.HighlightedText: "sobre_primaria",
            role.PlaceholderText: "secundario",
            role.Mid: "secundario",
            role.Midlight: "borda_decorativa",
            role.Light: "superficie",
            role.Dark: "secundario",
            role.BrightText: "erro",
        }.items():
            palette.setColor(key, QColor(colors[name]))
        for key in (role.WindowText, role.ButtonText, role.Text):
            palette.setColor(
                QPalette.ColorGroup.Disabled, key, QColor(colors["secundario"])
            )
        self.app.setPalette(palette)
        self.colorsChanged.emit()

    def close(self):
        self.app.styleHints().colorSchemeChanged.disconnect(self._system_changed)

    def font(self, role="body"):
        if role not in self._fonts:
            size, weight = FONT_ROLES[role]
            font = QFont(self.family)
            font.setPointSizeF(pixels("--text-" + size) * 72 / 96 * self._scale / 100)
            font.setWeight(QFont.Weight(int(CSS["--weight-" + weight])))
            if role == "hero":
                font.setPointSizeF(font.pointSizeF() * 1.12)
            elif role == "eyebrow":
                font.setLetterSpacing(QFont.SpacingType.PercentageSpacing, 114)
            self._fonts[role] = font
        return QFont(self._fonts[role])

    def text_scale(self, percent):
        if percent not in SCALES:
            raise ValueError("Escala de texto desconhecida")
        if percent != self._scale:
            self._scale = percent
            self._fonts.clear()
            self.app.setFont(self.font())
            self.scaleChanged.emit()
