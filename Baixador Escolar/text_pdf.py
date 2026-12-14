"""Texto Unicode paginado com a fonte OFL local. Nenhuma fonte do sistema é incorporada."""

from pathlib import Path
from struct import unpack_from, pack
from functools import lru_cache
import os

from PIL import ImageFont
from pypdf.generic import (
    NameObject as N,
    NumberObject as Num,
    DictionaryObject as Dict,
    ArrayObject as Array,
    DecodedStreamObject,
    TextStringObject,
)

FONT = (
    Path(__file__).resolve().parent / "ui_qt/fonts/NunitoSans[YTLC,opsz,wdth,wght].ttf"
)


def _stream(writer, data, **attributes):
    obj = DecodedStreamObject()
    obj.set_data(data)
    encoded = obj.flate_encode()
    encoded.update({N("/" + k): v for k, v in attributes.items()})
    return writer._add_object(encoded)


def _map(writer, chars, wide=True):
    size = 4 if wide else 2
    lines = [
        "/CIDInit /ProcSet findresource begin",
        "12 dict begin",
        "begincmap",
        "/CIDSystemInfo << /Registry (Adobe) /Ordering (UCS) /Supplement 0 >> def",
        "/CMapName /Adobe-Identity-UCS def",
        "/CMapType 2 def",
        "1 begincodespacerange",
        f"<{'0' * size}> <{'F' * size}>",
        "endcodespacerange",
    ]
    chars = list(chars)
    for i in range(0, len(chars), 100):
        group = chars[i : i + 100]
        lines.append(f"{len(group)} beginbfchar")
        lines.extend(
            f"<{cid:0{size}X}> <{char.encode('utf-16-be').hex()}>"
            for cid, char in enumerate(group, i + 1)
        )
        lines.append("endbfchar")
    lines.extend(
        ["endcmap", "CMapName currentdict /CMap defineresource pop", "end", "end"]
    )
    return _stream(writer, "\n".join(lines).encode())


@lru_cache(maxsize=1)
def _metrics():
    # Leitor apenas da cmap 4 da Nunito Sans distribuída com o aplicativo.
    data = FONT.read_bytes()

    def u16(pos):
        return unpack_from(">H", data, pos)[0]

    tables = {}
    for pos in range(12, 12 + 16 * u16(4), 16):
        tag, _, start, _ = unpack_from(">4sIII", data, pos)
        tables[tag] = start
    start = tables[b"cmap"]
    base = start + unpack_from(">I", data, start + 8)[0]
    if u16(base) != 4:
        raise ValueError("Tabela da Nunito Sans incompatível.")
    length = u16(base + 6)
    em = u16(tables[b"head"] + 18)
    last = u16(tables[b"hhea"] + 34) - 1
    result = {}
    for offset in range(0, length, 2):
        end = base + 14 + offset
        first = end + length + 2
        delta = first + length
        relative = delta + length
        for code in range(u16(first), min(65534, u16(end)) + 1):
            gid = (
                code
                if not u16(relative)
                else u16(relative + u16(relative) + 2 * (code - u16(first)))
            )
            gid = (gid + u16(delta)) % 65536 if gid else 0
            if gid:
                advance = u16(tables[b"hmtx"] + 4 * min(last, gid))
                result[chr(code)] = (gid, round(advance * 1000 / em))
    return data, result


