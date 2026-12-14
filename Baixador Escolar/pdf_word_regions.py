"""Page-local paint evidence and assignment of vector regions to Word content.

All native calls run under the converter's PDFium lock. The scene contains
only values. Neither the PDF nor its content streams are saved or rewritten.
"""

from collections import Counter
from contextlib import closing, contextmanager
import ctypes
from dataclasses import dataclass, field, replace
from io import BytesIO
import math

import pypdfium2.raw as raw

import docx_writer as w
from pdfium_access import page_objects


def _rectangle(entry, count):
    """Accept only a closed, unclipped rectangle with four axial edges."""
    obj = entry.object
    if (
        count not in (4, 5)
        or raw.FPDFClipPath_CountPaths(raw.FPDFPageObj_GetClipPath(obj)) != -1
    ):
        return False
    points = []
    for index in range(count):
        segment = raw.FPDFPath_GetPathSegment(obj, index)
        x, y = ctypes.c_float(), ctypes.c_float()
        kind = raw.FPDF_SEGMENT_LINETO if index else raw.FPDF_SEGMENT_MOVETO
        if (
            raw.FPDFPathSegment_GetType(segment) != kind
            or not raw.FPDFPathSegment_GetPoint(segment, x, y)
            or bool(raw.FPDFPathSegment_GetClose(segment)) != (index == count - 1)
        ):
            return False
        points.append(entry.matrix.on_point(x.value, y.value))
    if count == 5 and points.pop() != points[0]:
        return False
    return (
        len(set(points)) == 4
        and all(
            a == c or b == d for (a, b), (c, d) in zip(points, points[1:] + points[:1])
        )
        and len({x for x, y in points}) == len({y for x, y in points}) == 2
    )


@dataclass(frozen=True)
class Paint:
    bounds: tuple
    matrix: tuple
    order: int
    fill: str | None
    stroke: str | None
    opacity: int
    segments: int
    rectangle: bool
    thickness: float

    @classmethod
    def read(cls, entry, order):
        obj = entry.object
        mode, stroke = ctypes.c_int(), ctypes.c_int()
        raw.FPDFPath_GetDrawMode(obj, mode, stroke)
        rgba = [ctypes.c_uint() for _ in range(4)]

        def color(getter):
            if getter(obj, *rgba):
                return "".join(f"{v.value:02X}" for v in rgba[:3])
            return None

        fill = color(raw.FPDFPageObj_GetFillColor) if mode.value else None
        opacity = rgba[3].value if fill else 255
        edge = color(raw.FPDFPageObj_GetStrokeColor) if stroke.value else None
        count = raw.FPDFPath_CountSegments(obj)
        rectangle = _rectangle(entry, count) and not raw.FPDFPageObj_HasTransparency(
            obj
        )
        thickness = 0
        if rectangle and edge:
            width = ctypes.c_float()
            a, b, c, d, _, _ = entry.matrix.get()
            if raw.FPDFPageObj_GetStrokeWidth(obj, width) and math.isclose(
                math.hypot(a, b), math.hypot(c, d), rel_tol=0.01
            ):
                thickness = width.value * math.hypot(a, b)
            rectangle = (
                rgba[3].value == 255
                and 0.25 <= thickness <= 3
                and raw.FPDFPageObj_GetDashCount(obj) == 0
            )
        return cls(
            entry.bounds,
            entry.matrix.get(),
            order,
            fill,
            edge,
            opacity,
            count,
            rectangle,
            thickness,
        )


@dataclass
class Scene:
    max_groups: int = 96
    paths: list[Paint] = field(default_factory=list)
    dense: bool = False
    tables: list = field(default_factory=list)
    captured: set[int] = field(default_factory=set)
    figures: int = 0
    label_count: int = 0
    review: bool = False
    visual_only: bool = False
    fractions: list = field(default_factory=list)
    outside: set[int] | None = None
    grid_paint: set[int] = field(default_factory=set)
    frames: list = field(default_factory=list)
    footer_rule: float = 0
    composited: bool = False

    def overlaps_images(self, images, cancel):
        """Separate layers only when no vector can cover the image area."""
        if not images or not self.paths:
            return False
        # A conservative envelope keeps the check linear on dense PDFs.
        left = min(i.left for i in images)
        right = max(i.right for i in images)
        bottom = min(i.bottom for i in images)
        top = max(i.top for i in images)
        for paint in self.paths:
            cancel()
            x, y, r, t = paint.bounds
            if x < right and r > left and y < top and t > bottom:
                return True
        return False


