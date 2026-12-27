"""The parts of the idea slides: boxed panels, lined tables, arrows, icons and charts, all on one grid.

Everything except icons and screenshots is a real PowerPoint object, and colours and fonts come from the theme,
so the whole deck can be restyled from the Design tab.
Text can hold **bold**, [link](address) and ^source^, as in the idea document.
"""
import io
import json
import re
import sys
from pathlib import Path

from lxml import etree
from PIL import Image
from playwright.sync_api import sync_playwright
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_TICK_MARK
from pptx.enum.dml import MSO_THEME_COLOR as T
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml import parse_xml
from pptx.oxml.ns import nsdecls, qn
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "submission" / "idea"))
from content import SOURCES  # noqa: E402

LEFT, RIGHT, TOP, BOTTOM, WIDE, GAP, BAR = .4, 12.93, 1.4, 6.9, 12.53, .25, .38  # the grid, in inches
THEME = {"dk1": "15172A", "lt1": "FFFFFF", "dk2": "4A5069", "lt2": "F1EFFB", "accent1": "5535E8", "accent2": "2A2650", "accent3": "1E7A4C", "accent4": "B3261E", "accent5": "FFD972", "accent6": "B9B5D0",
         "hlink": "4326CC", "folHlink": "4326CC"}
INK, WHITE, GREY, PALE, VIOLET, DARK, GREEN, RED, YELLOW, LILAC = T.TEXT_1, T.BACKGROUND_1, T.TEXT_2, T.BACKGROUND_2, T.ACCENT_1, T.ACCENT_2, T.ACCENT_3, T.ACCENT_4, T.ACCENT_5, T.ACCENT_6
MARKUP = re.compile(r"(\*\*.+?\*\*|\[[^\]]+\]\([^)]+\)|\^[a-z,]+\^)")
ALIGN = {"l": PP_ALIGN.LEFT, "c": PP_ALIGN.CENTER, "r": PP_ALIGN.RIGHT}
ANCHOR = {"t": MSO_ANCHOR.TOP, "m": MSO_ANCHOR.MIDDLE, "b": MSO_ANCHOR.BOTTOM}


def draw_icons(sizes: int = 320) -> dict:
    """Every icon in violet, dark, white, green and red, as PNG bytes."""
    shapes = json.loads((Path(__file__).parent / "icons.json").read_text("utf-8"))
    shapes.pop("_licence")
    colours = {VIOLET: THEME["accent1"], DARK: THEME["accent2"], WHITE: "FFFFFF", GREEN: THEME["accent3"], RED: THEME["accent4"]}
    out = {}
    with sync_playwright() as play:
        browser = play.chromium.launch(channel="chrome")
        page = browser.new_page(viewport={"width": sizes, "height": sizes})
        for name, inside in shapes.items():
            for key, code in colours.items():
                page.set_content(f'<style>body{{margin:0;background:transparent}}</style><svg id=i xmlns="http://www.w3.org/2000/svg" width="{sizes}" height="{sizes}" viewBox="0 0 24 24" fill="none" stroke="#{code}" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">{inside}</svg>')
                out[name, key] = page.locator("#i").screenshot(omit_background=True)
        browser.close()
    return out


