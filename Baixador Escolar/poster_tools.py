"""Motor local e independente de interface para pôsteres PDF paginados."""

from __future__ import annotations

import math
import zlib
from contextlib import ExitStack
from pypdf.generic import (
    NameObject as N,
    NumberObject,
    DictionaryObject,
    StreamObject,
    ArrayObject,
    FloatObject,
    RectangleObject,
)
from file_publication import file_identity, publish_new_file
from pdf_tools import _read_pdf, PdfToolsError
import os
import tempfile
import warnings
from collections.abc import Callable
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from threading import Event
from typing import Final

from PIL import Image, ImageDraw, ImageOps, UnidentifiedImageError
from pypdf import PdfReader, PdfWriter

from local_files import (
    LocalFilesError,
    validate_local_output_path,
    validate_local_regular_file,
)
from print_layout import (
    EffectivePpi,
    MarginPreset,
    Orientation,
    OverlapPreset,
    PaperSize,
    PdfImageQuality,
    PosterGrid,
    PosterLayout,
    PrintLayoutError,
    Rect,
    Size,
    choose_poster_orientation,
    classify_ppi,
    MAX_PANEL_MM,
    CustomGrid,
    millimetres_to_points,
    page_content_rect,
    page_dimensions,
    poster_page_position,
    poster_panel_size,
    raster_dimensions,
    validate_conversion_image_dimensions,
    validate_pdf_page_dimensions,
)


SUPPORTED_POSTER_IMAGE_SUFFIXES: Final = frozenset({".jpg", ".jpeg", ".png"})
POSTER_RENDER_DPI: Final = PdfImageQuality.STANDARD.dpi
POSTER_MARGIN: Final = MarginPreset.NORMAL
_POINTS_PER_INCH: Final = 72.0
_PDF_DIMENSION_TOLERANCE_POINTS: Final = 1.0
_CROP_MARK_LENGTH_POINTS: Final = 9.0
_CROP_MARK_GAP_POINTS: Final = 3.0


class PosterToolsError(Exception):
    """Erro seguro do motor de pôster que pode ser apresentado pela interface."""


class InvalidPosterImageError(PosterToolsError):
    """A imagem de entrada não pôde ser usada com segurança."""


class PosterOperationCancelled(PosterToolsError):
    """A criação do pôster foi cancelada cooperativamente."""


@dataclass(frozen=True, slots=True)
class PosterProgress:
    """Progresso imutável em páginas concluídas."""

    completed_pages: int
    total_pages: int


@dataclass(frozen=True, slots=True)
class NormalizedCrop:
    """Recorte normalizado da imagem original, no intervalo de zero a um."""

    left: float
    top: float
    right: float
    bottom: float

    def __post_init__(self) -> None:
        values = (self.left, self.top, self.right, self.bottom)
        if not all(math.isfinite(value) for value in values):
            raise PosterToolsError("O recorte calculado para o pôster é inválido.")
        if not (0 <= self.left < self.right <= 1):
            raise PosterToolsError("O recorte horizontal do pôster é inválido.")
        if not (0 <= self.top < self.bottom <= 1):
            raise PosterToolsError("O recorte vertical do pôster é inválido.")

    @property
    def width(self) -> float:
        return self.right - self.left

    @property
    def height(self) -> float:
        return self.bottom - self.top


@dataclass(frozen=True, slots=True)
class PosterTilePlan:
    """Plano puro de uma folha, em ordem de leitura."""

    page_index: int
    row: int
    column: int
    panel_viewport: Rect
    source_crop: NormalizedCrop | None
    destination: Rect | None


@dataclass(frozen=True, slots=True)
class PosterPlan:
    """Geometria completa e determinística de um pôster."""

    orientation: Orientation
    page_size: Size
    content_rect: Rect
    panel_size: Size
    image_placement: Placement
    effective_ppi: EffectivePpi
    tiles: tuple[PosterTilePlan, ...]
    frame: Rect

    @property
    def page_count(self) -> int:
        return len(self.tiles)


