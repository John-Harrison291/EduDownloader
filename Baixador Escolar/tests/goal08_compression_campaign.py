"""Campanha local de compressão. Não inclui fotos, originais escolares ou dados de perfil."""

from __future__ import annotations

import argparse
from contextlib import ExitStack, closing
from hashlib import file_digest
from io import BytesIO
import json
import math
from statistics import median
from pathlib import Path
import subprocess
import sys
import time

from PIL import Image, ImageDraw, ImageFont, ImageChops, ImageStat
from pypdf import PdfReader, PdfWriter
from pypdf.generic import (
    NameObject as Name,
    NumberObject,
    StreamObject,
    DictionaryObject,
)
from pdf_tools import PdfToolsService, InvalidPdfError
from tests.goal08_campaign import exercises, memory, raster


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").digest()


def photo(writer, image, quality):
    data = BytesIO()
    image.save(data, format="JPEG", quality=quality, optimize=True, subsampling=0)
    obj = StreamObject()
    obj.set_data(data.getvalue())
    obj.update(
        {
            Name("/Type"): Name("/XObject"),
            Name("/Subtype"): Name("/Image"),
            Name("/Width"): NumberObject(image.width),
            Name("/Height"): NumberObject(image.height),
            Name("/BitsPerComponent"): NumberObject(8),
            Name("/ColorSpace"): Name("/DeviceRGB"),
            Name("/Filter"): Name("/DCTDecode"),
        }
    )
    return writer._add_object(obj)


def put_image(writer, page, ref, width, x, y, *, clip=False, rotate=False):
    obj = ref.get_object()
    h = width * obj["/Height"] / obj["/Width"]
    objects = DictionaryObject({Name("/Foto"): ref})
    page["/Resources"][Name("/XObject")] = objects
    matrix = f"{width} 0 0 {h:.5f} {x} {y}"
    if rotate:
        matrix = f"0 {width} {-h:.5f} 0 {x + h:.5f} {y}"
    mask = f"{x} {y} {width / 2} {h} re W n " if clip else ""
    commands = page.get_contents()
    contents = StreamObject()
    base = commands.get_data() if commands is not None else b""
    base = b"\n".join(line for line in base.splitlines() if b"/F 98 Tf" not in line)
    contents.set_data(base + f"\nq {mask}{matrix} cm /Foto Do Q\n".encode())
    page[Name("/Contents")] = writer._add_object(contents.flate_encode())