def _frame(group, labels):
    """Recognize a single line in a box, or a band between parallel rules."""
    if (
        not labels
        or not 1 <= len(group) <= 3
        or any(not p.rectangle or p.opacity != 255 for p in group)
    ):
        return None
    base, *edges = sorted(group, key=lambda p: p.order)
    x, y, r, t = base.bounds
    size = max(g.run.size for g in labels)
    ordered = tuple(sorted(labels, key=lambda g: g.left))
    if any(b.left - a.right > 2.2 * b.run.size for a, b in zip(ordered, ordered[1:])):
        return None
    if not (
        1.25 * size <= t - y <= 3.5 * size
        and all(
            abs(g.baseline - labels[0].baseline) <= 1
            and _inside((g.left, g.bottom, g.right, g.top), base.bounds, 0)
            for g in labels
        )
    ):
        return None
    if len(edges) == 2:
        low, high = sorted(edges, key=lambda p: p.bounds[1])
        if (
            not base.fill
            or base.stroke
            or not low.fill
            or low.fill != high.fill
            or any(
                p.stroke or abs(p.bounds[0] - x) > 0.5 or abs(p.bounds[2] - r) > 0.5
                for p in edges
            )
            or abs(low.bounds[1] - y) > 0.5
            or abs(high.bounds[3] - t) > 0.5
        ):
            return None
        thickness = low.bounds[3] - low.bounds[1]
        if (
            not 0.25 <= thickness <= 3
            or abs(high.bounds[3] - high.bounds[1] - thickness) > 0.1
        ):
            return None
        color = low.fill
    else:
        edge = edges[0] if edges else base
        if not edge.stroke or (
            edges
            and (
                base.stroke
                or not base.fill
                or edge.fill
                or not _inside(base.bounds, edge.bounds, 1)
                or not _inside(edge.bounds, base.bounds, 1)
            )
        ):
            return None
        color, thickness = edge.stroke, edge.thickness
    padding = max(0, min(31, math.floor((t - y - size * 1.24) / 2 - thickness)))
    frame = w.Frame(color, round(thickness * 8), padding, base.fill, len(edges) != 2)
    return (*base.bounds, frame, ordered)


def _fraction(group, chars):
    """Two centred rows around an isolated rule. Only digits become OMML."""
    if len(group) != 1:
        return None
    path = group[0]
    x, y, r, t = path.bounds
    if not path.stroke or not 6 <= r - x <= 80 or t - y > 2.5:
        return None
    mid = (y + t) / 2
    local = [
        g
        for g in chars
        if x - 2 <= g.left
        and g.right <= r + 2
        and abs((g.bottom + g.top) / 2 - mid) < 18
    ]
    if not 2 <= len(local) <= 16:
        return None
    rows = []
    for above in (True, False):
        row = sorted(
            (g for g in local if ((g.bottom + g.top) / 2 > mid) == above),
            key=lambda g: g.left,
        )
        if not row or len(row) > 8 or abs(row[0].left + row[-1].right - x - r) > 4:
            return None
        if any(abs(g.baseline - row[0].baseline) > 1 for g in row):
            return None
        if any(
            g.space_before or g.left - prev.right > g.run.size * 0.25
            for prev, g in zip(row, row[1:])
        ):
            return None
        if not all(
            0 <= (g.bottom - mid if above else mid - g.top) <= g.run.size * 0.65
            for g in row
        ):
            return None
        rows.append("".join(g.text for g in row))
    bottom, top = min(g.bottom for g in local), max(g.top for g in local)
    if any(
        g.bottom < top and g.top > bottom and (g.left < x - 2 or g.right > r + 2)
        for g in chars
    ):
        return None
    editable = all(row.isascii() and row.isdigit() for row in rows) and not any(
        g.run.script for g in local
    )
    return (x, bottom, r, top, w.Fraction(*rows) if editable else None), local


def _inside(bounds, box, tolerance=1.5):
    x, y, r, t = bounds
    return (
        x >= box[0] - tolerance
        and y >= box[1] - tolerance
        and r <= box[2] + tolerance
        and t <= box[3] + tolerance
    )


