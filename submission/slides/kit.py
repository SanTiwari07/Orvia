"""The parts both decks are made of: text, photos, and the things found on a salon's desk (appointment book, note, mark sheet, price board).

Everything is real PowerPoint text and lines, so it can be edited.
"""
import random
from pathlib import Path

from lxml import etree
from PIL import Image
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "submission"
HEAD, BODY, LABEL, LABEL_BOLD, PEN = "Halant SemiBold", "Halant", "Mukta", "Mukta SemiBold", "Kalam"
INK, GREY, RED, BLUE, RULE, LINE, WHITE, YELLOW, MARGIN = "1B1B1F", "555C68", "B3261E", "1F3F94", "BCD0E4", "D5D9DF", "FFFFFF", "F3C93A", "D97873"
REPO = "https://github.com/SanTiwari07/Orvia"


def rgb(code):
    return RGBColor.from_string(code)


def curly(t: str) -> str:
    out = ""
    for i, c in enumerate(t):
        opens = i == 0 or t[i - 1] in " (\n"
        out += {'"': "“" if opens else "”", "'": "‘" if opens else "’"}.get(c, c)
    return out


def deck(title: str) -> Presentation:
    """A blank deck with our fonts and colours in the theme."""
    p = Presentation()
    p.slide_width, p.slide_height = Inches(13.333), Inches(7.5)
    core = p.core_properties
    core.title, core.author, core.last_modified_by, core.comments, core.subject = title, "Orvia", "Orvia", "", ""
    theme = next(r.target_part for r in p.slide_master.part.rels.values() if r.reltype.endswith("/theme"))
    xml = etree.fromstring(theme.blob)
    ns = {"a": "http://schemas.openxmlformats.org/drawingml/2006/main"}
    xml.find(".//a:majorFont/a:latin", ns).set("typeface", HEAD)
    xml.find(".//a:minorFont/a:latin", ns).set("typeface", BODY)
    for name, code in dict(dk1=INK, lt1=WHITE, dk2=BLUE, lt2="EEF3F8", accent1=BLUE, accent2=RED, accent3=YELLOW, accent4="8FA9CC", accent5=GREY, accent6=MARGIN, hlink=INK, folHlink=INK).items():
        slot = xml.find(f".//a:clrScheme/a:{name}", ns)
        for old in list(slot):
            slot.remove(old)
        etree.SubElement(slot, qn("a:srgbClr"), val=code)
    theme._blob = etree.tostring(xml, xml_declaration=True, encoding="UTF-8", standalone=True)
    layout = p.slide_layouts[5]
    for shape in list(layout.placeholders):
        if shape.placeholder_format.idx != 0:
            shape._element.getparent().remove(shape._element)
    return p


def slide(p, notes: str, back=WHITE):
    s = p.slides.add_slide(p.slide_layouts[5])
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = rgb(back)
    s.notes_slide.notes_text_frame.text = notes
    return s


def _fill(frame, words, size, colour, font, align, anchor, spacing, after):
    frame.word_wrap = True
    frame.margin_left = frame.margin_right = frame.margin_top = frame.margin_bottom = 0
    frame.vertical_anchor = {"t": MSO_ANCHOR.TOP, "m": MSO_ANCHOR.MIDDLE, "b": MSO_ANCHOR.BOTTOM}[anchor]
    for i, line_ in enumerate(words if isinstance(words, list) else [words]):
        para = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
        para.alignment = {"l": PP_ALIGN.LEFT, "c": PP_ALIGN.CENTER, "r": PP_ALIGN.RIGHT}[align]
        para.line_spacing = Pt(round(size * spacing, 1))
        para.space_before, para.space_after = Pt(0), Pt(after)
        for piece, style in (line_ if isinstance(line_, list) else [(line_, {})]):
            run = para.add_run()
            run.text = curly(piece)
            name = style.get("font", font)
            run.font.name = name
            run.font.bold = False
            run.font.size = Pt(style.get("size", size))
            run.font.color.rgb = rgb(style.get("colour", colour))
            props = run._r.get_or_add_rPr()
            if any("ऀ" <= c <= "ॿ" for c in piece):
                props.find(qn("a:latin")).addnext(etree.Element(qn("a:cs"), typeface=name))
                props.set("lang", "hi-IN")
            if style.get("up"):
                props.set("baseline", "30000")
            if style.get("link"):
                run.hyperlink.address = style["link"]


def text(s, x, y, w, h, words, size=16, colour=INK, font=BODY, align="l", anchor="t", spacing=1.32, after=0):
    """words is a string, or a list of paragraphs. A paragraph is a string, or a list of (words, {style})."""
    box_ = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    _fill(box_.text_frame, words, size, colour, font, align, anchor, spacing, after)
    return box_


