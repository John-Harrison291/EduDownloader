"""Local reproducible corpus. Run with -m tests.pdf_word_campaign OUTPUT."""

import argparse
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import time
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from PIL import Image, ImageDraw, ImageFont
from pypdf import PdfReader, PdfWriter
from pypdf.generic import DecodedStreamObject, NameObject, NumberObject

from docx_writer import NS
from pdf_ocr_runtime import OcrRuntime
from pdf_to_docx import PdfToDocxError, PdfToDocxService
from tests.pdf_word_fixtures import make_pdf
from tests.test_pdf_word_advanced import advanced_pdf, grid_pdf


def raster(path, *, colour=False, mixed=False, photo=None, grid=False):
    make_pdf(path, image=mixed, scanned=() if mixed else (0,))
    writer = PdfWriter(clone_from=PdfReader(path))
    page = writer.pages[0]
    with Image.new("RGB", (1200, 600), "white") as image:
        draw = ImageDraw.Draw(image)
        if colour:
            for i in range(48):
                draw.rectangle(
                    (25 * i, 0, 25 * i + 24, 599),
                    fill=(i * 43 % 256, i * 71 % 256, i * 97 % 256),
                )
            draw.ellipse((200, 130, 1000, 470), fill="navy", outline="gold", width=15)
        if photo:
            with Image.open(photo) as source:
                source.thumbnail(image.size)
                image.paste(
                    source,
                    (
                        (image.width - source.width) // 2,
                        (image.height - source.height) // 2,
                    ),
                )
        elif grid:
            for x in (120, 600, 1080):
                draw.line((x, 90, x, 510), fill="black", width=4)
            for y in (90, 230, 370, 510):
                draw.line((120, y, 1080, y), fill="black", width=4)
            for row, values in enumerate(
                (("Grupo", "Pontos"), ("Azul", "142"), ("Verde", "250"))
            ):
                for column, label in enumerate(values):
                    draw.text(
                        (170 + 480 * column, 130 + 140 * row),
                        label,
                        font=ImageFont.truetype("arial.ttf", 45),
                        fill="black",
                    )
        else:
            for row, line in enumerate(
                ("Leitura e interpretação", "Atividade 38", "Quanto é 24 + 13?")
            ):
                draw.text(
                    (320, 180 + row * 68),
                    line,
                    font=ImageFont.truetype("arial.ttf", 50),
                    fill="white" if colour else "black",
                )
        obj = page["/Resources"]["/XObject"]["/Im1"]
        obj[NameObject("/Width")] = NumberObject(image.width)
        obj[NameObject("/Height")] = NumberObject(image.height)
        obj.set_data(image.tobytes())
    stream = DecodedStreamObject()
    stream.set_data(
        page.get_contents()
        .get_data()
        .replace(
            b"240 0 0 120 48 462",
            b"500 0 0 250 48 180" if mixed else b"595 0 0 842 0 0",
        )
    )
    page[NameObject("/Contents")] = writer._add_object(stream)
    writer.write(path)
    writer.close()


def mathematics(path):
    advanced_pdf(
        path,
        lines=[
            (52, 765, 16, "B", "Potências e frações"),
            (52, 725, 14, "R", "x"),
            (60, 730, 9, "R", "3"),
            (52, 690, 14, "R", "a"),
            (61, 686, 9, "R", "2"),
            (80, 640, 12, "R", "2"),
            (80, 624, 12, "R", "7"),
            (52, 580, 12, "R", "18 ÷ 3 + 6 × 2 = ____"),
        ],
        paths=["0.5 w 75 637 m 92 637 l S"],
    )


def corpus(root, photo=None):
    make_pdf(root / "texto.pdf")
    make_pdf(root / "orientacao.pdf", count=3, landscape=(1,))
    make_pdf(root / "longo.pdf", count=100)
    make_pdf(root / "sem-bordas.pdf", table=True)
    grid_pdf(root / "grade.pdf")
    grid_pdf(root / "mesclas.pdf", merged=True)
    advanced_pdf(root / "tipografia.pdf", times=True)
    advanced_pdf(
        root / "colunas.pdf",
        lines=[
            (x, 730 - r * 24, 11, "R", f"{name} linha {r}.")
            for x, name in ((48, "Leste"), (320, "Oeste"))
            for r in range(6)
        ],
    )
    advanced_pdf(
        root / "alternativas.pdf",
        lines=[(48, 760, 14, "B", "1. Compare os valores.")]
        + [
            (58, 720 - i * 16, 11, "R", f"({key}) {value}")
            for i, (key, value) in enumerate(
                zip("ABCD", ("107", "1 072", "R$ 12,30", "8h16"))
            )
        ],
    )
    advanced_pdf(
        root / "grafico.pdf",
        paths=[
            f"0 .4 .7 rg {100 + i * 65} 380 40 {h} re f"
            for i, h in enumerate((68, 109, 85, 125))
        ]
        + ["80 380 m 400 380 l S", "80 380 m 80 540 l S"],
        lines=[
            (48, 730, 14, "B", "Leia a figura."),
            (110, 403, 12, "R", "28"),
            (175, 403, 12, "R", "46"),
        ],
    )
    advanced_pdf(
        root / "denso.pdf",
        paths=[
            f"0 .3 .8 rg {60 + i % 40 * 4} {450 + i // 40 * 4} 3 3 re f"
            for i in range(620)
        ],
    )
    mathematics(root / "matematica.pdf")
    raster(root / "arte.pdf", colour=True)
    raster(root / "digitalizado.pdf")
    raster(root / "misto.pdf", mixed=True)
    raster(root / "grade-digitalizada.pdf", grid=True)
    if photo:
        raster(root / "fotografia.pdf", mixed=True, photo=photo)
    # Reserved combination of a landscape page and an unruled grid.
    make_pdf(root / "reserva.pdf", count=2, landscape=(0,), table=True)