def style_table(region, scene, cancel):
    """Use opaque fills that match whole cell bounds, never infer missing data."""
    x, y, r, t, table = region
    fills = []
    borders = Counter()
    vertical = [x]
    horizontal = [t]
    for width in table.widths:
        vertical.append(vertical[-1] + width)
    for height in table.heights:
        horizontal.append(horizontal[-1] - height)
    for paint in scene.paths:
        cancel()
        a, b, c, d = paint.bounds
        if not _inside(paint.bounds, region):
            continue
        thickness = min(c - a, d - b)
        if thickness <= 2 and (
            (c - a <= 2 and any(abs((a + c) / 2 - v) < 1.5 for v in vertical))
            or (d - b <= 2 and any(abs((b + d) / 2 - h) < 1.5 for h in horizontal))
        ):
            scene.grid_paint.add(paint.order)
            if paint.fill and paint.opacity == 255:
                borders[paint.fill, max(2, round(thickness * 8))] += 1
        elif (
            paint.fill
            and paint.opacity == 255
            and paint.segments in (4, 5)
            and all(
                any(abs(offset - edge) <= 1.5 for edge in edges)
                for offset, edges in (
                    (a, vertical),
                    (c, vertical),
                    (b, horizontal),
                    (d, horizontal),
                )
            )
        ):
            fills.append(paint)
            scene.grid_paint.add(paint.order)
    rows = []
    top = t
    for i, row in enumerate(table.rows):
        cancel()
        cells = []
        for cell in row:
            left = x + sum(table.widths[: cell.column])
            right = left + sum(table.widths[cell.column : cell.column + cell.colspan])
            bottom = top - sum(table.heights[i : i + cell.rowspan])
            box = (left, bottom, right, top)
            for paint in reversed(fills):
                if _inside(box, paint.bounds):
                    cell = replace(cell, fill=paint.fill)
                    break
            if not cell.fill:
                cell = replace(
                    cell,
                    blocks=tuple(
                        replace(
                            p,
                            runs=tuple(
                                replace(run, color="000000")
                                if min(bytes.fromhex(run.color)) > 210
                                else run
                                for run in p.runs
                            ),
                        )
                        for p in cell.blocks
                    ),
                )
            cells.append(cell)
        rows.append(tuple(cells))
        top -= table.heights[i]
    color, size = (
        borders.most_common(1)[0][0]
        if borders
        else (table.border_color, table.border_size)
    )
    return (
        x,
        y,
        r,
        t,
        replace(table, rows=tuple(rows), border_color=color, border_size=size),
    )


def _bands(items, axis, distance):
    """Projection cuts. Two sorted sweeps bound work even for overlapping paths."""
    band = []
    end = -math.inf
    for item in sorted(items, key=lambda p: p.bounds[axis]):
        if band and item.bounds[axis] > end + distance:
            yield band
            band = []
        end = max(end, item.bounds[axis + 2])
        band.append(item)
    if band:
        yield band


@contextmanager
def hide_paint(page, cancel, limit, kinds):
    # Exclude glyph paint in memory, without white rectangles, and restore
    # every active object even when cancellation interrupts rendering.
    with page_objects(page, cancel=cancel, limit=limit) as objects:
        hidden = []
        try:
            for entry in objects:
                cancel()
                obj = entry.object
                if obj.type not in kinds:
                    continue
                active = ctypes.c_int()
                limit(raw.FPDFPageObj_GetIsActive(obj, active))
                if active.value:
                    limit(raw.FPDFPageObj_SetIsActive(obj, 0))
                    hidden.append(obj)
            yield
        finally:
            for obj in hidden:
                raw.FPDFPageObj_SetIsActive(obj, 1)