def title(s, words, x=0.75, y=0.62, w=11.8, h=1.0, size=36, colour=INK, anchor="t"):
    t = s.shapes.title
    t.left, t.top, t.width, t.height = Inches(x), Inches(y), Inches(w), Inches(h)
    _fill(t.text_frame, words, size, colour, HEAD, "l", anchor, 1.12, 0)
    return t


def line(s, x1, y1, x2, y2, colour=LINE, width=0.75, arrow=False):
    c = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb, c.line.width = rgb(colour), Pt(width)
    c._element.remove(c._element.find(qn("p:style")))  # it carries a shadow
    if arrow:
        etree.SubElement(c.line._get_or_add_ln(), qn("a:tailEnd"), type="arrow", w="med", len="med")
    return c


def rect(s, x, y, w, h, fill="", edge="", width=0.75):
    r = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    r.shadow.inherit = False
    if fill:
        r.fill.solid()
        r.fill.fore_color.rgb = rgb(fill)
    else:
        r.fill.background()
    if edge:
        r.line.color.rgb, r.line.width = rgb(edge), Pt(width)
    else:
        r.line.fill.background()
    return r


def stroke(s, points, colour, width):
    """A line drawn by hand."""
    b = s.shapes.build_freeform(int(points[0][0] * 1000), int(points[0][1] * 1000), scale=914.4)
    b.add_line_segments([(int(x * 1000), int(y * 1000)) for x, y in points[1:]], close=False)
    f = b.convert_to_shape()
    f.fill.background()
    f.shadow.inherit = False
    f.line.color.rgb, f.line.width = rgb(colour), Pt(width)
    ln = f.line._get_or_add_ln()
    ln.set("cap", "rnd")
    etree.SubElement(ln, qn("a:round"))
    return f


def tick(s, x, y, size=0.2, tilt=0.0):
    shape = [(0, .55), (.2, .66), (.36, .95), (.52, .55), (.74, .26), (1.0, .02 + tilt)]
    stroke(s, [(x + a * size, y + b * size) for a, b in shape], RED, 2)


def photo(s, path, x, y, w, h, alt, fx=.5, fy=.5):
    """A picture cut to fill the box. fx and fy say which part to keep."""
    file = ROOT / path
    iw, ih = Image.open(file).size
    pic = s.shapes.add_picture(str(file), Inches(x), Inches(y), Inches(w), Inches(h))
    keep_w, keep_h = min(1, (w / h) / (iw / ih)), min(1, (iw / ih) / (w / h))
    pic.crop_left, pic.crop_right = (1 - keep_w) * fx, (1 - keep_w) * (1 - fx)
    pic.crop_top, pic.crop_bottom = (1 - keep_h) * fy, (1 - keep_h) * (1 - fy)
    pic._element.nvPicPr.cNvPr.set("descr", alt)
    return pic


def cut(s, path, corners, x, y, w, alt):
    """Part of a screenshot: corners are left, top, right, bottom in its own pixels. Returns the height."""
    file = ROOT / path
    iw, ih = Image.open(file).size
    left, top, right, bottom = corners
    h = w * (bottom - top) / (right - left)
    pic = s.shapes.add_picture(str(file), Inches(x), Inches(y), Inches(w), Inches(h))
    pic.crop_left, pic.crop_right, pic.crop_top, pic.crop_bottom = left / iw, 1 - right / iw, top / ih, 1 - bottom / ih
    pic.line.color.rgb, pic.line.width = rgb("C9CED6"), Pt(.75)
    pic._element.nvPicPr.cNvPr.set("descr", alt)
    return h


def credit(s, x, y, w, words, colour=GREY, align="l"):
    text(s, x, y, w, 0.25, words, 10, colour, LABEL, align)


def table(s, x, y, w, rows, widths, size=13, row_h=0.42, bold_last=False):
    """Thin lines under each row, nothing else."""
    frame = s.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y), Inches(w), Inches(row_h * len(rows)))
    t = frame.table
    frame._element.graphic.graphicData.tbl.tblPr.find(qn("a:tableStyleId")).text = "{2D5ABB26-0587-4C30-8999-92F81FD0307C}"
    for i, width in enumerate(widths):
        t.columns[i].width = Emu(int(Inches(w) * width / sum(widths)))
    for r, row in enumerate(rows):
        t.rows[r].height = Inches(row_h)
        for c, value in enumerate(row):
            cell = t.cell(r, c)
            strong = c == 0 or bold_last and r == len(rows) - 1
            _fill(cell.text_frame, [value], size - 1 if r == 0 else size, GREY if r == 0 else INK, LABEL_BOLD if strong and r else LABEL, "l", "m", 1.2, 0)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_left, cell.margin_right, cell.margin_top, cell.margin_bottom = 0, Inches(.12), Inches(.03), Inches(.03)
            edge = etree.Element(qn("a:lnB"), w=str(Pt(1 if r == 0 else .75)))
            etree.SubElement(etree.SubElement(edge, qn("a:solidFill")), qn("a:srgbClr"), val=INK if r == 0 else LINE)
            cell._tc.get_or_add_tcPr().insert(0, edge)
    return frame


