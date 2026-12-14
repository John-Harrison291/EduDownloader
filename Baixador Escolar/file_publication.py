"""Exclusive publication of an already-flushed, parent-local temporary file.

Windows rename fails if the target exists, including on FAT/exFAT. It avoids
requiring NTFS hard links. POSIX keeps link-based exclusive publication.
Destination validation, ownership and temporary cleanup remain with callers.
"""

import errno
import os
from pathlib import Path
import stat


def content_stamp(source):
    """Identidade do conteúdo no handle aberto, incluindo ChangeTime no Windows."""
    info = os.fstat(source.fileno())
    change = info.st_ctime_ns
    if os.name == "nt":
        import ctypes
        import msvcrt

        basic = (ctypes.c_longlong * 5)()
        handle = ctypes.c_void_p(msvcrt.get_osfhandle(source.fileno()))
        if not ctypes.windll.kernel32.GetFileInformationByHandleEx(
            handle, 0, ctypes.byref(basic), ctypes.sizeof(basic)
        ):
            return None
        change = basic[3]
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, change


def file_identity(path):
    """Identity stable across same-volume publication and removal of staging links."""
    info = path.lstat()
    if (
        not stat.S_ISREG(info.st_mode)
        or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    ):
        raise OSError("O resultado deve ser um arquivo local regular.")
    return info.st_size, info.st_mtime_ns, info.st_dev, info.st_ino


def _stage_is_local(staged, destination, owned_staging):
    parent = destination.parent.resolve(strict=True)
    staged_parent = staged.parent.resolve(strict=True)
    if owned_staging is None:
        return staged_parent == parent
    root = owned_staging.resolve(strict=True)
    return root.parent == parent and staged_parent.is_relative_to(root)


def publish_new_file(
    staged: Path,
    destination: Path,
    *,
    check_cancel=lambda: None,
    owned_staging: Path | None = None,
):
    if (
        not staged.is_absolute()
        or not destination.is_absolute()
        or any(p.is_symlink() or p.is_junction() for p in staged.parents)
        or any(p.is_symlink() or p.is_junction() for p in destination.parents)
        or not _stage_is_local(staged, destination, owned_staging)
        or staged == destination
        or staged.is_symlink()
        or staged.is_junction()
        or not stat.S_ISREG(staged.stat().st_mode)
    ):
        raise OSError(errno.EXDEV, "Publication requires an owned parent-local file")
    check_cancel()
    identity = file_identity(staged)
    if os.name == "nt":
        os.rename(staged, destination)  # Windows: no replacement, same volume.
    else:
        os.link(staged, destination)
    return identity
