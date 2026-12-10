"""Abrir a janela experimental com python -m ui_qt.main no ambiente Qt."""

import sys


def main():
    if getattr(sys, "frozen", False):
        raise SystemExit(
            "A janela experimental está disponível apenas pelo código-fonte."
        )
    from .brand import LAB_LOGO
    from .demo import run
    from .main_window import MainWindow

    return run(MainWindow, "JanelaQt", brand_path=LAB_LOGO)


if __name__ == "__main__":
    raise SystemExit(main())