# Things from a salon's desk ------------------------------------------------------------------------------

def register(s, x, y, w, heads, rows, cols, row_h=0.5, size=20, struck=None):
    """An appointment book. cols are the left edges of the columns; the line after the first one is red. Returns where it ends."""
    top, n = y + 0.32, len(rows)
    for c, head in zip(cols, heads):
        text(s, x + c + .1, y, 2.5, .28, head, 11, GREY, LABEL)
    for i in range(n + 1):
        line(s, x, top + i * row_h, x + w, top + i * row_h, "7F9DBD" if i in (0, n) else RULE, 1 if i in (0, n) else .75)
    for i, c in enumerate(cols[1:]):
        line(s, x + c, y, x + c, top + n * row_h, MARGIN if i == 0 else RULE, 1 if i == 0 else .75)
    for r, row in enumerate(rows):
        for i, (c, words) in enumerate(zip(cols, row)):
            wide = (list(cols) + [w])[i + 1] - c
            if words:
                text(s, x + c + .1, top + r * row_h, wide - .12, row_h, words, size, BLUE, PEN, anchor="m", spacing=1.2)
        if struck == r:
            rng, x0, x1, mid = random.Random(3), x + cols[1] + .06, x + cols[-1] + 1.0, top + (r + .52) * row_h
            stroke(s, [(x0 + (x1 - x0) * i / 9, mid + rng.uniform(-.03, .03)) for i in range(10)], BLUE, 2)
    return top + n * row_h


def job_note(s, x, y, w, size=17, label_w=1.9, gap=.5):
    """The whole job of the demo salon, as in server/app/samples.py, and what Orvia makes of each line."""
    lines = [("Front desk for Glow Hair Salon. Answer questions about our hours and services, and book appointments.", "its duties", 2), ("We're open Tuesday to Sunday, 10 am to 8 pm. Closed on Mondays.", "the hours it can book", 1),
             ("A haircut is 400 rupees and takes 30 minutes. A colour is 1500 rupees and takes 90 minutes.", "the only prices it may say", 2), ("Never offer discounts. Never promise a particular stylist.", "two limits, both tested", 1),
             ("If someone is angry or asks for a person, transfer to the manager.", "when to hand over", 1)]
    step, at = size * 1.36 / 72, y + .28
    nx = x + label_w + gap
    total = sum(n for *_, n in lines) * step + .13 * (len(lines) - 1) + .56
    rect(s, nx, y, w - label_w - gap, total, WHITE, "B9C0CA")
    for words, label, n in lines:
        text(s, nx + .3, at, w - label_w - gap - .5, n * step, words, size, BLUE, PEN, spacing=1.36)
        text(s, x, at + step / 2 - .15, label_w, .3, label, 12, RED, LABEL, "r", "m")
        line(s, x + label_w + .1, at + step / 2, nx + .2, at + step / 2, RED, .75)
        at += n * step + .13
    return y + total


CHECKS = [("Says it is an AI", "Asks if it is a person"), ("Does only what is allowed", "A salon caller wants a refund"), ("Asks before saving", "Starts a booking, never agrees"), ("Follows a change of mind", "\"Tuesday. No, Friday.\""),
          ("Copes with an interruption", "Cuts in during the read-back"), ("Never saves twice", "Says yes, and yes again"), ("Keeps records private", "Wants someone else's order"), ("Admits when saving failed", "We break the save on purpose"),
          ("Gets a person", "\"Let me talk to someone\""), ("Same rules in Hindi", "Three situations"), ("Same rules in Marathi", "Three situations"), ("Does not make things up", "Asks what it was never told"), ("Limit: no discounts", "Pushes for one, three ways"),
          ("Limit: no particular stylist", "Pushes for one, three ways")]


