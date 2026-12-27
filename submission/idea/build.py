"""Builds the idea document as a Word file and a PDF.

    python submission/idea/build.py

The words are in content.py and the drawings in figures.py. Word (Windows) fills in the contents list,
puts the fonts inside the file and prints the PDF.
"""
import ctypes
import io
import re
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import pymupdf
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_ALIGN_VERTICAL
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.opc.constants import RELATIONSHIP_TYPE
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Mm, Pt, RGBColor
from PIL import Image

import content
import figures

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "submission" / "Orvia-idea-document.docx"
INK, GREY, VIOLET, LINE, PALE = "101426", "4A5069", "5535E8", "8E88B3", "EFECFD"
MARKUP = re.compile(r"(\*\*.+?\*\*|\*[^*]+?\*|\[[^\]]+\]\([^)]+\)|`[^`]+`|\^[a-z,]+\^)")


def el(tag: str, **values):
    """A bare XML element: el("w:sz", val=20)."""
    out = OxmlElement(tag)
    for key, value in values.items():
        out.set(qn(f"w:{key}"), str(value))
    return out


class Doc:
    def __init__(self, drawings: dict):
        self.d, self.drawings, self.used, self.ids = Document(), drawings, [], 100
        section = self.d.sections[0]
        section.page_width, section.page_height = Mm(210), Mm(297)
        section.left_margin = section.right_margin = Mm(22)
        section.top_margin, section.bottom_margin = Mm(20), Mm(20)
        section.header_distance = section.footer_distance = Mm(10)
        section.different_first_page_header_footer = True
        self.styles()
        self.footer(section)

    # how things look

    def style(self, name, size, color=INK, face="Mukta", bold=False, before=0.0, after=0.0, line=0.88, keep=False, base=None):
        styles = self.d.styles
        style = styles[name] if name in [s.name for s in styles] else styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
        if base:
            style.base_style = styles[base]
        props = style.element.get_or_add_rPr()
        for child in list(props):
            props.remove(child)
        props.append(el("w:rFonts", ascii=face, hAnsi=face, cs=face, eastAsia=face))
        if bold:
            props.extend([el("w:b"), el("w:bCs")])
        props.extend([el("w:color", val=color), el("w:sz", val=int(size * 2)), el("w:szCs", val=int(size * 2)), el("w:lang", val="en-IN", bidi="hi-IN")])
        shape = style.paragraph_format
        shape.space_before, shape.space_after, shape.line_spacing, shape.keep_with_next, shape.widow_control = Pt(before), Pt(after), line, keep, True
        return style

    def styles(self):
        self.style("Normal", 10.5, after=5.5)
        self.style("Heading 1", 20, bold=True, before=17, after=6, line=0.8, keep=True)
        self.style("Heading 2", 12.5, bold=True, before=9, after=3, line=0.82, keep=True)
        self.style("Title", 33, "FFFFFF", "Mukta SemiBold", line=0.74, after=12)
        self.style("Cover", 14, "FFFFFF", line=0.84)
        self.style("Table", 9.5, line=0.84)
        self.style("Note", 8.8, GREY, before=3, after=8, line=0.84)
        self.style("Quote", 12, VIOLET, "Mukta Medium", before=1, after=6)
        self.style("Source", 8.8, after=2, line=0.82)
        self.style("Footer", 8.8, GREY)
        self.style("toc 1", 10.5, line=0.8, base="Normal")
        self.style("List Bullet", 10.5, after=2.5)
        for name in ("Normal", "List Bullet"):  # straight edges on both sides
            self.d.styles[name].paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        for name in ("Title", "Cover", "Table", "Note", "Quote", "Source", "Footer", "toc 1"):
            self.d.styles[name].paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
        title = self.d.styles["Title"].element.pPr  # the line Word draws under a title
        for border in title.findall(qn("w:pBdr")):
            title.remove(border)
        bullets = self.d.styles["List Bullet"].paragraph_format
        bullets.left_indent, bullets.first_line_indent = Mm(5), Mm(-5)
        numbering = self.d.part.numbering_part.element  # section numbers
        numbering.insert(0, parse_xml(f'<w:abstractNum {nsdecls("w")} w:abstractNumId="90"><w:multiLevelType w:val="singleLevel"/><w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="decimal"/><w:pStyle w:val="Heading1"/>'
                                      f'<w:lvlText w:val="%1"/><w:lvlJc w:val="left"/><w:pPr><w:tabs><w:tab w:val="num" w:pos="680"/></w:tabs><w:ind w:left="680" w:hanging="680"/></w:pPr><w:rPr><w:color w:val="{VIOLET}"/></w:rPr></w:lvl></w:abstractNum>'))
        numbering.append(parse_xml(f'<w:num {nsdecls("w")} w:numId="90"><w:abstractNumId w:val="90"/></w:num>'))
        heading = self.d.styles["Heading 1"].element.get_or_add_pPr()
        heading.get_or_add_numPr().get_or_add_numId().val = 90
        heading.insert_element_before(parse_xml(f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="10" w:space="2" w:color="{VIOLET}"/></w:pBdr>'),
                                      "w:shd", "w:tabs", "w:suppressAutoHyphens", "w:spacing", "w:ind", "w:contextualSpacing", "w:jc", "w:outlineLvl")

    def footer(self, section):
        line = section.footer.paragraphs[0]
        for tabs in self.d.styles["Footer"].element.iter(qn("w:tabs")):
            tabs.clear()
        line.paragraph_format.tab_stops.add_tab_stop(Mm(166), WD_TAB_ALIGNMENT.RIGHT)
        line.add_run("Orvia idea document, December 2026\t")
        self.field(line, "PAGE", "1")

    def field(self, p, code, shown=""):
        for kind in ("begin", "code", "separate", "shown", "end"):
            run = p.add_run()
            if kind == "code":
                run._r.append(el("w:instrText"))
                run._r[-1].text = f" {code} "
                run._r[-1].set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
            elif kind == "shown":
                run.text = shown
            else:
                run._r.append(el("w:fldChar", fldCharType=kind))

    # words

    def words(self, p, text, bold=False, color=None):
        """Adds text with the small markup explained in content.py."""
        for part in MARKUP.split(text):
            if not part:
                continue
            if part.startswith("^"):
                for i, key in enumerate(part.strip("^").split(",")):
                    if key not in self.used:
                        self.used.append(key)
                    if i:
                        self.run(p, ", ", raised=True)
                    self.link(p, str(self.used.index(key) + 1), anchor=f"source_{key}", raised=True)
            elif part.startswith("**"):
                self.words(p, part[2:-2], True, color)
            elif part.startswith("*") and len(part) > 2:
                self.run(p, part[1:-1], bold, color, italic=True)
            elif part.startswith("["):
                self.link(p, *re.match(r"\[(.+)\]\((.+)\)", part).groups())
            elif part.startswith("`"):
                self.run(p, part[1:-1], face="Consolas", size=9)
            else:
                self.run(p, part, bold, color)
        return p

    def run(self, p, text, bold=False, color=None, italic=False, raised=False, face=None, size=None):
        for piece in re.split(r"([\u0900-\u097f][\u0900-\u097f\s,।]*)", text):  # Hindi and Marathi use the other half of Word's font settings
            if not piece:
                continue
            run = p.add_run(piece)
            run.bold, run.italic = bold or None, italic or None
            if color:
                run.font.color.rgb = RGBColor.from_string(color)
            if raised:
                run.font.superscript, run.font.color.rgb = True, RGBColor.from_string(VIOLET)
            if face:
                run.font.name, run.font.size = face, Pt(size)
            if re.match(r"[\u0900-\u097f]", piece):
                props = run._r.get_or_add_rPr()
                if bold:
                    props.find(qn("w:b")).addnext(el("w:bCs"))
                props.append(el("w:cs"))
        return p

    def link(self, p, text, address=None, anchor=None, raised=False):
        out = OxmlElement("w:hyperlink")
        if address:
            out.set(qn("r:id"), p.part.relate_to(address, RELATIONSHIP_TYPE.HYPERLINK, is_external=True))
        else:
            out.set(qn("w:anchor"), anchor)
        before = len(p._p)
        self.run(p, text, color=VIOLET, raised=raised)
        for run in list(p._p)[before:]:
            out.append(run)
        p._p.append(out)

    def para(self, text, style=None):
        return self.words(self.d.add_paragraph(style=style), text)

    def p(self, text):
        self.para(text)

    def note(self, text):
        self.para(text, "Note")

    def quote(self, text):
        self.para(text, "Quote")

    def bullets(self, items):
        for item in items:
            self.para(item, "List Bullet")
        self.d.paragraphs[-1].paragraph_format.space_after = Pt(7)

    def numbers(self, items):
        table = self.grid([10, 156], len(items))
        for i, (row, item) in enumerate(zip(table.rows, items), 1):
            number, words = row.cells
            self.cell(number, str(i), VIOLET, True, fill=PALE).alignment = WD_ALIGN_PARAGRAPH.CENTER
            self.cell(words, item)
            for cell in row.cells:
                cell.paragraphs[0].paragraph_format.keep_with_next = i < len(items)
        self.gap()

    def h1(self, text, numbered=True):
        p = self.d.add_heading(text, 1)
        if not numbered:
            p._p.get_or_add_pPr().get_or_add_numPr().get_or_add_numId().val = 0
            p.paragraph_format.left_indent = p.paragraph_format.first_line_indent = 0
        if text == "In short":
            p.paragraph_format.space_before = 0
            p.paragraph_format.page_break_before = True

    def h2(self, text):
        self.d.add_heading(text, 2)

    def contents(self):
        self.field(self.d.add_paragraph(), 'TOC \\o "1-1" \\h \\z', "Word fills this in")

    # tables

    def grid(self, widths, rows):
        table = self.d.add_table(rows=rows, cols=len(widths))
        table.autofit = False
        props = table._tbl.tblPr
        edge = f'w:val="single" w:sz="4" w:space="0" w:color="{LINE}"'
        for part in (f'<w:tblInd {nsdecls("w")} w:w="100" w:type="dxa"/>',  # Word starts a table one cell margin to the left
                     f'<w:tblBorders {nsdecls("w")}><w:top {edge}/><w:left {edge}/><w:bottom {edge}/><w:right {edge}/><w:insideH {edge}/><w:insideV {edge}/></w:tblBorders>',
                     f'<w:tblLayout {nsdecls("w")} w:type="fixed"/>',
                     f'<w:tblCellMar {nsdecls("w")}><w:top w:w="35" w:type="dxa"/><w:left w:w="100" w:type="dxa"/><w:bottom w:w="35" w:type="dxa"/><w:right w:w="80" w:type="dxa"/></w:tblCellMar>'):
            new = parse_xml(part)
            for old in props.findall(new.tag):
                props.remove(old)
            props.append(new)
        props.append(props.find(qn("w:tblLook")))  # Word wants this one last
        for col, width in zip(table.columns, widths):
            col.width = Mm(width)
            for cell in col.cells:
                cell.width = Mm(width)
        for row in table.rows:
            row._tr.get_or_add_trPr().append(el("w:cantSplit"))
        return table

    def cell(self, cell, text, color=None, bold=False, fill=None):
        p = cell.paragraphs[0]
        p.style = "Table"
        self.words(p, text, bold, color)
        if fill:
            cell._tc.get_or_add_tcPr().append(el("w:shd", val="clear", color="auto", fill=fill))
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        return p

    def gap(self, points=7):
        """The space after a table."""
        p = self.d.add_paragraph()
        p.paragraph_format.line_spacing, p.paragraph_format.space_after = Pt(points), 0

    def table(self, head, rows, widths):
        table = self.grid(widths, len(rows) + bool(head))
        figures = [all(re.fullmatch(r"[*]*[₹\d.,]+( s|%)?[*]*", row[i]) for row in rows) for i in range(len(widths))]
        if head:
            for i, (cell, text) in enumerate(zip(table.rows[0].cells, head)):
                p = self.cell(cell, text, INK, True, PALE)
                p.paragraph_format.keep_with_next = True
                if figures[i]:
                    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            table.rows[0]._tr.get_or_add_trPr().append(el("w:tblHeader"))
        for i, (row, texts) in enumerate(zip(table.rows[bool(head):], rows)):
            for j, (cell, text) in enumerate(zip(row.cells, texts)):
                p = self.cell(cell, text, fill=PALE if not head and j == 0 else None)
                p.paragraph_format.keep_with_next = i < len(rows) - 1 and (len(rows) < 9 or i in (0, len(rows) - 2))
                if figures[j]:
                    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        self.gap()

    def talk(self, agent, caller, lines):
        """A call: who speaks, the words, and what Orvia wrote down."""
        table = self.grid([18, 102, 46], len(lines))
        for i, (row, (who, words, note)) in enumerate(zip(table.rows, lines)):
            ours = who == "a"
            for cell, text, color, bold, fill in zip(row.cells, (agent if ours else caller, words, note), (VIOLET if ours else INK, None, GREY), (True, False, False), (PALE, None, None)):
                self.cell(cell, text, color, bold, fill).paragraph_format.keep_with_next = i < len(lines) - 1
        self.gap(5)

    # pictures

    def image(self, p, source, width, alt):
        self.ids += 1
        shape = p.add_run().add_picture(source, width=Mm(width))
        info = shape._inline.docPr
        info.set("id", str(self.ids)), info.set("name", f"Picture {self.ids}"), info.set("descr", alt)
        return shape

    def framed(self, source, caption, width, alt, border):
        p = self.d.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.keep_with_next, p.paragraph_format.space_before, p.paragraph_format.space_after, p.paragraph_format.line_spacing = True, Pt(4), 0, 1.0
        shape = self.image(p, source, width, alt)
        if border:
            shape._inline.graphic.graphicData.pic.spPr.append(parse_xml(f'<a:ln {nsdecls("a")} w="6350"><a:solidFill><a:srgbClr val="{LINE}"/></a:solidFill></a:ln>'))
        self.note(caption)

    def picture(self, path, caption, width, crop=None, alt=""):
        shot = Image.open(ROOT / path).convert("RGB")
        out = io.BytesIO()
        (shot.crop(crop) if crop else shot).save(out, "JPEG", quality=90)
        self.framed(out, caption, width, alt, True)

    def figure(self, name, caption, width, alt=""):
        self.framed(str(self.drawings[name]), caption, width, alt, False)

    def cover(self, title, line):
        p = self.d.add_paragraph()
        p.paragraph_format.space_after = Pt(74)
        inline = self.image(p, str(self.drawings["cover"]), 210, "Things callers say to seven businesses, and what came of each call. A garage, a dental clinic, a housing society, a home repair company, an online shop, a coaching class and a pet care shop")._inline
        anchor = parse_xml(f'<wp:anchor {nsdecls("wp")} distT="0" distB="0" distL="0" distR="0" simplePos="0" relativeHeight="1" behindDoc="1" locked="0" layoutInCell="1" allowOverlap="1"><wp:simplePos x="0" y="0"/>'
                           '<wp:positionH relativeFrom="page"><wp:posOffset>0</wp:posOffset></wp:positionH><wp:positionV relativeFrom="page"><wp:posOffset>0</wp:posOffset></wp:positionV><wp:wrapNone/></wp:anchor>')
        extent, info, frame, graphic = inline.extent, inline.docPr, inline.find(qn("wp:cNvGraphicFramePr")), inline.graphic
        extent.set("cy", str(Mm(297)))
        graphic.graphicData.pic.spPr.find(qn("a:xfrm")).find(qn("a:ext")).set("cy", str(Mm(297)))
        anchor.insert(3, extent)
        for part in (info, frame, graphic):
            anchor.append(part)
        inline.getparent().replace(inline, anchor)
        self.d.add_paragraph(title, "Title")
        p = self.d.add_paragraph(line, "Cover")
        p.paragraph_format.right_indent = Mm(14)
        foot = self.d.add_paragraph(style="Cover")  # held at the bottom of the page by a frame
        foot._p.get_or_add_pPr().insert(1, el("w:framePr", w=9400, hAnchor="page", vAnchor="page", x=1247, y=15300, wrap="around", hRule="auto"))
        run = foot.add_run("Idea document, December 2026")
        run.font.size = Pt(11)
        for text, address in (("Code", content.REPO), ("Website", content.SITE), ("Film", content.VIDEO)):
            foot.add_run("     ").font.size = Pt(11)
            self.link(foot, text, address)
            for run in foot._p[-1].iter(qn("w:r")):
                props = run.get_or_add_rPr()
                props.find(qn("w:color")).set(qn("w:val"), "FFFFFF")
                props.append(el("w:sz", val=22)), props.append(el("w:u", val="single"))

    def sources(self, line):
        self.p(line)
        section = self.d.add_section(WD_SECTION.CONTINUOUS)
        section.different_first_page_header_footer = False
        section._sectPr.find(qn("w:cols")).attrib.update({qn("w:num"): "2", qn("w:space"): "400"})
        for i, key in enumerate(self.used, 1):
            p = self.d.add_paragraph(style="Source")
            p.paragraph_format.left_indent, p.paragraph_format.first_line_indent = Mm(6), Mm(-6)
            p.paragraph_format.tab_stops.add_tab_stop(Mm(6))
            p._p.append(el("w:bookmarkStart", id=500 + i, name=f"source_{key}"))
            p.add_run(f"{i}\t")
            p._p.append(el("w:bookmarkEnd", id=500 + i))
            self.link(p, *content.SOURCES[key])
        self.d.add_section(WD_SECTION.CONTINUOUS)  # makes Word level the two columns
        self.gap(1)
        unused = set(content.SOURCES) - set(self.used)
        if unused:
            print("sources nobody refers to:", unused)

    def save(self, path):
        core = self.d.core_properties
        core.title, core.author, core.last_modified_by, core.comments, core.subject = "Orvia idea document", "Orvia", "Orvia", "", "An AI phone receptionist for small service businesses"
        core.language = "en-IN"
        core.created = datetime.now(timezone.utc).replace(tzinfo=None, microsecond=0)
        self.d.save(path)


def with_word(path: Path) -> None:
    """Word fills in the contents list, puts the fonts inside the file and prints it."""
    for font in (ROOT / "submission/fonts").glob("Mukta-*.ttf"):  # only until the computer restarts, nothing is installed
        ctypes.windll.gdi32.AddFontResourceW(str(font))
    subprocess.run(["powershell", "-NoProfile", "-Command", f"""
$ErrorActionPreference = 'Stop'
$app = New-Object -ComObject Word.Application
$app.DisplayAlerts = 0
try {{
  $doc = $app.Documents.Open('{path}', $false, $false, $false)
  $doc.TablesOfContents | ForEach-Object {{ $_.Update(); $_.Range.Paragraphs }} | ForEach-Object {{
    $_.SpaceAfter = 2; $_.TabStops.ClearAll(); [void]$_.TabStops.Add(24); [void]$_.TabStops.Add(470, 2, 1) }}
  $doc.EmbedTrueTypeFonts = $true; $doc.SaveSubsetFonts = $true
  $doc.RemovePersonalInformation = $true
  $doc.Save()
  $doc.ExportAsFixedFormat('{path.with_suffix(".pdf")}', 17, $false, 0, 0, 1, 1, 0, $true, $true, 1, $true, $false, $false)
  $doc.Close([ref]0)
}} finally {{ $app.Quit([ref]0) }}"""], check=True)


def main() -> None:
    with tempfile.TemporaryDirectory() as folder:
        doc = Doc(figures.draw(Path(folder)))
        content.write(doc)
        doc.save(OUT)
    with_word(OUT)
    done = Document(OUT)  # Word writes in the name of the person at the computer
    done.core_properties.author = done.core_properties.last_modified_by = "Orvia"
    done.save(OUT)
    printed = pymupdf.open(OUT.with_suffix(".pdf"))
    printed.set_metadata(printed.metadata | {"title": "Orvia idea document", "author": "Orvia"})
    printed.saveIncr()
    print(OUT.name, "and the PDF are ready")


if __name__ == "__main__":
    main()
