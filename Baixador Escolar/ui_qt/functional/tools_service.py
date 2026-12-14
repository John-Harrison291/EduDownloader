"""Adaptador da candidata Qt. Operações deste módulo executam fora da thread gráfica."""

from collections import deque
from dataclasses import dataclass, replace
from concurrent.futures import CancelledError
from functools import cached_property, lru_cache
from pathlib import Path
from paths import ComponentRoots
from PIL import Image, ImageDraw

from documents_tools import (
    DocumentConversionRequest,
    DocumentConversionStatus,
    DocumentInputFormat,
    DocumentsConversionService,
)
from file_preview import FilePreviewService
from file_publication import file_identity
from image_preparation import ImagePreparationReader, PRINT_WARNING_PPI
from local_files import (
    LocalFileEntry,
    LocalFilesError,
    classify_local_file,
    open_local_file,
    reveal_local_file,
    validate_local_output_path,
    validate_local_regular_file,
)
from media_time import parse_media_segment
from media_tools import MediaToolsService, MediaOperationCancelled, MediaToolsError
from mp3_quality import MP3_QUALITY_OPTIONS
from pdf_previews import (
    PageRenderer,
    PreviewBundle,
    PreviewSpec,
    PreviewWorker,
    Raster,
    checkpoint,
    fingerprint,
)
from pdf_results import result_identity
from pdf_tools import (
    PdfOperationCancelled,
    PdfToolsError,
    PdfToolsService,
    parse_page_selection,
)
from poster_tools import (
    PosterOperationCancelled,
    PosterRequest,
    PosterService,
    PosterToolsError,
    plan_poster,
)
from print_layout import (
    ImagePageLayout,
    MarginPreset,
    Orientation,
    OverlapPreset,
    PaperSize,
    PdfImageQuality,
    PosterGrid,
    PosterLayout,
    PpiQuality,
    PrintLayoutError,
    pdf_export_requires_warning,
)

from .internal_services import OFFICE_IMAGE_MESSAGES, office_check, office_root
from .tools_publication import Cancelled, Publication, ToolError, directory_identity


PUBLIC_ERRORS = (
    PdfToolsError,
    PosterToolsError,
    MediaToolsError,
    LocalFilesError,
    PrintLayoutError,
)


def guarded_path(path):
    if (
        not path.is_absolute()
        or path.anchor.startswith(("//", "\\\\"))
        or ".." in path.parts
    ):
        raise ToolError("Escolha um caminho local absoluto.")
    if any(p.is_symlink() or p.is_junction() for p in (path, *path.parents)):
        raise ToolError("Selecione um caminho local sem links ou junções.")
    return path


def file_entry(path):
    path = validate_local_regular_file(guarded_path(path))
    stat = path.stat()
    return LocalFileEntry(path, classify_local_file(path), stat.st_size, stat.st_mtime)


def page_layout(route, options):
    prefix = "images" if route == "images_pdf" else "poster"
    paper = PaperSize.A4 if options[prefix + "_paper"] == "A4" else PaperSize.LETTER
    direction = {
        "Automática": Orientation.AUTO,
        "Retrato": Orientation.PORTRAIT,
        "Paisagem": Orientation.LANDSCAPE,
    }[options[prefix + "_orientation"]]
    if route == "images_pdf":
        margins = {
            "Normal": MarginPreset.NORMAL,
            "Pequena": MarginPreset.SMALL,
            "Sem margem": MarginPreset.NONE,
        }
        return ImagePageLayout(
            paper,
            direction,
            margins[options["images_margin"]],
            int(options["images_per_page"][0]),
        )
    rows = int(options["poster_grid"][0])
    return PosterLayout(
        paper,
        direction,
        grid=PosterGrid((rows, rows)),
        overlap=OverlapPreset.SMALL
        if options["poster_overlap"] == "Pequena"
        else OverlapPreset.NONE,
        show_crop_marks=options["poster_crop_marks"],
    )