def _distance(source, output):
    """Edit distance on this small corpus, with one row of storage."""
    costs = list(range(len(output) + 1))
    for i, a in enumerate(source, 1):
        row = [i]
        for j, b in enumerate(output, 1):
            row.append(min(row[-1] + 1, costs[j] + 1, costs[j - 1] + (a != b)))
        costs = row
    return costs[-1]


def assess(case, doc, paragraphs):
    """Keep recognition errors distinct from missing native structures."""
    rows = [s for s in paragraphs if s]
    text = " ".join(rows)
    quality = {}
    cells = [
        "".join(t.text or "" for t in c.findall(".//w:t", NS))
        for c in doc.findall(".//w:tc", NS)
    ]
    unruled = [f"L{r}C{c}" for r in range(1, 5) for c in range(1, 4)]
    expected = {
        "grade": [f"L{r}C{c}" for r in range(1, 4) for c in range(1, 3)],
        "grade-digitalizada": ["Grupo", "Pontos", "Azul", "142", "Verde", "250"],
        "mesclas": ["L1C1", "L2C1", "L2C2", "", "L3C2"],
        "sem-bordas": unruled,
        "reserva": unruled * 2,
    }
    if case in expected:
        gold = expected[case]
        quality.update(
            expected_cells=len(gold),
            matching_cells=sum(a == b for a, b in zip(gold, cells)),
            exact_table=gold == cells,
        )
    if case == "digitalizado":
        gold = "Leitura e interpretação Atividade 38 Quanto é 24 + 13?"
        quality.update(
            cer=_distance(gold, text) / len(gold),
            wer=_distance(gold.split(), text.split()) / len(gold.split()),
        )
    if case == "colunas":
        quality["reading_order"] = rows == [
            f"{name} linha {r}." for name in ("Leste", "Oeste") for r in range(6)
        ]
    if case == "alternativas":
        quality["answers"] = rows[1:] == [
            "(A) 107",
            "(B) 1 072",
            "(C) R$ 12,30",
            "(D) 8h16",
        ]
    if case in ("misto", "fotografia", "texto", "longo", "orientacao"):
        quality["digital_headings"] = text.count("Ciências página")
    if case == "misto":
        quality["recognized_once"] = text.count("Atividade 38") == 1
    if case == "matematica":
        quality["fraction_fallback"] = rows.count("2/7") == 1
        quality["scripts"] = [
            v.get("{" + NS["w"] + "}val") for v in doc.findall(".//w:vertAlign", NS)
        ]
    if case in ("grafico", "denso", "arte", "fotografia"):
        quality["picture"] = bool(doc.findall(".//w:drawing", NS))
    if case == "arte":
        quality["words_over_art"] = len(text.split())
    if case == "tipografia":
        quality["color_run"] = bool(doc.findall(".//w:color", NS))
    return quality


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--ocr", type=Path)
    parser.add_argument(
        "--photo", type=Path, help="Local test photograph to embed in a worksheet"
    )
    args = parser.parse_args()
    root = args.output.resolve()
    root.mkdir(parents=True, exist_ok=False)
    corpus(root, args.photo)
    runtime = OcrRuntime(root=args.ocr) if args.ocr else None
    service = PdfToDocxService(runtime, component_base_dir=root)
    reports = {}
    for source in sorted(root.glob("*.pdf")):
        target = source.with_suffix(".docx")
        digest = hashlib.sha256(source.read_bytes()).hexdigest()
        item = reports[source.stem] = {"pdf": digest}
        start = time.perf_counter()
        try:
            result = service.convert(source, target)
        except PdfToDocxError as error:
            item["error"] = error.code
            item["seconds"] = time.perf_counter() - start
        else:
            item["seconds"] = time.perf_counter() - start
            item.update(
                analysis=[asdict(a) for a in result.page_analysis],
                bytes=target.stat().st_size,
                docx=hashlib.sha256(target.read_bytes()).hexdigest(),
            )
            with ZipFile(target) as archive:
                doc = ET.fromstring(archive.read("word/document.xml"))
                item["counts"] = {
                    key: len(
                        doc.findall(
                            ".//" + key,
                            NS
                            | {
                                "m": "http://schemas.openxmlformats.org/officeDocument/2006/math"
                            },
                        )
                    )
                    for key in (
                        "w:p",
                        "w:tbl",
                        "w:tc",
                        "w:drawing",
                        "w:sectPr",
                        "m:f",
                        "w:vertAlign",
                    )
                }
                item["paragraphs"] = [
                    "".join(
                        e.text or "" for e in p.iter() if e.tag == f"{{{NS['w']}}}t"
                    )
                    for p in doc.findall(".//w:p", NS)
                ]
                item["quality"] = assess(source.stem, doc, item["paragraphs"])
        if hashlib.sha256(source.read_bytes()).hexdigest() != digest:
            raise RuntimeError("Source changed")
        (root / "metrics.json").write_text(
            json.dumps(reports, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        print(
            source.stem, item.get("error", "OK"), round(item["seconds"], 3), flush=True
        )


if __name__ == "__main__":
    main()
