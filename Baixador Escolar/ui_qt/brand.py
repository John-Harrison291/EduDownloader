"""Leitura e validação dos logotipos de produção e laboratório."""

from hashlib import sha256
from pathlib import Path

from PySide6.QtCore import QThread, Signal
from PySide6.QtGui import QImage

from .appearance import DESIGN


PRODUCT_LOGO = (
    Path(__file__).resolve().parents[1] / "branding/edudownloader-logo-original.png"
)
PRODUCT_LOGO_BYTES = 452_529
PRODUCT_LOGO_SHA256 = "fe0321dbff7338b322cd458a5d40ea8d07b0ff31dff142c5d803b7b3ff0bae56"

LOGO_KEY = "src/assets/edudownloader-logo.png"
LAB_LOGO = (
    Path(__file__).resolve().parents[3]
    / "EduDownloader-UI-Lab"
    / "EduDownloader para Professores"
    / LOGO_KEY
)


def read_approved_logo(path):
    if path.name == PRODUCT_LOGO.name:
        size, digest = PRODUCT_LOGO_BYTES, PRODUCT_LOGO_SHA256
    else:
        asset = DESIGN["ativos_originais"][LOGO_KEY]
        size, digest = asset["bytes"], asset["sha256"]
    with path.open("rb") as source:
        data = source.read(size + 1)
    if len(data) != size or sha256(data).hexdigest() != digest:
        raise ValueError("O PNG difere do logotipo aprovado.")
    image = QImage.fromData(data, "PNG")
    if image.isNull():
        raise ValueError("Não foi possível abrir o PNG aprovado.")
    return image


class BrandReader(QThread):
    loaded = Signal(QImage)

    def __init__(self, parent, path):
        super().__init__(parent)
        self.path = path

    def run(self):
        try:
            image = read_approved_logo(self.path)
        except (OSError, ValueError):
            return
        if not self.isInterruptionRequested():
            self.loaded.emit(image)
