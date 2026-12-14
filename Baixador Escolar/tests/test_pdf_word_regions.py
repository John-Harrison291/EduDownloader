"""Regression checks for region ownership, math, privacy and package integrity."""

from contextlib import closing
from io import BytesIO
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch
from xml.etree import ElementTree as ET
import zipfile

from PIL import Image, ImageDraw, ImageFont
from pypdf import PdfReader, PdfWriter
from pypdf.generic import (
    ArrayObject,
    DecodedStreamObject,
    DictionaryObject,
    NameObject,
    NumberObject,
)
import pypdfium2 as pdfium

import docx_writer as w
import pdf_to_docx as service
import pdf_word_layout as layout
import pdf_word_ocr as ocr
from pdfium_access import PDFIUM_LOCK
from tests.pdf_word_campaign import assess, mathematics, raster
from tests.pdf_word_fixtures import make_pdf
from tests.test_pdf_word_advanced import advanced_pdf
from word_preview import preview_word


class RegionTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.src = self.root / "Atividade.pdf"
        self.dst = self.root / "Atividade.docx"
        self.runtime = Mock(available=Mock(return_value=False))

    def convert(self):
        before = self.src.read_bytes()
        self.events = []
        self.result = service.PdfToDocxService(
            self.runtime, component_base_dir=self.root
        ).convert(self.src, self.dst, progress=self.events.append)
        self.assertEqual(before, self.src.read_bytes())
        with zipfile.ZipFile(self.dst) as archive:
            return ET.fromstring(archive.read("word/document.xml"))

    def test_ink_gap_is_not_an_advance_or_an_explicit_space(self):
        def digit(value, x, space=False, generated=False):
            return layout.Glyph(
                value,
                x + 1,
                0,
                x + 4,
                9,
                0,
                w.Run(value),
                space,
                int(x),
                (x, x + 6),
                None,
                generated,
            )

        row = [
            digit("1", 0),
            digit("0", 6),
            digit("1", 15, True, True),
            digit("6", 21, True, True),
            digit("4", 27, True),
        ]
        self.assertEqual(layout.line_runs(layout.Line(tuple(row)))[0].text, "10 16 4")

    def test_alternatives_tabs_and_stages(self):
        advanced_pdf(
            self.src,
            lines=[(48, 780, 12, "R", "Aluno"), (300, 780, 12, "R", "Data")]
            + [
                (48, 740 - i * 16, 12, "R", f"({key}) {i + 1}")
                for i, key in enumerate("ABCD")
            ],
        )
        doc = self.convert()
        self.assertEqual(len(doc.findall(".//w:p", w.NS)), 5)
        self.assertEqual(len(doc.findall(".//w:tabs/w:tab", w.NS)), 1)
        self.assertEqual(preview_word(self.dst).text.count("\t"), 1)
        self.assertEqual([e.completed_items for e in self.events], [0, 1])
        self.assertIn("Gerando", self.events[-1].phase)

    def test_illustration_is_not_ocr_text(self):
        raster(self.src, colour=True)
        doc = self.convert()
        self.assertEqual(self.result.non_editable_pages, (1,))
        self.assertFalse(self.result.ocr_pages)
        self.runtime.available.assert_not_called()
        self.assertEqual(len(doc.findall(".//wp:anchor", w.NS)), 1)
        self.assertFalse(doc.findall(".//w:t", w.NS))
        with self.assertRaises(ValueError):
            w.validate(self.dst, "")

    def _art(self, variant):
        raster(self.src, colour=True)
        writer = PdfWriter(clone_from=PdfReader(self.src))
        page = writer.pages[0]
        page.mediabox.upper_right = (640, 340)
        resource = page["/Resources"]["/XObject"]["/Im1"]
        pixels = resource.get_data()
        program = b"600 0 0 300 20 20 cm /Im1 Do"
        if variant == "mirror":
            program = b"-600 0 0 300 620 20 cm /Im1 Do"
        elif variant == "stretch":
            program = b"600 0 0 270 20 20 cm /Im1 Do"
        elif variant == "clip":
            program = b"0 0 320 340 re W n " + program
        elif variant == "crop":
            page.cropbox.upper_right = (550, 340)
        elif variant == "rotate":
            page.rotate(90)
        elif variant == "overlay":
            program += b" 1 1 1 rg 0 0 0.5 1 re f"
        elif variant == "annotation":
            annot = DictionaryObject(
                {
                    NameObject("/Type"): NameObject("/Annot"),
                    NameObject("/Subtype"): NameObject("/Square"),
                    NameObject("/Rect"): ArrayObject(
                        map(NumberObject, (30, 40, 120, 150))
                    ),
                }
            )
            page[NameObject("/Annots")] = ArrayObject([writer._add_object(annot)])
        elif variant == "form":
            form = DecodedStreamObject()
            form.update(
                {
                    NameObject("/Type"): NameObject("/XObject"),
                    NameObject("/Subtype"): NameObject("/Form"),
                    NameObject("/BBox"): ArrayObject(
                        map(NumberObject, (0, 0, 640, 340))
                    ),
                    NameObject("/Resources"): page["/Resources"],
                }
            )
            form.set_data(program)
            page[NameObject("/Resources")] = DictionaryObject(
                {
                    NameObject("/XObject"): DictionaryObject(
                        {NameObject("/Fig"): writer._add_object(form)}
                    )
                }
            )
            program = b"/Fig Do"
        elif variant == "mask":
            mask = DecodedStreamObject()
            mask.update(
                {
                    NameObject("/Type"): NameObject("/XObject"),
                    NameObject("/Subtype"): NameObject("/Image"),
                    NameObject("/Width"): NumberObject(2),
                    NameObject("/Height"): NumberObject(1),
                    NameObject("/ColorSpace"): NameObject("/DeviceGray"),
                    NameObject("/BitsPerComponent"): NumberObject(8),
                }
            )
            mask.set_data(bytes([0, 255]))
            resource[NameObject("/SMask")] = writer._add_object(mask)
        stream = DecodedStreamObject()
        stream.set_data(program)
        page[NameObject("/Contents")] = writer._add_object(stream)
        writer.write(self.src)
        writer.close()
        self.dst = self.root / (variant + ".docx")
        doc = self.convert()
        self.assertEqual(self.result.non_editable_pages, (1,))
        self.assertFalse(self.result.ocr_pages)
        self.runtime.available.assert_not_called()
        with zipfile.ZipFile(self.dst) as archive:
            media = [n for n in archive.namelist() if n.startswith("word/media/")]
            self.assertEqual(len(media), 1)
            with Image.open(BytesIO(archive.read(media[0]))) as im:
                return doc, pixels, im.convert("RGB")

    def test_native_visible_pixels_and_margins(self):
        doc, pixels, im = self._art("opaque")
        with im:
            self.assertEqual(im.size, (1200, 600))
            self.assertEqual(im.tobytes(), pixels)
        offsets = doc.findall(".//wp:posOffset", w.NS)
        self.assertEqual([int(v.text) for v in offsets], [20 * 12700] * 2)
        self.assertEqual(
            doc.find(".//wp:extent", w.NS).attrib,
            dict(cx=str(600 * 12700), cy=str(300 * 12700)),
        )

    def test_soft_mask_is_applied_even_when_metadata_reports_opaque(self):
        # PDFium may report opaque RGB for the raw resource. Compare every
        # exported pixel to a full page painted at an integral scale.
        doc, pixels, im = self._art("mask")
        with (
            im,
            PDFIUM_LOCK,
            closing(pdfium.PdfDocument(self.src)) as source,
            closing(source[0]) as page,
            closing(page.render(scale=2)) as bitmap,
            bitmap.to_pil() as rgb,
            rgb.crop((40, 40, 1240, 640)) as expected,
        ):
            self.assertEqual(
                [int(v.text) for v in doc.findall(".//wp:posOffset", w.NS)],
                [254000] * 2,
            )
            self.assertNotEqual(im.tobytes(), pixels)
            self.assertEqual(im.tobytes(), expected.tobytes())
            self.assertEqual(im.getpixel((300, 300)), (255, 255, 255))
            self.assertEqual(im.getpixel((900, 300)), (0, 0, 128))

    def test_mixed_page_never_exposes_covered_pixels_to_analysis_or_media(self):
        for width, height in ((200, 100), (500, 500)):
            with self.subTest(width=width):
                make_pdf(self.src, image=True, text_lines=[(40, 760, 12, "Atividade")])
                writer = PdfWriter(clone_from=PdfReader(self.src))
                page = writer.pages[0]
                with Image.new("RGB", (240, 120), "blue") as bitmap:
                    ImageDraw.Draw(bitmap).rectangle((30, 30, 85, 90), fill="red")
                    page["/Resources"]["/XObject"]["/Im1"].set_data(bitmap.tobytes())
                stream = DecodedStreamObject()
                stream.set_data(
                    page.get_contents()
                    .get_data()
                    .replace(
                        b"240 0 0 120 48 462 cm",
                        f"{width} 0 0 {height} 40 100 cm".encode(),
                    )
                    + f"\n1 1 1 rg 40 100 {width // 2} {height} re f".encode()
                )
                page[NameObject("/Contents")] = writer._add_object(stream)
                writer.write(self.src)
                writer.close()
                self.dst = self.root / f"mixed-{width}.docx"

                def check_pixels(image):
                    y = round((1 - (100 + height / 2) / 842) * image.height)
                    x = round((40 + width / 4) * image.width / 595)
                    right = round((40 + 3 * width / 4) * image.width / 595)
                    self.assertEqual(image.getpixel((x, y))[:3], (255, 255, 255))
                    self.assertEqual(image.getpixel((right, y))[:3], (0, 0, 255))

                analyze = ocr.analyze_page

                def inspect(image, *args):
                    check_pixels(image)
                    return analyze(image, *args)

                with patch.object(ocr, "analyze_page", side_effect=inspect) as analysis:
                    doc = self.convert()
                analysis.assert_called_once()
                self.assertEqual([t.text for t in doc.iter(w.q("w:t"))], ["Atividade"])
                with zipfile.ZipFile(self.dst) as archive:
                    media = [
                        n for n in archive.namelist() if n.startswith("word/media/")
                    ]
                    self.assertEqual(len(media), 1)
                    with Image.open(BytesIO(archive.read(media[0]))) as image:
                        check_pixels(image)

    def test_composition_preserves_transforms_crops_and_overlays(self):
        for variant in (
            "annotation",
            "form",
            "crop",
            "clip",
            "overlay",
            "mirror",
            "rotate",
            "stretch",
        ):
            with self.subTest(variant=variant):
                doc, _, im = self._art(variant)
                with im:
                    self.assertEqual(
                        [int(v.text) for v in doc.findall(".//wp:posOffset", w.NS)],
                        [0, 0],
                    )
                    self.assertNotEqual(im.size, (1200, 600))
                    white = (255, 255, 255)
                    if variant in ("clip", "overlay"):
                        sample = [
                            im.getpixel((k * im.width // 4, im.height // 2))
                            for k in [1, 3]
                        ]
                        left, right = sample
                        self.assertEqual(right if variant == "clip" else left, white)
                        self.assertNotEqual(left if variant == "clip" else right, white)
                    if variant == "rotate":
                        self.assertGreater(im.height, im.width)

    def test_boxes_and_bands_are_editable_and_can_expand(self):
        advanced_pdf(
            self.src,
            lines=[
                (170, 758, 12, "B", "Medidas"),
                (64, 710, 12, "R", "Calcule a soma."),
                (106, 680, 12, "B", "14 + 25"),
            ],
            paths=[
                ".8 .9 1 rg 50 750 290 26 re f",
                "0 .2 .6 rg 50 750 290 1 re f",
                "50 775 290 1 re f",
                "1 w 0 0 .5 RG 64 672 126 26 re S",
            ],
        )
        doc = self.convert()
        self.assertFalse(doc.findall(".//w:drawing", w.NS))
        self.assertFalse(doc.findall(".//w:tc", w.NS))
        bands = doc.findall(".//w:pBdr", w.NS)
        self.assertEqual([len(e) for e in bands], [2, 4])
        self.assertEqual(len(doc.findall(".//w:shd", w.NS)), 1)
        ps = doc.findall(".//w:pPr", w.NS)
        self.assertIsNotNone(ps[1].find("w:keepNext", w.NS))
        self.assertIsNotNone(ps[2].find("w:keepLines", w.NS))
        self.assertTrue(
            all(
                p.find("w:spacing", w.NS).get(w.q("w:lineRule")) == "atLeast"
                for p in ps
            )
        )
        self.assertEqual("".join(doc.itertext()).count("14 + 25"), 1)

    def test_ambiguous_boxes_keep_graphic_and_text_separate(self):
        for path, extra in [
            ("[4 2] 0 d 50 700 300 28 re S", []),
            ("50 700 300 28 re S", [(270, 710, 12, "R", "Data")]),
            ("50 700 300 28 re S", [(410, 710, 12, "R", "Fora")]),
            ("50 700 m 350 700 l 345 728 l 50 728 l h S", []),
            ("-5 700 355 28 re S", []),
        ]:
            with self.subTest(path=path, extra=extra):
                advanced_pdf(
                    self.src, lines=[(70, 710, 12, "R", "Nome")] + extra, paths=[path]
                )
                doc = self.convert()
                self.assertFalse(doc.findall(".//w:pBdr", w.NS))
                self.assertTrue(doc.findall(".//wp:anchor", w.NS))
                self.assertEqual("".join(doc.itertext()).count("Nome"), 1)
                self.dst.unlink()

    def test_fraction_cannot_borrow_a_digit_in_a_nearby_box(self):
        advanced_pdf(
            self.src,
            lines=[(83, 638, 12, "R", "7"), (83, 617, 12, "R", "2")],
            paths=["0.5 w 74 636 24 18 re S", "75 630 m 97 630 l S"],
        )
        doc = self.convert()
        self.assertFalse(doc.findall(".//m:f", w.NS))
        self.assertEqual([t.text for t in doc.findall(".//w:t", w.NS)], ["7", "2"])

    def test_frame_alone_is_body_content_above_a_footer(self):
        advanced_pdf(
            self.src,
            lines=[(90, 710, 12, "B", "15 + 12"), (70, 25, 9, "R", "Folha 1")],
            paths=["60 700 110 30 re S"],
        )
        doc = self.convert()
        self.assertEqual(len(doc.findall(".//w:pBdr", w.NS)), 1)
        self.assertEqual("".join(doc.itertext()), "15 + 12")
        with zipfile.ZipFile(self.dst) as z:
            footer = ET.fromstring(z.read("word/footer1.xml"))
            self.assertEqual("".join(footer.itertext()), "Folha 1")

    def test_short_choices_stay_with_box_and_prompt_without_linking_next_question(self):
        lines = [
            (60, 760, 12, "R", "Calcule."),
            (95, 730, 12, "B", "18 + 2"),
            (60, 700, 12, "R", "Qual é a soma?"),
        ]
        lines.extend(
            (72, 680 - 18 * i, 11, "R", f"({letter}) {i + 19}")
            for i, letter in enumerate("ABC")
        )
        lines.append((60, 610, 12, "R", "Outra atividade"))
        advanced_pdf(self.src, lines=lines, paths=["60 720 110 26 re S"])
        doc = self.convert()
        props = doc.findall(".//w:body/w:p/w:pPr", w.NS)
        self.assertEqual(
            [p.find("w:keepNext", w.NS) is not None for p in props],
            [True, True, True, True, True, False, False],
        )

    def test_long_or_incomplete_lists_can_paginate(self):
        def p(text):
            return w.Paragraph((w.Run(text),), line=15)

        for letters in ("AC", "ABCDEFG"):
            items = [p("Opções:")] + [p(f"({k}) exemplo") for k in letters]
            layout._keep_short_choices(items, 700, lambda: None)
            self.assertFalse(any(item.keep_next for item in items))

    def test_full_width_diagram_respects_measured_margins(self):
        advanced_pdf(
            self.src,
            lines=[(32, 680, 12, "R", "Observe a escala."), (60, 630, 11, "R", "Sul")],
            paths=[f"0 .3 .5 rg {24 + i * 91} 600 90 64 re f" for i in range(6)],
        )
        doc = self.convert()
        extent = doc.find(".//wp:inline/wp:extent", w.NS)
        self.assertEqual(int(extent.get("cx")), 547 * 12700)
        self.assertEqual(int(extent.get("cy")), 66 * 12700)

    def test_standalone_diagram_follows_its_introduction_and_caption(self):
        advanced_pdf(
            self.src,
            lines=[
                (60, 680, 12, "R", "Observe o gráfico."),
                (63, 632, 11, "R", "Norte"),
                (60, 583, 12, "R", "Figura 1"),
            ],
            paths=[f"0 .3 .5 rg {55 + i * 12} 600 9 64 re f" for i in range(6)],
        )
        doc = self.convert()
        ps = doc.findall(".//w:body/w:p", w.NS)
        self.assertEqual(len(ps), 3)
        self.assertIsNotNone(ps[1].find(".//wp:inline", w.NS))
        self.assertTrue(
            all(p.find("w:pPr/w:keepNext", w.NS) is not None for p in ps[:2])
        )
        self.assertNotIn("Norte", "".join(doc.itertext()))
        self.assertFalse(doc.findall(".//wp:anchor", w.NS))

    def test_hyphen_at_a_line_end_can_be_lexical(self):
        advanced_pdf(
            self.src,
            lines=[
                (48, 750, 12, "R", "Ao observá-"),
                (48, 735, 12, "R", "lo de perto."),
            ],
        )
        self.assertIn("observá-lo", "".join(self.convert().itertext()))

    def test_numeric_fraction_and_indices_are_editable(self):
        mathematics(self.src)
        doc = self.convert()
        self.assertEqual(doc.findtext(".//m:num/m:r/m:t", namespaces=w.NS), "2")
        self.assertEqual(doc.findtext(".//m:den/m:r/m:t", namespaces=w.NS), "7")
        self.assertEqual(doc.findtext(".//mc:Fallback/w:r/w:t", namespaces=w.NS), "2/7")
        self.assertEqual(
            [v.get(w.q("w:val")) for v in doc.findall(".//w:vertAlign", w.NS)],
            ["superscript", "subscript"],
        )
        text = preview_word(self.dst).text
        self.assertEqual(text.count("2/7"), 1)
        for value in ("x^3", "a_2", "2/7", "18 ÷ 3 + 6 × 2 = ____"):
            self.assertIn(value, text)
        self.assertEqual(self.result.page_analysis[0].graphic_characters, 0)

    def test_campaign_distinguishes_structure_and_text_errors(self):
        doc = ET.Element("document")
        metrics = assess(
            "digitalizado",
            doc,
            ["Leitura e interpretação", "Atividade 39", "Quanto é 24 + 13?"],
        )
        self.assertEqual(metrics["wer"], 0.1)
        self.assertEqual(metrics["cer"], 1 / 54)
        self.assertFalse(assess("grade", doc, [])["exact_table"])

    def test_multiple_figures_never_restore_hidden_content(self):
        paths = ["BT /R 12 Tf 3 Tr 1 0 0 1 70 750 Tm (OCULTO) Tj ET"]
        for y in (300, 500):
            paths.extend(f"0 .3 .5 rg {55 + i * 10} {y} 8 60 re f" for i in range(6))
        advanced_pdf(
            self.src,
            paths=paths,
            lines=[(60, 520, 11, "R", "Sul"), (60, 320, 11, "R", "Norte")],
        )
        doc = self.convert()
        self.assertNotIn("OCULTO", "".join(doc.itertext()))
        self.assertEqual(len(doc.findall(".//w:drawing", w.NS)), 2)
        self.assertEqual(len(doc.findall(".//w:t", w.NS)), 1)

    def test_unresolved_fraction_preserves_the_two_rows_together(self):
        advanced_pdf(
            self.src,
            lines=[
                (52, 765, 16, "B", "Complete"),
                (80, 640, 12, "R", "x"),
                (80, 624, 12, "R", "y"),
            ],
            paths=["0.5 w 75 637 m 92 637 l S"],
        )
        doc = self.convert()
        self.assertEqual([t.text for t in doc.findall(".//w:t", w.NS)], ["Complete"])
        self.assertFalse(doc.findall(".//m:oMath", w.NS))
        self.assertEqual(len(doc.findall(".//wp:anchor", w.NS)), 1)
        self.assertEqual(self.result.review_pages, (1,))
        self.assertEqual(self.result.page_analysis[0].graphic_characters, 2)

    def test_table_row_fill_and_non_grid_paint(self):
        paths = ["0 .2 .6 rg 50 650 200 50 re f", "1 0 0 rg 112 613 16 14 re f"]
        paths += [f"{x} 600 m {x} 700 l S" for x in (50, 150, 250)]
        paths += [f"50 {y} m 250 {y} l S" for y in (600, 650, 700)]
        advanced_pdf(
            self.src,
            paths=paths,
            lines=[(x, y, 11, "R", str(x + y)) for y in (670, 620) for x in (60, 160)],
        )
        doc = self.convert()
        self.assertEqual(len(doc.findall(".//w:tc", w.NS)), 4)
        self.assertEqual(len(doc.findall(".//w:shd", w.NS)), 2)
        self.assertTrue(doc.findall(".//w:drawing", w.NS))

    def test_page_with_only_unresolved_expressions_has_one_backdrop(self):
        advanced_pdf(
            self.src,
            lines=[
                (80, y, 12, "R", label)
                for y, label in ((640, "x"), (624, "y"), (540, "a"), (524, "b"))
            ],
            paths=["0.5 w 75 637 m 92 637 l S", "0.5 w 75 537 m 92 537 l S"],
        )
        doc = self.convert()
        self.assertEqual(self.result.non_editable_pages, (1,))
        self.assertEqual(len(doc.findall(".//wp:anchor", w.NS)), 1)
        self.assertFalse(doc.findall(".//w:t", w.NS))

    def test_fraction_never_flattens_superscript_into_decimal_digits(self):
        advanced_pdf(
            self.src,
            lines=[
                (52, 765, 16, "B", "Compare"),
                (78, 640, 12, "R", "2"),
                (85, 644, 8, "R", "3"),
                (80, 624, 12, "R", "5"),
            ],
            paths=["0.5 w 75 637 m 92 637 l S"],
        )
        doc = self.convert()
        self.assertFalse(doc.findall(".//m:f", w.NS))
        self.assertNotIn("23", preview_word(self.dst).text)
        self.assertTrue(doc.findall(".//wp:anchor", w.NS))

    def test_over_512_paths_and_dense_grid_keep_content(self):
        advanced_pdf(
            self.src,
            paths=[
                f"0 0 .7 rg {50 + i % 35 * 5} {350 + i // 35 * 3} 4 1 re f"
                for i in range(1560)
            ],
        )
        doc = self.convert()
        self.assertIn("Atividade de estudo", "".join(doc.itertext()))
        self.assertTrue(doc.findall(".//w:drawing", w.NS))
        self.assertEqual(self.result.review_pages, (1,))

    def test_colour_guard_preserves_complicated_background(self):
        with Image.new("RGB", (80, 60), "white") as im:
            im.putpixel((0, 30), (12, 38, 160))
            self.assertIsNone(ocr._paper(im, (0, 0, 79, 59)))
            im.paste("navy", (0, 0, 80, 60))
            protected = {}
            store = w.ImageStore()
            self.addCleanup(store.close)
            graphics = ocr._graphics(
                im, [(3, 3, 30, 15)], (), (200, 200), store, lambda: None, protected
            )
            self.assertIn(0, protected)
            self.assertEqual(len(graphics), 1)

    def test_searchable_layer_needs_ink_and_plain_paper(self):
        font = ImageFont.truetype("arial.ttf", 24)
        with Image.new("RGB", (480, 120), "white") as image:
            chars = []
            draw = ImageDraw.Draw(image)
            for index, letter in enumerate("documento"):
                x = 12 + index * 25
                box = draw.textbbox((x, 30), letter, font=font)
                chars.append(
                    layout.Glyph(
                        letter,
                        box[0],
                        120 - box[3],
                        box[2],
                        120 - box[1],
                        68,
                        w.Run(letter, 24),
                    )
                )
            self.assertFalse(ocr.recover_layer(image, image.size, chars, lambda: None))
            for index, glyph in enumerate(chars):
                draw.text((12 + index * 25, 30), glyph.text, font=font, fill="black")
            unverified = [replace(g, text="8") for g in chars]
            self.assertFalse(
                ocr.recover_layer(image, image.size, unverified, lambda: None)
            )
            self.assertTrue(ocr.recover_layer(image, image.size, chars, lambda: None))
            self.assertEqual(image.getextrema(), ((255, 255),) * 3)

    def test_reconstructed_scan_does_not_keep_a_second_grid(self):
        with Image.new("RGB", (520, 360), "white") as scan:
            draw = ImageDraw.Draw(scan)
            grid = [(x, 30, x, 330) for x in (40, 260, 480)] + [
                (40, y, 480, y) for y in (30, 130, 230, 330)
            ]
            for line in grid:
                draw.line(line, fill="black", width=6)
            store = w.ImageStore()
            self.addCleanup(store.close)
            self.assertEqual(
                ocr._graphics(scan, [], grid, scan.size, store, lambda: None, {}), ()
            )
            draw.rectangle((6, 5, 36, 22), fill="navy")
            retained = set()
            protected = {}
            graphics = ocr._graphics(
                scan,
                [(10, 9, 32, 18), (80, 70, 130, 90)],
                grid,
                scan.size,
                store,
                lambda: None,
                protected,
                grids=[({1}, grid)],
                retained=retained,
            )
            self.assertEqual(set(protected), {0})
            self.assertFalse(retained)
            self.assertEqual(len(graphics), 1)
            self.assertLess(graphics[0][2], 50)

    def test_only_an_axis_aligned_dominant_scan_can_be_rescaled(self):
        scan = service._Block(
            "",
            0,
            0,
            600,
            800,
            image=b"scan",
            image_ratio=0.5,
            matrix=(600, 0, 0, 800, 0, 0),
        )

        def size(*items):
            return service._scan_size((2400, 3200), (600, 800), items)

        self.assertEqual(size(scan), (2400, 1200))
        self.assertEqual(size(scan, scan), (2400, 3200))
        scan.matrix = (0, 800, -600, 0, 0, 0)
        self.assertEqual(size(scan), (2400, 3200))
        scan.matrix = (600, 0, 0, 800, 0, 0)
        scan.top = 700
        self.assertEqual(size(scan), (2400, 3200))

    def test_validation_binds_image_order_and_fraction_structure(self):
        def picture(color):
            with Image.new("RGB", (28, 28), color) as im, BytesIO() as stream:
                im.save(stream, "PNG")
                return w.Picture(stream.getvalue(), 28, 28, position=(0, 0))

        for pages in (
            [w.Page(595, 842, (picture(c),)) for c in ("red", "blue")],
            [w.Page(595, 842, (w.Fraction("1", "23"),))],
        ):
            parts, text = w.package_parts(pages)
            expected = w.part_hashes(parts)

            def save():
                with self.dst.open("wb") as stream:
                    w.save_parts(parts, stream)

            save()
            w.validate(self.dst, text, expected_parts=expected)
            xml = parts["word/document.xml"]
            if text:
                xml = xml.replace(b">1</m:t>", b">12</m:t>").replace(
                    b">23</m:t>", b">3</m:t>"
                )
            else:
                xml = (
                    xml.replace(b"rId1", b"temp")
                    .replace(b"rId2", b"rId1")
                    .replace(b"temp", b"rId2")
                )
            parts["word/document.xml"] = xml
            save()
            with self.assertRaises(ValueError):
                w.validate(self.dst, text, expected_parts=expected)

    def test_frame_properties_and_tracking_have_a_strict_context(self):
        block = w.Paragraph(
            (w.Run("Teste", tracking=8),),
            frame=w.Frame("123456", 6, 4, "ABCDEF"),
            keep_next=True,
            keep_lines=True,
        )
        parts, text = w.package_parts([w.Page(595, 842, (block,))])
        original = parts["word/document.xml"]
        for find, sub in [
            (b'w:space="4"', b'w:space="32"'),
            (b'w:sz="6"', b'w:sz="0"'),
            (b'w:color="123456"', b'w:color="auto"'),
            (b'w:fill="ABCDEF"', b'w:fill="FFF"'),
            (b'w:val="single"', b'w:val="double"'),
            (b"<w:left ", b"<w:right "),
            (b"<w:keepLines />", b"<w:keepLines /><w:keepLines />"),
            (b"<w:keepNext />", b"<w:keepNext><w:t/></w:keepNext>"),
            (b"<w:pBdr>", b'<w:pBdr w:val="nil">'),
            (b"<w:body>", b"<w:body><w:pBdr/>"),
            (b"<w:pPr>", b'<w:pPr><w:top w:space="1"/>'),
            (b"<w:pPr>", b'<w:pPr><w:spacing w:val="3"/>'),
            (b'w:val="8"', b'w:val="41"'),
        ]:
            with self.subTest(sub=sub):
                self.assertIn(find, original)
                parts["word/document.xml"] = original.replace(find, sub, 1)
                with self.dst.open("wb") as stream:
                    w.save_parts(parts, stream)
                with self.assertRaises(ValueError):
                    w.validate(self.dst, text)

    def test_letter_spacing_needs_consistent_advances(self):
        def display(offsets):
            line = layout.Line(
                tuple(
                    layout.Glyph(
                        str(i), x, 0, x + 5, 9, 0, w.Run(str(i)), advance=(x, x + 6)
                    )
                    for i, x in enumerate(offsets)
                )
            )
            return layout._display_runs(line)[0]

        self.assertEqual(display([0, 6.5, 13]), w.Run("012", tracking=10))
        self.assertEqual(display([0, 6.5]).tracking, 0)
        self.assertEqual(display([0, 6.5, 13.5]).tracking, 0)
        self.assertEqual(display([0, 6, 12]).tracking, 0)

    def test_reject_unsupported_math_and_shading(self):
        parts, text = w.package_parts([w.Page(595, 842, (w.Fraction("2", "5"),))])
        original = parts["word/document.xml"]
        for changed in [
            original.replace(b"2/5", b"5/2"),
            original.replace(b'Requires="m"', b'Requires="w"'),
            original.replace(b"<mc:Fallback>", b"<mc:Fallback><w:r/>"),
        ]:
            parts["word/document.xml"] = changed
            with self.dst.open("wb") as stream:
                w.save_parts(parts, stream)
            with self.assertRaises(ValueError):
                w.validate(self.dst)
        for mutation in (
            b'<w:shd w:val="clear" w:fill="oops"/>',
            b"<m:t>6</m:t>",
            b"<m:f/>",
            b'<w:vertAlign w:val="other"/>',
        ):
            parts["word/document.xml"] = original.replace(
                b"<w:pPr>", b"<w:pPr>" + mutation
            )
            with self.dst.open("wb") as stream:
                w.save_parts(parts, stream)
            with self.assertRaises(ValueError):
                w.validate(self.dst, text)