def prepare(out, photos, large):
    out.mkdir()
    exercises(out)
    sheets = out / "fichas.pdf"
    cases = (
        "fotografias",
        "misto",
        "otimizado",
        "compartilhada",
        "dois-usos",
        "recorte",
        "legenda",
        "rotulo",
        "digitalizacao",
        "miniatura",
        "atividade",
        "duplicada",
        "tracos",
    )
    with PdfReader(sheets) as reader:
        for name in cases:
            with PdfWriter() as writer:
                shared = None
                count = (
                    3
                    if name in ("fotografias", "misto")
                    else 2
                    if name
                    in ("compartilhada", "dois-usos", "digitalizacao", "duplicada")
                    else 1
                )
                for i in range(count):
                    if name == "digitalizacao":
                        with raster(sheets, i, 220 / 72) as scan:
                            ref = photo(writer, scan, 84)
                        page = writer.add_blank_page(595, 842)
                        put_image(writer, page, ref, 595, 0, 0)
                        continue
                    page = writer.add_page(reader.pages[i])
                    if name == "atividade":
                        page.compress_content_streams()
                        continue
                    if name == "miniatura":
                        # Detalhe de uma digitalização em alta resolução, com texto e linhas.
                        with raster(sheets, 1, 240 / 72) as scan:
                            with scan.crop((110, 1935, 1850, 2610)) as detail:
                                ref = photo(writer, detail, 92)
                        put_image(writer, page, ref, 195, 335, 660)
                        continue
                    path = (
                        photos[i]
                        if name == "fotografias"
                        else large[0 if name == "duplicada" else i]
                    )
                    if shared is None:
                        with Image.open(path) as src, src.convert("RGB") as art:
                            if name == "fotografias":
                                art.thumbnail((512, 512))
                            else:
                                art.thumbnail(
                                    (900 if name == "otimizado" else 2100, 1600),
                                    Image.Resampling.LANCZOS,
                                )
                            if name in ("legenda", "rotulo", "tracos") and art.size != (
                                2100,
                                1313,
                            ):
                                raise ValueError(
                                    "Use uma paisagem 16:10 que resulte em 2100 × 1313 px para calibrar os recortes."
                                )
                            if name == "legenda":
                                font = ImageFont.truetype(
                                    "ui_qt/fonts/NunitoSans[YTLC,opsz,wdth,wght].ttf",
                                    24,
                                )
                                draw = ImageDraw.Draw(art)
                                draw.rectangle((64, 66, 770, 118), fill="white")
                                draw.text(
                                    (80, 76),
                                    "Amostra 18   ·   0,25 / 0,75   ·   8,6 °C   ·   24,01",
                                    fill="black",
                                    font=font,
                                )
                            if name == "rotulo":
                                font = ImageFont.truetype(
                                    "ui_qt/fonts/NunitoSans[YTLC,opsz,wdth,wght].ttf",
                                    28,
                                )
                                draw = ImageDraw.Draw(art)
                                draw.text(
                                    (160, 125), "38,6 / 36,8", fill="#7c8084", font=font
                                )
                                draw.line((160, 166, 320, 166), fill="#686d72", width=2)
                            if name == "tracos":
                                # Duas séries e marcas finas sobre a fotografia, sem texto PDF.
                                font = ImageFont.truetype(
                                    "ui_qt/fonts/NunitoSans[YTLC,opsz,wdth,wght].ttf",
                                    34,
                                )
                                draw = ImageDraw.Draw(art)
                                for y, color, label in (
                                    (80, "#b78060", "A   1,8"),
                                    (135, "#367889", "B   1,6"),
                                ):
                                    draw.text((100, y), label, fill=color, font=font)
                                    draw.line(
                                        (240, y + 23, 420, y + 23), fill=color, width=2
                                    )
                                    for tick in range(240, 421, 30):
                                        draw.line(
                                            (tick, y + 16, tick, y + 30),
                                            fill=color,
                                            width=2,
                                        )
                            ref = photo(writer, art, 83 if name == "otimizado" else 95)
                        if name in ("compartilhada", "dois-usos"):
                            shared = ref
                    else:
                        ref = shared
                    width = (
                        54
                        if name == "fotografias"
                        else 504
                        if name == "compartilhada" and i
                        else 142
                        if name == "dois-usos" and i
                        else 270
                    )
                    if width == 504:
                        page = writer.pages[i]
                        # Página de abertura com a mesma foto usada antes em tamanho menor.
                        page[Name("/Contents")] = writer._add_object(_title())
                        put_image(writer, page, ref, width, 45, 290)
                    else:
                        put_image(
                            writer,
                            page,
                            ref,
                            width,
                            302 if width > 100 else 470,
                            623,
                            clip=name == "recorte",
                            rotate=name == "dois-usos" and i == 1,
                        )
                writer.compress_identical_objects(
                    remove_duplicates=False, remove_unreferenced=True
                )
                path = out / (name + ".pdf")
                writer.write(path)
            with PdfReader(path) as check:
                assert len(check.pages) == count
                for i, page in enumerate(check.pages):
                    text = page.extract_text()
                    if name == "digitalizacao":
                        assert not text.strip() and len(page.images) == 1
                    elif name == "compartilhada" and i:
                        assert "Observe a figura" in text
                    else:
                        assert all(
                            part in text
                            for part in (
                                "Leitura de dados",
                                "2,25 + 0,75",
                                "3/4",
                                "Grupo e justificativa",
                            )
                        )
                        assert b"0.35 w" in page.get_contents().get_data()
                    assert len(page.images) == int(name != "atividade")
                    if name != "atividade":
                        assert (
                            page["/Resources"]["/XObject"]["/Foto"]["/Filter"]
                            == "/DCTDecode"
                        )

    manifest = {
        f"{stem}.pdf": digest(out / f"{stem}.pdf").hex() for stem in ("fichas", *cases)
    }
    (out / "gerados.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")


