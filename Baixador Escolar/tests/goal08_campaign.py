"""Medição sequencial local. Rodar como módulo, em diretório privado novo."""

from __future__ import annotations
from contextlib import closing
from hashlib import sha256
from pathlib import Path
import argparse
import ctypes
import json
import time
import random

from PIL import Image, ImageChops, ImageStat, ImageDraw, ImageFont
from pypdf import PdfReader, PdfWriter
from pdfium_access import serialized_pdfium
from documents_tools import (
    DocumentConversionRequest,
    DocumentInputFormat,
    DocumentsConversionService,
)
from paths import ComponentRoots
from poster_tools import PosterRequest, PosterService, plan_poster
from print_layout import (
    PosterLayout,
    CustomGrid,
    PaperSize,
    Orientation,
    Measure,
    Size,
    millimetres_to_points,
)
from pdf_tools import PdfToolsService, Sheet
from tests.goal08_office_samples import sample_document
from tests.pdf_word_fixtures import make_pdf


def memory():
    """Pico de working set do processo até a amostra, em MiB (Windows x64)."""
    stats = (ctypes.c_size_t * 11)()
    stats[0] = ctypes.sizeof(stats)
    if not ctypes.windll.psapi.GetProcessMemoryInfo(
        ctypes.c_void_p(-1), ctypes.byref(stats), ctypes.sizeof(stats)
    ):
        raise ctypes.WinError()
    return round(stats[1] / 1024**2, 2)


def timed(report, name, call):
    t = time.perf_counter()
    cpu = time.process_time()
    value = call()
    report[name] = dict(
        seconds=round(time.perf_counter() - t, 4),
        cpu=round(time.process_time() - cpu, 4),
        peak_mib=memory(),
    )
    return value


@serialized_pdfium
def raster(path, number, scale=1):
    import pypdfium2 as pdfium

    with (
        pdfium.PdfDocument(path) as doc,
        closing(doc[number]) as page,
        closing(page.render(scale=scale)) as bitmap,
    ):
        return bitmap.to_pil().convert("RGB")


def art(src):
    im = Image.new("RGB", (2400, 1600), "#faf4de")
    d = ImageDraw.Draw(im)

    def font(n):
        return ImageFont.truetype("ui_qt/fonts/NunitoSans[YTLC,opsz,wdth,wght].ttf", n)

    for x in range(0, 2400, 80):
        d.line((x, 0, x, 1600), fill="#e1dfca", width=3)
    for y in range(0, 1600, 80):
        d.line((0, y, 2400, y), fill="#e1dfca", width=3)
    d.rounded_rectangle((100, 100, 2300, 460), 60, fill="#173b50")
    d.text((1200, 260), "Biomas do Brasil", font=font(197), fill="white", anchor="mm")
    for i, (name, color) in enumerate(
        zip(
            ["Amazônia", "Cerrado", "Caatinga", "Mata Atlântica", "Pantanal", "Pampa"],
            ["#136652", "#ad4900", "#89412a", "#215b3a", "#185887", "#725285"],
        )
    ):
        x = 100 + i % 3 * 750
        y = 520 + i // 3 * 500
        d.rounded_rectangle((x, y, x + 700, y + 450), 55, fill=color)
        d.text((x + 350, y + 323), name, font=font(91), fill="white", anchor="mm")
        for j in range(3):
            cx = x + 215 + j * 135
            d.ellipse(
                (cx - 53, y + 125 - j * 32, cx + 53, y + 231 - j * 32), fill="#ffdd89"
            )
            d.line((cx, y + 181 - j * 32, cx, y + 245), fill="#fff7df", width=12)
    im.save(src)
    im.close()


