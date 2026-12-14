"""Perfil de imagem administrativa baseado nos recursos de interface do MSI."""

from __future__ import annotations

import hashlib
import json
import os
import re
import stat
import sys
from collections.abc import Iterable
from concurrent.futures import CancelledError
from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import Path, PurePosixPath


_CATALOG_NAME = "libreoffice-ui-resources.txt"
IMAGE_FILES = ("libreoffice-image.json", _CATALOG_NAME, "libreoffice-signatures.json")
_KEEP = {"common", "en_US", "pt_BR"}
_TRANSLATION = re.compile(
    r"program/resource/([A-Za-z0-9_@-]+)/LC_MESSAGES/[A-Za-z0-9_-]+\.mo"
)
OWNERSHIP_FILE = ".edudownloader-office.json"
_cancel_event = ContextVar("office_inventory_cancel", default=None)


@contextmanager
def cancellable_office_verification(event):
    """Propaga o pedido também à descoberta por callbacks sem parâmetros."""
    token = _cancel_event.set(event if event is not None else _cancel_event.get())
    try:
        yield
    finally:
        _cancel_event.reset(token)


def _checkpoint(event):
    if event is not None and event.is_set():
        raise CancelledError


def profile_directory() -> Path:
    return Path(getattr(sys, "_MEIPASS", Path(__file__).parent)) / "installer"


def office_process_environment(component, temporary: Path, *, preview_proxy=None):
    """Restringe a busca de módulos à imagem aprovada e ao Windows."""
    import ctypes

    directory = ctypes.create_unicode_buffer(32768)
    length = ctypes.windll.kernel32.GetSystemWindowsDirectoryW(
        directory, len(directory)
    )
    if not 0 < length < len(directory):
        raise OSError("windows_directory_unavailable")
    windows = Path(directory.value)
    environment = {
        "SystemRoot": str(windows),
        "WINDIR": str(windows),
        "PATH": os.pathsep.join(
            map(
                str,
                (component.soffice_entrypoint.parent, windows / "System32", windows),
            )
        ),
        "PYTHONHOME": str(component.python_home),
        "PYTHONNOUSERSITE": "1",
        "PYTHONDONTWRITEBYTECODE": "1",
        # O teste de OpenCL abre program/opencl/cl-test.ods e escreve um
        # arquivo de bloqueio na própria imagem, inclusive em modo headless.
        "SAL_DISABLE_OPENCL": "1",
        **{
            name: str(temporary)
            for name in ("TMP", "TEMP", "APPDATA", "LOCALAPPDATA", "USERPROFILE")
        },
    }
    if preview_proxy and re.fullmatch(
        r"http://127\.0\.0\.1:[1-9][0-9]{0,4}", preview_proxy
    ):
        # A prévia exporta uma página local sem abrir impressora nem contexto de GPU.
        environment.update(
            HTTP_PROXY=preview_proxy,
            HTTPS_PROXY=preview_proxy,
            SAL_DISABLE_DEFAULTPRINTER="1",
            SAL_DISABLE_PRINTERLIST="1",
            SAL_DISABLEGL="1",
            SAL_DISABLESKIA="1",
        )
    return environment


class OfficeInventoryUnavailable(ValueError):
    """A entrega não inclui inventário completo do MSI compatível."""


class OfficeImageMismatch(ValueError):
    """A imagem local perdeu a correspondência com o inventário."""


def _execution_inventory(path, version, msi_digest):
    from component_transactions import ordinary_component_path

    if not ordinary_component_path(path) or path.stat().st_size > 24 * 1024 * 1024:
        raise OfficeInventoryUnavailable
    payload = json.loads(path.read_bytes())
    if (
        payload["engine_version"] != version
        or payload["source_msi_sha256"] != msi_digest
        or not isinstance(payload["entries"], list)
        or len(payload["entries"]) > 100_000
    ):
        raise OfficeInventoryUnavailable
    files = {}
    for item in payload["entries"]:
        name, size, digest = item["path"], item["size_bytes"], item["sha256"]
        if (
            not name
            or name.startswith("/")
            or "\\" in name
            or ":" in name
            or any(part in ("", ".", "..") for part in name.split("/"))
            or type(size) is not int
            or size < 0
            or re.fullmatch(r"[0-9a-fA-F]{64}", digest) is None
            or name.casefold() in files
        ):
            raise OfficeInventoryUnavailable
        files[name.casefold()] = size, digest.casefold()
    if (
        not {
            "program/soffice.com",
            "program/soffice.exe",
            "program/soffice.bin",
            "program/mergedlo.dll",
        }
        <= files.keys()
    ):
        raise OfficeInventoryUnavailable
    return files