class TextFonts:
    def __init__(self, writer):
        self.writer = writer
        self.data, self.metrics = _metrics()
        self.normal = {}
        self.other = {}
        self.resources = Dict()

    def width(self, char):
        return self.metrics.get(char, (0, 1000))[1]

    def line(self, text):
        chunks = []
        last = None
        for char in text:
            if char in self.metrics:
                name = "N"
                cid = self.normal.setdefault(char, len(self.normal) + 1)
                code = f"{cid:04X}"
            else:
                pos = self.other.setdefault(char, len(self.other))
                if pos >= 2048:
                    raise ValueError("O texto requer muitos símbolos diferentes.")
                name = f"U{pos // 240}"
                code = f"{pos % 240 + 1:02X}"
            if name != last:
                if last:
                    chunks.append("> Tj ")
                chunks.append(f"/{name} 11 Tf <")
                last = name
            chunks.append(code)
        if last:
            chunks.append("> Tj")
        return "".join(chunks)

    def finish(self, checkpoint):
        if self.normal:
            font = N("/NunitoSans")
            desc = Dict(
                {
                    N("/Type"): N("/FontDescriptor"),
                    N("/FontName"): font,
                    N("/Flags"): Num(32),
                    N("/FontBBox"): Array(map(Num, (-1100, -420, 2300, 1250))),
                    N("/Ascent"): Num(1011),
                    N("/Descent"): Num(-353),
                    N("/CapHeight"): Num(705),
                    N("/ItalicAngle"): Num(0),
                    N("/StemV"): Num(80),
                    N("/FontFile2"): _stream(
                        self.writer, self.data, Length1=Num(len(self.data))
                    ),
                }
            )
            mapped = bytes(2) + b"".join(
                pack(">H", self.metrics[c][0]) for c in self.normal
            )
            face = Dict(
                {
                    N("/Type"): N("/Font"),
                    N("/Subtype"): N("/CIDFontType2"),
                    N("/BaseFont"): font,
                    N("/CIDSystemInfo"): Dict(
                        {
                            N("/Registry"): TextStringObject("Adobe"),
                            N("/Ordering"): TextStringObject("Identity"),
                            N("/Supplement"): Num(0),
                        }
                    ),
                    N("/FontDescriptor"): self.writer._add_object(desc),
                    N("/CIDToGIDMap"): _stream(self.writer, mapped),
                    N("/W"): Array(
                        [Num(1), Array(Num(self.width(c)) for c in self.normal)]
                    ),
                }
            )
            self.resources[N("/N")] = self.writer._add_object(
                Dict(
                    {
                        N("/Type"): N("/Font"),
                        N("/Subtype"): N("/Type0"),
                        N("/BaseFont"): font,
                        N("/Encoding"): N("/Identity-H"),
                        N("/DescendantFonts"): Array([self.writer._add_object(face)]),
                        N("/ToUnicode"): _map(self.writer, self.normal),
                    }
                )
            )
        for i in range(0, len(self.other), 240):
            self._symbols(i // 240, list(self.other)[i : i + 240], checkpoint)

    def _symbols(self, index, chars, checkpoint):
        # Glifos de reserva Type 3 com mapa de cópia próprio, sem distribuir o arquivo da fonte.
        from PIL import Image, ImageDraw

        system = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
        fallback = next(
            (
                system / name
                for name in ("msyh.ttc", "segoeui.ttf")
                if (system / name).is_file()
            ),
            FONT,
        )
        cjk = ImageFont.truetype(fallback, 64)
        regular = (
            ImageFont.truetype(system / "segoeui.ttf", 64)
            if (system / "segoeui.ttf").is_file()
            else cjk
        )
        procs = Dict()
        names = Array([Num(1)])
        for i, char in enumerate(chars):
            checkpoint()
            face = cjk if 0x3000 <= ord(char) <= 0xFAFF else regular
            name = N(f"/g{i}")
            names.append(name)
            with Image.new("1", (72, 80), 1) as glyph:
                ImageDraw.Draw(glyph).text((36, 60), char, 0, font=face, anchor="ms")
                data = glyph.tobytes().hex()
            commands = f"1000 0 0 -250 1000 950 d1 q 1000 0 0 1200 0 -250 cm BI /W 72 /H 80 /IM true /BPC 1 /F /AHx ID\n{data}>\nEI Q"
            procs[name] = _stream(self.writer, commands.encode())
        from pypdf.generic import FloatObject

        self.resources[N(f"/U{index}")] = self.writer._add_object(
            Dict(
                {
                    N("/Type"): N("/Font"),
                    N("/Subtype"): N("/Type3"),
                    N("/FontBBox"): Array(map(Num, (0, -250, 1000, 950))),
                    N("/FontMatrix"): Array(
                        map(FloatObject, (0.001, 0, 0, 0.001, 0, 0))
                    ),
                    N("/CharProcs"): procs,
                    N("/Encoding"): Dict(
                        {N("/Type"): N("/Encoding"), N("/Differences"): names}
                    ),
                    N("/FirstChar"): Num(1),
                    N("/LastChar"): Num(len(chars)),
                    N("/Widths"): Array(Num(1000) for _ in chars),
                    N("/Resources"): Dict(),
                    N("/ToUnicode"): _map(self.writer, chars, False),
                }
            )
        )

    def page(self, lines):
        page = self.writer.add_blank_page(width=595.276, height=841.89)
        page[N("/Resources")] = Dict({N("/Font"): self.resources})
        commands = (
            "BT 48 782 Td 16 TL\n"
            + "\nT*\n".join(self.line(line) for line in lines)
            + "\nET"
        )
        page[N("/Contents")] = _stream(self.writer, commands.encode())