def panel_check(path, layout, report, out):
    # 2 pixels/mm. Rasterizar a folha inteira e depois remover a margem técnica.
    plan = plan_poster((2400, 1600), layout)
    factor = 25.4 * 2 / 72
    # PDFium arredonda a tela para cima. Compensar a precisão dos pontos
    # fracionários em A4 para obter exatamente 2 px/mm nos dois eixos.

    def pixels(x):
        return round(x * factor)

    def size(r):
        return pixels(r.width), pixels(r.height)

    canvas = Image.new("RGB", size(plan.panel_size), "white")
    m = pixels(plan.content_rect.x)
    w, h = size(plan.content_rect)
    overlap = pixels(layout.overlap.points)
    seams = []
    for tile in plan.tiles:
        with raster(path, tile.page_index, factor - 1e-6) as image:
            assert image.size == size(plan.page_size)
            sheet = image.crop((m, m, m + w, m + h))
        x, y = pixels(tile.panel_viewport.x), pixels(tile.panel_viewport.y)
        boxes = []
        if tile.column:
            boxes.append((0, 0, overlap, h))
        if tile.row:
            boxes.append((0, 0, w, overlap))
        for a, b, c, d in boxes:
            difference = ImageChops.difference(
                canvas.crop((x + a, y + b, x + c, y + d)), sheet.crop((a, b, c, d))
            )
            seams.append(round(sum(ImageStat.Stat(difference).mean) / 3, 4))
        canvas.paste(sheet, (x, y))
        sheet.close()
    canvas.save(out / f"reconstrucao-{layout.fit}.png")
    canvas.close()
    report["juncoes_" + layout.fit] = {
        "px_por_mm": 2,
        "erro_medio_absoluto_por_faixa_0_a_255": seams,
    }
    if not seams or max(seams) > 10:
        raise ValueError("Revisar junções")


def exercises(out):
    """Quatro fichas com números pequenos, tabela, gráfico e frações em texto."""
    from pypdf.generic import DictionaryObject, NameObject, DecodedStreamObject

    with PdfWriter() as writer:
        for i, (name, color) in enumerate(
            (
                ("Água", "0.07 0.30 0.52"),
                ("Florestas", "0.08 0.37 0.26"),
                ("Energia", "0.66 0.25 0.02"),
                ("Reciclagem", "0.33 0.20 0.52"),
            ),
            1,
        ):
            page = writer.add_blank_page(595, 842)
            face = DictionaryObject(
                {
                    NameObject("/Type"): NameObject("/Font"),
                    NameObject("/Subtype"): NameObject("/Type1"),
                    NameObject("/BaseFont"): NameObject("/Helvetica"),
                    NameObject("/Encoding"): NameObject("/WinAnsiEncoding"),
                }
            )
            page[NameObject("/Resources")] = DictionaryObject(
                {
                    NameObject("/Font"): DictionaryObject(
                        {NameObject("/F"): writer._add_object(face)}
                    )
                }
            )

            def label(x, y, n, value):
                return f"BT /F {n} Tf {x} {y} Td <{value.encode('cp1252').hex()}> Tj ET"

            commands = [
                f"{color} rg 0 608 595 234 re f",
                "1 g",
                label(45, 778, 16, f"CIÊNCIAS    /    página {i}"),
                label(45, 666, 58, name),
                label(434, 664, 98, f"0{i}"),
                "0.09 0.18 0.25 rg",
                label(45, 558, 20, "Leitura de dados"),
                label(
                    45,
                    530,
                    13,
                    "Quatro grupos responderam ao questionário. Observe as pontuações.",
                ),
                f"{color} rg",
            ]
            for j in range(4):
                points = 3 + (i * 3 + j * 5) % 12
                commands += [
                    f"45 {458 - j * 49} {points * 26} 28 re f",
                    label(457, 465 - j * 49, 14, f"{chr(65 + j)}   /   {points}"),
                ]
            commands += [
                "0.09 0.18 0.25 rg",
                label(
                    45,
                    236,
                    13,
                    "Qual é a média? Em qual grupo o resultado ficou mais próximo de 10?",
                ),
                "0.35 w 0.45 G 45 130 502 75 re S 45 167 m 547 167 l S 240 130 m 240 205 l S",
                label(56, 182, 10, "Média"),
                label(250, 182, 10, "Grupo e justificativa"),
                label(
                    45,
                    72,
                    8,
                    "Use (A + B + C + D) / 4. Verifique na calculadora se 2,25 + 0,75 = 3 e se 3/4 = 0,75.",
                ),
            ]
            data = DecodedStreamObject()
            data.set_data("\n".join(commands).encode("ascii"))
            page[NameObject("/Contents")] = writer._add_object(data)
        writer.write(out / "fichas.pdf")


