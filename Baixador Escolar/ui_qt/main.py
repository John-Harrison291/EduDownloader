"""Composição Qt do produto e entrada de laboratório para um perfil separado."""

import sys
from argparse import ArgumentParser
from pathlib import Path


def main():
    if getattr(sys, "frozen", False):
        raise SystemExit(
            "A janela experimental está disponível apenas pelo código-fonte."
        )
    return run(sys.argv[1:])


def run(arguments, *, production=False):
    parser = ArgumentParser(prog="EduDownloader Qt")
    parser.add_argument(
        "--perfil", type=Path, help="Pasta isolada de dados e preferências"
    )
    parser.add_argument(
        "--importar-preferencias",
        type=Path,
        metavar="JSON",
        help="Importa preferências anteriores para um perfil novo",
    )
    parser.add_argument(
        "--aparencia-ini", type=Path, help="Aparência Qt anterior a importar"
    )
    options = parser.parse_args(arguments)
    if options.importar_preferencias and not options.perfil:
        parser.error("A importação requer uma pasta nova em --perfil.")
    if options.aparencia_ini and not options.importar_preferencias:
        parser.error("--aparencia-ini requer --importar-preferencias.")
    from .brand import LAB_LOGO, PRODUCT_LOGO
    from PySide6.QtCore import QLibraryInfo, QSettings, QTranslator
    from PySide6.QtWidgets import QMessageBox
    from .appearance import create_application
    from .main_window import MainWindow

    app = create_application(sys.argv[:1])
    app.setApplicationName("EduDownloader")
    if production:
        app.setOrganizationName("EduDownloader")
    translator = QTranslator()
    directory = QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)
    if translator.load("qtbase_pt_BR", directory):
        app.installTranslator(translator)
    try:
        if options.perfil:
            from .functional.profile import check_isolated_profile

            check_isolated_profile(options.perfil)
        if options.importar_preferencias:
            from .functional.profile import migrate_profile

            migrate_profile(
                options.importar_preferencias, options.perfil, options.aparencia_ini
            )
        profile = options.perfil
        if production and profile is None:
            from .functional.profile import product_base_directory

            profile = product_base_directory()
        store = (
            None
            if profile is not None
            else QSettings(
                QSettings.Format.IniFormat,
                QSettings.Scope.UserScope,
                "EduDownloader-Laboratorio",
                "JanelaQt",
            )
        )
        window = MainWindow(
            profile=profile,
            settings_store=store,
            brand_path=PRODUCT_LOGO if production else LAB_LOGO,
        )
        app.aboutToQuit.connect(window.prepare_shutdown)
        window.show()
        try:
            return app.exec()
        finally:
            window.prepare_shutdown()
            window.wait_closed()
    except (OSError, ValueError, RuntimeError):
        QMessageBox.critical(
            None,
            "EduDownloader",
            "Não foi possível abrir a sessão. Confira a pasta do perfil selecionado.",
        )
        return 1
    finally:
        app.removeTranslator(translator)


if __name__ == "__main__":
    raise SystemExit(main())
