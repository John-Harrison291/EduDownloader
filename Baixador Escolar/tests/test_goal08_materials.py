"""Campanha determinística das quatro ferramentas do GOAL 08."""

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
from unittest import TestCase
from unittest.mock import patch

from PIL import Image
from pypdf import PdfReader, PdfWriter
from pypdf.generic import NameObject, DictionaryObject
from pdfium_access import serialized_pdfium
from documents_tools import (
    DocumentConversionRequest,
    DocumentInputFormat,
    DocumentsConversionService,
    DocumentConversionStatus,
    _validate_office,
    _PROFILE_CONFIGURATION,
)
from pdf_tools import (
    PdfToolsService,
    Sheet,
    InvalidPdfError,
    PdfOperationCancelled,
    PdfToolsError,
)
from poster_tools import PosterRequest, PosterService, plan_poster
from print_layout import (
    CustomGrid,
    Measure,
    Orientation,
    PaperSize,
    PosterLayout,
    Size,
    PrintLayoutError,
    millimetres_to_points,
)
from tests.goal08_office_samples import sample_document
from tests.pdf_word_fixtures import make_pdf
from word_preview import require_offline_document


@serialized_pdfium
def rendered(path, scale=1):
    from contextlib import closing
    import pypdfium2 as pdfium

    frames = []
    with pdfium.PdfDocument(path) as doc:
        for page in doc:
            with closing(page), closing(page.render(scale=scale)) as bitmap:
                frames.append(bitmap.to_pil().convert("RGB").tobytes())
    return frames


