"""Regional OCR geometry for the existing editable Word reconstructor.

Only detached Pillow images and immutable layout records enter this module.
PDFium and Tk are never accessed here.
"""

from dataclasses import dataclass, replace
from io import BytesIO
from statistics import median
import unicodedata

from PIL import ImageDraw, ImageFont, ImageOps

import docx_writer as w
import pdf_word_layout as layout
from pdf_ocr_runtime import OcrUnavailable, OcrBatch
from pdf_ocr_vision import analyze, ink_components, VisionLimit


@dataclass(frozen=True)
class Recognition:
    glyphs: tuple
    graphics: tuple
    segments: tuple
    words: int
    review: bool
    seconds: float
    peak_memory_bytes: int
    regions: int
    engine: str = "tesseract"
    protected_words: int = 0
    frames: tuple = ()


def _score(words):
    useful = [word for word in words if any(c.isalnum() for c in word.text)]
    return sum(
        max(0, (word.confidence or 0) - 25) * min(12, len(word.text)) for word in useful
    )


def _accepted(words):
    useful = [
        word
        for word in words
        if _text_token(word.text) and any(c.isalnum() for c in word.text)
    ]
    if not useful:
        return False
    if not any(
        len(word.text) >= 3 or any(c.isdigit() for c in word.text) for word in useful
    ):
        return False
    if (
        len(useful) >= 4
        and all(len(word.text) == 1 for word in useful)
        and len({word.text for word in useful}) <= 2
    ):
        return False
    known = [word.confidence for word in useful if word.confidence is not None]
    if not known:
        return (
            any(any(c.isdigit() for c in word.text) for word in useful)
            or sum(len(word.text) for word in useful) >= 4
        )
    confidence = median(known)
    if len(useful) == 1 and useful[0].text.isdigit() and confidence >= 85:
        return True
    return (len(useful) >= 3 and confidence >= 48) or (
        confidence >= 78 and sum(len(word.text) for word in useful) >= 4
    )


def _text_token(text):
    return not (len(text) >= 4 and text.isalpha() and len(set(text.casefold())) == 1)


def _font():
    try:
        return ImageFont.truetype("arial.ttf", 100)
    except OSError:
        return None


def _inverse_box(box, angle, width, height):
    x, y, xx, yy = box
    if angle == 90:  # Pillow rotation is counterclockwise.
        return width - yy, x, width - y, xx
    if angle == 180:
        return width - xx, height - yy, width - x, height - y
    if angle == 270:
        return y, height - xx, yy, height - x
    return box