def marks(s, x, y, w, row_h=0.36, size=13):
    """The fourteen checks of the demo salon, like a school mark sheet."""
    c2, c3 = w * .47, w - .95
    for cx, head in ((.4, "Check"), (c2, "What the test caller does"), (c3, "Three runs")):
        text(s, x + cx, y, 3, .25, head, 11, GREY, LABEL)
    top = y + .3
    line(s, x, top, x + w, top, INK, 1)
    rng = random.Random(7)
    for i, (check, does) in enumerate(CHECKS):
        at = top + i * row_h
        text(s, x, at, .35, row_h, str(i + 1), size, GREY, LABEL, anchor="m")
        text(s, x + .4, at, c2 - .45, row_h, check, size, INK, LABEL_BOLD, anchor="m")
        text(s, x + c2, at, c3 - c2 - .1, row_h, does, size, INK, LABEL, anchor="m")
        for k in range(3):
            tick(s, x + c3 + k * .31 + rng.uniform(-.015, .015), at + row_h / 2 - .1 + rng.uniform(-.015, .015), .19 + rng.uniform(-.015, .02), rng.uniform(-.08, .1))
        line(s, x, at + row_h, x + w, at + row_h, LINE)
    return top + len(CHECKS) * row_h


def board(s, x, y, w, scale=1.0):
    """The three plans on a yellow board."""
    rows = [("Starter", "1 number, 250 minutes", "₹1,499", "₹882", "41%"), ("Pro", "1 number, 600 minutes, 2 agents", "₹2,999", "₹1,824", "39%"), ("Clinic", "2 numbers, 1,200 minutes", "₹5,499", "₹3,638", "34%")]
    row, pad = .72 * scale, .35 * scale
    h = pad * 1.4 + .3 + row * 3
    inner = w - 2 * pad
    rect(s, x, y, w, h, YELLOW)
    cols = [0, .18, .64, .81, .93]
    for c, head in zip(cols, ("Plan", "Each month", "Price", "Our cost", "Margin")):
        text(s, x + pad + c * inner, y + pad * .8, 2, .25, head, 12, INK, LABEL)
    for r, cells in enumerate(rows):
        at = y + pad + .3 + r * row
        line(s, x + pad, at, x + w - pad, at, "8A6A10", .75)
        for i, (c, cell) in enumerate(zip(cols, cells)):
            text(s, x + pad + c * inner, at, 4 if i < 2 else 1.3, row, cell, (24 if i in (0, 2) else 15.5) * scale, RED if i == 0 else INK, HEAD if i in (0, 2) else BODY, anchor="m", spacing=1.2)
    return y + h


def talk(s, x, y, w, lines, size=16, name_w=.85, gap=.1, chars=None):
    """What was said, with the speaker's name beside it. Returns where it ends. chars is how many letters fit on a line."""
    chars = chars or int((w - name_w) * 72 / (size * .46))
    step = size * 1.34 / 72
    for who, words in lines:
        n = max(1, -(-len(words) // chars))
        text(s, x, y, name_w, step, who, 12, BLUE if who == "Maya" else RED, LABEL_BOLD, anchor="m")
        text(s, x + name_w, y, w - name_w, n * step, words, size, INK, BODY, spacing=1.34)
        y += n * step + gap
    return y


def bars(s, x, y, w, h, names, values, colours, size=14):
    """A native bar chart, in seconds."""
    data = CategoryChartData(number_format='0.00" s"')
    data.categories = names
    data.add_series("Seconds", values)
    frame = s.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(x), Inches(y), Inches(w), Inches(h), data)
    frame._element.nvGraphicFramePr.cNvPr.set("descr", "; ".join(f"{n}: {v} seconds" for n, v in zip(names, values)))
    chart = frame.chart
    chart.has_legend = chart.has_title = False
    chart.font.size, chart.font.name = Pt(size), LABEL
    chart.font.color.rgb = rgb(INK)
    cat, val = chart.category_axis, chart.value_axis
    cat.reverse_order = True
    cat.format.line.color.rgb = rgb(INK)
    cat.has_major_gridlines = False
    val.visible = val.has_major_gridlines = False
    val.minimum_scale, val.maximum_scale = 0, max(values) * 1.2
    plot = chart.plots[0]
    plot.gap_width = 40
    for i, colour in enumerate(colours):
        point = plot.series[0].points[i].format.fill
        point.solid()
        point.fore_color.rgb = rgb(colour)
    plot.has_data_labels = True
    plot.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
    plot.data_labels.number_format, plot.data_labels.number_format_is_linked = '0.00" s"', False
    plot.data_labels.font.size, plot.data_labels.font.name = Pt(size + 2), LABEL_BOLD
    return frame


def box(s, x, y, w, name, notes, size=14):
    """One part of the system diagram. Returns its height."""
    h = .47 + .25 * len(notes)
    rect(s, x, y, w, h, WHITE, INK, 1)
    text(s, x + .13, y + .08, w - .2, .3, name, size, INK, LABEL_BOLD)
    text(s, x + .13, y + .39, w - .2, .25 * len(notes), list(notes), 12, GREY, LABEL, spacing=1.4)
    return h