def compression(out, report):
    exercises(out)
    service = PdfToolsService()
    for name in ("texto", "digitalizacao", "foto", "apostila", "otimizado", "fichas"):
        original = out / (name + ".pdf")
        target = out / (name + "-menor.pdf")
        if name == "foto":
            # Cena sintética com tons contínuos, textura e detalhes em JPEG.
            with Image.linear_gradient("L").resize((1024, 768)) as gradient:
                from PIL import ImageOps

                photo = ImageOps.colorize(gradient, "#1366a1", "#ffbf6f")
            draw = ImageDraw.Draw(photo)
            draw.ellipse((680, 346, 780, 446), fill="#fff2b7")
            draw.polygon(
                [(0, 412), (300, 235), (600, 563), (1024, 430), (1024, 768), (0, 768)],
                fill="#22554a",
            )
            with Image.frombytes(
                "RGB", photo.size, random.Random(8).randbytes(1024 * 768 * 3)
            ) as noise:
                with Image.blend(photo, noise, 0.095) as picture:
                    picture.save(original, "PDF", quality=94)
            photo.close()
        elif name == "otimizado":
            # Arquivo textual já compactado, com recursos de impressão reais.
            with PdfReader(out / "texto-menor.pdf") as reader:
                writer = PdfWriter(clone_from=reader)
                writer.write(original)
        elif name != "fichas":
            make_pdf(
                original,
                count=6,
                image=name == "apostila",
                scanned=range(6) if name == "digitalizacao" else (),
                landscape=(2,),
            )
        digest = sha256(original.read_bytes()).hexdigest()
        key = "comprimir_" + name
        result = timed(report, key, lambda: service.compress(original, target))
        data = report[key]
        data.update(
            antes=result.original_bytes,
            depois=result.final_bytes,
            paginas=result.page_count,
            publicado=target.is_file(),
        )
        assert digest == sha256(original.read_bytes()).hexdigest()
        if not result.output_path:
            assert not target.exists()
            continue
        with PdfReader(original) as a, PdfReader(target) as b:
            assert len(a.pages) == len(b.pages) == result.page_count
            for n, (src, dst) in enumerate(zip(a.pages, b.pages, strict=True)):
                assert src.extract_text() == dst.extract_text()
                with (
                    raster(original, n, 150 / 72) as before,
                    raster(target, n, 150 / 72) as after,
                ):
                    assert (
                        before.size == after.size
                        and not ImageChops.difference(before, after).getbbox()
                    )
        data["pixels_texto_identicos"] = True


def office(out, root, report):
    state = out.parent / "perfil"
    state.mkdir(exist_ok=True)
    docs = out / "office"
    docs.mkdir()
    service = DocumentsConversionService(
        temporary_parent=state,
        component_base_dir=ComponentRoots(Path.cwd(), state),
        memory_limit=1024**3,
    )
    for fmt in ("docx", "odt", "odp", "pptx", "rtf", "ods", "xlsx"):
        path = docs / f"aula-{fmt}.{fmt}"
        sample_document(path)
        req = DocumentConversionRequest(
            path,
            path.with_suffix(".pdf"),
            root,
            input_format=DocumentInputFormat(fmt.upper()),
        )
        result = timed(report, fmt, lambda: service.convert(req))
        if not result.output_path:
            raise ValueError(result.diagnostic_code)
        report[fmt].update(version=result.engine_version)
        check_document(result.output_path, report[fmt])


