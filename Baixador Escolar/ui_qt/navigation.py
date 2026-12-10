"""Registro, histórico e foco de páginas já montadas."""

from collections import deque
from shiboken6 import isValid
from PySide6.QtCore import QObject, Signal, Qt
from PySide6.QtWidgets import QApplication, QStackedWidget, QWidget


class Navigator(QObject):
    deactivated = Signal(str)
    activated = Signal(str)

    def __init__(self, stack: QStackedWidget):
        super().__init__(stack)
        self.stack = stack
        self.pages: dict[str, tuple[QWidget, QWidget]] = {}
        self._focus: dict[str, QWidget] = {}
        self._history: deque[str] = deque(maxlen=64)
        self.current = ""
        self.closed = False
        self._switching = False
        self._pending = None

    def register(self, name, page, initial_focus):
        if (
            self.closed
            or name in self.pages
            or page in (p for p, _ in self.pages.values())
        ):
            raise ValueError("Página indisponível para registro")
        if not page.isAncestorOf(initial_focus):
            raise ValueError("O controle inicial deve pertencer à página")
        self.pages[name] = (page, initial_focus)
        self.stack.addWidget(page)

    def open(self, name, *, remember=True):
        if self.closed or name == self.current:
            return False
        if name not in self.pages:
            raise KeyError(name)
        if self._switching:
            self._pending = (name, remember)
            return False
        self._switching = True
        try:
            while not self.closed and name != self.current:
                old = self.current
                if old:
                    page, _ = self.pages[old]
                    focus = QApplication.focusWidget()
                    if focus is None or not page.isAncestorOf(focus):
                        focus = page.focusWidget()
                    if focus and page.isAncestorOf(focus):
                        self._focus[old] = focus
                    if remember:
                        self._history.append(old)
                    self.deactivated.emit(old)
                if self.closed:
                    break
                page, default = self.pages[name]
                self.stack.setCurrentWidget(page)
                self.current = name
                target = self._focus.get(name, default)
                if (
                    not isValid(target)
                    or not page.isAncestorOf(target)
                    or not target.isVisibleTo(page)
                    or not target.isEnabled()
                ):
                    target = default
                target.setFocus(Qt.FocusReason.OtherFocusReason)
                self.activated.emit(name)
                if self._pending is None:
                    break
                name, remember = self._pending
                self._pending = None
            return True
        finally:
            self._switching = False

    def back(self):
        if self.closed or not self._history:
            return False
        return self.open(self._history.pop(), remember=False)

    @property
    def can_go_back(self):
        return bool(self._history) and not self.closed

    def close(self):
        self.closed = True
        self._history.clear()
        self._focus.clear()
        self._pending = None
