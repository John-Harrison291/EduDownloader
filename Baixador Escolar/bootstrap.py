"""Inicialização do EduDownloader a partir das fontes e do portátil."""

import sys

from app_factory import ApplicationFactory
from constants import APP_NAME

PUBLIC_BOOTSTRAP_ERROR = (
    "Não foi possível iniciar o aplicativo com segurança. "
    "Feche o programa e tente novamente; se o problema continuar, procure o suporte."
)


def run_application(arguments=None) -> int:
    try:
        return ApplicationFactory().run(
            sys.argv[1:] if arguments is None else arguments
        )
    except Exception:
        _show_public_bootstrap_error()
        return 1


def _show_public_bootstrap_error():
    try:
        from PySide6.QtWidgets import QApplication, QMessageBox

        if QApplication.instance() is not None:
            QMessageBox.critical(None, APP_NAME, PUBLIC_BOOTSTRAP_ERROR)
            return
    except (ImportError, RuntimeError, OSError):
        pass
    if sys.stderr is not None:
        print(PUBLIC_BOOTSTRAP_ERROR, file=sys.stderr)
    elif sys.platform == "win32":
        # O portátil sem console ainda pode informar falha antes de criar QApplication.
        import ctypes

        ctypes.windll.user32.MessageBoxW(None, PUBLIC_BOOTSTRAP_ERROR, APP_NAME, 0x10)