def _check_inventory_contents(candidates, files):
    """Confere todos os bytes do inventário, com memória e leitores limitados."""
    from component_updates import _valid_file

    event = _cancel_event.get()
    if os.name != "nt":
        for name, path in candidates.items():
            _checkpoint(event)
            if not _valid_file(path, *files[name]):
                return False
        return True

    import ctypes
    import msvcrt
    from concurrent.futures import ThreadPoolExecutor
    from ctypes import wintypes
    from itertools import batched
    from threading import local
    from component_updates import _content_stamp

    final_path = ctypes.WinDLL(
        "kernel32", use_last_error=True
    ).GetFinalPathNameByHandleW
    final_path.argtypes = (
        wintypes.HANDLE,
        wintypes.LPWSTR,
        wintypes.DWORD,
        wintypes.DWORD,
    )
    final_path.restype = wintypes.DWORD
    buffers = local()

    def verify(item):
        _checkpoint(event)
        name, path = item
        size, digest = files[name]
        with path.open("rb") as stream:
            # O nome final é o do handle que fornece os bytes, inclusive se um
            # ancestral tiver sido trocado por uma junção após a enumeração.
            # O caminho UTF-16 pode ocupar duas unidades por caractere.
            capacity = min(32768, 2 * len(str(path)) + 16)
            actual = ctypes.create_unicode_buffer(capacity)
            handle = msvcrt.get_osfhandle(stream.fileno())
            length = final_path(handle, actual, len(actual), 0)
            if not 0 < length < len(actual):
                return False
            opened = actual.value.removeprefix("\\\\?\\")
            if opened.startswith("UNC\\"):
                opened = "\\\\" + opened[4:]
            if os.path.normcase(opened) != os.path.normcase(path):
                return False
            info = os.fstat(stream.fileno())
            if (
                info.st_size != size
                or not stat.S_ISREG(info.st_mode)
                or info.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT
            ):
                return False
            before = _content_stamp(stream)
            if before is None:
                return False
            # A mesma área de leitura atende os milhares de arquivos pequenos
            # deste leitor. Cada arquivo recebe um digest novo sob o próprio handle.
            if not hasattr(buffers, "view"):
                buffers.view = memoryview(bytearray(256 * 1024))
            view = buffers.view
            hashed = hashlib.sha256()
            while count := stream.readinto(view):
                _checkpoint(event)
                hashed.update(view[:count])
            return hashed.hexdigest() == digest and before == _content_stamp(stream)

    with ThreadPoolExecutor(
        max_workers=4, thread_name_prefix="office-integridade"
    ) as pool:
        return all(
            all(pool.map(verify, batch)) for batch in batched(candidates.items(), 64)
        )


def _inventory_candidates(root, files):
    from component_transactions import ordinary_component_path

    if not ordinary_component_path(root):
        return None
    candidates = {}
    pending = [root]
    directories = 0
    event = _cancel_event.get()
    while pending:
        _checkpoint(event)
        directory = pending.pop()
        with os.scandir(directory) as children:
            for child in children:
                path = Path(child.path)
                name = path.relative_to(root).as_posix().casefold()
                attributes = child.stat(follow_symlinks=False)
                if (
                    stat.S_ISLNK(attributes.st_mode)
                    or getattr(attributes, "st_file_attributes", 0)
                    & stat.FILE_ATTRIBUTE_REPARSE_POINT
                ):
                    return None
                if child.is_dir(follow_symlinks=False):
                    directories += 1
                    if directories > 100_000:
                        return None
                    pending.append(path)
                    continue
                if not child.is_file(follow_symlinks=False):
                    return None
                # Registro privado de desinstalação. Nunca concede autoridade ao conteúdo.
                if name == OWNERSHIP_FILE:
                    continue
                if (
                    name not in files
                    or name in candidates
                    or attributes.st_size != files[name][0]
                ):
                    return None
                candidates[name] = path, attributes.st_mtime_ns
    return candidates if candidates.keys() == files.keys() else None


def _matches_inventory(root, files):
    # Identifique a variante antes de ler o conteúdo. A segunda enumeração
    # detecta também inclusão, remoção ou mudança durante a leitura do lote.
    before = _inventory_candidates(root, files)
    if before is None:
        return False
    paths = {name: entry[0] for name, entry in before.items()}
    return _check_inventory_contents(paths, files) and before == _inventory_candidates(
        root, files
    )


def approved_office_msi(version: str, component_roots):
    """Retorna a aprovação compatível e seu MSI na autoridade de execução."""
    from component_updates import effective_catalogue

    catalogue = effective_catalogue(component_roots, for_execution=True)
    approved = next(
        (
            (approval, asset)
            for approval in catalogue.approvals
            if approval.component == "libreoffice"
            and approval.version == version
            and approval.compatible()
            and not catalogue.is_revoked("libreoffice", version)
            for asset in approval.assets
            if asset.kind == "msi"
        ),
        None,
    )
    if approved is None:
        raise OfficeInventoryUnavailable
    return approved


