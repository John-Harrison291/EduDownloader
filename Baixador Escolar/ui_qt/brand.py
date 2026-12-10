"""Leitura limitada da marca opcional da exportação local."""

from hashlib import sha256
from pathlib import Path

from PySide6.QtGui import QImage

from .appearance import DESIGN


LOGO_KEY = "src/assets/edudownloader-logo.png"
LAB_LOGO = (
    Path(__file__).resolve().parents[3]
    / "EduDownloader-UI-Lab"
    / "EduDownloader para Professores"
    / LOGO_KEY
)


def read_approved_logo(path):
    asset = DESIGN["ativos_originais"][LOGO_KEY]
    with path.open("rb") as source:
        data = source.read(asset["bytes"] + 1)
    if len(data) != asset["bytes"] or sha256(data).hexdigest() != asset["sha256"]:
        raise ValueError("O PNG difere do logotipo aprovado.")
    image = QImage.fromData(data, "PNG")
    if image.isNull():
        raise ValueError("Não foi possível abrir o PNG aprovado.")
    return image