@dataclass(frozen=True, slots=True)
class PosterRequest:
    """Pedido imutável para gerar um único PDF de pôster."""

    input_path: Path
    output_path: Path
    paper: PaperSize = PaperSize.A4
    orientation: Orientation = Orientation.AUTO
    grid: PosterGrid = PosterGrid.TWO_BY_TWO
    overlap: OverlapPreset = OverlapPreset.SMALL
    show_crop_marks: bool = False
    overwrite: bool = False
    cancel_event: Event | None = None
    progress: Callable[[PosterProgress], None] | None = None
    layout: PosterLayout | None = None
    pdf_index: int = 0

    def configuration(self):
        if self.layout is not None:
            return self.layout
        return PosterLayout(
            self.paper,
            self.orientation,
            POSTER_MARGIN,
            self.grid,
            self.overlap,
            self.show_crop_marks,
        )

    def __post_init__(self) -> None:
        if not isinstance(self.input_path, Path) or not isinstance(
            self.output_path, Path
        ):
            raise PosterToolsError("Os caminhos do pôster são inválidos.")
        try:
            if (
                not isinstance(self.configuration(), PosterLayout)
                or type(self.pdf_index) is not int
                or self.pdf_index < 0
            ):
                raise PrintLayoutError("Opções inválidas.")
        except PrintLayoutError as error:
            raise PosterToolsError("A configuração do pôster é inválida.") from error
        if not isinstance(self.overwrite, bool):
            raise PosterToolsError("A política de substituição é inválida.")
        _validate_operation_hooks(self.cancel_event, self.progress)


@dataclass(frozen=True, slots=True)
class PosterResult:
    """Resultado validado de uma criação de pôster."""

    output_path: Path
    page_count: int
    orientation: Orientation
    effective_ppi: EffectivePpi


class PosterService:
    """Gera pôsteres locais sem importar ou conhecer a interface gráfica."""

    def create(self, request: PosterRequest) -> PosterResult:
        if not isinstance(request, PosterRequest):
            raise PosterToolsError("O pedido de pôster é inválido.")
        is_pdf = request.input_path.suffix.casefold() == ".pdf"
        try:
            source_path = (
                validate_local_regular_file(request.input_path)
                if is_pdf
                else _validate_image_input(request.input_path)
            )
            stamp = file_identity(source_path)
            if stamp[0] > 128 * 1024**2:
                raise PosterToolsError("Use uma origem de até 128 MB.")
            output_path = _validate_output(
                request.output_path, source_path, request.overwrite
            )
            _raise_if_cancelled(request.cancel_event)
            layout = request.configuration()
            with ExitStack() as stack:
                writer = PdfWriter()
                stack.callback(writer.close)
                if is_pdf:
                    reader = _read_pdf(
                        stack.enter_context(source_path.open("rb")), source_path.name
                    )
                    page, size = poster_pdf_page(reader, request.pdf_index)
                    plan = plan_poster(size, layout)
                    resource = _pdf_resource(writer, page, request.cancel_event)
                else:
                    with _load_normalized_image(source_path) as image:
                        plan = plan_poster(image.size, layout)
                        resource = _image_resource(
                            writer, image, source_path, request.cancel_event
                        )
                _write_poster_atomically(
                    request, output_path, writer, resource, plan, stamp
                )
        except PosterToolsError:
            raise
        except (PdfToolsError, PrintLayoutError, LocalFilesError) as error:
            raise PosterToolsError(str(error)) from error
        except Exception as error:
            raise PosterToolsError("Não foi possível criar o pôster PDF.") from error
        return PosterResult(
            output_path=output_path,
            page_count=plan.page_count,
            orientation=plan.orientation,
            effective_ppi=plan.effective_ppi,
        )


@dataclass(frozen=True, slots=True)
class Placement:
    """A arte pode ultrapassar o painel quando se escolhe um recorte."""

    x: float
    y: float
    width: float
    height: float


