"""Contratos do compressor em PDFs com recursos JPEG já comprimidos."""

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from PIL import Image
from pypdf import PdfReader, PdfWriter
from pypdf.generic import NameObject as Name, NumberObject, StreamObject

from pdf_tools import PdfToolsService
from tests.goal08_compression_campaign import photo, put_image, raster


class JpegCompressionTests(TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.source = self.root / "aula.pdf"
        self.target = self.root / "resultado.pdf"

    def build(self, *, shared=False, masked=False):
        with PdfWriter() as writer, Image.new("RGB", (256, 256), "#2a6080") as image:
            for y in range(0, 256, 4):
                image.paste((255 - y, y, 30), (0, y, 256, y + 2))
            for i in range(2):
                page = writer.add_blank_page(240, 260)
                if not i or not shared:
                    ref = photo(writer, image, 89)
                if masked:
                    mask = StreamObject()
                    mask.set_data(bytes([64 + 128 * i]) * 256**2)
                    mask.update(
                        {
                            Name("/Type"): Name("/XObject"),
                            Name("/Subtype"): Name("/Image"),
                            Name("/ColorSpace"): Name("/DeviceGray"),
                            Name("/Width"): NumberObject(256),
                            Name("/Height"): NumberObject(256),
                            Name("/BitsPerComponent"): NumberObject(8),
                        }
                    )
                    ref.get_object()[Name("/SMask")] = writer._add_object(mask)
                put_image(
                    writer, page, ref, 32 if not i else 200, 20, 18, rotate=bool(i)
                )
                if masked:
                    # Conteúdo vetorial sem compressão garante uma saída a conferir.
                    commands = StreamObject()
                    commands.set_data(
                        b"0.5 w 0 G 0 0 m 5 5 l S\n" * 100
                        + page.get_contents().get_data()
                    )
                    page[Name("/Contents")] = writer._add_object(commands)
            if masked:
                writer.compress_identical_objects(
                    remove_duplicates=False, remove_unreferenced=True
                )
            writer.write(self.source)

    def compress(self):
        data = self.source.read_bytes()
        with patch(
            "PIL.Image.open",
            side_effect=AssertionError("Tentativa de decodificar JPEG"),
        ):
            result = PdfToolsService().compress(
                self.source, self.target, overwrite=True
            )
        self.assertEqual(data, self.source.read_bytes())
        self.assertEqual({self.source, self.target}, set(self.root.iterdir()))
        return result

    def test_already_shared_jpeg_keeps_previous_destination(self):
        self.build(shared=True)
        self.target.write_bytes(b"anterior")
        self.assertIsNone(self.compress().output_path)
        self.assertEqual(self.target.read_bytes(), b"anterior")

    def test_duplicate_jpeg_is_shared_without_reencoding(self):
        self.build()
        result = self.compress()
        self.assertLess(result.final_bytes, result.original_bytes)
        self.check_pair(shared=True)

    def test_different_soft_masks_on_identical_jpegs_remain_distinct(self):
        self.build(masked=True)
        self.assertEqual(self.compress().output_path, self.target)
        self.check_pair(shared=False)

    def check_pair(self, *, shared):
        with PdfReader(self.source) as a, PdfReader(self.target) as b:
            references = []
            for i, (left, right) in enumerate(zip(a.pages, b.pages, strict=True)):
                old = left["/Resources"]["/XObject"]["/Foto"]
                new = right["/Resources"]["/XObject"]["/Foto"]
                self.assertEqual(new["/Filter"], "/DCTDecode")
                self.assertEqual(new._data, old._data)
                if not shared:
                    self.assertEqual(old["/SMask"].get_data(), new["/SMask"].get_data())
                references.append(new.indirect_reference)
                with (
                    raster(self.source, i, 150 / 72) as original,
                    raster(self.target, i, 150 / 72) as output,
                ):
                    self.assertEqual(original.size, output.size)
                    self.assertEqual(original.tobytes(), output.tobytes())
            self.assertEqual(len(references), 2)
            self.assertEqual(references[0] == references[1], shared)