def _title():
    content = StreamObject()
    content.set_data(b"BT /F 18 Tf 45 700 Td (Observe a figura ampliada.) Tj ET")
    return content.flate_encode()


# Ensaio restrito às fichas geradas acima. Não é um interpretador de PDFs gerais.
def uses(writer):
    inventory = {}
    for page in writer.pages:
        resources = page["/Resources"]
        if (
            set(resources) - {"/Font", "/XObject"}
            or "/Annots" in page
            or "/Group" in page
            or page.get("/UserUnit", 1) != 1
            or page.cropbox != page.mediabox
        ):
            return {}
        objects = resources.get("/XObject", {})
        if not objects:
            continue
        if set(objects) != {"/Foto"}:
            return {}
        image = objects["/Foto"]
        if (
            image.get("/Subtype") != "/Image"
            or image.get("/Filter") != "/DCTDecode"
            or image.get("/ColorSpace") != "/DeviceRGB"
            or image.get("/BitsPerComponent") != 8
            or set(image)
            - {
                "/Type",
                "/Subtype",
                "/Width",
                "/Height",
                "/ColorSpace",
                "/BitsPerComponent",
                "/Filter",
            }
        ):
            return {}
        # As matrizes do gerador ficam em um único q cm Do Q, sem aninhamento.
        ops = page.get_contents().operations
        if [
            op
            for _, op in ops
            if op in {b"q", b"cm", b"Do", b"Q", b"W", b"W*", b"gs", b"INLINE IMAGE"}
        ] != [b"q", b"cm", b"Do", b"Q"]:
            return {}
        if [op for _, op in ops[-4:]] != [b"q", b"cm", b"Do", b"Q"] or ops[-2][0] != [
            "/Foto"
        ]:
            return {}
        a, b, c, d, _, _ = map(float, ops[-3][0])
        if (a * d - b * c) == 0 or a * c + b * d != 0:
            return {}
        ppi = min(
            72 * image["/Width"] / math.hypot(a, b),
            72 * image["/Height"] / math.hypot(c, d),
        )
        number = image.indirect_reference.idnum
        inventory.setdefault(number, []).append((objects, ppi))
    return inventory


def encode(raw, ppi, variant):
    if ppi < 500 or len(raw._data) > 8 * 1024**2:
        return None
    with Image.open(BytesIO(raw._data), formats=("JPEG",)) as source:
        if (
            source.size != (raw["/Width"], raw["/Height"])
            or source.mode != "RGB"
            or source.width * source.height > 6_000_000
            or set(source.info) & {"icc_profile", "exif", "progressive", "adobe"}
        ):
            return None
        # Filtrar imagens quase monocromáticas, documentos de fundo branco e artes simples.
        with (
            source.resize((256, 256)) as sample,
            sample.convert("HSV") as hsv,
            sample.convert("L") as luma,
        ):
            saturation = ImageStat.Stat(hsv).mean[1]
            whites = sum(luma.histogram()[238:]) / (256 * 256)
            texture = ImageStat.Stat(
                ImageChops.difference(luma, ImageChops.offset(luma, 1, 0))
            ).mean[0]
            if saturation < 20 or whites > 0.3 or luma.entropy() < 5.0:
                return None
        goal, quality = (420, 95) if texture > 10 else (360, 91)
        scale = goal / ppi if variant == "reduzir" else 1
        size = tuple(math.ceil(v * scale) for v in source.size)
        data = BytesIO()
        with source.resize(size, Image.Resampling.LANCZOS) as reduced:
            reduced.save(
                data, format="JPEG", quality=quality, subsampling=0, optimize=True
            )
        if len(data.getvalue()) >= len(raw._data) * 0.9:
            return None
        stream = StreamObject()
        stream.update(raw)
        stream[Name("/Width")] = NumberObject(size[0])
        stream[Name("/Height")] = NumberObject(size[1])
        stream.set_data(data.getvalue())
        return stream, dict(ppi=round(ppi, 2), tamanho=size, qualidade=quality)