def _physical_grid(layout, orientation):
    content = page_content_rect(layout.paper, orientation, layout.margin)
    overlap = layout.overlap.points
    if overlap >= min(content.width, content.height) / 2:
        raise PrintLayoutError("Diminua a sobreposição ou a margem.")

    def count(size, available):
        return max(1, math.ceil((size - overlap) / (available - overlap) - 1e-9))

    return CustomGrid(
        count(layout.target.width, content.width),
        count(layout.target.height, content.height),
    )


def resolve_grid(image, layout):
    preferred = (
        choose_poster_orientation(image, layout) if layout.target is None else None
    )
    choices = []
    for orientation in (Orientation.PORTRAIT, Orientation.LANDSCAPE):
        if layout.orientation not in (Orientation.AUTO, orientation):
            continue
        try:
            grid = (
                layout.grid
                if layout.target is None
                else _physical_grid(layout, orientation)
            )
            panel = poster_panel_size(
                layout.paper, orientation, layout.margin, grid, layout.overlap
            )
            if max(panel.width, panel.height) > millimetres_to_points(MAX_PANEL_MM):
                raise PrintLayoutError(
                    "Use um mosaico de até 6 metros em cada direção."
                )
        except PrintLayoutError:
            if layout.orientation != Orientation.AUTO:
                raise
            continue
        choices.append((orientation, grid))
    if not choices:
        raise PrintLayoutError(
            "Reduza as medidas, a margem ou a sobreposição do painel."
        )
    return min(choices, key=lambda item: (item[1].page_count, item[0] != preferred))


def plan_poster(
    image_size: Size | tuple[float, float], layout: PosterLayout
) -> PosterPlan:
    """Uma única geometria, em pontos, para a prévia, a montagem e o PDF."""
    if not isinstance(layout, PosterLayout):
        raise PosterToolsError("A configuração do pôster é inválida.")
    image = image_size if isinstance(image_size, Size) else Size(*image_size)
    orientation, grid = resolve_grid(image, layout)
    page_size = page_dimensions(layout.paper, orientation)
    content = page_content_rect(layout.paper, orientation, layout.margin)
    panel = poster_panel_size(
        layout.paper, orientation, layout.margin, grid, layout.overlap
    )
    target = layout.target or panel
    if layout.fit == "stretch":
        w, h = target.width, target.height
    else:
        scale = (min if layout.fit == "contain" else max)(
            target.width / image.width, target.height / image.height
        )
        w, h = image.width * scale, image.height * scale
    w *= layout.zoom
    h *= layout.zoom
    frame = Rect(
        (panel.width - target.width) / 2 if panel.width > target.width else 0,
        (panel.height - target.height) / 2 if panel.height > target.height else 0,
        target.width,
        target.height,
    )
    placement = Placement(
        (panel.width - w) / 2 + layout.offset_x * panel.width,
        (panel.height - h) / 2 + layout.offset_y * panel.height,
        w,
        h,
    )
    if not _intersect_rectangles(frame, placement):
        raise PrintLayoutError(
            "A imagem ficou fora do painel. Restaure o enquadramento."
        )
    tiles = tuple(
        _plan_tile(
            i,
            grid,
            content,
            placement,
            content.width - layout.overlap.points,
            content.height - layout.overlap.points,
            frame,
        )
        for i in range(grid.page_count)
    )
    px, py = image.width * 72 / w, image.height * 72 / h
    return PosterPlan(
        orientation,
        page_size,
        content,
        panel,
        placement,
        EffectivePpi(px, py, min(px, py), classify_ppi(min(px, py))),
        tiles,
        frame,
    )