@dataclass(frozen=True)
class Plan:
    outputs: tuple
    existing: tuple
    large: bool
    sources: tuple
    directory: tuple


@dataclass(frozen=True)
class Result:
    outputs: tuple
    identities: tuple
    message: str

    @property
    def size_bytes(self):
        return sum(stamp[0] for stamp in self.identities)


@dataclass(frozen=True)
class PosterPreview(PreviewBundle):
    overview: Raster | None = None


class ToolRenderer(PageRenderer):
    def __init__(self, profile):
        super().__init__()
        self.profile = profile
        self.document_text = deque(maxlen=1)
        self.files = FilePreviewService(
            media_dir=ComponentRoots.for_profile(profile),
            document_component=lambda: office_root(profile),
            component_base_dir=ComponentRoots.for_profile(profile),
        )

    def close(self):
        self.files.close()
        super().close()

    def bundle(self, spec, index, bounds, cancel=None):
        for source in spec.paths:
            guarded_path(source)
        if spec.kind not in ("audio", "documents_pdf"):
            bundle = super().bundle(spec, index, bounds, cancel)
            if spec.kind == "poster" and bundle.main:
                thumb, dimensions = self.image_thumbnail(spec.paths[0], bounds, cancel)
                plan = plan_poster(dimensions, spec.layout)
                overview = self._poster_overview(thumb, plan, index, bounds)
                return PosterPreview(
                    index, bundle.total, bundle.main, bundle.thumbs, overview=overview
                )
            return bundle
        path = spec.paths[0]
        if spec.kind == "documents_pdf" and path.suffix.casefold() == ".txt":
            file_entry(path)
            return PreviewBundle(
                0, 0, None, error="A prévia visual está indisponível para TXT."
            )
        result = self.files.create_cancellable_preview(
            file_entry(path),
            path.parent,
            cancel,
            on_text=lambda value: self.document_text.append((cancel, value.text)),
        )
        checkpoint(cancel)
        if result.rgba:
            with (
                Image.frombytes(
                    "RGBA", (result.width, result.height), result.rgba
                ) as rgba,
                rgba.convert("RGB") as rgb,
            ):
                pixels = rgb.tobytes()
            details = []
            if result.source_dimensions:
                details.append(
                    " × ".join(str(value) for value in result.source_dimensions) + " px"
                )
            if result.duration_seconds is not None:
                seconds = round(result.duration_seconds)
                details.append(
                    f"{seconds // 3600:02}:{seconds // 60 % 60:02}:{seconds % 60:02}"
                )
            raster = Raster(
                result.width, result.height, pixels, caption=" · ".join(details)
            )
            return PreviewBundle(0, 1, raster)
        return PreviewBundle(
            0, 0, None, error=result.text or result.message or "Prévia indisponível."
        )

    @staticmethod
    def _poster_overview(thumb, plan, selected, bounds):
        panel, placement = plan.panel_size, plan.image_placement
        scale = min(bounds[0] / panel.width, bounds[1] / panel.height)

        def pixels(number):
            return round(number * scale)

        size = max(1, pixels(panel.width)), max(1, pixels(panel.height))
        with Image.new("RGB", size, "white") as image, thumb.image() as original:
            fit = max(1, pixels(placement.width)), max(1, pixels(placement.height))
            with original.resize(fit, Image.Resampling.LANCZOS) as artwork:
                image.paste(artwork, (pixels(placement.x), pixels(placement.y)))
            draw = ImageDraw.Draw(image)
            for tile in plan.tiles:
                rect = tile.panel_viewport
                left, top = pixels(rect.x), pixels(rect.y)
                right = min(image.width - 1, pixels(rect.x + rect.width))
                bottom = min(image.height - 1, pixels(rect.y + rect.height))
                active = tile.page_index == selected
                color = "#246FA8" if active else "#536B82"
                draw.rectangle(
                    (left, top, right, bottom), outline=color, width=3 if active else 1
                )
                draw.rounded_rectangle(
                    (left + 3, top + 3, left + 26, top + 23), 4, fill=color
                )
                draw.text(
                    (left + 15, top + 13),
                    str(tile.page_index + 1),
                    fill="white",
                    anchor="mm",
                )
            width_cm, height_cm = panel.width * 2.54 / 72, panel.height * 2.54 / 72
            caption = f"{width_cm:.1f} × {height_cm:.1f} cm · {round(plan.effective_ppi.conservative)} DPI".replace(
                ".", ","
            )
            caption += (
                "\n"
                + {
                    PpiQuality.OK: "Qualidade adequada para este tamanho.",
                    PpiQuality.LOW: "A imagem pode perder definição neste tamanho.",
                    PpiQuality.VERY_LOW: "A imagem pode ficar bastante pixelada neste tamanho.",
                }[plan.effective_ppi.quality]
            )
            return Raster(*image.size, image.tobytes(), caption=caption)


