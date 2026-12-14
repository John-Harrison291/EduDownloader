"""Contratos locais de arquivos usados pela biblioteca Qt."""

from pathlib import Path
from paths import ComponentRoots

from local_files import (
    LocalFileCategory,
    LocalFileSort,
    LocalFilesError,
    list_local_files,
    open_local_file,
    project_local_files,
    reveal_local_file,
    revalidate_local_file,
)
from settings import (
    FavoriteFolderResult,
    add_favorite_folder,
    favorite_folder_comparison_key,
    get_favorite_folders,
    remove_favorite_folder,
)
from utils import format_size

from .profile import load_profile, profile_transaction

CATEGORIES = {
    "Todos": None,
    "PDF": LocalFileCategory.PDF,
    "Documentos": LocalFileCategory.DOCUMENT,
    "Imagens": LocalFileCategory.IMAGE,
    "Vídeos": LocalFileCategory.VIDEO,
    "Áudios": LocalFileCategory.AUDIO,
}
SORT = {"Mais recentes": LocalFileSort.RECENT, "Nome": LocalFileSort.NAME}
FILE_ICONS = {
    LocalFileCategory.PDF: "document",
    LocalFileCategory.DOCUMENT: "document",
    LocalFileCategory.IMAGE: "image",
    LocalFileCategory.VIDEO: "video",
    LocalFileCategory.AUDIO: "audio",
}
ROUTE_LABELS = {
    "pdf_word": "PDF para Word",
    "merge": "Juntar PDFs",
    "extract": "Extrair páginas",
    "pdf_images": "PDF para imagens",
    "documents_pdf": "Documentos para PDF",
    "images_pdf": "Imagens para PDF",
    "poster": "Criar pôster ou painel",
    "audio": "Extrair áudio de vídeo",
}


def compatible_tools(entry):
    if entry.category == LocalFileCategory.DOCUMENT:
        return (
            ("documents_pdf",)
            if entry.suffix.lower() in (".docx", ".odt", ".txt")
            else ()
        )
    return {
        LocalFileCategory.PDF: ("pdf_word", "merge", "extract", "pdf_images"),
        LocalFileCategory.IMAGE: ("images_pdf", "poster"),
        LocalFileCategory.VIDEO: ("audio",),
    }.get(entry.category, ())


def size_text(entry):
    return format_size(entry.size_bytes).replace(".", ",")


def safe_directory(folder):
    # O serviço valida a pasta final. Bloqueie também ancestrais redirecionados.
    if (
        not folder.is_absolute()
        or folder.drive.startswith("\\\\")
        or ".." in folder.parts
        or any(p.is_symlink() or p.is_junction() for p in (folder, *folder.parents))
    ):
        raise LocalFilesError(
            "Escolha uma pasta local, sem links ou redirecionamentos."
        )


def scan(directory, default):
    safe_directory(directory)
    if directory == default and not directory.exists():
        return ()
    return list_local_files(directory)


def project(entries, category, query, order):
    items = project_local_files(
        entries, category=CATEGORIES[category], query=query, sort=SORT[order]
    ).entries
    return items, {entry.path: row for row, entry in enumerate(items)}


def read_favorites(profile):
    return tuple(load_profile(profile)["favorite_folders"])


def toggle_favorite(profile, directory):
    safe_directory(directory)
    with profile_transaction(profile) as path:
        key = favorite_folder_comparison_key(directory)
        favorites = get_favorite_folders(path)
        remove = any(favorite_folder_comparison_key(f) == key for f in favorites)
        result = (remove_favorite_folder if remove else add_favorite_folder)(
            directory, path
        )
        if result == FavoriteFolderResult.LIMIT_REACHED:
            raise LocalFilesError("Você pode favoritar até 10 pastas.")
        if result == FavoriteFolderResult.INVALID_PATH:
            raise LocalFilesError("Não foi possível favoritar esta pasta.")
        return get_favorite_folders(path)


def apply_action(route, entry, directory):
    safe_directory(directory)
    if route == "open":
        return open_local_file(entry, directory)
    if route == "reveal":
        return reveal_local_file(entry, directory)
    refreshed = revalidate_local_file(entry, directory)
    if route not in compatible_tools(refreshed):
        raise LocalFilesError("O arquivo selecionado é incompatível com a ferramenta.")
    return refreshed.path


class LibraryPreviews:
    """Um único serviço, criado sob demanda pelo worker da primeira prévia."""

    def __init__(self, profile, on_text=None):
        self.profile = Path(profile)
        self.service = None
        self.on_text = on_text

    def _component(self):
        from .internal_services import office_root

        return office_root(self.profile)

    def read(self, entry, directory, cancel):
        from file_preview import FilePreviewService

        safe_directory(directory)
        if self.service is None:
            self.service = FilePreviewService(
                media_dir=ComponentRoots.for_profile(self.profile),
                document_component=self._component,
                component_base_dir=ComponentRoots.for_profile(self.profile),
            )
        return self.service.create_cancellable_preview(
            entry,
            directory,
            cancel,
            on_text=(lambda result: self.on_text(cancel, result))
            if self.on_text
            else None,
        )

    def close(self):
        if self.service is not None:
            self.service.close()
