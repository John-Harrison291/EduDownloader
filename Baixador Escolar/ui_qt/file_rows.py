"""Projeção de metadados de arquivos para o modelo de demonstração."""

from dataclasses import dataclass
from typing import Protocol
from collections.abc import Iterable


class EntryMetadata(Protocol):
    @property
    def name(self) -> str: ...
    @property
    def suffix(self) -> str: ...


@dataclass(frozen=True, slots=True)
class FileRow:
    name: str
    kind: str


def file_rows(entries: Iterable[EntryMetadata]) -> tuple[FileRow, ...]:
    """Projeta apenas nome e tipo, preservando a ordem recebida."""
    return tuple(
        FileRow(item.name, item.suffix.lstrip(".").upper()) for item in entries
    )