def _plan_tile(
    page_index: int,
    grid: PosterGrid,
    content: Rect,
    placement: Rect,
    step_x: float,
    step_y: float,
    frame: Rect,
) -> PosterTilePlan:
    row, column = poster_page_position(grid, page_index)
    viewport = Rect(
        column * step_x,
        row * step_y,
        content.width,
        content.height,
    )
    intersection = _intersect_rectangles(viewport, placement)
    if intersection:
        intersection = _intersect_rectangles(intersection, frame)
    if intersection is None:
        return PosterTilePlan(page_index, row, column, viewport, None, None)
    crop = NormalizedCrop(
        left=_unit_interval((intersection.x - placement.x) / placement.width),
        top=_unit_interval((intersection.y - placement.y) / placement.height),
        right=_unit_interval(
            (intersection.x + intersection.width - placement.x) / placement.width
        ),
        bottom=_unit_interval(
            (intersection.y + intersection.height - placement.y) / placement.height
        ),
    )
    destination = Rect(
        content.x + intersection.x - viewport.x,
        content.y + intersection.y - viewport.y,
        intersection.width,
        intersection.height,
    )
    return PosterTilePlan(
        page_index,
        row,
        column,
        viewport,
        crop,
        destination,
    )


def _intersect_rectangles(first: Rect, second: Rect) -> Rect | None:
    left = max(first.x, second.x)
    top = max(first.y, second.y)
    right = min(first.x + first.width, second.x + second.width)
    bottom = min(first.y + first.height, second.y + second.height)
    if right - left <= 1e-8 or bottom - top <= 1e-8:
        return None
    return Rect(left, top, right - left, bottom - top)


def _unit_interval(value: float) -> float:
    return min(1.0, max(0.0, value))


