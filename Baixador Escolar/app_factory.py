"""Composição da interface oficial em Qt Widgets."""


class ApplicationFactory:
    def run(self, arguments) -> int:
        from ui_qt.main import run

        return run(arguments, production=True)
