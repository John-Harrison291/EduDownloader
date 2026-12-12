"""Publicação de resultados preparados na mesma unidade, com rollback conservador."""

import os
from pathlib import Path
import shutil
import stat
import tempfile

from file_publication import file_identity, publish_new_file
from pdf_results import result_identity


class ToolError(Exception):
    """Mensagem pública da operação."""


class Cancelled(ToolError):
    pass


def directory_identity(path):
    if any(p.is_symlink() or p.is_junction() for p in (path, *path.parents)):
        raise ToolError("A pasta de destino mudou. Confira o local escolhido.")
    info = path.stat()
    if not stat.S_ISDIR(info.st_mode):
        raise ToolError("O destino deve ser uma pasta.")
    return info.st_dev, info.st_ino


def _same_after_move(path, expected):
    # O ctime pode mudar durante uma renomeação. Tamanho, mtime e inode
    # acompanham o mesmo arquivo através dessa operação no volume local.
    if path.is_symlink() or path.is_junction() or not path.is_file():
        return False
    size, mtime, _, inode = result_identity(path)
    return (size, mtime, inode) == (expected[0], expected[1], expected[3])


class Publication:
    """A pasta privada só é mantida se arquivos preexistentes exigem recuperação."""

    def __init__(self, parent, expected_identity=None):
        self.parent = parent
        self.parent_id = directory_identity(parent)
        if expected_identity is not None and self.parent_id != expected_identity:
            raise ToolError("A pasta de destino mudou desde a preparação.")
        self.root = Path(
            tempfile.mkdtemp(prefix=".edudownloader-materiais-", dir=parent)
        )
        self.root_id = directory_identity(self.root)
        self.results = self.root / "resultados"
        self.originals = self.root / "originais"
        self.withdrawn = self.root / "retirados"
        self.keep = False

    def __enter__(self):
        self._check_root()
        self.results.mkdir()
        return self

    def _check_root(self):
        if (
            directory_identity(self.parent) != self.parent_id
            or directory_identity(self.root) != self.root_id
        ):
            raise ToolError("A pasta mudou durante a operação.")

    def __exit__(self, *_):
        self._check_root()
        if not self.keep:
            shutil.rmtree(self.root)

    def _checkpoint(self, cancel):
        self._check_root()
        if cancel.is_set():
            raise Cancelled("Operação cancelada.")

    def publish(self, produced, plan, cancel):
        expected = tuple(self.results / target.name for target in plan.outputs)
        if tuple(produced) != expected:
            raise ToolError(
                "O conjunto de resultados mudou. Confira os arquivos e tente novamente."
            )
        backups = {}
        published = {}
        self.originals.mkdir()
        self.withdrawn.mkdir()
        try:
            for target, stamp in plan.existing:
                self._checkpoint(cancel)
                if (
                    not _same_after_move(target, stamp)
                    or result_identity(target) != stamp
                ):
                    raise ToolError(
                        "Um destino mudou durante a conversão. Os arquivos anteriores foram preservados."
                    )
                backup = self.originals / target.name
                os.rename(target, backup)
                backups[target] = backup
                if not _same_after_move(backup, stamp):
                    raise ToolError("O destino mudou durante a publicação.")
            for source, target in zip(expected, plan.outputs, strict=True):
                published[target] = publish_new_file(
                    source,
                    target,
                    owned_staging=self.root,
                    check_cancel=lambda: self._checkpoint(cancel),
                )
            self._checkpoint(cancel)
            for target, stamp in published.items():
                if file_identity(target) != stamp:
                    raise ToolError("Um resultado mudou durante a publicação.")
            return tuple(published.values())
        except Exception:
            self._rollback(backups, published)
            raise

    def _rollback(self, backups, published):
        try:
            self._check_root()
            for target, stamp in reversed(published.items()):
                # Uma criação ou edição de terceiro permanece no destino.
                if (
                    not target.is_file()
                    or target.is_symlink()
                    or file_identity(target) != stamp
                ):
                    continue
                withdrawn = self.withdrawn / target.name
                try:
                    os.rename(target, withdrawn)
                    if file_identity(withdrawn) != stamp:
                        # Uma troca entre a verificação e o rename também é preservada.
                        publish_new_file(withdrawn, target, owned_staging=self.root)
                except FileNotFoundError:
                    continue
                except OSError:
                    self.keep = True
            for target, backup in backups.items():
                try:
                    publish_new_file(backup, target, owned_staging=self.root)
                except OSError:
                    self.keep = True
        except (OSError, ToolError):
            self.keep = True
        if self.keep:
            raise ToolError(
                f"Outro processo alterou a pasta. Confira os arquivos preservados em {self.root.name}, na pasta de destino."
            )
