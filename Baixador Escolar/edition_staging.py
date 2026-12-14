"""Lista dos arquivos usados para congelar o EduDownloader com PyInstaller."""

from __future__ import annotations

from pathlib import Path
import shutil

from edition_profiles import EditionBuildProfile
from libreoffice_image import IMAGE_FILES
from windows_metadata import version_resource


SHARED_SOURCES = (
    "app_factory",
    "bootstrap",
    "component_manager",
    "component_release_policy",
    "component_runtime",
    "component_transactions",
    "constants",
    "documents_component",
    "documents_tools",
    "docx_writer",
    "downloader",
    "download_network",
    "download_queue",
    "file_preview",
    "file_publication",
    "image_preparation",
    "libreoffice_managed",
    "libreoffice_image",
    "local_files",
    "media_tools",
    "media_time",
    "mp3_quality",
    "paths",
    "pdfium_access",
    "pdf_ocr_runtime",
    "pdf_ocr_vision",
    "pdf_ocr_windows",
    "office_preview_linguistics",
    "pdf_previews",
    "pdf_results",
    "pdf_tools",
    "pdf_page_selection",
    "pdf_to_docx",
    "pdf_word_layout",
    "pdf_word_regions",
    "pdf_word_ocr",
    "poster_tools",
    "print_layout",
    "settings",
    "text_pdf",
    "utils",
    "video_preview",
    "word_preview",
    "yt_dlp_update",
)
QT_SOURCES = (
    "ui_qt/__init__.py",
    "ui_qt/appearance.py",
    "ui_qt/brand.py",
    "ui_qt/components.py",
    "ui_qt/functional/__init__.py",
    "ui_qt/functional/downloads.py",
    "ui_qt/functional/home.py",
    "ui_qt/functional/internal.py",
    "ui_qt/functional/internal_pages.py",
    "ui_qt/functional/internal_services.py",
    "ui_qt/functional/library.py",
    "ui_qt/functional/library_services.py",
    "ui_qt/functional/profile.py",
    "ui_qt/functional/poster_editor.py",
    "ui_qt/functional/organizer.py",
    "ui_qt/functional/queue_view.py",
    "ui_qt/functional/session.py",
    "ui_qt/functional/startup.py",
    "ui_qt/functional/tools.py",
    "ui_qt/functional/tools_config.py",
    "ui_qt/functional/tools_page.py",
    "ui_qt/functional/tools_preview.py",
    "ui_qt/functional/tools_publication.py",
    "ui_qt/functional/tools_service.py",
    "ui_qt/functional/tools_widgets.py",
    "ui_qt/functional/widgets.py",
    "ui_qt/icons.py",
    "ui_qt/main.py",
    "ui_qt/main_window.py",
    "ui_qt/navigation.py",
    "ui_qt/sidebar.py",
    "ui_qt/style.py",
)
QT_MODULE_SOURCES = {
    relative.removesuffix("/__init__.py")
    .removesuffix(".py")
    .replace("/", "."): relative
    for relative in QT_SOURCES
}
COMPONENT_SOURCES = (
    "installed_maintenance",
    "windows_attachment",
    "component_catalog",
    "component_smoke",
    "component_updates",
)
COMMUNITY_DATA = {
    "installer/libreoffice-preview-dictionaries.json": "installer/libreoffice-preview-dictionaries.json",
    "docs/GOAL_05_DESIGN_TOKENS.json": "docs/GOAL_05_DESIGN_TOKENS.json",
    "ui_qt/fonts/NunitoSans[YTLC,opsz,wdth,wght].ttf": "ui_qt/fonts/NunitoSans[YTLC,opsz,wdth,wght].ttf",
    "ui_qt/fonts/OFL.txt": "ui_qt/fonts/OFL.txt",
    "installer/libreoffice-execution-26.8.3.1-complete.json": "installer/libreoffice-execution-26.8.3.1-complete.json",
    "installer/libreoffice-execution-26.8.3.1-managed.json": "installer/libreoffice-execution-26.8.3.1-managed.json",
    **{f"installer/{name}": f"installer/{name}" for name in IMAGE_FILES},
    "installer/community-components-v1.json": "installer/community-components-v1.json",
    "installer/component-assets/DENO-2.9.8-DEPENDENCIAS.txt": "installer/component-assets/DENO-2.9.8-DEPENDENCIAS.txt",
    "installer/component-assets/DENO-BASELINE-LICENSES.txt": "docs/compliance/deno/DENO_THIRD_PARTY_NOTICES.txt",
    "installer/component-assets/FFMPEG_BTBN_LICENSE.txt": "Licencas/FFMPEG_BTBN_LICENSE.txt",
    "installer/component-assets/FFMPEG_BTBN_NOTICE.txt": "Licencas/FFMPEG_BTBN_NOTICE.txt",
}
EXCLUDED_MODULES = (
    "tests",
    "tkinter",
    "_tkinter",
    "customtkinter",
    "PIL.ImageTk",
    "PIL._imagingtk",
    "docx",
    "lxml",
    "pytesseract",
    "sqlite3",
    "_sqlite3",
)


def stage_sources(root: Path, target: Path, profile: EditionBuildProfile) -> None:
    """Fresh staging only. Never copy a working tree recursively or private tooling."""
    windows_version = tuple(int(part) for part in profile.app_version.split(".")) + (0,)
    if len(windows_version) != 4 or any(
        part < 0 or part > 65535 for part in windows_version
    ):
        raise ValueError("Invalid Windows product version")
    target.mkdir(parents=True, exist_ok=False)
    sources = [f"{name}.py" for name in SHARED_SOURCES] + [profile.entrypoint]
    sources.extend(QT_SOURCES)
    sources.extend(f"{name}.py" for name in COMPONENT_SOURCES)
    sources.extend(
        (
            "branding/edudownloader-logo-original.png",
            "branding/edudownloader-symbol.ico",
        )
    )
    for relative in sources:
        source = root / relative
        if not source.is_file() or any(
            p.is_symlink() or p.is_junction() for p in (source, *source.parents)
        ):
            raise ValueError(f"Missing/unsafe build source: {relative}")
        dest = target / relative
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, dest)
    for destination, relative in COMMUNITY_DATA.items():
        source = root / relative
        if not source.is_file() or any(
            p.is_symlink() or p.is_junction() for p in (source, *source.parents)
        ):
            raise ValueError(f"Missing/unsafe Community data: {relative}")
        output = target / destination
        output.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, output)
    spec = root / "EduDownloader.spec"
    if spec.is_symlink() or spec.is_junction() or not spec.is_file():
        raise ValueError("Missing/unsafe PyInstaller specification")
    shutil.copyfile(spec, target / spec.name)
    # Build metadata only; no edition switch or sidecar is distributed to clients.
    (target / "version_info.txt").write_text(
        str(version_resource(edition=profile.edition)) + "\n",
        encoding="utf-8",
    )