class ToolPreparationReader(ImagePreparationReader):
    """Calcula os dados de impressão ou da lista de PDFs no worker de análise."""

    def __init__(self):
        super().__init__()
        self.page_count = lru_cache(maxsize=128)(
            lambda path, stamp: PdfToolsService().page_count(path)
        )

    def bundle(self, spec, index, bounds, cancel):
        if spec.kind != "merge":
            return super().bundle(spec, index, bounds, cancel)
        details = []
        for path in spec.paths:
            checkpoint(cancel)
            try:
                stamp = fingerprint(guarded_path(path))
                count = self.page_count(path, stamp)
                if stamp != fingerprint(path):
                    raise ToolError("O PDF mudou durante a leitura.")
                details.append((path, count, stamp[1]))
            except (OSError, ValueError, ToolError, PdfToolsError, LocalFilesError):
                details.append((path, 0, 0))
        return tuple(details)

    def close(self):
        self.page_count.cache_clear()
        super().close()


class ToolServices:
    def __init__(self, profile):
        self.profile = Path(profile)
        self.pdf = PdfToolsService()
        roots = ComponentRoots.for_profile(profile)
        self.roots = roots
        self.documents = DocumentsConversionService(component_base_dir=roots)
        self.poster = PosterService()
        self.media = MediaToolsService(roots)
        self.previews = PreviewWorker(ToolRenderer(profile))
        self.analysis = PreviewWorker(ToolPreparationReader())

    @cached_property
    def word(self):
        from pdf_to_docx import PdfToDocxService

        return PdfToDocxService(component_base_dir=self.roots)

    def take_document_text(self):
        try:
            token, text = self.previews.renderer.document_text.popleft()
        except IndexError:
            return None
        # invalidate() sinaliza o mesmo token antes de agendar outra origem.
        return None if token.is_set() else text

    def preview(self, route, generation, paths, rotations, options, index, bounds):
        kind = {
            "images_pdf": "images",
            "poster": "poster",
            "merge": "merge",
            "audio": "audio",
            "documents_pdf": "documents_pdf",
        }.get(route, "pdf")
        layout = page_layout(route, options) if kind in ("images", "poster") else None
        spec = PreviewSpec(
            kind, paths, layout, options.get("poster_crop_marks", False), rotations
        )
        self.previews.submit(route, generation, spec, index, bounds)
        if kind in ("images", "merge"):
            self.analysis.submit(route, generation, spec, 0, (400, 340))

    def invalidate(self, route):
        self.previews.invalidate(route)
        self.analysis.invalidate(route)

    def close(self):
        self.previews.close()
        self.analysis.close()

    def wait(self):
        self.close()
        for worker in (self.previews, self.analysis):
            if worker.thread:
                worker.thread.join()

    @property
    def stopped(self):
        return all(
            w.thread is None or not w.thread.is_alive()
            for w in (self.previews, self.analysis)
        )

    def plan(self, job):
        try:
            sources = tuple(
                result_identity(file_entry(path).path) for path in job.paths
            )
            output = guarded_path(job.output)
            parent = output if job.route == "pdf_images" else output.parent
            parent_id = directory_identity(parent)
            if job.route == "extract":
                parse_page_selection(job.selection, self.pdf.page_count(job.paths[0]))
            if job.route == "pdf_images":
                paths = self.pdf.pdf_to_image_output_paths(
                    job.paths[0],
                    job.selection or None,
                    job.options["pdf_images_format"],
                    output,
                )
                large = pdf_export_requires_warning(len(paths))
            else:
                paths = (output,)
                large = False
            existing = []
            for path in paths:
                validate_local_output_path(guarded_path(path), inputs=job.paths)
                if path.exists():
                    if any(path.samefile(source) for source in job.paths):
                        raise ToolError(
                            "O arquivo de saída corresponde a um dos originais."
                        )
                    existing.append((path, result_identity(path)))
            if directory_identity(parent) != parent_id:
                raise ToolError("A pasta de destino mudou durante a preparação.")
            return Plan(paths, tuple(existing), large, sources, parent_id)
        except PUBLIC_ERRORS as error:
            raise ToolError(str(error)) from error

    def run(self, job, plan, cancel, progress):
        try:
            if cancel.is_set():
                raise Cancelled("Operação cancelada.")
            if self.plan(job) != plan:
                raise ToolError(
                    "Os arquivos mudaram desde a preparação. Confira os dados e tente novamente."
                )
            with Publication(plan.outputs[0].parent, plan.directory) as stage:
                directory_output = job.route == "pdf_images"
                output = (
                    stage.results
                    if directory_output
                    else stage.results / job.output.name
                )
                raw = self._convert(replace(job, output=output), cancel, progress)
                produced = (
                    tuple(raw.output_paths) if directory_output else (raw.output_path,)
                )
                if (
                    tuple(result_identity(file_entry(path).path) for path in job.paths)
                    != plan.sources
                ):
                    raise ToolError(
                        "A origem mudou durante a conversão. Confira o arquivo e tente novamente."
                    )
                identities = stage.publish(produced, plan, cancel)
        except (
            CancelledError,
            PdfOperationCancelled,
            PosterOperationCancelled,
            MediaOperationCancelled,
        ) as error:
            raise Cancelled("Operação cancelada.") from error
        except PUBLIC_ERRORS as error:
            raise ToolError(str(error)) from error
        outputs = plan.outputs
        message = (
            f"Concluído · {outputs[0].name}"
            if len(outputs) == 1
            else f"Concluído · {len(outputs)} imagens"
        )
        if job.route == "pdf_word":
            message += word_guidance(raw)
        elif hasattr(raw, "page_count"):
            unit = "página" if raw.page_count == 1 else "páginas"
            message += f" · {raw.page_count} {unit}"
        if job.route == "pdf_images":
            from utils import format_size

            size = format_size(sum(stamp[0] for stamp in identities)).replace(".", ",")
            message += f" · {size}\nPasta: {outputs[0].parent}"
        return Result(outputs, identities, message)

    def _convert(self, job, cancel, progress):
        route, opts, source, output = job.route, job.options, job.paths[0], job.output
        shared = {"overwrite": False, "cancel_event": cancel}
        if route == "documents_pdf":
            fmt = DocumentInputFormat(source.suffix[1:].upper())
            root = None
            if fmt is not DocumentInputFormat.TXT:
                check = office_check(self.profile, cancel, identify_only=True)
                if check.diagnostic_code in OFFICE_IMAGE_MESSAGES:
                    raise ToolError(OFFICE_IMAGE_MESSAGES[check.diagnostic_code])
                root = check.component.root if check.component else None
            result = self.documents.convert(
                DocumentConversionRequest(
                    source, output, root, input_format=fmt, **shared
                )
            )
            if result.status == DocumentConversionStatus.CANCELLED:
                raise Cancelled(result.public_message)
            if result.status != DocumentConversionStatus.COMPLETED:
                raise ToolError(result.public_message)
            return result
        if route == "audio":
            quality = next(
                q for q in MP3_QUALITY_OPTIONS if q.display_label == opts["quality"]
            )
            if opts["segment"]:
                try:
                    start, end = parse_media_segment(opts["start"], opts["end"])
                except ValueError as error:
                    raise ToolError(str(error)) from error
                return self.media.video_segment_to_mp3(
                    source,
                    output,
                    start_seconds=start,
                    end_seconds=end,
                    quality=quality,
                    on_progress=progress,
                    **shared,
                )
            return self.media.video_to_mp3(
                source, output, quality=quality, on_progress=progress, **shared
            )
        shared["progress"] = progress
        if route == "pdf_word":
            return self.word.convert(source, output, **shared)
        if route == "merge":
            return self.pdf.merge_pdfs(job.paths, output, **shared)
        if route == "extract":
            return self.pdf.extract_pages(source, job.selection, output, **shared)
        if route == "pdf_images":
            quality = (
                PdfImageQuality.HIGH
                if opts["pdf_images_quality"] == "Alta"
                else PdfImageQuality.STANDARD
            )
            return self.pdf.pdf_to_images(
                source,
                job.selection or None,
                opts["pdf_images_format"],
                output,
                quality=quality,
                **shared,
            )
        layout = page_layout(route, opts)
        if route == "images_pdf":
            return self.pdf.images_to_pdf(
                job.paths, output, layout=layout, rotations=job.rotations, **shared
            )
        return self.poster.create(
            PosterRequest(
                source,
                output,
                layout.paper,
                layout.orientation,
                layout.grid,
                layout.overlap,
                layout.show_crop_marks,
                **shared,
            )
        )


