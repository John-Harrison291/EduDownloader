"""Execute com python -m ui_qt.demo no ambiente Qt separado."""

import sys


def main():
    if getattr(sys, "frozen", False):
        raise SystemExit("A demonstração está disponível apenas pelo código-fonte.")
    from PySide6.QtCore import QSettings
    from PySide6.QtWidgets import QMessageBox
    from .shell import FoundationWindow, create_application

    app = create_application(sys.argv[:1])
    preferences = QSettings(
        QSettings.Format.IniFormat,
        QSettings.Scope.UserScope,
        "EduDownloader-Laboratorio",
        "FundacaoQtCommunity",
    )
    try:
        window = FoundationWindow(settings_store=preferences)
    except Exception:
        QMessageBox.critical(
            None, "Demonstração Qt", "Não foi possível abrir a demonstração."
        )
        return 1
    app.aboutToQuit.connect(window.prepare_shutdown)
    window.show()
    try:
        return app.exec()
    finally:
        # Também cobre uma saída direta do event loop. A espera ocorre após exec().
        window.prepare_shutdown()
        window.tasks.wait_closed()
        window.artwork.reader.wait()


if __name__ == "__main__":
    raise SystemExit(main())