def verify_office_image(root: Path, version: str, component_roots) -> None:
    """Compara a árvore inteira com recursos da entrega vinculados ao MSI aprovado."""
    from component_transactions import ordinary_component_path
    from component_updates import _office_assets

    _checkpoint(_cancel_event.get())
    if not ordinary_component_path(root):
        raise OfficeImageMismatch
    approval, msi = approved_office_msi(version, component_roots)
    inspected = False
    for variant in ("complete", "managed"):
        authority = (
            profile_directory() / f"libreoffice-execution-{version}-{variant}.json"
        )
        try:
            files = _execution_inventory(authority, version, msi.sha256)
        except FileNotFoundError:
            continue
        except (KeyError, TypeError, UnicodeError, ValueError, OSError) as error:
            raise OfficeInventoryUnavailable from error
        inspected = True
        if variant == "managed" and (root / ".edudownloader-profile").exists():
            assets = _office_assets(approval)
            if assets is None:
                continue
            for name, item in assets[1].items():
                files[".edudownloader-profile/" + name.casefold()] = (
                    item.size,
                    item.sha256,
                )
        if _matches_inventory(root, files):
            return
    if inspected:
        raise OfficeImageMismatch
    raise OfficeInventoryUnavailable


def is_redirected(path: Path) -> bool:
    try:
        status = path.lstat()
        return bool(
            stat.S_ISLNK(status.st_mode)
            or getattr(status, "st_file_attributes", 0)
            & stat.FILE_ATTRIBUTE_REPARSE_POINT
        )
    except FileNotFoundError:
        return False


def file_hash(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def record_office_ownership(root: Path, installed_at: Path) -> None:
    """Registra o conteúdo produzido em um destino próprio recém-criado."""
    if any(is_redirected(path) for path in (root, *root.parents)):
        raise ValueError("Destino redirecionado")
    items = {}
    for path in sorted(root.rglob("*")):
        if is_redirected(path):
            raise ValueError("Arquivo redirecionado na imagem")
        if path.is_file():
            items[path.relative_to(root).as_posix()] = file_hash(path)
    if not items:
        raise ValueError("Imagem vazia")
    with (root / OWNERSHIP_FILE).open("x", encoding="utf-8") as output:
        json.dump(
            {"schema": 1, "installed_at": str(installed_at), "files": items}, output
        )


def read_removal_catalog(source: Path) -> tuple[dict, tuple[tuple[str, int], ...]]:
    profile = json.loads((source / "libreoffice-image.json").read_text("ascii"))
    content = (source / _CATALOG_NAME).read_text("ascii")
    if (
        hashlib.sha256(content.encode("ascii")).hexdigest()
        != profile["catalog_sha256_lf"]
    ):
        raise ValueError("O catálogo de recursos do LibreOffice foi alterado")
    rows: list[tuple[str, int]] = []
    paths: set[str] = set()
    for line in content.splitlines():
        path, size = line.split("|")
        entry = _TRANSLATION.fullmatch(path)
        size_bytes = int(size)
        if (
            entry is None
            or entry[1] in _KEEP
            or path.casefold() in paths
            or size_bytes <= 0
        ):
            raise ValueError("O catálogo contém recurso fora do perfil de interface")
        paths.add(path.casefold())
        rows.append((path, size_bytes))
    if (
        len(rows) != profile["catalog_removed_files"]
        or sum(size for _, size in rows) != profile["catalog_removed_bytes"]
    ):
        raise ValueError("O catálogo de recursos diverge do inventário")
    if (
        profile["administrative_image_bytes"]
        - profile["administrative_msi_copy_bytes"]
        - profile["catalog_removed_bytes"]
        != profile["installed_bytes"]
    ):
        raise ValueError("A dimensão do perfil LibreOffice diverge do inventário")
    return profile, tuple(rows)


def prune_ui_resources(root: Path, entries: Iterable[tuple[str, int]]) -> None:
    """Remove apenas traduções catalogadas de uma imagem temporária já autenticada."""
    root = root.absolute()
    if any(part.is_symlink() or part.is_junction() for part in (root, *root.parents)):
        raise ValueError("A imagem precisa estar em um diretório físico")
    for relative, size in entries:
        entry = _TRANSLATION.fullmatch(relative)
        if entry is None or entry[1] in _KEEP or size <= 0:
            raise ValueError("Recurso fora do perfil de interface")
        path = root.joinpath(*PurePosixPath(relative).parts)
        for item in (
            path,
            path.parent,
            path.parent.parent,
            root / "program/resource",
            root / "program",
        ):
            if item.is_symlink() or item.is_junction():
                raise ValueError("O recurso catalogado está redirecionado")
        if not path.is_file() or path.stat().st_size != size:
            raise ValueError("A imagem não corresponde ao catálogo")
        path.unlink()
