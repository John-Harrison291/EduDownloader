"""Adaptador da candidata Qt. Operações deste módulo executam fora da thread gráfica."""

from collections import deque
from dataclasses import dataclass, replace
from concurrent.futures import CancelledError
from functools import cached_property, lru_cache
from pathlib import Path
from paths import ComponentRoots
from PIL import Image
from .tools_config import TOOLS

from documents_tools import (
    DocumentConversionRequest,
    DocumentConversionStatus,
    DocumentInputFormat,
    DocumentsConversionService,
)
from file_preview import FilePreviewService
from file_publication import file_identity, content_stamp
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
    PreviewCancelled,
    PreviewImageTooLarge,
    Raster,
    checkpoint,
    fingerprint,
    preview_dpi,
)
from pdf_results import result_identity
from pdf_tools import (
    PdfOperationCancelled,
    PdfToolsError,
    PdfToolsService,
    Sheet,
    MAX_EDIT_FILES,
    MAX_EDIT_PAGES,
    MAX_EDIT_BYTES,
    parse_page_selection,
)
from poster_tools import (
    PosterOperationCancelled,
    PosterRequest,
    PosterService,
    PosterToolsError,
    plan_poster,
    poster_pdf_size,
    _render_poster_page,
)
from print_layout import (
    ImagePageLayout,
    MarginPreset,
    Orientation,
    OverlapPreset,
    PaperSize,
    PdfImageQuality,
    PosterGrid,
    CustomGrid,
    Measure,
    Size,
    millimetres_to_points,
    PosterLayout,
    PpiQuality,
    validate_conversion_image_dimensions,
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
    paper = {
        "A4": PaperSize.A4,
        "A3": PaperSize.A3,
        "A5": PaperSize.A5,
        "Carta": PaperSize.LETTER,
        "Ofício (216 × 330 mm)": PaperSize.OFICIO,
    }[options[prefix + "_paper"]]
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
    choice = options["poster_grid"]
    target = None
    grid = PosterGrid.TWO_BY_TWO
    if choice == "Personalizada":
        grid = CustomGrid(options["columns"], options["rows"])
    elif choice == "Em centímetros":
        target = Size(
            millimetres_to_points(options["width"] * 10),
            millimetres_to_points(options["height"] * 10),
        )
    else:
        n = int(choice[0])
        grid = PosterGrid((n, n))
    overlap = {"Pequena": OverlapPreset.SMALL, "Nenhuma": OverlapPreset.NONE}.get(
        options["poster_overlap"], Measure(options.get("mm", 5))
    )
    return PosterLayout(
        paper,
        direction,
        margin=Measure(options.get("margin", 15)),
        grid=grid,
        overlap=overlap,
        show_crop_marks=options["poster_crop_marks"],
        numbered=options.get("numbered", False),
        target=target,
        fit=options.get("fit", "contain"),
        zoom=options.get("zoom", 1),
        offset_x=options.get("offset_x", 0),
        offset_y=options.get("offset_y", 0),
    )


@dataclass(frozen=True)
class Plan:
    outputs: tuple
    existing: tuple
    large: bool
    sources: tuple
    directory: tuple
    sheets: int = 0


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
    plan: object = None
    ratio: float = 1
    source_count: int = 1
    stamp: tuple = ()


@dataclass(frozen=True)
class OrganizationPreview(PreviewBundle):
    sources: tuple = ()
    sheets: tuple = ()


def verify_source(source):
    with guarded_path(source.path).open("rb") as file:
        if content_stamp(file) != source.stamp:
            raise ToolError(
                "Um PDF mudou. Limpe a lista e adicione o arquivo novamente."
            )


def compression_message(result):
    before, after = result.original_bytes, result.final_bytes
    difference = before - after
    details = f"Original {before:,} B · Final {after:,} B · Economia {difference:,} B ({difference * 100 / before:.1f}%)"
    return details.replace(",", " ").replace(".", ",")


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
        if spec.kind == "organize":
            try:
                return self._organize(spec, cancel)
            except (*PUBLIC_ERRORS, ToolError, OSError) as error:
                message = (
                    str(error)
                    if not isinstance(error, OSError)
                    else "Não foi possível acessar o PDF."
                )
                return PreviewBundle(0, 0, None, error=message)
        if spec.kind == "poster":
            try:
                return self._poster_bundle(spec, index, bounds, cancel)
            except (*PUBLIC_ERRORS, ToolError) as error:
                return PreviewBundle(index, 0, None, error=str(error))
        if spec.kind not in ("audio", "documents_pdf"):
            return super().bundle(spec, index, bounds, cancel)
        path = spec.paths[0]
        if spec.kind == "documents_pdf" and path.suffix.casefold() == ".txt":
            file_entry(path)
            return PreviewBundle(
                0, 0, None, error="A prévia visual está indisponível para TXT."
            )
        if spec.kind == "documents_pdf" and path.suffix.lower() not in (
            ".docx",
            ".odt",
        ):
            return PreviewBundle(
                0,
                0,
                None,
                error="Prévia indisponível para este formato. Confira o resultado após converter.",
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

    def _organize(self, spec, cancel):
        options = spec.layout
        if options["batch"]:
            cells = []
            error = ""
            for i, (source, index) in enumerate(options["batch"]):
                checkpoint(cancel)
                try:
                    verify_source(source)
                    image = self.render(
                        PreviewSpec("pdf", (source.path,)), index, (188, 188), cancel
                    )
                    verify_source(source)
                except PreviewCancelled:
                    raise
                except Exception:
                    image = None
                    error = (
                        "Algumas miniaturas estão indisponíveis. Confira as origens."
                    )
                cells.append((i, image))
            return PreviewBundle(0, len(cells), None, tuple(cells), error=error)
        known = options["sources"]
        added = []
        used = sum(s.stamp[2] for s in known)
        count = sum(s.count for s in known)
        if len(spec.paths) > MAX_EDIT_FILES:
            raise ToolError("Adicione até 64 PDFs.")
        for path in spec.paths[len(known) :]:
            checkpoint(cancel)
            source = PdfToolsService().inspect_material(path, cancel)
            used += source.stamp[2]
            count += source.count
            if used > MAX_EDIT_BYTES or count > MAX_EDIT_PAGES:
                raise ToolError("Use até 5.000 páginas e 128 MB de PDFs no total.")
            added.append(source)
        sheets = tuple(Sheet(i, s, i) for s in added for i in range(s.count))
        if len(sheets) + len(options["sheets"]) > MAX_EDIT_PAGES:
            raise ToolError("Use até 5.000 páginas, incluindo cópias.")
        return OrganizationPreview(0, count, None, sources=tuple(added), sheets=sheets)

    def _poster_bundle(self, spec, index, bounds, cancel):
        path = spec.paths[0]
        options = spec.layout
        layout = page_layout("poster", options)
        pdf = path.suffix.lower() == ".pdf"
        stamp = fingerprint(path)
        if pdf:
            number = options["pdf_index"]
            try:
                dimensions, count = self._metadata(
                    ("poster_pdf", stamp, number), lambda: poster_pdf_size(path, number)
                )
            except (PosterToolsError, PrintLayoutError) as error:
                count = self._metadata(
                    ("pdf", stamp), lambda: PdfToolsService().page_count(path)
                )
                if count > 10000:
                    raise ToolError("Este PDF excede 10.000 páginas.") from error
                return PosterPreview(
                    index, 0, None, error=str(error), source_count=count
                )
            thumb = self.render(
                PreviewSpec("pdf", (path,)), number, (1280, 1280), cancel
            )
        else:
            try:
                thumb, dimensions = self.image_thumbnail(path, (1280, 1280), cancel)
            except PreviewImageTooLarge as error:
                thumb, dimensions = None, error.size
            validate_conversion_image_dimensions(dimensions.width, dimensions.height)
            count = 1
        checkpoint(cancel)
        if fingerprint(path) != stamp:
            raise ToolError("A origem mudou. Selecione o arquivo novamente.")
        plan = plan_poster(dimensions, layout)
        index = min(index, plan.page_count - 1)
        tile = plan.tiles[index]
        main = None
        if thumb is not None:
            with (
                thumb.image() as source,
                _render_poster_page(
                    source,
                    plan,
                    tile,
                    show_crop_marks=layout.show_crop_marks,
                    render_dpi=preview_dpi(plan.page_size, bounds),
                    numbered=layout.numbered,
                ) as sheet,
            ):
                main = Raster(*sheet.size, sheet.tobytes(), plan.page_count)

        def cm(box):
            return f"{box.width * 2.54 / 72:.1f} × {box.height * 2.54 / 72:.1f} cm".replace(
                ".", ","
            )

        art = plan.image_placement
        frame = plan.frame
        visible = Size(
            min(frame.x + frame.width, art.x + art.width) - max(frame.x, art.x),
            min(frame.y + frame.height, art.y + art.height) - max(frame.y, art.y),
        )
        caption = (
            f"{plan.page_count} {'folha' if plan.page_count == 1 else 'folhas'} · {plan.tiles[-1].column + 1} × {plan.tiles[-1].row + 1} · Mosaico {cm(plan.panel_size)}\n"
            f"Folha {cm(plan.page_size)} · Área útil {cm(plan.content_rect)}\n"
            f"Arte visível {cm(visible)} · Sobreposição {layout.overlap.points * 25.4 / 72:g} mm"
        )
        if not pdf:
            caption += (
                f"\n{round(plan.effective_ppi.conservative)} DPI efetivos · "
                + {
                    PpiQuality.OK: "Resolução adequada.",
                    PpiQuality.LOW: "Pode perder definição.",
                    PpiQuality.VERY_LOW: "A imagem pode ficar pixelada.",
                }[plan.effective_ppi.quality]
            )
        else:
            caption += f"\nOrigem PDF · página {options['pdf_index'] + 1} de {count}"
        if layout.margin.points == 0:
            caption += "\nA impressão sem bordas depende da impressora."
        return PosterPreview(
            index,
            plan.page_count,
            main,
            error=""
            if thumb
            else caption
            + "\nImagem grande demais para a prévia. A exportação está disponível.",
            overview=replace(thumb, caption=caption) if thumb else None,
            plan=plan,
            ratio=dimensions.width / dimensions.height,
            source_count=count,
            stamp=stamp,
        )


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
        self.documents = DocumentsConversionService(
            component_base_dir=roots, memory_limit=1024**3
        )
        self.poster = PosterService()
        self.media = MediaToolsService(roots)
        self.previews = PreviewWorker(ToolRenderer(profile), owners=len(TOOLS))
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
            "organize": "organize",
            "audio": "audio",
            "documents_pdf": "documents_pdf",
        }.get(route, "pdf")
        layout = (
            options
            if kind in ("poster", "organize")
            else page_layout(route, options)
            if kind == "images"
            else None
        )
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
            if job.route == "organize":
                for source in job.options["sources"]:
                    verify_source(source)
            sheets = 0
            if job.route == "poster":
                layout = page_layout(job.route, job.options)
                path = job.paths[0]
                stamp = fingerprint(path)
                if (
                    job.options.get("preview_stamp")
                    and job.options["preview_stamp"] != stamp
                ):
                    raise ToolError("A origem mudou. Selecione o arquivo novamente.")
                if path.suffix.lower() == ".pdf":
                    size, _ = poster_pdf_size(path, job.options["pdf_index"])
                else:
                    size = ImagePreparationReader().size(path, stamp)
                sheets = plan_poster(size, layout).page_count
                large = sheets > 36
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
            return Plan(paths, tuple(existing), large, sources, parent_id, sheets)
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
                if job.route == "compress" and raw.output_path is None:
                    return Result(
                        (),
                        (),
                        "O PDF já está otimizado ou a redução foi pequena. Nenhum arquivo foi criado.\n"
                        + compression_message(raw),
                    )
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
        if job.route == "compress":
            message += "\n" + compression_message(raw)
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
        if route == "organize":
            return self.pdf.organize(opts["sheets"], output, **shared)
        if route == "compress":
            return self.pdf.compress(source, output, **shared)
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
                layout=layout,
                pdf_index=opts["pdf_index"],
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
