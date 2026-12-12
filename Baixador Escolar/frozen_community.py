"""Despacho do portátil Windows antes da composição da interface."""

import sys


def main() -> int:
    from installed_maintenance import command_exit

    arguments = sys.argv[1:]
    result = command_exit(arguments)
    if result is not None:
        return result
    from bootstrap import run_application

    return run_application(arguments)


if __name__ == "__main__":
    raise SystemExit(main())