def trial(src, dst, variant):
    """Só no laboratório, depois da tentativa real sem perdas e fora do aplicativo."""
    with PdfReader(src) as reader, closing(PdfWriter(clone_from=reader)) as writer:
        assert len(writer.pages) == len(reader.pages) > 0
        results = []
        for entries in uses(writer).values():
            answer = encode(
                entries[0][0]["/Foto"], min(ppi for _, ppi in entries), variant
            )
            if answer is None:
                continue
            stream, details = answer
            results.append(details)
            ref = writer._add_object(stream)
            for objects, _ in entries:
                objects[Name("/Foto")] = ref
        if results:
            writer.compress_identical_objects(
                remove_duplicates=False, remove_unreferenced=True
            )
            with BytesIO() as candidate:
                writer.write(candidate)
                if candidate.tell() >= src.stat().st_size * 0.92:
                    return []
                with dst.open("xb") as handle:
                    handle.write(candidate.getbuffer())
        return results


def measure(src, dst, variant):
    source_hash = digest(src)
    if variant:
        generated = json.loads(
            (src.parent / "gerados.json").read_text(encoding="utf-8")
        )
        if generated.get(src.name) != source_hash.hex() or dst.name.startswith(
            "escolar-"
        ):
            raise ValueError("Os ensaios com perdas são exclusivos do corpus gerado.")
    size = src.stat().st_size
    service = PdfToolsService()
    start = memory()
    clock = time.perf_counter()
    cpu = time.process_time()
    details = []
    try:
        result = service.compress(src, dst)
        mode = "sem perdas" if result.output_path else "sem copia"
        assert bool(result.output_path) == dst.is_file()
        if variant and not result.output_path:
            details = trial(src, dst, variant)
            if details:
                mode = "ensaio"
                assert dst.stat().st_size < size * 0.92
    except InvalidPdfError as exc:
        if "ações automáticas ou anexos" not in str(exc) or not dst.name.startswith(
            "escolar-"
        ):
            raise
        with PdfReader(src) as check:
            if "/AF" not in check.root_object:
                raise
        mode = "recusado"
        assert not dst.exists()
    elapsed = time.perf_counter() - clock
    cpu = time.process_time() - cpu
    peak = memory()
    end = dst.stat().st_size if dst.exists() else size
    assert digest(src) == source_hash
    return dict(
        fotos=details,
        antes=size,
        depois=end,
        economia=round((size - end) * 100 / size, 2),
        modo=mode,
        tempo_s=round(elapsed, 4),
        cpu_s=round(cpu, 4),
        pico_inicial_mib=start,
        pico_mib=peak,
    )


def cases(files, private):
    generated = json.loads((files / "gerados.json").read_text(encoding="utf-8"))
    paths = sorted(files.glob("*.pdf"))
    assert sorted(generated) == [p.name for p in paths]
    for path in paths:
        assert generated[path.name] == digest(path).hex()
        yield path.stem, path
    if private:
        for ordinal, path in enumerate(sorted(private.glob("*.pdf")), 1):
            yield f"escolar-{ordinal}", path


def bench(files, folder, private, variant):
    if private and variant:
        raise ValueError("Originais privados só participam da referência sem perdas.")
    folder.mkdir()
    report = {}
    for name, path in cases(files, private):
        assert name not in report
        destination = folder / "restrito" if name.startswith("escolar-") else folder
        destination.mkdir(exist_ok=True)
        target = destination / (name + ".pdf")
        results = []
        before = digest(path)
        for i in range(2):
            location = target if i == 0 else destination / (name + "-2.pdf")
            call = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    "-m",
                    "tests.goal08_compression_campaign",
                    "medir",
                    str(path),
                    str(location),
                    *(["--trial", variant] if variant else []),
                ],
                capture_output=True,
                check=False,
            )
            if call.returncode:
                if not name.startswith("escolar-"):
                    print(call.stderr.decode(errors="replace")[-600:])
                raise RuntimeError("Falha ao medir " + name)
            results.append(json.loads(call.stdout))
        assert digest(path) == before
        assert results[0]["modo"] == results[1]["modo"]
        if target.is_file():
            assert digest(target) == digest(location)
        if name == "misto" and variant == "reduzir":
            assert results[0]["modo"] == "ensaio"
        if name in ("fichas", "duplicada"):
            assert results[0]["modo"] == "sem perdas"
        if name in (
            "recorte",
            "miniatura",
            "compartilhada",
            "digitalizacao",
            "otimizado",
            "atividade",
        ):
            assert results[0]["modo"] == "sem copia"
        report[name] = results
        (folder / "medidas.json").write_text(
            json.dumps(report, indent=2), encoding="utf-8"
        )
        print(name, results[0], flush=True)


