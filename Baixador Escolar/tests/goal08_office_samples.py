"""Entradas sintéticas para a campanha local do GOAL 08, sem componentes adicionais."""

from io import BytesIO
from zipfile import ZipFile, ZIP_DEFLATED
from PIL import Image

OD = "urn:oasis:names:tc:opendocument:xmlns:"
REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
OO = "http://schemas.openxmlformats.org/"
XS = OO + "spreadsheetml/2006/main"
NS = (
    " ".join(
        f'xmlns:{n}="{OD}{"drawing" if n == "draw" else n}:1.0"'
        for n in ("office", "text", "draw", "table", "style", "presentation")
    )
    + f' xmlns:svg="{OD}svg-compatible:1.0" xmlns:fo="{OD}xsl-fo-compatible:1.0" xmlns:xlink="http://www.w3.org/1999/xlink"'
)


def relations(*items):
    return (
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        + "".join(
            f'<Relationship Id="rId{i}" Type="{REL}/{kind}" Target="{target}"/>'
            for i, (kind, target) in enumerate(items, 1)
        )
        + "</Relationships>"
    )


def sample_document(path):
    kind = path.suffix[1:]
    image = BytesIO()
    with Image.new("RGB", (200, 80), "#187347") as stamp:
        stamp.save(image, "PNG")
    if kind == "rtf":
        path.write_bytes(
            rb"{\rtf1\ansi\ansicpg1252{\fonttbl{\f0\fswiss Arial;}}{\colortbl;\red24\green115\blue71;}\f0\fs36\cf1 Aula de ci\'eancias 18\par\page Turma 25\par}"
        )
        return
    with ZipFile(path, "w") as archive:

        def part(name, content):
            archive.writestr(name, content, compress_type=ZIP_DEFLATED)

        if kind in ("odt", "odp", "ods"):
            doc = {"odt": "text", "odp": "presentation", "ods": "spreadsheet"}[kind]
            mime = "application/vnd.oasis.opendocument." + doc
            archive.writestr("mimetype", mime)
            pic = '<draw:frame svg:width="4cm" svg:height="1.6cm" svg:x="2cm" svg:y="6cm"><draw:image xlink:href="Pictures/fig.png" xlink:type="simple" xlink:show="embed" xlink:actuate="onLoad"/></draw:frame>'
            paragraphs = ""
            for i, title in enumerate(["Ciências 18", "Turma 25"], 1):
                if kind == "odp":
                    paragraphs += f'<draw:page draw:name="Aula{i}" draw:master-page-name="Master"><draw:frame svg:width="16cm" svg:height="3cm" svg:x="2cm" svg:y="2cm"><draw:text-box><text:p>{title}</text:p></draw:text-box></draw:frame>{pic}</draw:page>'
                elif kind == "ods":
                    paragraphs += f'<table:table table:name="Aula{i}" table:style-name="sheet" table:print-ranges="Aula{i}.A1:Aula{i}.B1"><table:table-column table:style-name="col"/><table:table-column/><table:table-row><table:table-cell table:style-name="cell" office:value-type="string"><text:p>{title}</text:p></table:table-cell><table:table-cell office:value-type="float" office:value="42"><text:p>42</text:p></table:table-cell></table:table-row><table:table-row><table:table-cell office:value-type="string"><text:p>OMITIR</text:p></table:table-cell></table:table-row></table:table>'
                else:
                    paragraphs += f"<text:p>{title}{pic}</text:p>"
            part("Pictures/fig.png", image.getvalue())
            part(
                "content.xml",
                f'<office:document-content {NS} office:version="1.3"><office:automatic-styles><style:style style:name="sheet" style:family="table" style:master-page-name="Master"/><style:style style:name="col" style:family="table-column"><style:table-column-properties style:column-width="7cm"/></style:style><style:style style:name="cell" style:family="table-cell"><style:table-cell-properties fo:background-color="#187347"/></style:style></office:automatic-styles><office:body><office:{doc}>{paragraphs}</office:{doc}></office:body></office:document-content>',
            )
            part(
                "styles.xml",
                f'<office:document-styles {NS} office:version="1.3"><office:automatic-styles><style:page-layout style:name="pm"><style:page-layout-properties fo:page-width="29.7cm" fo:page-height="21cm" style:print-orientation="landscape"/></style:page-layout></office:automatic-styles><office:master-styles><style:master-page style:name="Master" style:page-layout-name="pm"/></office:master-styles></office:document-styles>',
            )
            part(
                "META-INF/manifest.xml",
                f'<manifest:manifest xmlns:manifest="{OD}manifest:1.0">'
                + "".join(
                    f'<manifest:file-entry manifest:media-type="{t}" manifest:full-path="{n}"/>'
                    for n, t in [
                        ("/", mime),
                        ("content.xml", "text/xml"),
                        ("styles.xml", "text/xml"),
                        ("Pictures/fig.png", "image/png"),
                    ]
                )
                + "</manifest:manifest>",
            )
            return
        main, typ = {
            "pptx": ("ppt/presentation.xml", "presentationml.presentation"),
            "xlsx": ("xl/workbook.xml", "spreadsheetml.sheet"),
            "docx": ("word/document.xml", "wordprocessingml.document"),
        }[kind]
        part("_rels/.rels", relations(("officeDocument", main)))
        types = {main: typ + ".main"}
        if kind == "docx":
            part(
                main,
                f'<w:document xmlns:w="{OO}wordprocessingml/2006/main"><w:body><w:p><w:r><w:rPr><w:color w:val="187347"/></w:rPr><w:t>Ciências 18</w:t><w:br w:type="page"/><w:t>Turma 25</w:t></w:r></w:p></w:body></w:document>',
            )
        if kind == "xlsx":
            part(
                main,
                f'<workbook xmlns="{XS}" xmlns:r="{REL}"><sheets><sheet name="Aula 1" sheetId="1" r:id="rId1"/><sheet name="Aula 2" sheetId="2" r:id="rId2"/></sheets><definedNames>'
                + "".join(
                    f'<definedName name="_xlnm.Print_Area" localSheetId="{i - 1}">&apos;Aula {i}&apos;!$A$1:$B$1</definedName>'
                    for i in (1, 2)
                )
                + "</definedNames></workbook>",
            )
            part(
                "xl/_rels/workbook.xml.rels",
                relations(
                    ("worksheet", "worksheets/sheet1.xml"),
                    ("worksheet", "worksheets/sheet2.xml"),
                    ("styles", "styles.xml"),
                ),
            )
            part(
                "xl/styles.xml",
                f'<styleSheet xmlns="{XS}"><fonts count="2"><font><sz val="11"/><name val="Arial"/></font><font><color rgb="FF187347"/><sz val="16"/><name val="Arial"/></font></fonts><fills count="1"><fill><patternFill patternType="none"/></fill></fills><borders count="1"><border/></borders><cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs><cellXfs count="2"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/><xf numFmtId="0" fontId="1" fillId="0" borderId="0" xfId="0" applyFont="1"/></cellXfs></styleSheet>',
            )
            types["xl/styles.xml"] = "spreadsheetml.styles"
            for i, title in enumerate(["Ciências 18", "Turma 25"], 1):
                name = f"xl/worksheets/sheet{i}.xml"
                types[name] = "spreadsheetml.worksheet"
                part(
                    name,
                    f'<worksheet xmlns="{XS}"><cols><col min="1" max="2" width="32" customWidth="1"/></cols><sheetData><row r="1" ht="30" customHeight="1"><c r="A1" s="1" t="inlineStr"><is><t>{title}</t></is></c><c r="B1"><f>SUM(21,21)</f><v>42</v></c></row><row r="2"><c r="A2" t="inlineStr"><is><t>OMITIR</t></is></c></row></sheetData><pageSetup paperSize="9" orientation="landscape" scale="90"/></worksheet>',
                )
        if kind == "pptx":
            ns = f'xmlns:p="{OO}presentationml/2006/main" xmlns:a="{OO}drawingml/2006/main" xmlns:r="{REL}"'
            part(
                main,
                f'<p:presentation {ns}><p:sldIdLst><p:sldId id="256" r:id="rId1"/><p:sldId id="257" r:id="rId2"/></p:sldIdLst><p:sldSz cx="9144000" cy="6858000"/><p:notesSz cx="6858000" cy="9144000"/></p:presentation>',
            )
            part(
                "ppt/_rels/presentation.xml.rels",
                relations(
                    ("slide", "slides/slide1.xml"), ("slide", "slides/slide2.xml")
                ),
            )
            part("ppt/media/fig.png", image.getvalue())
            for i, title in enumerate(["Ciências 18", "Turma 25"], 1):
                name = f"ppt/slides/slide{i}.xml"
                types[name] = "presentationml.slide"
                part(
                    f"ppt/slides/_rels/slide{i}.xml.rels",
                    relations(("image", "../media/fig.png")),
                )
                part(
                    name,
                    f'<p:sld {ns}><p:cSld><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr/><p:sp><p:nvSpPr><p:cNvPr id="2" name="Titulo"/><p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr><p:spPr><a:xfrm><a:off x="720000" y="720000"/><a:ext cx="5700000" cy="1400000"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr><p:txBody><a:bodyPr/><a:lstStyle/><a:p><a:r><a:rPr sz="3200"/><a:t>{title}</a:t></a:r></a:p></p:txBody></p:sp><p:pic><p:nvPicPr><p:cNvPr id="3" name="Figura"/><p:cNvPicPr/><p:nvPr/></p:nvPicPr><p:blipFill><a:blip r:embed="rId1"/><a:stretch><a:fillRect/></a:stretch></p:blipFill><p:spPr><a:xfrm><a:off x="720000" y="2160000"/><a:ext cx="1440000" cy="576000"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr></p:pic></p:spTree></p:cSld></p:sld>',
                )
        part(
            "[Content_Types].xml",
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Default Extension="png" ContentType="image/png"/>'
            + "".join(
                f'<Override PartName="/{n}" ContentType="application/vnd.openxmlformats-officedocument.{t}+xml"/>'
                for n, t in types.items()
            )
            + "</Types>",
        )