def decorative_image(source):
    """Look for distributed, multicolour ink rather than a single logo or a tint."""
    with source.resize((96, 96)) as sample:
        tiles, hues = set(), set()
        saturated = 0
        for i, pixel in enumerate(sample.get_flattened_data()):
            r, g, b = pixel[:3]
            if max(r, g, b) - min(r, g, b) >= 65:
                saturated += 1
                tiles.add((i % 96 // 16, i // 1536))
                hues.add((r // 64, g // 64, b // 64))
        return saturated >= 96 * 96 * 0.12 and len(tiles) >= 20 and len(hues) >= 12


def _paper(image, box):
    a, b, c, d = box
    # Include both centre pixels on even-width edges, and guard stripes
    # between the corners. Work is bounded independently of word length.
    xs = {a, c, (a + c) // 2, (a + c + 1) // 2, a + (c - a) // 4, c - (c - a) // 4}
    ys = {b, d, (b + d) // 2, (b + d + 1) // 2, b + (d - b) // 4, d - (d - b) // 4}
    rim = [image.getpixel((u, v))[:3] for u in (a, c) for v in ys]
    rim.extend(image.getpixel((u, v))[:3] for u in xs for v in (b, d))
    paper = tuple(int(median(channel)) for channel in zip(*rim))
    if (
        min(paper) >= 220
        and max(paper) - min(paper) < 20
        and all(max(pixel) - min(pixel) < 35 for pixel in rim)
    ):
        return paper
    return None


def _plain_outline(crop):
    """Recognize four continuous, uniform sides around otherwise blank paper."""
    with (
        ImageOps.grayscale(crop) as gray,
        gray.point(lambda v: 255 if v < 180 else 0) as ink,
    ):
        bounds = ink.getbbox()
        if not bounds:
            return None
        x, y, r, t = bounds
        if min(r - x, t - y) < 24:
            return None
        with ink.crop(bounds) as mask:
            data = mask.tobytes()
            width, height = mask.size
            middle = (height // 2) * width
            row = data[middle : middle + width]
            column = data[width // 2 :: width]
            sides = [s.find(b"\0") for s in (row, row[::-1], column, column[::-1])]
        if (
            min(sides) < 2
            or max(sides) - min(sides) > 2
            or max(sides) * 5 > min(width, height)
        ):
            return None
    a, b, c, d = sides
    # A resampling speck may survive erasure. Keep even pale illustrations
    # when the tint extends beyond individual pixels.
    with (
        crop.crop((x + a + 1, y + c + 1, r - b - 1, t - d - 1)) as center,
        center.reduce(3) as paper,
    ):
        if any(low < 225 for low, _ in center.getextrema()) or any(
            low < 245 for low, _ in paper.getextrema()
        ):
            return None
    # Inspect the core of every edge, excluding only the antialiasing fringe.
    color = crop.getpixel((x + a // 2, (y + t) // 2))
    for strip in (
        (x + 1, y + 1, x + a - 1 if a > 2 else x + a, t - 1),
        (r - b + 1, y + 1, r - 1 if b > 2 else r, t - 1),
        (x + 1, y + 1, r - 1, y + c - 1 if c > 2 else y + c),
        (x + 1, t - d + 1, r - 1, t - 1 if d > 2 else t),
    ):
        with crop.crop(strip) as edge:
            if any(
                max(channel - low, high - channel) > 40
                for channel, (low, high) in zip(color, edge.getextrema())
            ):
                return None
    return bounds, median(sides), bytes(color).hex().upper()


def _labeled_frame(crop, bounds, chars, protected, native, tables):
    """Promote only a single editable line in its own horizontal band."""
    left, bottom, right, top = bounds
    if any(g.top > bottom and g.bottom < top for g in native) or any(
        t > bottom and y < top for _, y, _, t, _ in tables
    ):
        return None
    labels = []
    for i, glyph in enumerate(chars):
        if glyph.top > bottom and glyph.bottom < top:
            if i in protected:
                return None
            labels.append(glyph)
    if not labels:
        return None
    labels.sort(key=lambda g: g.left)
    if any(abs(g.baseline - labels[0].baseline) > 1 for g in labels) or any(
        b.left - a.right > 2.2 * b.run.size for a, b in zip(labels, labels[1:])
    ):
        return None
    outline = _plain_outline(crop)
    if not outline:
        return None
    (a, b, c, d), stroke, color = outline
    sx = (right - left) / crop.width
    sy = (top - bottom) / crop.height
    x, y, r, t = left + a * sx, top - d * sy, left + c * sx, top - b * sy
    width = stroke * (sx + sy) / 2
    if not 0.25 <= width <= 12 or any(
        g.left <= x + width
        or g.right >= r - width
        or g.bottom <= y + width
        or g.top >= t - width
        for g in labels
    ):
        return None
    size = max(g.run.size for g in labels)
    padding = max(0, min(31, int((t - y - size * 1.24) / 2 - width)))
    return x, y, r, t, w.Frame(color, round(width * 8), padding), tuple(labels)


def _graphics(
    image,
    erased,
    segments,
    dimensions,
    store,
    cancel,
    protected,
    *,
    grids=(),
    retained=None,
    promote=None,
):
    """Retain coherent non-text crops, with recovered text removed once."""
    scale = min(
        1, 1399 / image.width, (1_990_000 / (image.width * image.height)) ** 0.5
    )
    with image.convert("RGB") as rgb:
        cleaned = rgb.resize((round(image.width * scale), round(image.height * scale)))
    try:
        draw = ImageDraw.Draw(cleaned)
        pending = {}
        for index, (x, y, xx, yy) in enumerate(erased):
            cancel()
            # Erase ink only on a demonstrably plain paper background. Sample
            # the perimeter, never the dark foreground of the recognized word.
            a, b = max(0, int(x * scale) - 1), max(0, int(y * scale) - 1)
            c, d = (
                min(cleaned.width - 1, int(xx * scale) + 1),
                min(cleaned.height - 1, int(yy * scale) + 1),
            )
            if c <= a or d <= b:
                protected[index] = (a, b, c, d)
                continue
            paper = _paper(cleaned, (a, b, c, d))
            if paper:
                pending[index] = ((a, b, c, d), paper)
            else:
                protected[index] = (a, b, c, d)
        # One protected cell keeps its whole table together. A coloured stamp
        # elsewhere must not disable unrelated editable grids on the same page.
        if retained is None:
            retained = set()
        for members, rules in grids:
            cancel()
            if not members.isdisjoint(protected):
                retained.update(rules)
                for index in members:
                    if index in pending:
                        protected[index] = pending.pop(index)[0]
        for box, paper in pending.values():
            cancel()
            draw.rectangle(box, fill=paper)
        for rule in segments:
            cancel()
            if rule in retained:
                continue
            x, y, xx, yy = rule
            # raster_segments accepts rules up to seven sampled pixels wide.
            # Sample beyond both shoulders, including the resampling fringe.
            bounds = (
                max(0, round(min(x, xx) * scale) - 5),
                max(0, round(min(y, yy) * scale) - 5),
                min(cleaned.width - 1, round(max(x, xx) * scale) + 5),
                min(cleaned.height - 1, round(max(y, yy) * scale) + 5),
            )
            paper = _paper(cleaned, bounds)
            if paper:
                draw.line(
                    (
                        round(x * scale),
                        round(y * scale),
                        round(xx * scale),
                        round(yy * scale),
                    ),
                    fill=paper,
                    width=9,
                )
        with (
            ImageOps.grayscale(cleaned) as gray,
            gray.point(lambda v: 0 if v < 225 else 255) as binary,
        ):
            candidates = [
                c
                for c in ink_components(binary, cancel)
                if c.area > 160 and c.width > 16 and c.height > 16
            ]
        # A word with no reliable background belongs to the preserved image,
        # even when the ink alone falls below the component size threshold.
        boxes = []
        for item in candidates:
            x, y, xx, yy = item.left, item.top, item.right, item.bottom
            remaining = []
            for a, b, aa, bb in boxes:
                if x < aa + 12 and a < xx + 12 and y < bb + 12 and b < yy + 12:
                    x, y, xx, yy = min(x, a), min(y, b), max(xx, aa), max(yy, bb)
                else:
                    remaining.append((a, b, aa, bb))
            boxes = remaining + [(x, y, xx, yy)]
        for a, b, c, d in protected.values():
            cancel()
            others = []
            for x, y, xx, yy in boxes:
                if x < c + 12 and a < xx + 12 and y < d + 12 and b < yy + 12:
                    a, b, c, d = min(a, x), min(b, y), max(c, xx), max(d, yy)
                else:
                    others.append((x, y, xx, yy))
            boxes = others + [(a, b, c, d)]
            if len(boxes) > 128:
                raise VisionLimit("graphic crop limit")
        if len(boxes) > 128:
            raise VisionLimit("graphic crop limit")
        result = []
        for index, (x, y, xx, yy) in enumerate(boxes):
            cancel()
            if not protected and (xx - x < 24 or yy - y < 24):
                continue
            box = (
                max(0, x - 2),
                max(0, y - 2),
                min(cleaned.width, xx + 2),
                min(cleaned.height, yy + 2),
            )
            left, right = (
                box[0] / cleaned.width * dimensions[0],
                box[2] / cleaned.width * dimensions[0],
            )
            bottom, top = (
                dimensions[1] * (1 - box[3] / cleaned.height),
                dimensions[1] * (1 - box[1] / cleaned.height),
            )
            with cleaned.crop(box) as crop:
                if (
                    promote
                    and not any(
                        i != index and b < yy and d > y
                        for i, (_, b, _, d) in enumerate(boxes)
                    )
                    and promote(crop, (left, bottom, right, top))
                ):
                    continue
                stream = BytesIO()
                crop.save(stream, "PNG")
            result.append(
                (
                    left,
                    bottom,
                    right,
                    top,
                    w.Picture(
                        store.add(stream.getvalue()),
                        right - left,
                        top - bottom,
                        position=(left, dimensions[1] - top),
                    ),
                )
            )
        return tuple(result)
    finally:
        cleaned.close()


def recognize_page(
    image, dimensions, native, analysis, runtime, store, cancel, *, native_segments=()
):
    """Batch candidate regions, then feed word geometry to the document layout engine."""
    if (
        len(analysis.regions) > 96
        or sum((r.box[2] - r.box[0]) * (r.box[3] - r.box[1]) for r in analysis.regions)
        > 40_000_000
    ):
        raise VisionLimit("retained region pixel limit")
    sx, sy = image.width / dimensions[0], image.height / dimensions[1]
    digital_boxes = [
        (
            g.left * sx,
            (dimensions[1] - g.top) * sy,
            g.right * sx,
            (dimensions[1] - g.bottom) * sy,
        )
        for g in native
    ]
    crops, regions = [], []
    seconds = 0.0
    peak = 0
    try:
        for region in analysis.regions:
            cancel()
            crop = image.crop(region.box).convert("L")
            draw = ImageDraw.Draw(crop)
            x, y, xx, yy = region.box
            for a, b, aa, bb in digital_boxes:
                if a < xx and aa > x and b < yy and bb > y:
                    draw.rectangle(
                        (a - x - 2, b - y - 2, aa - x + 2, bb - y + 2), fill="white"
                    )
            if analysis.inverted:
                replacement = ImageOps.invert(crop)
                crop.close()
                crop = replacement
            crops.append(crop)
            regions.append(region)
        if not crops:
            return Recognition((), (), (), 0, False, 0, 0, 0)
        # Overlapping candidates never multiply the bounded page raster budget.
        batches = [[] for _ in crops]
        windows_rows = {}
        font = _font()
        engine = "tesseract"
        windows_method = getattr(runtime, "recognize_windows", None)
        windows = (
            windows_method(image, digital_boxes, cancel=cancel)
            if callable(windows_method)
            else None
        )
        if isinstance(windows, OcrBatch):
            engine = "windows-ocr"
            seconds += windows.seconds
            peak = max(peak, windows.peak_memory_bytes)
            for word in windows.pages[0]:
                cancel()
                area = max(1, word.width * word.height)
                choices = []
                for number, region in enumerate(regions):
                    x, y, xx, yy = region.box
                    overlap = max(
                        0, min(xx, word.left + word.width) - max(x, word.left)
                    ) * max(0, min(yy, word.top + word.height) - max(y, word.top))
                    if overlap / area >= 0.5:
                        choices.append((overlap / area, not region.vertical, number))
                if choices:
                    number = max(choices)[2]
                    x, y, _, _ = regions[number].box
                    batches[number].append(
                        replace(word, left=word.left - x, top=word.top - y)
                    )
                    windows_rows.setdefault(word.line, []).append(word)
        windows_baselines = {
            key: median(word.top + word.height for word in row)
            for key, row in windows_rows.items()
        }
        windows_sizes = {}
        for key, row in windows_rows.items():
            widths = [
                word.width / sx / (font.getlength(word.text) / 100)
                for word in row
                if font is not None
                and len(word.text) >= 3
                and font.getlength(word.text) > 0
            ]
            if widths:
                windows_sizes[key] = min(
                    median(widths), median(word.height / sy for word in row) * 1.65
                )
        missing = [
            number for number, words in enumerate(batches) if not _accepted(words)
        ]
        start = 0
        while start < len(missing):
            end, pixels = start, 0
            while (
                end < len(missing)
                and pixels + crops[missing[end]].width * crops[missing[end]].height
                <= 20_000_000
            ):
                pixels += crops[missing[end]].width * crops[missing[end]].height
                end += 1
            if end == start:
                raise VisionLimit("recognition pixel limit")
            selected_crops = [crops[number] for number in missing[start:end]]
            # One-line segmentation only for a batch of low, wide strips.
            # Tall blocks and multi-column scans keep their regional layout.
            line_only = all(
                im.height <= 120 and im.width > im.height * 6 for im in selected_crops
            )
            batch = runtime.recognize(
                selected_crops, psm=7 if line_only else 6, cancel=cancel
            )
            if isinstance(windows, OcrBatch):
                engine = "windows-ocr+tesseract"
            for number, words in zip(missing[start:end], batch.pages):
                batches[number] = words
            seconds += batch.seconds
            peak = max(peak, batch.peak_memory_bytes)
            start = end
        chars, erased, seen = [], [], []
        review = False
        rotated_trials = 0
        for number, (region, crop, initial) in enumerate(zip(regions, crops, batches)):
            cancel()
            words, angle = initial, 0
            if (
                region.vertical
                and rotated_trials < 8
                and crop.width * crop.height < 4_000_000
            ):
                rotated_trials += 1
                variants = [
                    crop.rotate(a, expand=True, fillcolor=255) for a in (90, 180, 270)
                ]
                try:
                    factors = []
                    large_card = region.vertical and max(crop.size) > 1800
                    for variant in variants:
                        original_width = variant.width
                        if large_card:
                            variant.thumbnail((1200, 1200))
                        factors.append(original_width / variant.width)
                    try:
                        trial = runtime.recognize(
                            variants,
                            family="best" if large_card else "fast",
                            cancel=cancel,
                        )
                    except OcrUnavailable:
                        trial = runtime.recognize(variants, cancel=cancel)
                    seconds += trial.seconds
                    peak = max(peak, trial.peak_memory_bytes)
                    pages = [
                        tuple(
                            replace(
                                word,
                                left=word.left * factor,
                                top=word.top * factor,
                                width=word.width * factor,
                                height=word.height * factor,
                            )
                            for word in page
                        )
                        for page, factor in zip(trial.pages, factors)
                    ]
                    choices = [(words, 0)] + [
                        (page, a)
                        for page, a in zip(pages, (90, 180, 270))
                        if _accepted(page)
                    ]
                    selected, rotation = max(choices, key=lambda item: _score(item[0]))
                    if (
                        _accepted(selected)
                        and _score(selected) > _score(words) * 1.35 + 60
                    ):
                        words, angle = selected, rotation
                finally:
                    for variant in variants:
                        variant.close()
            if not _accepted(words):
                review = True
                continue
            by_line = {}
            for word in words:
                by_line.setdefault((word.block, word.paragraph, word.line), []).append(
                    word
                )
            valid_lines = {key for key, row in by_line.items() if _accepted(row)}
            if len(valid_lines) < len(by_line):
                review = True
            words = tuple(
                word
                for word in words
                if (word.block, word.paragraph, word.line) in valid_lines
                and _text_token(word.text)
            )
            if not words:
                continue
            review |= angle != 0 or any(
                word.confidence is None or word.confidence < 75 for word in words
            )
            x, y, xx, yy = region.box
            rw, rh = (crop.height, crop.width) if angle in (90, 270) else crop.size
            # Rotated cards become horizontal editable text in their own region.
            mx, my = (xx - x) / rw / sx, (yy - y) / rh / sy
            line_sizes, line_bottoms, line_heights = {}, {}, {}
            for word in words:
                key = word.block, word.paragraph, word.line
                baseline = (
                    windows_baselines[word.line] - y
                    if word.confidence is None and word.line in windows_baselines
                    else word.top + word.height
                )
                line_bottoms.setdefault(key, []).append(baseline)
                line_heights.setdefault(key, []).append(word.height * my)
                if (
                    font is not None
                    and len(word.text) >= 3
                    and (word.confidence is None or word.confidence >= 60)
                ):
                    advance = font.getlength(word.text) / 100
                    if advance > 0:
                        line_sizes.setdefault(key, []).append(word.width * mx / advance)
            for word in words:
                cancel()
                text = w.safe_text(unicodedata.normalize("NFC", word.text)).strip()
                if not text or (word.confidence is not None and word.confidence < 35):
                    review = True
                    continue
                if set(text) <= set("|_~"):
                    # Isolated rules/frame edges are not recovered prose.
                    review = True
                    continue
                source_box = _inverse_box(
                    (
                        word.left,
                        word.top,
                        word.left + word.width,
                        word.top + word.height,
                    ),
                    angle,
                    crop.width,
                    crop.height,
                )
                a, b, aa, bb = source_box
                source_box = (x + a, y + b, x + aa, y + bb)
                duplicate = False
                for index, (previous, box) in enumerate(seen):
                    if index % 64 == 0:
                        cancel()
                    if previous.casefold() != text.casefold():
                        continue
                    overlap = max(
                        0, min(box[2], source_box[2]) - max(box[0], source_box[0])
                    ) * max(0, min(box[3], source_box[3]) - max(box[1], source_box[1]))
                    area = max(
                        1,
                        (source_box[2] - source_box[0])
                        * (source_box[3] - source_box[1]),
                    )
                    if overlap / area > 0.5:
                        duplicate = True
                        break
                if duplicate:
                    continue
                seen.append((text, source_box))
                erased.append(source_box)
                key = word.block, word.paragraph, word.line
                size = (
                    median(line_sizes[key])
                    if key in line_sizes
                    else word.height * my * 1.2
                )
                if word.confidence is None and word.line in windows_sizes:
                    size = windows_sizes[word.line]
                # Sparse/artifact-joined word boxes can be much too wide.
                # Their width must not turn a 5 pt-high worksheet line into
                # 18 pt text and force unrelated questions onto extra pages.
                height_limit = median(line_heights[key]) * 1.65
                review |= size > height_limit * 1.1
                size = min(size, height_limit)
                size = max(6, min(72, round(size * 2) / 2))
                left, right = (
                    x / sx + word.left * mx,
                    x / sx + (word.left + word.width) * mx,
                )
                top = dimensions[1] - y / sy - word.top * my
                bottom = top - word.height * my
                baseline = dimensions[1] - y / sy - median(line_bottoms[key]) * my
                chars.append(
                    layout.Glyph(
                        text,
                        left,
                        bottom,
                        right,
                        top,
                        baseline,
                        w.Run(text, size),
                        True,
                        -(number + 1),
                    )
                )
        segments = tuple(
            (a / sx, dimensions[1] - b / sy, aa / sx, dimensions[1] - bb / sy)
            for a, b, aa, bb in analysis.segments
        )

        def limit_grid(valid):
            if not valid:
                raise VisionLimit("recovered table limit")

        tables, _ = layout.ruled_tables(
            segments, list(native) + chars, cancel, limit_grid
        )
        # A number line, answer rule or diagram stays graphical. Erase only
        # dividers for tables actually recoverable by the shared table engine.
        # The ends of a rule can extend beyond the centre of the intersecting
        # divider. The tolerance is in analysis pixels, not fixed page units.
        dx = max(2, 5 / (sx * analysis.scale))
        dy = max(2, 5 / (sy * analysis.scale))
        grids = []
        table_segments = set()
        for left, bottom, right, top, _ in tables:
            cancel()
            members = {
                i
                for i, g in enumerate(chars)
                if left - 1 <= (g.left + g.right) / 2 <= right + 1
                and bottom - 1 <= (g.top + g.bottom) / 2 <= top + 1
            }
            rules = {
                pixel
                for pixel, segment in zip(analysis.segments, segments)
                if left - dx
                <= min(segment[0], segment[2])
                <= max(segment[0], segment[2])
                <= right + dx
                and bottom - dy
                <= min(segment[1], segment[3])
                <= max(segment[1], segment[3])
                <= top + dy
            }
            grids.append((members, rules))
            table_segments.update(rules)
        retained = set()
        protected = {}
        frames = []

        def promote(crop, bounds):
            # Native table rules are hidden from OCR on mixed pages. Leave
            # their labels to the combined table pass, never emit them twice.
            if any(
                max(y, t) > bounds[1] and min(y, t) < bounds[3]
                for _, y, _, t in native_segments
            ):
                return None
            frame = _labeled_frame(crop, bounds, chars, protected, native, tables)
            if frame:
                frames.append(frame)
            return frame

        graphics = (
            _graphics(
                image,
                erased,
                sorted(table_segments),
                dimensions,
                store,
                cancel,
                protected,
                grids=grids,
                retained=retained,
                promote=promote,
            )
            if chars
            else ()
        )
        if protected:
            review = True
            chars = [g for i, g in enumerate(chars) if i not in protected]
            segments = tuple(
                s
                for s, rule in zip(segments, analysis.segments)
                if rule not in retained
            )
        return Recognition(
            tuple(chars),
            graphics,
            segments,
            len(chars),
            review,
            seconds,
            peak,
            len(regions),
            engine,
            len(protected),
            tuple(frames),
        )
    finally:
        for crop in crops:
            crop.close()


def recover_layer(image, dimensions, hidden, cancel):
    """Accept only an aligned, paper-backed layer on a searchable scan.

    Require actual ink in the character boxes and clear margins around every
    line. Do not erase anything until the entire layer passes the checks.
    """
    # Ink overlap cannot establish which digit was actually printed. For
    # numeric material rely on the visible scan instead of the hidden values.
    if not 8 <= len(hidden) <= 10000 or any(g.text.isnumeric() for g in hidden):
        return False
    sx, sy = image.width / dimensions[0], image.height / dimensions[1]
    boxes = []
    area = 0
    for line in layout.reading_lines(hidden):
        cancel()
        a, b = int(line.left * sx) - 3, int((dimensions[1] - line.top) * sy) - 3
        c, d = int(line.right * sx) + 3, int((dimensions[1] - line.bottom) * sy) + 3
        if not (0 <= a < c < image.width and 0 <= b < d < image.height):
            return False
        paper = _paper(image, (a, b, c, d))
        if not paper:
            return False
        boxes.append(((a, b, c, d), paper))
        hits = letters = 0
        for glyph in line.glyphs:
            cancel()
            if not glyph.text.isalnum():
                continue
            letters += 1
            x, y = int(glyph.left * sx), int((dimensions[1] - glyph.top) * sy)
            r, t = int(glyph.right * sx), int((dimensions[1] - glyph.bottom) * sy)
            area += max(0, r - x) * max(0, t - y)
            if r <= x or t <= y or area > image.width * image.height:
                return False
            with image.crop((x, y, r, t)) as ink:
                hits += all(
                    low < 140 and high > 190 for low, high in ink.getextrema()[:3]
                )
        if not letters or hits < letters * 0.9:
            return False
    draw = ImageDraw.Draw(image)
    for box, paper in boxes:
        draw.rectangle(box, fill=paper)
    return True


def analyze_page(image, dimensions, chars, cancel):
    sx, sy = image.width / dimensions[0], image.height / dimensions[1]
    boxes = [
        (
            g.left * sx,
            (dimensions[1] - g.top) * sy,
            g.right * sx,
            (dimensions[1] - g.bottom) * sy,
        )
        for g in chars
    ]
    return analyze(image, boxes, cancel=cancel)
