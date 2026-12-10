"""Tokens provisórios e preferências de apresentação do executor sintético."""

from dataclasses import dataclass
import ctypes
import sys

from PySide6.QtCore import Qt, QObject
from PySide6.QtGui import QColor, QFont, QPalette
from PySide6.QtWidgets import QApplication, QStyle


@dataclass(frozen=True, slots=True)
class Tokens:
    margin: int = 12
    spacing: int = 8
    compact_spacing: int = 4
    thumbnail_size: int = 32
    preview_size: int = 80
    motion_ms: int = 140
    # Bordas, raios, contraste e estados de interação seguem o estilo nativo.
    accent: QPalette.ColorRole = QPalette.ColorRole.Highlight
    foreground: QPalette.ColorRole = QPalette.ColorRole.WindowText
    surface: QPalette.ColorRole = QPalette.ColorRole.Window
    border: QPalette.ColorRole = QPalette.ColorRole.Mid
    file_icon: QStyle.StandardPixmap = QStyle.StandardPixmap.SP_FileIcon


TOKENS = Tokens()
THEMES = {
    "Sistema": Qt.ColorScheme.Unknown,
    "Claro": Qt.ColorScheme.Light,
    "Escuro": Qt.ColorScheme.Dark,
}


def windows_allows_motion():
    if sys.platform != "win32":
        return True
    from ctypes import wintypes

    allowed = wintypes.BOOL()
    # SPI_GETCLIENTAREAANIMATION é somente leitura. Falha conserva movimento reduzido.
    success = ctypes.windll.user32.SystemParametersInfoW(
        0x1042, 0, ctypes.byref(allowed), 0
    )
    return bool(success and allowed.value)


class Appearance(QObject):
    def __init__(self, app: QApplication, parent=None):
        super().__init__(parent)
        self.app = app
        self._choice = None
        self._system_palette = QPalette(
            app.property("foundationSystemPalette") or app.palette()
        )
        self._initial_scheme = app.styleHints().colorScheme()
        self.app.styleHints().colorSchemeChanged.connect(self._system_changed)
        self.base_font = QFont(app.property("foundationBaseFont") or app.font())
        self._scale = None

    def theme(self, choice):
        if choice not in THEMES:
            raise ValueError("Tema desconhecido")
        if choice != self._choice:
            self._choice = choice
            self._apply_palette(self.app.styleHints().colorScheme())

    def _system_changed(self, scheme):
        if self._choice == "Sistema":
            self._apply_palette(scheme)

    def _apply_palette(self, system_scheme):
        if self._choice == "Sistema" and system_scheme == self._initial_scheme:
            palette = QPalette(self._system_palette)
        else:
            dark = (
                system_scheme == Qt.ColorScheme.Dark
                if self._choice == "Sistema"
                else self._choice == "Escuro"
            )
            palette = QPalette(self.app.style().standardPalette())
            role = QPalette.ColorRole
            window, base, ink = (
                ("#252930", "#1b1e24", "#f1f3f5")
                if dark
                else ("#f2f3f5", "#ffffff", "#20242b")
            )
            selection, selected = (
                ("#a5ceff", "#142131") if dark else ("#245c95", "#ffffff")
            )
            for key, color in {
                TOKENS.surface: window,
                role.Base: base,
                role.AlternateBase: window,
                role.Button: window,
                TOKENS.foreground: ink,
                role.Text: ink,
                role.ButtonText: ink,
                role.ToolTipBase: base,
                role.ToolTipText: ink,
                TOKENS.accent: selection,
                TOKENS.border: "#787f88" if dark else "#767c85",
                role.HighlightedText: selected,
                role.Accent: selection,
                role.Link: selection,
                role.PlaceholderText: "#afb5bf" if dark else "#585f68",
            }.items():
                palette.setColor(key, QColor(color))
            for key in (role.WindowText, role.ButtonText, role.Text):
                palette.setColor(
                    QPalette.ColorGroup.Disabled,
                    key,
                    QColor("#a4a9b2" if dark else "#626871"),
                )
        if self.app.palette() != palette:
            self.app.setPalette(palette)

    def close(self):
        self.app.styleHints().colorSchemeChanged.disconnect(self._system_changed)

    def text_scale(self, percent):
        if percent == self._scale:
            return
        font = QFont(self.base_font)
        if font.pointSizeF() > 0:
            font.setPointSizeF(font.pointSizeF() * percent / 100)
        else:
            font.setPixelSize(max(1, round(font.pixelSize() * percent / 100)))
        self.app.setFont(font)
        self._scale = percent