class MaterialTests(TestCase):
    def setUp(self):
        self.folder = Path(self.enterContext(TemporaryDirectory()))
        self.source = self.folder / "origem.pdf"
        self.target = self.folder / "novo.pdf"
        make_pdf(self.source, count=4, landscape=(1,), image=True)
        self.service = PdfToolsService()

    def test_geometry(self):
        for w, h in ((1, 3), (3, 1), (2, 5), (5, 3), (4, 6), (10, 20)):
            for paper in PaperSize:
                with self.subTest(grid=(w, h), paper=paper):
                    layout = PosterLayout(
                        grid=CustomGrid(w, h),
                        paper=paper,
                        orientation=Orientation.LANDSCAPE,
                        overlap=Measure(7),
                        fit="cover",
                    )
                    plan = plan_poster((2048, 1024), layout)
                    self.assertEqual(plan.page_count, w * h)
                    for tile in plan.tiles:
                        self.assertIsNotNone(tile.source_crop)
                        if tile.column:
                            previous = plan.tiles[tile.page_index - 1]
                            self.assertAlmostEqual(
                                previous.panel_viewport.x
                                + previous.panel_viewport.width
                                - tile.panel_viewport.x,
                                millimetres_to_points(7),
                            )
        with self.assertRaises(PrintLayoutError):
            CustomGrid(20, 11)
        with self.assertRaises(PrintLayoutError):
            plan_poster(
                (10, 20),
                PosterLayout(grid=CustomGrid(1, 32), orientation=Orientation.PORTRAIT),
            )
        with self.assertRaises(PrintLayoutError):
            PosterLayout(margin=Measure(0), numbered=True)
        with self.assertRaises(PrintLayoutError):
            plan_poster(
                (10, 10),
                PosterLayout(
                    paper=PaperSize.A5, margin=Measure(48), overlap=Measure(27)
                ),
            )

    def test_auto_prefers_a_feasible_orientation(self):
        plan = plan_poster(
            (267, 7705), PosterLayout(paper=PaperSize.A3, grid=CustomGrid(1, 20))
        )
        self.assertEqual(plan.orientation, Orientation.LANDSCAPE)
        self.assertAlmostEqual(plan.panel_size.height, millimetres_to_points(5245))

    def test_reject_article_chains_and_excessive_formulas(self):
        from word_preview import _check_formula

        _check_formula("'Ciências 2'!$A$1:$B$18")
        _check_formula("of:=SUM([.A1:.A3])+[.$A$5]")
        for invalid in ("A" * 9000, "'[Externo]Aba'!A1", "['file:///a.ods'#$A.A1]"):
            with self.assertRaises(ValueError):
                _check_formula(invalid)
        writer = PdfWriter()
        page = writer.add_blank_page(310, 402)
        page[NameObject("/B")] = DictionaryObject()
        writer.write(self.target)
        with self.assertRaises(InvalidPdfError):
            self.service.inspect_material(self.target)

    def test_target_and_zoom(self):
        layout = PosterLayout(
            target=Size(millimetres_to_points(535), millimetres_to_points(250)),
            orientation=Orientation.PORTRAIT,
            fit="stretch",
        )
        plan = plan_poster((1000, 1000), layout)
        self.assertAlmostEqual(plan.image_placement.width, layout.target.width)
        self.assertEqual(plan.page_count, 4)
        zoom = plan_poster((1000, 1000), replace(layout, zoom=2, offset_x=-0.1))
        self.assertAlmostEqual(
            zoom.effective_ppi.horizontal, plan.effective_ppi.horizontal / 2
        )
        self.assertLess(zoom.image_placement.x, 0)
        self.assertLess(zoom.tiles[-1].source_crop.right, 1)

    def test_vector_poster_rotated_page_and_marks(self):
        with PdfReader(self.source) as reader:
            writer = PdfWriter()
            writer.add_page(reader.pages[1]).rotate(90)
            writer.write(self.target)
        out = self.folder / "poster.pdf"
        request = PosterRequest(
            self.target,
            out,
            layout=PosterLayout(
                grid=CustomGrid(2, 5), show_crop_marks=True, numbered=True, fit="cover"
            ),
        )
        PosterService().create(request)
        reader = PdfReader(out)
        self.assertEqual(len(reader.pages), 10)
        self.assertIn("página 2", reader.pages[0].extract_text())
        self.assertIn("10 / 10", reader.pages[-1].extract_text())
        self.assertEqual(
            reader.pages[0]["/Resources"]["/XObject"]["/Arte"]["/Subtype"], "/Form"
        )
        self.assertTrue(any(b < 100 for b in rendered(out, 0.4)[0]))

    def test_jpeg_and_transparent_png(self):
        for mode, ext in (("RGB", "jpg"), ("RGBA", "png")):
            path = self.folder / ("origem." + ext)
            with Image.new(mode, (2200, 800), "blue") as im:
                im.save(path)
            PosterService().create(
                PosterRequest(
                    path,
                    self.target,
                    overwrite=True,
                    layout=PosterLayout(grid=CustomGrid(3, 1)),
                )
            )
            with PdfReader(self.target) as reader:
                images = [p["/Resources"]["/XObject"]["/Arte"] for p in reader.pages]
                self.assertEqual(len({i.indirect_reference.idnum for i in images}), 1)
                self.assertEqual(images[0]["/Width"], 2200)
                if mode == "RGB":
                    self.assertEqual(images[0]._data, path.read_bytes())

    def test_organization_preserves_order_content_rotation_and_sources(self):
        second = self.folder / "outra.pdf"
        make_pdf(second, text_lines=[(20, 300, 18, "Fim")])
        before = [p.read_bytes() for p in (self.source, second)]
        a, b = map(self.service.inspect_material, (self.source, second))
        plan = (Sheet(3, a, 1, 90), Sheet(2, b, 0), Sheet(1, a, 0), Sheet(4, a, 1, 180))
        self.service.organize(plan, self.target)
        with PdfReader(self.target) as result:
            self.assertEqual([p.rotation for p in result.pages], [90, 0, 0, 180])
            self.assertEqual(
                [p.extract_text().splitlines()[0] for p in result.pages],
                ["Ciências página 2", "Fim", "Ciências página 1", "Ciências página 2"],
            )
        self.assertEqual(before, [p.read_bytes() for p in (self.source, second)])
        make_pdf(second, count=2)
        previous = self.target.read_bytes()
        with self.assertRaisesRegex(InvalidPdfError, "mudou"):
            self.service.organize(plan, self.target, overwrite=True)
        self.assertEqual(previous, self.target.read_bytes())

    def test_compress_preserves_rendering_text_and_optimized_destination(self):
        original = self.source.read_bytes()
        result = self.service.compress(self.source, self.target)
        self.assertLess(result.final_bytes, result.original_bytes)
        self.assertEqual(rendered(self.source, 1.3), rendered(self.target, 1.3))
        with PdfReader(self.source) as a, PdfReader(self.target) as b:
            self.assertEqual(
                [p.extract_text() for p in a.pages], [p.extract_text() for p in b.pages]
            )
        self.assertEqual(original, self.source.read_bytes())
        blank = self.folder / "minimo.pdf"
        writer = PdfWriter()
        writer.add_blank_page(300, 400)
        writer.write(blank)
        previous = self.target.read_bytes()
        result = self.service.compress(blank, self.target, overwrite=True)
        self.assertIsNone(result.output_path)
        self.assertEqual(previous, self.target.read_bytes())

    def test_both_operations_cancel_and_reject_sensitive_files(self):
        src = self.service.inspect_material(self.source)
        self.target.write_bytes(b"anterior")
        for method, arg in (
            (self.service.organize, [Sheet(12, src, 0)]),
            (self.service.compress, self.source),
        ):
            event = Event()
            with self.assertRaises(PdfOperationCancelled):
                method(
                    arg,
                    self.target,
                    overwrite=True,
                    cancel_event=event,
                    progress=lambda p: event.set() if p.completed_items else None,
                )
            self.assertEqual(self.target.read_bytes(), b"anterior")
        for key in ("/AcroForm", "/Perms", "/AA", "password", "bad"):
            writer = PdfWriter()
            writer.add_blank_page(100, 100)
            if key == "password":
                writer.encrypt("segredo")
            elif key != "bad":
                writer.root_object[NameObject(key)] = DictionaryObject()
            writer.write(self.source)
            if key == "bad":
                self.source.write_bytes(b"nao PDF")
            with self.assertRaises(PdfToolsError):
                self.service.inspect_material(self.source)
            with self.assertRaises(PdfToolsError):
                self.service.compress(self.source, self.target, overwrite=True)
        self.assertEqual(self.target.read_bytes(), b"anterior")

    def test_failure_and_source_change_during_compression(self):
        self.target.write_bytes(b"anterior")
        with (
            patch("pdf_tools._optimize_streams", side_effect=OSError),
            self.assertRaises(PdfToolsError),
        ):
            self.service.compress(self.source, self.target, overwrite=True)

        def update(p):
            if p.completed_items == 1:
                with self.source.open("ab") as handle:
                    handle.write(b" ")

        with self.assertRaises(PdfToolsError):
            self.service.compress(
                self.source, self.target, overwrite=True, progress=update
            )
        self.assertEqual(self.target.read_bytes(), b"anterior")

    def test_text_is_searchable(self):
        source = self.folder / "turma.txt"
        content = (
            "Ação 123 · ½ + ⅓ · 你好\n\n" + "x" * 8000 + "\n" + "Ciências 2,5\n" * 600
        )
        source.write_text(content, encoding="utf-8-sig")
        result = DocumentsConversionService().convert(
            DocumentConversionRequest(
                source, self.target, input_format=DocumentInputFormat.TXT
            )
        )
        self.assertEqual(result.status, DocumentConversionStatus.COMPLETED)
        with PdfReader(self.target) as reader:
            text = "".join(p.extract_text() for p in reader.pages)
            self.assertIn(content.splitlines()[0], text)
            self.assertEqual(text.count("Ciências 2,5"), 600)
            self.assertEqual(text.count("x"), 8000)
            self.assertGreater(len(reader.pages), 12)

    def test_valid_extensions_and_offline_policy(self):
        from xml.etree import ElementTree as ET
        from zipfile import ZipFile

        for ext in ("pptx", "xlsx", "odp", "ods", "rtf"):
            path = self.folder / ("aula." + ext)
            sample_document(path)
            fmt = DocumentInputFormat(ext.upper())
            self.assertEqual(_validate_office(path, fmt), path)
            if ext != "rtf":
                require_offline_document(path, None)
                with ZipFile(path, "a") as package:
                    package.writestr(
                        "extra.xml",
                        '<item><f>WEBSERVICE("https://example.invalid")</f></item>',
                    )
                with self.assertRaises(ValueError):
                    require_offline_document(path, None)
            else:
                path.write_bytes(rb"{\rtf1\ansi{\object embedded}}")
                with self.assertRaises(ValueError):
                    _validate_office(path, fmt)
        ns = "{http://openoffice.org/2001/registry}"
        root = ET.fromstring(_PROFILE_CONFIGURATION)
        scripting = next(
            x
            for x in root
            if x.get(ns + "path") == "/org.openoffice.Office.Common/Security/Scripting"
        )
        self.assertEqual(
            {prop.get(ns + "name") for prop in scripting},
            {
                "DisableMacrosExecution",
                "DisableActiveContent",
                "BlockUntrustedRefererLinks",
                "MacroSecurityLevel",
            },
        )