class Deck:
    def __init__(self, title: str):
        self.p, self.used, self.icons = Presentation(), [], draw_icons()
        self.p.slide_width, self.p.slide_height = Inches(13.333), Inches(7.5)
        core = self.p.core_properties
        core.title, core.author, core.last_modified_by, core.comments, core.subject = title, "Orvia", "Orvia", "", "An AI phone receptionist for small service businesses"
        self._theme()
        self._layouts()

    # the frame every slide shares

    def _theme(self):
        part = next(r.target_part for r in self.p.slide_master.part.rels.values() if r.reltype.endswith("/theme"))
        xml, ns = etree.fromstring(part.blob), {"a": "http://schemas.openxmlformats.org/drawingml/2006/main"}
        xml.set("name", "Orvia")
        for font in ("major", "minor"):
            xml.find(f".//a:{font}Font/a:latin", ns).set("typeface", "Arial")
            xml.find(f".//a:{font}Font/a:cs", ns).set("typeface", "Nirmala UI")
        for name, code in THEME.items():
            slot = xml.find(f".//a:clrScheme/a:{name}", ns)
            for old in list(slot):
                slot.remove(old)
            etree.SubElement(slot, qn("a:srgbClr"), val=code)
        part._blob = etree.tostring(xml, xml_declaration=True, encoding="UTF-8", standalone=True)

    def _layouts(self):
        """Keeps two layouts: the cover, with its words on the left, and a page with a centred heading, a line under it, the logo and the page number."""
        layouts = self.p.slide_layouts
        self.front, self.inside = layouts[0], layouts[1]
        for old in list(layouts)[2:]:
            layouts.remove(old)
        self.front.name, self.inside.name = "Cover", "Page"
        for layout, places in ((self.front, ((0, 1.85, .6, 5.25, 1.05, 60, INK), (1, .6, 1.95, 6.6, 1.0, 25, INK))), (self.inside, ((0, 2.2, .14, 8.93, .55, 26, INK), (1, 2.2, .68, 8.93, .38, 14, GREY)))):
            for shape in list(layout.placeholders):
                place = next((p for p in places if p[0] == shape.placeholder_format.idx), None)
                if not place:
                    shape._element.getparent().remove(shape._element)
                    continue
                _, x, y, w, h, size, colour = place
                shape.left, shape.top, shape.width, shape.height = map(Inches, (x, y, w, h))
                body = shape._element.txBody
                body.replace(body.find(qn("a:bodyPr")), parse_xml(f'<a:bodyPr {nsdecls("a")} lIns="0" tIns="0" rIns="0" bIns="0" anchor="ctr"><a:normAutofit/></a:bodyPr>'))
                style = parse_xml(f'<a:lstStyle {nsdecls("a")}><a:lvl1pPr marL="0" indent="0" algn="{"l" if layout is self.front else "ctr"}"><a:spcBef><a:spcPts val="0"/></a:spcBef><a:buNone/><a:defRPr sz="{size * 100}" b="{int(place[0] == 0 or layout is self.front)}"><a:solidFill><a:schemeClr val="{"tx1" if colour == INK else "tx2"}"/></a:solidFill></a:defRPr></a:lvl1pPr></a:lstStyle>')
                old = body.find(qn("a:lstStyle"))
                body.replace(old, style) if old is not None else body.insert(1, style)
        tree = self.inside.shapes._spTree
        _, rid = self.inside.part.get_or_add_image_part(str(ROOT / "submission/art/brand-main.png"))
        w, h = Image.open(ROOT / "submission/art/brand-main.png").size
        e = lambda v: int(Inches(v))
        tree.append(parse_xml(f'<p:pic {nsdecls("p", "a", "r")}><p:nvPicPr><p:cNvPr id="90" name="Orvia logo" descr="Orvia logo"/><p:cNvPicPr><a:picLocks noChangeAspect="1"/></p:cNvPicPr><p:nvPr userDrawn="1"/></p:nvPicPr><p:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></p:blipFill>'
                              f'<p:spPr><a:xfrm><a:off x="{e(LEFT)}" y="{e(.2)}"/><a:ext cx="{e(.72 * w / h)}" cy="{e(.72)}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr></p:pic>'))
        tree.append(parse_xml(f'<p:cxnSp {nsdecls("p", "a")}><p:nvCxnSpPr><p:cNvPr id="91" name="Heading line"/><p:cNvCxnSpPr/><p:nvPr userDrawn="1"/></p:nvCxnSpPr><p:spPr><a:xfrm><a:off x="0" y="{e(1.14)}"/><a:ext cx="{e(13.333)}" cy="0"/></a:xfrm><a:prstGeom prst="line"><a:avLst/></a:prstGeom><a:ln w="9525"><a:solidFill><a:schemeClr val="accent6"/></a:solidFill></a:ln></p:spPr></p:cxnSp>'))
        for number, name, x, y, size, colour, inside in ((92, "Name", 11.43, .38, 14, "accent1", '<a:r><a:rPr lang="en-IN" sz="1400" b="1"><a:solidFill><a:schemeClr val="accent1"/></a:solidFill></a:rPr><a:t>Orvia</a:t></a:r>'),
                                                        (93, "Page number", 11.43, 7.04, 11, "tx2", '<a:fld id="{6A1D0C7B-1111-4B7E-9E53-0A1B2C3D4E5F}" type="slidenum"><a:rPr lang="en-IN" sz="1100"><a:solidFill><a:schemeClr val="tx2"/></a:solidFill></a:rPr><a:t>1</a:t></a:fld>')):
            tree.append(parse_xml(f'<p:sp {nsdecls("p", "a")}><p:nvSpPr><p:cNvPr id="{number}" name="{name}"/><p:cNvSpPr txBox="1"/><p:nvPr userDrawn="1"/></p:nvSpPr><p:spPr><a:xfrm><a:off x="{e(x)}" y="{e(y)}"/><a:ext cx="{e(1.5)}" cy="{e(.28)}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/></p:spPr>'
                                  f'<p:txBody><a:bodyPr lIns="0" tIns="0" rIns="0" bIns="0" anchor="ctr"/><a:lstStyle/><a:p><a:pPr algn="r"/>{inside}</a:p></p:txBody></p:sp>'))

    def page(self, first: str, rest: str, line: str, notes: str) -> "Page":
        s = self.p.slides.add_slide(self.inside)
        self._heading(s.placeholders[0], [(first, VIOLET), (rest, None)])
        self._heading(s.placeholders[1], [(re.sub(r"\^([\w,]+)\^", lambda m: self.cite(m[1]), line), None)])
        s.notes_slide.notes_text_frame.text = notes
        return Page(self, s)

    def cite(self, keys: str) -> str:
        """The numbers of these sources, in the order in which the slides first use them."""
        keys = keys.split(",")
        self.used.extend(k for k in keys if k not in self.used)
        return "\u00a0[" + ",\u00a0".join(str(self.used.index(k) + 1) for k in keys) + "]"

    @staticmethod
    def _heading(shape, parts):
        p = shape.text_frame.paragraphs[0]
        for words, colour in parts:
            if words:
                run = p.add_run()
                run.text = words
                if colour is not None:
                    run.font.color.theme_color = colour

    def save(self, path):
        self.p.save(path)