def open_result(result, folder):
    if not result.outputs or len(result.outputs) != len(result.identities):
        raise ToolError("Não foi possível confirmar os arquivos do resultado.")
    if not folder and len(result.outputs) != 1:
        raise ToolError("Abra a pasta para consultar o conjunto de resultados.")
    for target, stamp in zip(result.outputs, result.identities, strict=True):
        if file_identity(guarded_path(target)) != stamp:
            raise ToolError("O resultado mudou. Confira o arquivo em Meus arquivos.")
    path = result.outputs[0]
    entry = file_entry(path)
    (reveal_local_file if folder else open_local_file)(entry, path.parent)


def word_guidance(result):
    lines = []
    uncertain = tuple(p for p in result.review_pages if p in result.ocr_pages)
    visual = tuple(
        p
        for p in result.review_pages
        if p not in result.ocr_pages and p not in result.ocr_unavailable_pages
    )
    for pages, description in (
        (result.non_editable_pages, "Preservadas como imagem, sem texto editável"),
        (result.ocr_pages, "Texto reconhecido por OCR"),
        (uncertain, "Reconhecimento parcial ou incerto"),
        (visual, "Confira a posição das figuras e do texto"),
        (
            result.ocr_unavailable_pages,
            "OCR local indisponível, texto em imagens não recuperado",
        ),
    ):
        if pages:
            numbers = ", ".join(map(str, pages[:12])) + ("…" if len(pages) > 12 else "")
            lines.append(f"{description} · pág. {numbers}.")
    if result.ocr_pages or result.review_pages:
        lines.append("Revise no Word os acentos, números e operações.")
    return "".join("\n" + line for line in lines)


def quality_report(report, selected):
    lines = []
    if report.qualities:
        low = sum(q.dpi < PRINT_WARNING_PPI for q in report.qualities)
        if low:
            text = "1 imagem pode" if low == 1 else f"{low} imagens podem"
            lines.append(f"{text} perder nitidez ao imprimir.")
        else:
            lines.append("Resolução adequada para o tamanho de impressão.")
        if 0 <= selected < len(report.qualities):
            item = report.qualities[selected]
            lines.append(
                f"{item.path.name} · {round(item.dpi)} DPI estimados na folha."
            )
    if report.estimated_bytes:
        low, high = (max(1, n // 1024) for n in report.estimated_bytes)
        lines.append(f"Tamanho estimado · {low}–{high} KB")
    if report.message:
        lines.append(report.message)
    return "\n".join(lines)