def _image_resource(writer, image, path, cancel):
    stream = StreamObject()
    stream.update(
        {
            N("/Type"): N("/XObject"),
            N("/Subtype"): N("/Image"),
            N("/Width"): NumberObject(image.width),
            N("/Height"): NumberObject(image.height),
            N("/ColorSpace"): N("/DeviceRGB"),
            N("/BitsPerComponent"): NumberObject(8),
        }
    )
    # Evita copiar metadados EXIF ou recomprimir uma fotografia JPEG simples.
    with Image.open(path, formats=("JPEG", "PNG")) as source:
        direct = (
            source.format == "JPEG"
            and source.mode == "RGB"
            and not source.info.keys() & {"exif", "icc_profile", "comment", "xmp"}
            and len(source.applist) == 1
            and source.applist[0][0] == "APP0"
            and len(source.applist[0][1]) == 14
            and source.applist[0][1].startswith(b"JFIF\x00")
            and source.applist[0][1][-2:] == bytes(2)
            and not source.info.get("progressive")
        )
    jpeg = path.read_bytes() if direct else b""
    if jpeg and jpeg.find(b"\xff\xd9") == len(jpeg) - 2:
        stream.set_data(jpeg)
        stream[N("/Filter")] = N("/DCTDecode")
    else:
        compressor = zlib.compressobj(6)
        data = BytesIO()
        step = max(1, 1_000_000 // image.width)
        for y in range(0, image.height, step):
            _raise_if_cancelled(cancel)
            with image.crop((0, y, image.width, min(y + step, image.height))) as strip:
                data.write(compressor.compress(strip.tobytes()))
            if data.tell() > 128 * 1024**2:
                raise PosterToolsError(
                    "A imagem excede a memória reservada para o pôster."
                )
        data.write(compressor.flush())
        stream.set_data(data.getvalue())
        stream[N("/Filter")] = N("/FlateDecode")
    return writer._add_object(stream)


def poster_pdf_page(reader, index):
    if reader.is_encrypted or not 0 <= index < len(reader.pages) <= 10_000:
        raise PosterToolsError("Selecione uma página válida de um PDF sem senha.")
    page = reader.pages[index]
    if (
        page.rotation % 90
        or page.get("/UserUnit", 1) != 1
        or page.get("/Annots")
        or "/OCProperties" in reader.root_object
    ):
        raise PosterToolsError(
            "Use uma página simples, sem anotações, formulários, camadas ou escala especial."
        )
    box = page.cropbox
    if not (
        page.mediabox.left <= box.left < box.right <= page.mediabox.right
        and page.mediabox.bottom <= box.bottom < box.top <= page.mediabox.top
    ):
        raise PosterToolsError("A área visível da página PDF é incompatível.")
    w, h = float(box.width), float(box.height)
    return page, validate_pdf_page_dimensions(
        *((h, w) if page.rotation % 180 else (w, h))
    )


def poster_pdf_size(path, index):
    with path.open("rb") as file:
        reader = _read_pdf(file, path.name)
        _, size = poster_pdf_page(reader, index)
        return size, len(reader.pages)


def _pdf_resource(writer, page, cancel=None):
    # Um Form XObject mantém fontes, imagens e vetores da página em um único lugar.
    box = page.cropbox
    w, h = float(box.width), float(box.height)
    left, b, r, t = map(float, box)
    matrix = {
        0: (1 / w, 0, 0, 1 / h, -left / w, -b / h),
        90: (0, -1 / w, 1 / h, 0, -b / h, r / w),
        180: (-1 / w, 0, 0, -1 / h, r / w, t / h),
        270: (0, 1 / w, -1 / h, 0, t / h, -left / w),
    }[page.rotation % 360]
    contents = page["/Contents"] if "/Contents" in page else ArrayObject()
    streams = contents if isinstance(contents, ArrayObject) else (contents,)
    # O limite é cumulativo. Evita juntar e descomprimir todas as partes de
    # uma página antes de descobrir que excede a memória reservada.
    compressor = zlib.compressobj()
    data = BytesIO()
    remaining = 32 * 1024**2
    for ref in streams:
        _raise_if_cancelled(cancel)
        stream = ref.get_object()
        if not isinstance(stream, StreamObject):
            raise PosterToolsError("O conteúdo da página PDF é inválido.")
        block = stream.get_data()
        remaining -= len(block) + 1
        if remaining < 0:
            raise PosterToolsError(
                "A página é muito complexa para ampliar com segurança."
            )
        data.write(compressor.compress(block))
        data.write(compressor.compress(b"\n"))
    data.write(compressor.flush())
    form = StreamObject()
    form.set_data(data.getvalue())
    form.update(
        {
            N("/Type"): N("/XObject"),
            N("/Subtype"): N("/Form"),
            N("/Filter"): N("/FlateDecode"),
            N("/BBox"): RectangleObject(box),
            N("/Matrix"): ArrayObject([FloatObject(v) for v in matrix]),
        }
    )
    for name in ("/Resources", "/Group"):
        if name in page:
            form[N(name)] = page[name].clone(writer)
    return writer._add_object(form)


def _append_sheet(writer, resource, plan, tile, layout):
    width, height = plan.page_size.width, plan.page_size.height
    page = writer.add_blank_page(width=width, height=height)
    resources = DictionaryObject()
    page[N("/Resources")] = resources
    commands = []
    if tile.destination:
        resources[N("/XObject")] = DictionaryObject({N("/Arte"): resource})
        d = tile.destination
        art = plan.image_placement
        x = plan.content_rect.x + art.x - tile.panel_viewport.x
        y = height - plan.content_rect.y - art.y + tile.panel_viewport.y - art.height
        commands.append(
            f"q {d.x:.6f} {height - d.y - d.height:.6f} {d.width:.6f} {d.height:.6f} re W n "
            f"{art.width:.6f} 0 0 {art.height:.6f} {x:.6f} {y:.6f} cm /Arte Do Q"
        )
    m = plan.content_rect.x
    if layout.show_crop_marks:
        commands.append("0.45 w 0 G")
        for x, dx in ((m, -1), (width - m, 1)):
            for y, dy in ((m, -1), (height - m, 1)):
                commands.append(
                    f"{x + dx * 3:.4f} {y:.4f} m {x + dx * 12:.4f} {y:.4f} l "
                    f"{x:.4f} {y + dy * 3:.4f} m {x:.4f} {y + dy * 12:.4f} l S"
                )
    if layout.numbered:
        resources[N("/Font")] = DictionaryObject(
            {
                N("/F"): DictionaryObject(
                    {
                        N("/Type"): N("/Font"),
                        N("/Subtype"): N("/Type1"),
                        N("/BaseFont"): N("/Helvetica"),
                    }
                )
            }
        )
        commands.append(
            f"BT /F 8 Tf {width / 2 - 26:.3f} {m / 2 - 2:.3f} Td ({tile.page_index + 1} / {plan.page_count}   {tile.row + 1}-{tile.column + 1}) Tj ET"
        )
    content = StreamObject()
    content.set_data(("\n".join(commands) + "\n").encode("ascii"))
    page[N("/Contents")] = writer._add_object(content)


def _write_poster_atomically(request, output_path, writer, resource, plan, stamp):
    temporary_path = None
    previous = file_identity(output_path) if output_path.exists() else None
    try:
        descriptor, temporary_name = tempfile.mkstemp(
            prefix=f".{output_path.stem}-",
            suffix=".tmp.pdf",
            dir=output_path.parent,
        )
        os.close(descriptor)
        temporary_path = Path(temporary_name)
        _report_progress(request.progress, 0, plan.page_count)
        for completed_pages, tile in enumerate(plan.tiles, start=1):
            _raise_if_cancelled(request.cancel_event)
            _append_sheet(writer, resource, plan, tile, request.configuration())
            _report_progress(request.progress, completed_pages, plan.page_count)
            _raise_if_cancelled(request.cancel_event)
        with temporary_path.open("wb") as destination:
            writer.write(destination)
        _raise_if_cancelled(request.cancel_event)
        _validate_generated_poster(temporary_path, plan)
        _raise_if_cancelled(request.cancel_event)
        if (
            file_identity(request.input_path) != stamp
            or (file_identity(output_path) if output_path.exists() else None)
            != previous
        ):
            raise PosterToolsError("A origem ou o destino mudou durante a operação.")
        _validate_output(output_path, request.input_path, request.overwrite)
        if previous is None:
            publish_new_file(temporary_path, output_path)
        else:
            _publish_output(temporary_path, output_path, request.overwrite)
            temporary_path = None
    except PosterToolsError:
        raise
    except (OSError, PermissionError) as error:
        raise PosterToolsError(
            "Não foi possível gravar o pôster. Verifique a pasta e o arquivo."
        ) from error
    except Exception as error:
        raise PosterToolsError("Não foi possível criar o pôster PDF.") from error
    finally:
        if temporary_path is not None:
            try:
                temporary_path.unlink(missing_ok=True)
            except OSError:
                pass


def _render_poster_page(
    image: Image.Image,
    plan: PosterPlan,
    tile: PosterTilePlan,
    *,
    show_crop_marks: bool,
    render_dpi: int = POSTER_RENDER_DPI,
    numbered: bool = False,
) -> Image.Image:
    page_pixels = raster_dimensions(plan.page_size, render_dpi)
    page = Image.new("RGB", page_pixels, "white")
    if tile.source_crop is not None and tile.destination is not None:
        source_box = _normalized_crop_to_pixels(tile.source_crop, image.size)
        destination_box = _rect_to_pixel_box(tile.destination, page_pixels, render_dpi)
        cropped = image.crop(source_box)
        fitted: Image.Image | None = None
        try:
            destination_size = (
                destination_box[2] - destination_box[0],
                destination_box[3] - destination_box[1],
            )
            fitted = cropped.resize(destination_size, Image.Resampling.LANCZOS)
            page.paste(fitted, destination_box[:2])
        finally:
            if fitted is not None:
                fitted.close()
            cropped.close()
    if show_crop_marks:
        _draw_crop_marks(page, plan.content_rect, render_dpi)
    if numbered:
        ImageDraw.Draw(page).text(
            (
                page.width // 2,
                page.height - round(plan.content_rect.y * render_dpi / 144),
            ),
            f"{tile.page_index + 1} / {plan.page_count}   {tile.row + 1}-{tile.column + 1}",
            anchor="mm",
            fill="black",
            font_size=max(1, round(8 * render_dpi / 72)),
        )
    return page


def _normalized_crop_to_pixels(
    crop: NormalizedCrop, image_size: tuple[int, int]
) -> tuple[int, int, int, int]:
    width, height = image_size
    left = max(0, min(width - 1, math.floor(crop.left * width)))
    top = max(0, min(height - 1, math.floor(crop.top * height)))
    right = max(left + 1, min(width, math.ceil(crop.right * width)))
    bottom = max(top + 1, min(height, math.ceil(crop.bottom * height)))
    return left, top, right, bottom


def _rect_to_pixel_box(
    rect: Rect, page_size: tuple[int, int], dpi: int = POSTER_RENDER_DPI
) -> tuple[int, int, int, int]:
    scale = dpi / _POINTS_PER_INCH
    left = max(0, min(page_size[0] - 1, math.floor(rect.x * scale)))
    top = max(0, min(page_size[1] - 1, math.floor(rect.y * scale)))
    right = max(
        left + 1,
        min(page_size[0], math.ceil((rect.x + rect.width) * scale)),
    )
    bottom = max(
        top + 1,
        min(page_size[1], math.ceil((rect.y + rect.height) * scale)),
    )
    return left, top, right, bottom


def _draw_crop_marks(
    page: Image.Image, content: Rect, dpi: int = POSTER_RENDER_DPI
) -> None:
    segments = _crop_mark_segments(content, page.size, dpi)
    draw = ImageDraw.Draw(page)
    width = max(1, round(0.5 * dpi / _POINTS_PER_INCH))
    for start, end in segments:
        draw.line((start, end), fill="black", width=width)


def _crop_mark_segments(
    content: Rect, page_size: tuple[int, int], dpi: int = POSTER_RENDER_DPI
) -> tuple[tuple[tuple[int, int], tuple[int, int]], ...]:
    scale = dpi / _POINTS_PER_INCH
    left, top, right, bottom = _rect_to_pixel_box(content, page_size, dpi)
    gap = max(1, round(_CROP_MARK_GAP_POINTS * scale))
    length = max(1, round(_CROP_MARK_LENGTH_POINTS * scale))
    return (
        ((max(0, left - gap - length), top), (left - gap, top)),
        ((left, max(0, top - gap - length)), (left, top - gap)),
        ((right + gap, top), (min(page_size[0] - 1, right + gap + length), top)),
        ((right - 1, max(0, top - gap - length)), (right - 1, top - gap)),
        ((max(0, left - gap - length), bottom - 1), (left - gap, bottom - 1)),
        ((left, bottom + gap), (left, min(page_size[1] - 1, bottom + gap + length))),
        (
            (right + gap, bottom - 1),
            (min(page_size[0] - 1, right + gap + length), bottom - 1),
        ),
        (
            (right - 1, bottom + gap),
            (right - 1, min(page_size[1] - 1, bottom + gap + length)),
        ),
    )


def _validate_generated_poster(path: Path, plan: PosterPlan) -> None:
    try:
        with path.open("rb") as stream:
            reader = PdfReader(stream, strict=False)
            if reader.is_encrypted or len(reader.pages) != plan.page_count:
                raise PosterToolsError("O PDF de pôster gerado não pôde ser validado.")
            for page in reader.pages:
                actual = validate_pdf_page_dimensions(
                    float(page.mediabox.width), float(page.mediabox.height)
                )
                if (
                    abs(actual.width - plan.page_size.width)
                    > _PDF_DIMENSION_TOLERANCE_POINTS
                    or abs(actual.height - plan.page_size.height)
                    > _PDF_DIMENSION_TOLERANCE_POINTS
                ):
                    raise PosterToolsError(
                        "O PDF de pôster gerado possui dimensões inesperadas."
                    )
    except PosterToolsError:
        raise
    except (OSError, ValueError, PrintLayoutError) as error:
        raise PosterToolsError(
            "O PDF de pôster gerado não pôde ser validado."
        ) from error


def _publish_output(temporary: Path, output: Path, overwrite: bool) -> None:
    validated = _validate_output(output, None, overwrite)
    if validated != output:
        raise PosterToolsError("O arquivo de saída mudou durante a operação.")
    if overwrite:
        os.replace(temporary, output)
    else:
        os.rename(temporary, output)


def _validate_image_input(value: Path) -> Path:
    if value.suffix.casefold() not in SUPPORTED_POSTER_IMAGE_SUFFIXES:
        raise InvalidPosterImageError("Selecione uma imagem JPG, JPEG ou PNG.")
    try:
        return validate_local_regular_file(value)
    except LocalFilesError as error:
        raise InvalidPosterImageError(str(error)) from error


def _validate_output(value: Path, source: Path | None, overwrite: bool) -> Path:
    if value.suffix.casefold() != ".pdf":
        raise PosterToolsError("O arquivo de saída deve usar a extensão .pdf.")
    try:
        output = validate_local_output_path(
            value,
            inputs=() if source is None else (source,),
        )
    except LocalFilesError as error:
        raise PosterToolsError(str(error)) from error
    if output.exists() and not overwrite:
        raise PosterToolsError("O arquivo de saída já existe e não foi substituído.")
    return output


def _load_normalized_image(path: Path) -> Image.Image:
    path = _validate_image_input(path)
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(path, formats=("JPEG", "PNG")) as source:
                if source.format not in {"JPEG", "PNG"}:
                    raise InvalidPosterImageError(
                        "A imagem selecionada não é um JPG ou PNG válido."
                    )
                validate_conversion_image_dimensions(source.width, source.height)
                source.load()
                ImageOps.exif_transpose(source, in_place=True)
                return _flatten_to_rgb(source)
    except InvalidPosterImageError:
        raise
    except PrintLayoutError as error:
        raise InvalidPosterImageError(
            "A imagem excede o limite seguro de conversão."
        ) from error
    except (
        OSError,
        ValueError,
        UnidentifiedImageError,
        Image.DecompressionBombError,
        Image.DecompressionBombWarning,
    ) as error:
        raise InvalidPosterImageError(
            "A imagem selecionada não pôde ser lida com segurança."
        ) from error


def _flatten_to_rgb(image: Image.Image) -> Image.Image:
    if image.mode in {"RGBA", "LA"} or (
        image.mode == "P" and "transparency" in image.info
    ):
        rgba = image if image.mode == "RGBA" else image.convert("RGBA")
        try:
            background = Image.new("RGB", rgba.size, "white")
            background.paste(rgba, mask=rgba.getchannel("A"))
            return background
        finally:
            rgba.close()
    return image.convert("RGB")


def _validate_operation_hooks(
    cancel_event: Event | None,
    progress: Callable[[PosterProgress], None] | None,
) -> None:
    if cancel_event is not None and not callable(getattr(cancel_event, "is_set", None)):
        raise PosterToolsError("O controle de cancelamento é inválido.")
    if progress is not None and not callable(progress):
        raise PosterToolsError("O callback de progresso é inválido.")


def _raise_if_cancelled(cancel_event: Event | None) -> None:
    if cancel_event is None:
        return
    try:
        cancelled = cancel_event.is_set()
    except Exception as error:
        raise PosterToolsError(
            "O controle de cancelamento não pôde ser consultado."
        ) from error
    if cancelled:
        raise PosterOperationCancelled("A criação do pôster foi cancelada.")


def _report_progress(
    callback: Callable[[PosterProgress], None] | None,
    completed_pages: int,
    total_pages: int,
) -> None:
    if callback is None:
        return
    try:
        callback(PosterProgress(completed_pages, total_pages))
    except PosterToolsError:
        raise
    except Exception as error:
        raise PosterToolsError(
            "Não foi possível comunicar o progresso do pôster."
        ) from error