class Page:
    def __init__(self, deck: Deck, slide):
        self.deck, self.s = deck, slide

    # words

    def _words(self, p, text, size, colour, bold=False):
        for part in MARKUP.split(text):
            if not part:
                continue
            strong, address = bold, None
            if part.startswith("^"):
                part = self.deck.cite(part.strip("^"))
            elif part.startswith("**"):
                part, strong = part[2:-2], True
            elif part.startswith("["):
                part, address = re.match(r"\[(.+)\]\((.+)\)", part).groups()
            run = p.add_run()
            run.text = part
            run.font.size, run.font.bold = Pt(size), strong
            if address:
                run.hyperlink.address = address
            else:
                run.font.color.theme_color = colour
            run._r.get_or_add_rPr().set("lang", "hi-IN" if re.search("[\u0900-\u097f]", part) else "en-IN")

    def _fill(self, frame, words, size, colour, align, anchor, pad, after=0, bold=False):
        frame.word_wrap = True
        frame.margin_left = frame.margin_right = Inches(pad)
        frame.margin_top = frame.margin_bottom = Inches(min(pad, .05))
        frame.vertical_anchor = ANCHOR[anchor]
        for i, line in enumerate(words if isinstance(words, list) else [words]):
            p = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
            p.alignment, p.space_before, p.space_after = ALIGN[align], Pt(0), Pt(after if isinstance(words, list) and i < len(words) - 1 else 0)
            text, style = (line, {}) if isinstance(line, str) else line
            self._words(p, text, style.get("size", size), style.get("colour", colour), style.get("bold", bold))

    def text(self, x, y, w, h, words, size=14, colour=INK, align="l", anchor="t", after=0, bold=False, name="Text"):
        shape = self.s.shapes.add_textbox(*map(Inches, (x, y, w, h)))
        shape.name = name
        self._fill(shape.text_frame, words, size, colour, align, anchor, 0, after, bold)
        return shape

    # boxes

    def box(self, x, y, w, h, words="", size=14, fill=WHITE, line=LILAC, colour=INK, align="c", anchor="m", pad=.1, after=0, bold=False, weight=1.0, name="Box", round_=0.0):
        shape = self.s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if round_ else MSO_SHAPE.RECTANGLE, *map(Inches, (x, y, w, h)))
        if round_:
            shape.adjustments[0] = round_
        shape.name, shape.shadow.inherit = name, False
        shape.fill.solid()
        shape.fill.fore_color.theme_color = fill
        if line is None:
            shape.line.fill.background()
        else:
            shape.line.color.theme_color, shape.line.width = line, Pt(weight)
        self._fill(shape.text_frame, words, size, colour, align, anchor, pad, after, bold)
        return shape

    def panel(self, x, y, w, h, heading, fill=DARK, body=WHITE):
        """A lined box with a heading bar. Gives back the box and the top of the space inside it."""
        shape = self.box(x, y, w, h, fill=body, line=LILAC, name=f"Panel: {heading}")
        self.box(x, y, w, BAR, heading, 14, fill, fill, INK if fill == YELLOW else WHITE, bold=True, name=f"Heading: {heading}")
        return shape, y + BAR

    def icon(self, name, x, y, size=.5, colour=VIOLET):
        shape = self.s.shapes.add_picture(io.BytesIO(self.deck.icons[name, colour]), *map(Inches, (x, y, size, size)))
        shape.name = f"Icon: {name}"
        shape._element.nvPicPr.cNvPr.set("descr", "")
        return shape

    def item(self, x, y, w, h, icon, heading, words, size=12, colour=VIOLET, icon_size=.42):
        """An icon with a bold line and a short explanation next to it."""
        self.icon(icon, x, y + (h - icon_size) / 2, icon_size, colour)
        self.text(x + icon_size + .18, y, w - icon_size - .18, h, [(heading, {"bold": True, "size": size + 1}), words], size, anchor="m", after=2, name=heading)

    def arrow(self, a, b, start=3, end=1, both=False):
        """An arrow that stays attached when a box is moved. Sides: 0 top, 1 left, 2 bottom, 3 right."""
        line = self.s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, 0, 0, 0, 0)
        line.begin_connect(a, start)
        line.end_connect(b, end)
        return self._heads(line, both)

    def arrow_across(self, box, x, both=False):
        """A level arrow from the side of a box to a point at x, for a tall box that takes several arrows."""
        y = box.top + box.height // 2
        line = self.s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, box.left, y, Inches(x), y)
        line.begin_connect(box, 3 if Inches(x) > box.left else 1)
        return self._heads(line, both)

    @staticmethod
    def _heads(line, both):
        line.line.color.theme_color, line.line.width, line.name = INK, Pt(1.5), "Arrow"
        line._element.find(qn("p:style")).find(qn("a:effectRef")).set("idx", "0")
        ends = line.line._get_or_add_ln()
        if both:
            ends.append(parse_xml(f'<a:headEnd {nsdecls("a")} type="triangle"/>'))
        ends.append(parse_xml(f'<a:tailEnd {nsdecls("a")} type="triangle"/>'))
        return line

    def flow(self, y, h, steps, x=LEFT, w=WIDE, gap=.35, size=12):
        """Boxes in a row with arrows between them. A step is its words, or (words, fill)."""
        wide, last = (w - gap * (len(steps) - 1)) / len(steps), None
        for i, step in enumerate(steps):
            words, fill = step if isinstance(step, tuple) else (step, WHITE)
            now = self.box(x + i * (wide + gap), y, wide, h, words, size, fill, LILAC if fill in (WHITE, PALE) else fill, WHITE if fill in (RED, GREEN, VIOLET, DARK) else INK, name="Step")
            if last is not None:
                self.arrow(last, now)
            last = now

    # tables

    def table(self, x, y, widths, rows, height, size=12, head=True, first=True, centre=(), right=(), name="Table"):
        """A lined table. Rows share the height. A cell is its words, or (words, colour) or (words, colour, fill)."""
        frame = self.s.shapes.add_table(len(rows), len(widths), Inches(x), Inches(y), Inches(sum(widths)), Inches(height))
        frame.name, table = name, frame.table
        props = table._tbl.tblPr
        props.set("bandRow", "0")
        props.set("firstRow", str(int(head)))
        props.find(qn("a:tableStyleId")).text = "{5940675A-B579-460E-94D1-54222C63F5DA}"  # "No Style, Table Grid"
        for col, w in zip(table.columns, widths):
            col.width = Inches(w)
        top = BAR if head else 0
        for i, row in enumerate(rows):
            table.rows[i].height = Inches(top if head and i == 0 else (height - top) / (len(rows) - bool(head)))
            for j, words in enumerate(row):
                cell, colour, fill = table.cell(i, j), INK, None
                if isinstance(words, tuple):
                    words, colour, fill = (*words, None)[:3]
                header = head and i == 0
                fill = PALE if header or (first and j == 0 and fill is None) else fill or WHITE
                cell.fill.solid()
                cell.fill.fore_color.theme_color = fill
                self._fill(cell.text_frame, words, size + 1 if header else size, colour, "c" if j in centre else "r" if j in right else "l", "m", .09, bold=header or (first and j == 0))
                cell.vertical_anchor = MSO_ANCHOR.MIDDLE
                cell.margin_left = cell.margin_right = Inches(.09)
                cell.margin_top = cell.margin_bottom = Inches(.03)
                tc = cell._tc.get_or_add_tcPr()
                for n, side in enumerate(("lnL", "lnR", "lnT", "lnB")):
                    tc.insert(n, parse_xml(f'<a:{side} {nsdecls("a")} w="9525"><a:solidFill><a:schemeClr val="accent6"/></a:solidFill></a:{side}>'))
        return frame

    # pictures and charts

    def picture(self, path, x, y, w, h, alt, crop=None):
        """A screenshot fitted inside a space and centred in it, with a thin line around it."""
        shot = Image.open(ROOT / path).convert("RGB")
        shot = shot.crop(crop) if crop else shot
        out = io.BytesIO()
        shot.save(out, "JPEG", quality=90)
        wide = min(w, h * shot.width / shot.height)
        tall = wide * shot.height / shot.width
        shape = self.s.shapes.add_picture(out, *map(Inches, (x + (w - wide) / 2, y + (h - tall) / 2, wide, tall)))
        shape.line.color.theme_color, shape.line.width, shape.name = LILAC, Pt(.75), "Screenshot"
        shape._element.nvPicPr.cNvPr.set("descr", alt)
        return shape

    def _chart(self, kind, x, y, w, h, data, colours, form, alt, size=12):
        series = CategoryChartData()
        series.categories = [k for k, _ in data]
        series.add_series("Value", [v for _, v in data])
        frame = self.s.shapes.add_chart(kind, *map(Inches, (x, y, w, h)), series)
        frame.name, chart = "Chart", frame.chart
        frame._element.nvGraphicFramePr.cNvPr.set("descr", alt)
        chart.has_legend = chart.has_title = False
        chart.font.size = Pt(size)
        chart.font.color.theme_color = INK
        plot = chart.plots[0]
        for i, colour in enumerate(colours):
            point = plot.series[0].points[i]
            point.format.fill.solid()
            point.format.fill.fore_color.theme_color = colour
        if form:
            plot.has_data_labels = True
            plot.data_labels.number_format, plot.data_labels.number_format_is_linked = form, False
            plot.data_labels.font.size, plot.data_labels.font.bold = Pt(size + 1), True
        return chart, plot

    def columns(self, x, y, w, h, data, colours, form, alt, bars=False, gap=60):
        chart, plot = self._chart(XL_CHART_TYPE.BAR_CLUSTERED if bars else XL_CHART_TYPE.COLUMN_CLUSTERED, x, y, w, h, data, colours, form, alt)
        plot.gap_width, plot.data_labels.position = gap, XL_LABEL_POSITION.OUTSIDE_END
        chart.value_axis.visible = chart.value_axis.has_major_gridlines = False
        chart.value_axis.minimum_scale = 0
        chart.value_axis.maximum_scale = max(v for _, v in data) * 1.18
        chart.category_axis.format.line.color.theme_color = LILAC
        chart.category_axis.has_major_gridlines = False
        if bars:
            chart.category_axis.reverse_order = True
            chart.category_axis.major_tick_mark = XL_TICK_MARK.NONE

    def ring(self, x, y, size, data, colours, middle, alt, hole=62):
        chart, plot = self._chart(XL_CHART_TYPE.DOUGHNUT, x, y, size, size, data, colours, None, alt)
        plot._element.find(qn("c:holeSize")).set("val", str(hole)) if plot._element.find(qn("c:holeSize")) is not None else plot._element.append(parse_xml(f'<c:holeSize {nsdecls("c")} val="{hole}"/>'))
        self.text(x + size * .22, y + size * .3, size * .56, size * .4, middle, 12, GREY, "c", "m", name="Middle of the chart")
