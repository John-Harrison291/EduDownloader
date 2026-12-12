"""Seleção de páginas por intervalos, sem abrir documentos ou inicializar o renderizador."""

import re
from dataclasses import dataclass


_PAGE_TOKEN = re.compile(r"(?P<start>\d+)(?:\s*-\s*(?P<end>\d+))?")


class PdfToolsError(Exception):
    """Erro seguro que pode ser apresentado diretamente à pessoa usuária."""


class InvalidPageSelectionError(PdfToolsError):
    """A expressão de páginas não representa uma seleção válida."""


@dataclass(frozen=True)
class PageRanges:
    intervals: tuple[tuple[int, int], ...]

    def __contains__(self, page):
        return any(start <= page <= end for start, end in self.intervals)

    def __len__(self):
        return sum(end - start + 1 for start, end in self.intervals)

    def without(self, page):
        pieces = []
        for start, end in self.intervals:
            if not start <= page <= end:
                pieces.append((start, end))
            else:
                if start < page:
                    pieces.append((start, page - 1))
                if page < end:
                    pieces.append((page + 1, end))
        return ",".join(str(a) if a == b else f"{a}-{b}" for a, b in pieces)


def page_ranges(selection, total_pages=None, *, unique=False):
    if total_pages is not None and total_pages < 1:
        raise InvalidPageSelectionError("O PDF não contém páginas disponíveis.")
    if not isinstance(selection, str) or not selection.strip():
        raise InvalidPageSelectionError("Informe ao menos uma página.")
    intervals = []
    for token in selection.split(","):
        match = _PAGE_TOKEN.fullmatch(token.strip())
        if match is None:
            raise InvalidPageSelectionError("Use páginas como 1, 1-3 ou 1-3,5,8-10.")
        start = int(match["start"])
        end = int(match["end"]) if match["end"] is not None else start
        if start == 0 or end == 0:
            raise InvalidPageSelectionError("A numeração das páginas começa em 1.")
        if end < start:
            raise InvalidPageSelectionError("Uma faixa de páginas está invertida.")
        if total_pages is not None and end > total_pages:
            raise InvalidPageSelectionError(
                f"O PDF possui somente {total_pages} página(s)."
            )
        intervals.append((start, end))
    if unique:
        ordered = sorted(intervals)
        if any(left[1] >= right[0] for left, right in zip(ordered, ordered[1:])):
            raise InvalidPageSelectionError("Não repita páginas na exportação.")
    return PageRanges(tuple(intervals))


def parse_page_selection(selection: str, total_pages: int) -> tuple[int, ...]:
    """Converte seleção humana em páginas baseadas em 1, mantendo ordem e duplicatas."""
    ranges = page_ranges(selection, total_pages)
    return tuple(n for start, end in ranges.intervals for n in range(start, end + 1))