def extremes(photo1, photo2):
    """Compara o JPEG original e a alternativa restaurada ao tamanho de origem."""
    with (
        Image.open(BytesIO(photo1._data)) as original,
        Image.open(BytesIO(photo2._data)) as alternative,
    ):
        with alternative.resize(original.size, Image.Resampling.LANCZOS) as restored:
            difference = ImageChops.difference(original, restored)
            return dict(
                max_rgb=max(v[1] for v in difference.getextrema()),
                erro_rgb=round(sum(ImageStat.Stat(difference).mean) / 3, 3),
            )


def bounds(page):
    return (
        list(page.mediabox),
        list(page.cropbox),
        page.rotation,
        page.get("/UserUnit", 1),
    )


def contrast(crop):
    """Mediana do contraste local nos 78 pixels centrais da linha do rótulo."""
    with crop.convert("L") as gray:
        values = []
        for x in range(90, 168):
            background = (gray.getpixel((x, 85)) + gray.getpixel((x, 93))) / 2
            stroke = min(gray.getpixel((x, y)) for y in range(87, 92))
            values.append(background - stroke)
        return median(values)


def region(name):
    # Retângulos em pontos a partir do canto superior esquerdo das fichas.
    if name in ("rotulo", "legenda", "tracos"):
        return 302, 842 - 623 - 270 * 1313 / 2100, 108, 29
    if name == "fotografias":
        return 467, 163, 61, 60
    if name == "miniatura":
        return 331, 103, 203, 83
    if name in ("misto", "dois-usos", "duplicada"):
        return 332, 82, 160, 107
    if name in ("digitalizacao", "atividade", "fichas"):
        return 38, 624, 348, 163
    return None


def area(name):
    x, y, w, h = region(name)
    return tuple(round(v * 300 / 72) for v in (x, y, x + w, y + h))


def image_bounds(page, dpi):
    """Limites do único Do das fichas elegíveis, incluindo o exemplo a 90°."""
    (values, op) = page.get_contents().operations[-3]
    assert op == b"cm"
    a, b, c, d, e, f = map(float, values)
    # O PDFium mapeia a página para a grade inteira do bitmap.
    sx = math.ceil(595 * dpi / 72) / 595
    sy = math.ceil(842 * dpi / 72) / 842
    corners = [
        ((x * a + y * c + e) * sx, (842 - x * b - y * d - f) * sy)
        for x, y in ((0, 0), (1, 0), (0, 1), (1, 1))
    ]
    xs, ys = zip(*corners, strict=True)
    return (
        math.floor(min(xs)),
        math.floor(min(ys)),
        math.ceil(max(xs)),
        math.ceil(max(ys)),
    )


def visual(first, second, number, dpi, folder, name, expected):
    with raster(first, number, dpi / 72) as a, raster(second, number, dpi / 72) as b:
        assert a.size == b.size
        with ImageChops.difference(a, b) as diff:
            box = diff.getbbox()
            if expected is not None:
                assert box and box[0] >= expected[0] and box[1] >= expected[1]
                assert box[2] <= expected[2] and box[3] <= expected[3]
            else:
                assert not box
            peak = max(v[1] for v in diff.getextrema())
            mean = round(sum(ImageStat.Stat(diff).mean) / 3, 4)
            entry = dict(max_rgb=peak, erro_pagina=mean, regiao=box)
            if box:
                with diff.crop(box) as part:
                    entry["erro_regiao"] = round(sum(ImageStat.Stat(part).mean) / 3, 3)
        if dpi == 300 and number == 0 and region(name):
            with a.crop(area(name)) as before, b.crop(area(name)) as after:
                with Image.new(
                    "RGB", (before.width * 2 + 12, before.height), "#637280"
                ) as montage:
                    montage.paste(before)
                    montage.paste(after, (before.width + 12, 0))
                    montage.save(folder / f"{name}.png")
                with ImageChops.difference(before, after) as local:
                    entry["pico_recorte"] = max(m[1] for m in local.getextrema())
                if name == "rotulo":
                    entry["contraste_linha"] = [contrast(before), contrast(after)]
        return entry


