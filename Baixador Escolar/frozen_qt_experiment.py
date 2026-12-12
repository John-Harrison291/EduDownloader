"""Entrada do pacote Qt de homologação, com os comandos auxiliares do portátil."""

import sys


def main(arguments=None):
    from installed_maintenance import command_exit

    arguments = sys.argv[1:] if arguments is None else arguments
    code = command_exit(arguments)
    if code is not None:
        return code
    from ui_qt.main import run

    return run(arguments)


if __name__ == "__main__":
    raise SystemExit(main())