def check_document(path, entry):
    fmt = path.stem.split("-")[-1]
    with PdfReader(path) as reader:
        texts = [p.extract_text() for p in reader.pages]
        entry.update(
            paginas=len(texts),
            imagens=sum(len(p.images) for p in reader.pages),
            textos=texts,
        )
        assert len(texts) == (1 if fmt == "odt" else 2)
        assert "ciências 18" in texts[0].lower() and "Turma 25" in texts[-1]
        if fmt in ("odp", "pptx", "odt"):
            assert entry["imagens"] >= len(texts)
        if fmt in ("xlsx", "ods"):
            assert all("42" in t and "OMITIR" not in t for t in texts)
            assert all(p.mediabox.width > p.mediabox.height for p in reader.pages)
        with raster(path, 0, 1.5) as rendered:
            colors = rendered.getcolors(maxcolors=2000000)
            entry["pixels_verdes"] = sum(
                n for n, (r, g, b) in colors if g > r + 22 and g > b + 10
            )
            assert entry["pixels_verdes"] > 0


def materials(out, report):
    source = out / "biomas.png"
    art(source)
    for name, layout in (
        ("poster-novo", PosterLayout()),
        (
            "poster-3x2",
            PosterLayout(
                grid=CustomGrid(3, 2),
                margin=Measure(10),
                overlap=Measure(8),
                fit="cover",
                numbered=True,
                show_crop_marks=True,
            ),
        ),
        (
            "poster-60x40cm",
            PosterLayout(
                target=Size(millimetres_to_points(600), millimetres_to_points(400)),
                paper=PaperSize.A3,
            ),
        ),
        (
            "poster-200",
            PosterLayout(
                grid=CustomGrid(20, 10),
                paper=PaperSize.A4,
                orientation=Orientation.PORTRAIT,
                fit="cover",
                numbered=True,
            ),
        ),
    ):
        target = out / (name + ".pdf")
        req = PosterRequest(source, target, layout=layout)
        result = timed(report, name, lambda: PosterService().create(req))
        report[name].update(
            bytes=target.stat().st_size,
            folhas=result.page_count,
            ppi=round(result.effective_ppi.conservative, 1),
        )
        if name == "poster-3x2":
            panel_check(target, layout, report, out)
            from dataclasses import replace

            full = replace(layout, fit="contain")
            target = out / "poster-3x2-inteiro.pdf"
            PosterService().create(PosterRequest(source, target, layout=full))
            panel_check(target, full, report, out)
    compression(out, report)
    src = out / "apostila.pdf"
    PosterService().create(PosterRequest(src, out / "vetor.pdf", pdf_index=2))
    service = PdfToolsService()
    a, b = (
        service.inspect_material(out / (name + ".pdf"))
        for name in ("apostila", "texto")
    )
    service.organize(
        (Sheet(0, a, 2, 90), Sheet(1, b, 0), Sheet(2, a, 2, 180)),
        out / "organizado.pdf",
    )
    with PdfReader(out / "organizado.pdf") as reader:
        assert [page.rotation for page in reader.pages] == [90, 0, 180]
        assert [page.extract_text().splitlines()[0][-1] for page in reader.pages] == [
            "3",
            "1",
            "3",
        ]
    source = out / "aula.txt"
    source.write_text(
        "Atividade de ciências — ação 18\n\nCópia 25 °C · 你好\nMatemática ½ + ⅓ = ⅚",
        encoding="utf-8-sig",
    )
    req = DocumentConversionRequest(
        source, out / "aula.pdf", input_format=DocumentInputFormat.TXT
    )
    result = timed(report, "TXT", lambda: DocumentsConversionService().convert(req))
    with PdfReader(result.output_path) as reader:
        assert "½ + ⅓ = ⅚" in reader.pages[0].extract_text()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("--office", type=Path)
    args = parser.parse_args()
    out = args.output.resolve()
    out.mkdir()
    report = {}
    try:
        materials(out, report)
        if args.office:
            office(out, args.office.resolve(), report)
    finally:
        (out / "medicoes.json").write_text(
            json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8"
        )


if __name__ == "__main__":
    main()