def compare(files, folder, private):
    report = {}
    measurements = json.loads((folder / "medidas.json").read_text(encoding="utf-8"))
    output = folder / "recortes"
    output.mkdir(exist_ok=True)
    for name, path in cases(files, private):
        info = measurements[name][0]
        restricted = name.startswith("escolar-")
        target = (folder / "restrito" if restricted else folder) / (name + ".pdf")
        changed = info["modo"] == "ensaio"
        pair = target.exists()
        assert pair == (info["modo"] in ("sem perdas", "ensaio"))
        assert path.stat().st_size == info["antes"]
        if pair:
            assert target.stat().st_size == info["depois"]
        before = digest(path)
        data = dict(saida=pair, paginas=[])
        report[name] = data
        if info["modo"] == "recusado":
            data["recusado"] = True
            continue
        with ExitStack() as stack:
            a = stack.enter_context(PdfReader(path))
            b = stack.enter_context(PdfReader(target)) if pair else None
            if pair:
                assert len(a.pages) == len(b.pages) > 0
            for index, p in enumerate(a.pages):
                text = p.extract_text()
                props = dict(caracteres=len(text), medidas=list(map(float, p.mediabox)))
                data["paginas"].append(props)
                if not pair:
                    if (
                        not restricted
                        and index == 0
                        and name in ("atividade", "digitalizacao", "miniatura")
                    ):
                        with (
                            raster(path, 0, 300 / 72) as original,
                            original.crop(area(name)) as control,
                        ):
                            control.save(output / f"original-{name}.png")
                    continue
                q = b.pages[index]
                assert text == q.extract_text() and bounds(p) == bounds(q)
                assert p.get_contents().get_data() == q.get_contents().get_data()
                props.update(texto_identico=True, conteudo_identico=True)
                altered = False
                if changed or name == "duplicada":
                    image1 = p["/Resources"]["/XObject"]["/Foto"]
                    image2 = q["/Resources"]["/XObject"]["/Foto"]
                    props["jpeg"] = extremes(image1, image2)
                    altered = (
                        any(image1[k] != image2[k] for k in ("/Width", "/Height"))
                        or image1._data != image2._data
                    )
                    if name in ("legenda", "rotulo", "tracos"):
                        assert (image1["/Width"], image1["/Height"]) == (2100, 1313)
                        values, op = p.get_contents().operations[-3]
                        assert op == b"cm" and list(map(float, values)) == [
                            270,
                            0,
                            0,
                            168.81429,
                            302,
                            623,
                        ]
                    if not changed:
                        assert not altered
                    if index and name in ("duplicada", "dois-usos"):
                        first = b.pages[0]["/Resources"]["/XObject"]["/Foto"]
                        assert image2.indirect_reference == first.indirect_reference
                for dpi in (150, 300):
                    expected = image_bounds(p, dpi) if altered else None
                    props[str(dpi)] = visual(
                        path, target, index, dpi, output, name, expected
                    )
        assert before == digest(path)
        if changed:
            assert any(page["300"]["regiao"] for page in data["paginas"])
        print(name, len(data["paginas"]), flush=True)
    assert set(measurements) == set(report)
    (folder / "verificacao.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("preparar", "medir", "campanha", "comparar"))
    parser.add_argument("source", type=Path)
    parser.add_argument("target", nargs="?", type=Path)
    parser.add_argument("--photos", type=Path, nargs=3)
    parser.add_argument("--large", type=Path, nargs=3)
    parser.add_argument("--private", type=Path)
    parser.add_argument("--trial", choices=("reduzir", "recodificar"))
    args = parser.parse_args()
    if args.mode == "preparar":
        prepare(args.source.resolve(), args.photos, args.large)
    elif args.mode == "medir":
        print(json.dumps(measure(args.source, args.target, args.trial)))
    elif args.mode == "campanha":
        bench(args.source.resolve(), args.target.resolve(), args.private, args.trial)
    else:
        compare(args.source.resolve(), args.target.resolve(), args.private)


if __name__ == "__main__":
    main()