def isolated_graphics(page, chars, images, dimensions, budget, cancel, limit, *, scene):
    """Render independent figures once. Preserve native text in frames and forms."""
    width, height = dimensions
    candidates = []
    for p in scene.paths:
        cancel()
        x, y, r, t = p.bounds
        if x >= width or y >= height or r <= 0 or t <= 0:
            continue
        if (
            p.fill == "FFFFFF"
            and not p.stroke
            and (r - x) * (t - y) >= width * height * 0.85
        ):
            continue
        if p.order in scene.grid_paint:
            continue
        candidates.append(p)
    groups = []
    isolated = set()
    for band in _bands(candidates, 1, 4):
        parts = list(_bands(band, 0, 30))
        groups.extend(parts)
        if len(parts) == 1:
            isolated.add(id(parts[0]))
    if not groups:
        return []
    if len(groups) > scene.max_groups:
        groups = [candidates]
        scene.dense = True
    result = []
    layers = []

    def crop(box, anchored):
        cancel()
        a, b, c, d = box
        scale = 2
        pixels = math.ceil((c - a) * scale) * math.ceil((d - b) * scale)
        budget[1] += pixels * 4
        limit(0 < pixels <= w.MAX_IMAGE_PIXELS and budget[1] <= w.MAX_BYTES)
        with (
            closing(
                page.render(
                    scale=scale,
                    crop=(a, b, width - c, height - d),
                    fill_color=(255, 255, 255, 0)
                    if images and anchored
                    else (255, 255, 255, 255),
                )
            ) as bitmap,
            bitmap.to_pil() as image,
            BytesIO() as stream,
        ):
            image.save(stream, "PNG")
            photo = w.Picture(
                stream.getvalue(),
                c - a,
                d - b,
                position=(a, height - d) if anchored else None,
            )
            result.append((*box, photo))

    boxes = [
        (
            max(0, min(p.bounds[0] for p in group) - 1),
            max(0, min(p.bounds[1] for p in group) - 1),
            min(width, max(p.bounds[2] for p in group) + 1),
            min(height, max(p.bounds[3] for p in group) + 1),
        )
        for group in groups
    ]
    for group, box in zip(groups, boxes):
        cancel()
        if not scene.tables and not images and not scene.dense:
            fraction = _fraction(group, chars)
            if fraction:
                # A fraction searches beyond the rule. Never borrow a digit
                # from a neighbouring frame, diagram or another expression.
                (x, y, r, t, _), local = fraction
                if any(id(g) in scene.captured for g in local) or any(
                    other is not box
                    and other[0] < r + 3
                    and other[2] > x - 3
                    and other[1] < t + 1
                    and other[3] > y - 1
                    for other in boxes
                ):
                    fraction = None
            if fraction:
                region, local = fraction
                scene.captured.update(id(g) for g in local)
                if region[4] is None:
                    scene.label_count += len(local)
                    scene.review = True
                    if not scene.fractions and len(scene.captured) == len(chars):
                        # No remaining text to anchor multiple ambiguous
                        # expressions. Keep the composition once as one page.
                        result.clear()
                        crop((0, 0, width, height), True)
                        scene.visual_only = True
                        scene.figures = 0
                        return result
                    x, y, r, t, _ = region
                    crop(
                        (
                            max(0, x - 3),
                            max(0, y - 1),
                            min(width, r + 3),
                            min(height, t + 1),
                        ),
                        True,
                    )
                    scene.figures += 1
                else:
                    scene.fractions.append(region)
                continue
        a, b, c, d = box
        if c <= a or d <= b:
            continue
        overlap = any(
            a < i.right and i.left < c and b < i.top and i.bottom < d for i in images
        )
        labels = [
            g
            for g in chars
            if g.left < c and g.right > a and g.bottom < d and g.top > b
        ]
        table = any(
            a < r and x < c and b < t and y < d for x, y, r, t, _ in scene.tables
        )
        # Only move a graphic into the story if it owns the full vertical
        # interval. A side-by-side chart must not push adjacent text down.
        standalone = (
            not images
            and not scene.dense
            and id(group) in isolated
            and not any(b < top and bottom < d for _, bottom, _, top, _ in scene.tables)
            and len(labels) == sum(g.bottom < d and g.top > b for g in chars)
        )
        if standalone and all(
            _inside(p.bounds, (0, 0, width, height), 0) for p in group
        ):
            frame = _frame(group, labels)
            if frame:
                scene.frames.append(frame)
                continue
            if (
                len(group) == 1
                and not labels
                and d < 72
                and d - b <= 4
                and c - a > width * 0.6
            ):
                scene.footer_rule = max(scene.footer_rule, d)
        # Small composite diagrams depend on exact label positions. Keep
        # all their labels in the same crop, and exclude them from the story.
        diagram = (
            len(group) >= 6
            and not scene.dense
            and not table
            and not overlap
            and (c - a) * (d - b) < width * height * 0.4
            and len(labels) + len(scene.captured) < len(chars)
            and all(_inside((g.left, g.bottom, g.right, g.top), box, 0) for g in labels)
        )
        if diagram and labels and not images:
            crop(box, not standalone)
            scene.figures += 1
            scene.label_count += len(labels)
            scene.captured.update(id(g) for g in labels)
        elif (
            not labels
            and not overlap
            and not table
            and not scene.dense
            and min(c - a, d - b) >= 12
        ):
            crop(box, False)
            scene.figures += 1
        else:
            scene.review |= table
            layers.append(box)
    if layers:
        with hide_paint(
            page, cancel, limit, (raw.FPDF_PAGEOBJ_TEXT, raw.FPDF_PAGEOBJ_IMAGE)
        ):
            for box in layers:
                crop(box, True)
    scene.review |= scene.dense
    return result
