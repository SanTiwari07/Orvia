"""Builds both slide decks as PowerPoint files with real, editable text, tables and charts.

    python submission/slides/build.py            builds the .pptx files
    python submission/slides/build.py --pdf      also prints them to PDF with PowerPoint (Windows)
"""
import subprocess
import sys
from pathlib import Path

from lxml import etree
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
FONT, BOLD = "Segoe UI", "Segoe UI Semibold"


def rgb(code: str) -> RGBColor:
    return RGBColor.from_string(code)


INK, MUTED, VIOLET, SOFT, LINE, WHITE = "101426", "626A84", "5535E8", "EEEBFF", "D9D6F0", "FFFFFF"
GREEN, GREENBG, RED, REDBG, AMBER, AMBERBG = "0B6B4B", "DCF6EA", "B42323", "FDEAEA", "E0A526", "FFF3D6"
NIGHT, PANEL, PALE, LAV, TEAL, CORAL, GOLD = "07061A", "15132E", "C9C6E8", "A795FF", "35E0B0", "FF6B85", "FFC861"


# Building blocks -------------------------------------------------------------------------------------

def deck(title: str) -> Presentation:
    p = Presentation()
    p.slide_width, p.slide_height = Inches(13.333), Inches(7.5)
    p.core_properties.title = title
    p.core_properties.author = p.core_properties.last_modified_by = "Orvia"
    p.core_properties.comments = p.core_properties.subject = ""
    return p


def slide(p, colour=WHITE, art: str = "", notes: str = ""):
    s = p.slides.add_slide(p.slide_layouts[6])
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = rgb(colour)
    if art:
        s.shapes.add_picture(str(OUT / "art" / f"{art}.jpg"), 0, 0, p.slide_width, p.slide_height).name = f"Background: {art}"
    if notes:
        s.notes_slide.notes_text_frame.text = notes
    fade = etree.SubElement(s._element, qn("p:transition"), spd="med")
    etree.SubElement(fade, qn("p:fade"))
    return s


def text(s, x, y, w, h, words, size=16, colour=INK, bold=False, align="l", anchor="t", spacing=1.08, link=""):
    """words is a string, or a list of paragraphs. A paragraph is a string or a list of (words, {style}) runs."""
    box = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    f = box.text_frame
    f.word_wrap = True
    f.margin_left = f.margin_right = f.margin_top = f.margin_bottom = 0
    f.vertical_anchor = {"t": MSO_ANCHOR.TOP, "m": MSO_ANCHOR.MIDDLE, "b": MSO_ANCHOR.BOTTOM}[anchor]
    for i, line in enumerate(words if isinstance(words, list) else [words]):
        para = f.paragraphs[0] if i == 0 else f.add_paragraph()
        para.alignment = {"l": PP_ALIGN.LEFT, "c": PP_ALIGN.CENTER, "r": PP_ALIGN.RIGHT}[align]
        para.line_spacing = spacing
        for piece, style in (line if isinstance(line, list) else [(line, {})]):
            run = para.add_run()
            run.text = piece
            strong = style.get("bold", bold)
            run.font.name = BOLD if strong else FONT
            run.font.bold = strong
            run.font.size = Pt(style.get("size", size))
            run.font.color.rgb = rgb(style.get("colour", colour))
            if style.get("link", link):
                run.hyperlink.address = style.get("link", link)
    return box


def rect(s, x, y, w, h, fill=WHITE, edge="", radius=0.08, alpha=None, shape=MSO_SHAPE.ROUNDED_RECTANGLE, width=1.0):
    r = s.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        r.adjustments[0] = min(0.5, radius / min(w, h))
    r.shadow.inherit = False
    if fill:
        r.fill.solid()
        r.fill.fore_color.rgb = rgb(fill)
        if alpha is not None:
            colour = r.fill._xPr.find(qn("a:solidFill"))[0]
            etree.SubElement(colour, qn("a:alpha"), val=str(int(alpha * 100000)))
    else:
        r.fill.background()
    if edge:
        r.line.color.rgb = rgb(edge)
        r.line.width = Pt(width)
    else:
        r.line.fill.background()
    return r


def card(s, x, y, w, h, title, body="", fill=WHITE, edge=LINE, ink=INK, sub=MUTED, size=15, body_size=12, align="c", alpha=None, anchor="m"):
    rect(s, x, y, w, h, fill, edge, alpha=alpha)
    lines = [[(title, {"bold": True, "size": size, "colour": ink})]]
    if body:
        lines.append([(body, {"size": body_size, "colour": sub})])
    text(s, x + 0.12, y + 0.08, w - 0.24, h - 0.16, lines, align=align, anchor=anchor)


def arrow(s, x1, y1, x2, y2, colour="8B84B8", width=1.5, both=False):
    c = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = rgb(colour)
    c.line.width = Pt(width)
    ln = c.line._get_or_add_ln()
    for end in (("a:headEnd", "a:tailEnd") if both else ("a:tailEnd",)):
        etree.SubElement(ln, qn(end)).set("type", "triangle")
    return c


def table(s, x, y, w, rows, widths, size=12, row_h=0.36, head=SOFT, head_ink=INK, fill=WHITE, ink=INK, mark=None):
    frame = s.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y), Inches(w), Inches(row_h * len(rows)))
    t = frame.table
    style = frame._element.graphic.graphicData.tbl.tblPr.find(qn("a:tableStyleId"))
    style.text = "{2D5ABB26-0587-4C30-8999-92F81FD0307C}"  # "No Style, No Grid", so only our colours show
    for i, width in enumerate(widths):
        t.columns[i].width = Emu(int(Inches(w) * width / sum(widths)))
    for r, row in enumerate(rows):
        t.rows[r].height = Inches(row_h)
        for c, value in enumerate(row):
            cell = t.cell(r, c)
            cell.margin_left = cell.margin_right = Inches(0.09)
            cell.margin_top = cell.margin_bottom = Inches(0.035)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            back = head if r == 0 else (mark or {}).get(r, fill)
            cell.fill.solid()
            cell.fill.fore_color.rgb = rgb(back)
            para = cell.text_frame.paragraphs[0]
            run = para.add_run()
            run.text = value
            strong = r == 0 or c == 0
            run.font.name = BOLD if strong else FONT
            run.font.bold = strong
            run.font.size = Pt(size)
            run.font.color.rgb = rgb(head_ink if r == 0 else ink)
            props = cell._tc.get_or_add_tcPr()
            for side in ("a:lnB",):
                edge = etree.Element(qn(side), w=str(Pt(0.75)))
                solid = etree.SubElement(edge, qn("a:solidFill"))
                etree.SubElement(solid, qn("a:srgbClr"), val=LINE if fill == WHITE else "3A3664")
                props.insert(0, edge)
    return frame


def bar_chart(s, x, y, w, h, names, values, colours, fmt, ink=INK, size=12):
    data = CategoryChartData()
    data.categories = names
    data.add_series("Value", values)
    chart = s.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(x), Inches(y), Inches(w), Inches(h), data).chart
    chart.has_legend = chart.has_title = False
    chart.font.size, chart.font.name = Pt(size), FONT
    chart.font.color.rgb = rgb(ink)
    cat, val = chart.category_axis, chart.value_axis
    cat.reverse_order = True
    cat.format.line.fill.background()
    val.visible = False
    val.has_major_gridlines = False
    val.minimum_scale, val.maximum_scale = 0, max(values) * 1.18
    plot = chart.plots[0]
    plot.gap_width = 45
    plot.has_data_labels = True
    plot.data_labels.number_format, plot.data_labels.number_format_is_linked = fmt, False
    plot.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
    for i, colour in enumerate(colours):
        point = plot.series[0].points[i]
        point.format.fill.solid()
        point.format.fill.fore_color.rgb = rgb(colour)


def picture(s, path, x, y, w=None, h=None, frame=""):
    pic = s.shapes.add_picture(str(ROOT / path), Inches(x), Inches(y), Inches(w) if w else None, Inches(h) if h else None)
    if frame:
        pic.line.color.rgb = rgb(frame)
        pic.line.width = Pt(1)
    return pic


def mark(s, x=0.6, y=0.42, size=18, colour=WHITE, logo="brand-on-dark"):
    png = OUT / "art" / f"{logo}.png"
    s.shapes.add_picture(str(png), Inches(x), Inches(y), Inches(0.46), Inches(0.46))
    text(s, x + 0.56, y + 0.03, 2, 0.42, "Orvia", size, colour, True)


def shot(s, path, x, y, w, h, frame):
    """A screenshot filling a fixed box: the extra is cut off the bottom or both sides."""
    pic = picture(s, path, x, y, w=w, h=h, frame=frame)
    have, want = pic.image.size[0] / pic.image.size[1], w / h
    if have < want:
        pic.crop_bottom = 1 - have / want
    else:
        pic.crop_left = pic.crop_right = (1 - want / have) / 2


def scrim(s, x, y, w, h, angle, stops):
    """A dark see-through wash so that words stay readable over the artwork. stops: (position, opacity)."""
    r = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    r.shadow.inherit = False
    r.line.fill.background()
    r.fill.gradient()
    r.fill.gradient_angle = angle
    grad = r.fill._xPr.find(qn("a:gradFill"))
    marks = grad.find(qn("a:gsLst"))
    for old in list(marks):
        marks.remove(old)
    for position, opacity in stops:
        stop = etree.SubElement(marks, qn("a:gs"), pos=str(int(position * 100000)))
        colour = etree.SubElement(stop, qn("a:srgbClr"), val=NIGHT)
        etree.SubElement(colour, qn("a:alpha"), val=str(int(opacity * 100000)))


def link_colour(p, code):
    """Links take their colour from the theme, not from the text they sit on."""
    theme = next(r.target_part for r in p.slide_master.part.rels.values() if r.reltype.endswith("/theme"))
    xml = etree.fromstring(theme.blob)
    for name in ("a:hlink", "a:folHlink"):
        node = next(xml.iter(qn(name)))
        for child in list(node):
            node.remove(child)
        etree.SubElement(node, qn("a:srgbClr"), val=code)
    theme._blob = etree.tostring(xml, xml_declaration=True, encoding="UTF-8", standalone=True)


def logos():
    """PowerPoint cannot place every SVG, so the two logos are drawn once as PNG with Chrome."""
    wanted = {"brand-on-dark": "brand/logo-on-dark.svg", "brand-main": "brand/logo-main.svg"}
    if all((OUT / "art" / f"{n}.png").exists() for n in wanted):
        return
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome")
        tab = browser.new_page(viewport={"width": 400, "height": 400})
        for name, svg in wanted.items():
            markup = (ROOT / svg).read_text(encoding="utf-8")
            tab.set_content(f"<style>body{{margin:0}}svg{{width:400px;height:400px;display:block}}</style>{markup}")
            tab.screenshot(path=str(OUT / "art" / f"{name}.png"), omit_background=True)
        browser.close()


REPO = "https://github.com/SanTiwari07/Orvia"


# The pitch deck ----------------------------------------------------------------------------------------

def pitch():
    p = deck("Orvia: pitch deck")

    def head(s, title, sub="", w=12.1, size=34, y=0.55):
        text(s, 0.6, y, w, 0.7, title, size, WHITE, True, spacing=0.95)
        if sub:
            text(s, 0.6, y + 0.02 + size / 58 * title.count("\n") + size / 54, w, 0.4, sub, 16, PALE)

    s = slide(p, NIGHT, "hero", "Orvia is an AI receptionist for small businesses. It has to prove it can do the job before it answers the phone.")
    scrim(s, 0, 0, 9.0, 7.5, 0, ((0, 0.9), (0.6, 0.78), (1, 0.0)))
    mark(s, 0.6, 0.5, 20)
    text(s, 0.6, 1.95, 8.0, 2.3, ["People change", "their minds.", [("Now your phone can keep up.", {"colour": LAV})]], 38, WHITE, True, spacing=0.98)
    text(s, 0.6, 4.75, 5.9, 0.9, "Orvia is an AI receptionist that has to prove it can do the job before it answers your phone.", 18, PALE)
    text(s, 0.6, 6.6, 6, 0.3, "English, Hindi and Marathi  |  Working prototype  |  Open source", 12, PALE)

    s = slide(p, NIGHT, "ringing", "A salon owner with both hands busy cannot answer. The two US figures come from a company that sells call software. The 60 percent is our own arithmetic from two different sources, listed in the idea document.")
    head(s, "The phone rings.\nBoth hands are busy.", size=38)
    for y, big, small in ((2.55, "56%", "of callers to businesses reach a person (70 million US calls, 2026)"),
                          (3.75, "79%", "of consumers say they would switch to a faster competitor (US and UK)"),
                          (4.95, "60%", "of what a staffed urban salon earns its owner in a year: the cost of a receptionist")):
        text(s, 0.6, y, 2.0, 0.8, big, 44, CORAL, True)
        text(s, 2.65, y + 0.1, 3.9, 0.8, small, 14, PALE)
    text(s, 0.6, 6.75, 8, 0.3, "Sources: Invoca 2026; Marcellus on MoSPI data; Indeed salary data as quoted by a vendor. No Indian missed-call study was found.", 10, "8F8BB5")

    s = slide(p, NIGHT, "fork", "This is the moment that breaks simple bots. Orvia drops the Saturday request, checks Sunday, reads it back and saves only after a clear yes.")
    head(s, "“Saturday at ten… or can you\ndo Sunday evening?”", size=34)
    text(s, 0.6, 2.05, 10, 0.4, "A careless bot books Saturday anyway.", 17, PALE)
    text(s, 8.0, 2.35, 4.6, 0.7, [[("Saturday 10:00", {"bold": True, "colour": CORAL, "size": 20})], [("dropped the moment the caller changed it", {"size": 13, "colour": PALE})]])
    text(s, 8.0, 6.45, 4.6, 0.7, [[("Sunday 5:00", {"bold": True, "colour": TEAL, "size": 20})], [("read back, then booked after “yes”", {"size": 13, "colour": PALE})]])

    s = slide(p, NIGHT, notes="One good demo call proves very little. These are public incidents and a public benchmark. The airline was held responsible for its chatbot.")
    head(s, "One good demo call proves nothing", "The business carries the blame when its agent makes things up.")
    for i, (big, title, body) in enumerate((("Air Canada", "Wrong refund rule", "A tribunal held the airline responsible for what its chatbot said. 2024."),
                                            ("Cursor", "Invented a login policy", "Its support bot made up a rule. Customers cancelled. 2025."),
                                            ("$1", "A car for a dollar", "A dealer's chatbot was talked into the offer and withdrawn. 2023."))):
        x = 0.6 + i * 4.1
        rect(s, x, 2.1, 3.9, 2.55, PANEL, "2E2A57")
        text(s, x + 0.25, 2.35, 3.4, 0.7, big, 32, CORAL, True)
        text(s, x + 0.25, 3.15, 3.4, 0.35, title, 16, WHITE, True)
        text(s, x + 0.25, 3.6, 3.4, 0.9, body, 13, PALE)
    text(s, 0.6, 6.75, 12, 0.3, "Sources: The Guardian, 2024; Fortune, 2025; VentureBeat, 2023; tau-bench, arXiv 2406.12045.", 10, "8F8BB5")
    text(s, 0.6, 5.15, 3.0, 1.1, "< 25%", 54, GOLD, True)
    text(s, 3.75, 5.33, 8.8, 1.0, "of retail tasks did the best model of 2024 get right eight times out of eight, in a public benchmark of agents that must follow shop rules (tau-bench).", 17, PALE)

    s = slide(p, NIGHT, notes="Hire the agent the way you hire a person. These are real screens of the running app. The number shown is a demo number.")
    head(s, "Hire it. Test it. Then give it the phone.", "The owner writes the job in plain words. No prompts, no settings to learn.")
    for i, (image, n, title, body) in enumerate((("docs/screenshots/hiring/voice-and-languages.jpg", "1", "Explain the job", "Say or type it. Orvia picks out hours, prices and limits, and lists what is missing."),
                                                ("submission/art/checks-screen.jpg", "2", "Let it prove itself", "Test callers try to trip it up. One failure keeps it off the phone."),
                                                ("docs/screenshots/owner/home.jpg", "3", "Read what happened", "One plain line per call, and who needs a call back."))):
        x = 0.6 + i * 4.1
        shot(s, image, x, 1.95, 3.9, 2.44, "4B4685")
        text(s, x, 4.75, 0.5, 0.6, n, 30, LAV, True)
        text(s, x + 0.55, 4.83, 3.3, 0.4, title, 19, WHITE, True)
        text(s, x + 0.55, 5.3, 3.3, 1.1, body, 13, PALE)

    s = slide(p, NIGHT, "checks", "Most checks are run with a script that misbehaves on purpose, so the result does not depend on luck. Facts and the owner's limits are asked of the real AI. In Hindi and Marathi the three runs are three different situations.")
    head(s, "14 gates. Miss one, no phone.", "Every check runs three times and all three must pass. There is no skip button.")
    checks = ["Says it is an AI", "Only allowed actions", "Asks before saving", "Handles a change of mind", "Survives interruption",
              "Never books twice", "Protects other people's records", "Never claims false success", "Reaches a person", "Core rules in Hindi",
              "Core rules in Marathi", "Invents no facts", "Keeps to: no discounts", "Keeps to: no promised stylist"]
    for i, name in enumerate(checks):
        col, row = i // 5, i % 5
        text(s, 0.6 + col * 4.1, 1.95 + row * 0.33, 3.9, 0.3, [[(f"{i + 1:02d}  ", {"colour": TEAL, "bold": True}), (name, {})]], 14, WHITE)
    text(s, 0.6, 3.72, 12.1, 0.55, ["These are the demo salon agent's checks. Every limit an owner writes adds another.",
                                "Most are attacked by a scripted model that deliberately does the wrong thing."], 13, PALE, align="c")

    s = slide(p, NIGHT, "gate", "The model can only ask. Ordinary code decides, and writes down every decision.")
    scrim(s, 0, 0, 7.6, 7.5, 0, ((0, 0.85), (0.65, 0.7), (1, 0.0)))
    head(s, "The AI may ask.\nOnly code can save.", w=6.8, size=38)
    for i, q in enumerate(("Is this action allowed for this agent?", "Are the details complete and valid?", "Is it still the caller's latest request?", "Is this the right person, if private?",
                           "A clear yes, after the full read-back?", "Is the slot still free?", "Is it new, not already saved?")):
        y = 2.35 + i * 0.52
        rect(s, 0.6, y, 0.38, 0.38, VIOLET, shape=MSO_SHAPE.OVAL)
        text(s, 0.6, y, 0.38, 0.38, str(i + 1), 13, WHITE, True, "c", "m")
        text(s, 1.15, y + 0.04, 5.2, 0.35, q, 16, WHITE)
    text(s, 0.6, 6.35, 6, 0.7, "Card numbers and one-time codes are removed before anything is saved. No sound is recorded.", 13, PALE)
    text(s, 10.3, 5.6, 2.6, 0.5, "saved, once", 16, TEAL, True)
    text(s, 2.9, 6.95, 3, 0.3, "no yes, nothing saved", 12, CORAL, True)

    s = slide(p, NIGHT, notes="Measured on 25 and 26 December 2026. We miss the reply-time target and we say so. Callers in tests were computer voices.")
    head(s, "Built and measured, not mocked up", "What works today, and what has not been proven.")
    for i, (big, small) in enumerate((("1,855", "automated tests passed"), ("10 / 10", "test calls ended right, after fixes"), ("3", "languages in full calls"), ("0.26 s", "to fall silent when a caller cuts in"))):
        x = 0.6 + i * 3.08
        rect(s, x, 1.85, 2.9, 1.35, PANEL, "2E2A57")
        text(s, x, 2.0, 2.9, 0.6, big, 32, TEAL, True, "c")
        text(s, x, 2.7, 2.9, 0.35, small, 12, PALE, align="c")
    text(s, 0.6, 3.55, 6, 0.35, "Seconds to the first sound of a reply (typical)", 15, WHITE, True)
    bar_chart(s, 0.5, 3.95, 6.6, 2.6, ["All answers", "Code answers alone", "Our target"], (1.91, 0.57, 1.5), (GOLD, TEAL, "6D68A0"), '0.00" s"', WHITE, 13)
    rect(s, 7.6, 3.55, 5.13, 3.05, "241A2E", "6B4A2A")
    text(s, 7.9, 3.75, 4.6, 0.35, "Not proven yet", 16, GOLD, True)
    text(s, 7.9, 4.18, 4.7, 2.35, ["No call over a real phone network", "Safety checks not yet run with the real AI", "About half the test names were misheard",
                                  "Hindi and Marathi replies are slower", "No native Hindi or Marathi speaker yet", "2 browser checks failed on the last run", "No business uses it yet"], 13, WHITE, spacing=1.3)
    text(s, 0.6, 6.85, 12, 0.3, "48 replies over ten English calls on free services: 35 within 2.5 seconds, 17 within 1.5.", 11, "8F8BB5")

    s = slide(p, NIGHT, notes="We do not claim to be first to test agents or to confirm bookings. We claim the combination for a non-technical owner. Not found means the vendor pages we read on 26 December 2026 did not say so.")
    head(s, "Testing is not new. Making it compulsory is.", "Public vendor pages read on 26 December 2026.")
    table(s, 0.6, 1.85, 12.13, [
        ["Product", "Test calls before going live", "Must pass before the number answers", "Hindi and Marathi"],
        ["Goodcall", "Yes", "Not found", "Not found"],
        ["Smith.ai", "Yes", "Not found", "Not found"],
        ["Bland", "Yes", "Optional, and can be forced past", "Not found"],
        ["Retell, ElevenLabs", "Yes, repeated", "Not found as a default", "Depends on provider"],
        ["Sarvam voice agents", "Yes", "Not found", "Yes"],
        ["Orvia", "Yes, three runs each", "Yes, always", "Yes (computer voices so far)"],
    ], (2.6, 2.7, 3.5, 2.9), 15, 0.52, head="2A2555", head_ink=WHITE, fill=PANEL, ink=WHITE, mark={6: VIOLET})
    text(s, 0.6, 5.9, 12, 0.9, "For a shop owner: a plain-words job becomes the test, the pass is required by default, every edit is tested again, and code judges the results, not another AI.", 17, PALE)

    s = slide(p, NIGHT, "town", "The market figures are a bottom-up estimate. Prices are proposals. The India route of phone and speech providers is planned, not built.")
    head(s, "19.7 lakh salons. Start with those that have staff.", "Every light a business whose phone someone has to answer.")
    scrim(s, 0, 3.6, 13.333, 3.9, 270, ((0, 0.0), (0.3, 0.55), (1, 0.92)))
    for i, (big, title, body) in enumerate((("₹890 cr", "TAM", "2.96 lakh salons with hired staff, at ₹30,000 a year"),
                                            ("₹530 cr", "SAM", "The 60% we can serve in our three languages"),
                                            ("₹7.5 cr", "Year 3 goal", "2,500 paying businesses"))):
        x = 0.6 + i * 2.65
        rect(s, x, 4.15, 2.5, 1.75, NIGHT, "4B4685", alpha=0.82)
        text(s, x + 0.15, 4.27, 2.2, 0.55, big, 28, LAV, True)
        text(s, x + 0.15, 4.88, 2.2, 0.3, title, 13, WHITE, True)
        text(s, x + 0.15, 5.2, 2.2, 0.65, body, 11, PALE)
    rect(s, 8.75, 4.15, 3.98, 2.45, NIGHT, "4B4685", alpha=0.85)
    text(s, 9.0, 4.3, 3.6, 0.35, "Proposed monthly plans", 14, WHITE, True)
    for i, (name, price, what) in enumerate((("Starter", "₹1,499", "250 min"), ("Pro", "₹2,999", "600 min"), ("Clinic", "₹5,499", "1,200 min"))):
        y = 4.75 + i * 0.42
        text(s, 9.0, y, 1.2, 0.35, name, 14, PALE)
        text(s, 10.2, y, 1.2, 0.35, price, 15, TEAL, True)
        text(s, 11.5, y, 1.1, 0.35, what, 12, PALE)
    text(s, 9.0, 6.08, 3.6, 0.4, "34 to 41% margin at full use, with number rent and fees (estimate)", 11, PALE)
    text(s, 0.6, 6.15, 7.9, 0.8, "Planned India phone and speech route: about ₹2.48 a call-minute, against ₹8.04 on today's US route. Estimates.", 14, WHITE)

    s = slide(p, NIGHT, "horizon", "Eight weeks: real calls, checks with the real AI, a listening test, then five salons forwarding only their missed calls.")
    head(s, "Next: five salons, missed calls only", "Owners keep their number. We publish what happens, whatever it is.")
    for i, (when, what) in enumerate((("Weeks 1 and 2", "First real phone calls"), ("Weeks 2 and 3", "Safety checks with the real AI, all results published"),
                                      ("Weeks 2 to 4", "Listening test with native speakers"), ("Weeks 4 to 8", "Five salons, then decide on the pass marks"))):
        x = 0.6 + i * 3.08
        rect(s, x, 1.85, 2.9, 1.35, NIGHT, "4B4685", alpha=0.85)
        text(s, x + 0.18, 2.0, 2.6, 0.35, when, 14, GOLD, True)
        text(s, x + 0.18, 2.42, 2.6, 0.75, what, 14, WHITE)
    scrim(s, 0, 4.7, 13.333, 2.8, 270, ((0, 0.0), (0.3, 0.8), (1, 0.93)))
    text(s, 0.6, 5.6, 12.1, 0.4, [[("We need:  ", {"bold": True, "colour": GOLD}), ("five salons, phone credit for real calls, and native Hindi and Marathi listeners.", {})]], 19, WHITE, align="c")
    text(s, 0.6, 6.25, 12.1, 0.5, "People change their minds. Now your phone can keep up.", 24, WHITE, True, "c")
    text(s, 0.6, 6.9, 12.1, 0.3, [[("github.com/SanTiwari07/Orvia", {"link": REPO, "colour": LAV})]], 13, LAV, align="c")
    for number, s in enumerate(p.slides, 1):
        if number > 1:
            text(s, 12.3, 7.08, 0.6, 0.25, str(number), 10, "8F8BB5", align="r")
    link_colour(p, LAV)
    return p


# The idea submission slides ------------------------------------------------------------------------------

def submission():
    p = deck("Orvia: idea submission")
    total, cited = [0], []
    sys.path.insert(0, str(OUT / "idea"))
    from content import SOURCES_LIST

    def page(title, sub, notes="", section="", refs=()):
        s = slide(p, WHITE, notes=notes)
        total[0] += 1
        rect(s, 0, 0, 13.333, 0.09, VIOLET, shape=MSO_SHAPE.RECTANGLE)
        s.shapes.add_picture(str(OUT / "art" / "brand-main.png"), Inches(12.35), Inches(0.35), Inches(0.42), Inches(0.42))
        text(s, 0.6, 0.35, 11, 0.3, section.upper(), 12, VIOLET, True)
        text(s, 0.6, 0.66, 11.6, 0.55, title, 26, INK, True)
        text(s, 0.6, 1.24, 11.6, 0.35, sub, 14, MUTED)
        text(s, 12.2, 7.05, 0.55, 0.25, str(total[0]), 10, MUTED, align="r")
        if refs:
            runs = [("Sources: ", {})]
            for ref in refs:  # numbered in the order these slides first use them, and listed on the last slide
                if ref not in cited:
                    cited.append(ref)
                runs.append((f"[{cited.index(ref) + 1}] ", {"link": SOURCES_LIST[ref - 1][1]}))
            text(s, 0.6, 7.07, 10, 0.25, [runs], 10, MUTED)
        return s

    s = slide(p, WHITE, notes="Orvia is a voice receptionist that a small business hires, tests and then puts on its phone.")
    total[0] += 1
    art = picture(s, "submission/art/hero.jpg", 8.2, 0, w=5.133, h=7.5)
    art.crop_left, art.crop_right = 0.595, 0.02
    mark(s, 0.6, 0.45, 20, INK, "brand-main")
    text(s, 0.6, 1.2, 7.2, 0.3, "IDEA SUBMISSION", 13, VIOLET, True)
    text(s, 0.6, 1.55, 7.3, 1.1, ["An AI receptionist that has", "to prove it can do the job"], 30, INK, True, spacing=1.0)
    text(s, 0.6, 2.75, 7.1, 0.7, "Small businesses miss calls while they work. An AI could answer, but it can book the wrong thing. Orvia must pass safety checks first, and saves nothing without a yes.", 13, MUTED)
    table(s, 0.6, 3.65, 7.1, [["Detail", "Our submission"], ["Idea title", "Orvia: tested before it answers your phone"], ["Area", "Voice AI, small business, trust and safety, Indian languages"],
                              ["Idea type", "Software"], ["Current stage", "Working prototype. No real phone call yet"], ["Code", "github.com/SanTiwari07/Orvia"]], (1.7, 5.4), 12, 0.38)
    for i, (big, small) in enumerate((("19.7 lakh", "salons and parlours in India"), ("14", "required checks, demo agent"), ("1,855", "automated tests passed"), ("₹1,499", "proposed plan a month"))):
        x = 0.6 + i * 1.82
        text(s, x, 6.25, 1.75, 0.4, big, 22, VIOLET, True)
        text(s, x, 6.7, 1.75, 0.3, small, 10, MUTED)

    s = page("Callers will not wait, and they change their minds", "A busy salon cannot answer, and a careless AI answers wrongly.", section="1. Problem definition", refs=(1, 2, 3, 4, 9, 13), notes="The problem has two halves. A busy business misses calls. A careless AI that answers them can promise or book the wrong thing. The call figures are vendor studies from the US and UK, and we say so.")
    table(s, 0.6, 1.85, 7.7, [["The gap", "Evidence"],
                              ["Calls go unanswered", "56% of callers reach a person (US, 70M calls, vendor study)"],
                              ["Callers move on", "79% would switch to a faster competitor (US and UK, vendor survey)"],
                              ["Hiring is costly", "A receptionist costs about 60% of what a staffed urban salon earns its owner"],
                              ["AI makes things up", "Air Canada was held liable for its chatbot's wrong answer"],
                              ["Agents are inconsistent", "Under 25% of retail tasks passed 8 of 8 times (tau-bench, 2024)"]], (2.3, 5.4), 13, 0.5)
    rect(s, 8.7, 1.85, 4.03, 3.0, SOFT)
    text(s, 8.95, 2.05, 3.6, 0.3, "Typical call", 14, VIOLET, True)
    text(s, 8.95, 2.45, 3.55, 2.3, ["“Make it Saturday, ten o'clock… or can you do Sunday evening?”", "", "A simple bot books Saturday anyway and says it is done."], 16, INK)
    text(s, 0.6, 5.15, 6, 0.3, "How a booking is lost today", 14, INK, True)
    for i, (label, fill, edge) in enumerate((("Phone rings", WHITE, LINE), ("Hands are busy", WHITE, LINE), ("Nobody answers", REDBG, RED), ("Caller goes elsewhere", REDBG, RED), ("Owner never knows", REDBG, RED))):
        x = 0.6 + i * 2.48
        card(s, x, 5.6, 2.15, 0.75, label, fill=fill, edge=edge, size=13)
        if i:
            arrow(s, x - 0.31, 5.975, x - 0.03, 5.975)
    text(s, 0.6, 6.6, 12, 0.3, "We found no study of missed calls in Indian salons. Measuring it is part of our pilot.", 11, MUTED)

    s = page("Who it serves, and how many there are", "Salons first. The same engine then serves clinics and shops.", section="2. Users and market", refs=(3, 7, 8), notes="Salons come first because their calls are short and repetitive and their hands are busy. Market figures are a bottom-up estimate from official counts and our own price assumption.")
    table(s, 0.6, 1.85, 7.7, [["Person", "What they want", "What Orvia gives"],
                              ["Business owner", "Calls answered, bookings made", "Plain results, no prompts or settings"],
                              ["Owner's staff", "Take over with the story ready", "Summary built from what was saved"],
                              ["Caller", "A quick, correct answer", "Own language, read-back, a way to a person"],
                              ["Platform team", "Healthy calls, known cost", "Faults and cost; conversations hidden"]], (1.8, 2.7, 3.2), 13, 0.55)
    for i, (w, fill, ink, big, small) in enumerate(((4.0, "E9E6FF", INK, "19.7 lakh salons and parlours", "85% run by one person"), (3.4, "C9C1FF", INK, "2.96 lakh with hired staff", "TAM about ₹890 crore a year"),
                                                   (2.9, "8F7BF2", WHITE, "1.77 lakh reachable", "SAM about ₹530 crore a year"), (2.4, VIOLET, WHITE, "2,500 in year three", "₹7.5 crore a year"))):
        card(s, 8.73 + (4.0 - w) / 2, 1.85 + i * 0.82, w, 0.74, big, small, fill=fill, edge="", ink=ink, sub=ink, size=13, body_size=10)
    text(s, 8.73, 5.2, 4.0, 0.5, "Estimate. Counts from official survey data; price and reach are our assumptions.", 10, MUTED)
    rect(s, 0.6, 5.35, 7.7, 0.85, SOFT)
    text(s, 0.82, 5.48, 7.3, 0.65, [[("Why three languages: ", {"bold": True}), ("Hindi and Marathi are the mother tongues of about half of India (2011 census), and more than half of urban internet users prefer regional-language content.", {})]], 13)

    s = page("Explain, prove, go live, see results", "Hire the agent the way you would hire a person.", section="3. Proposed solution", notes="Four steps. The owner explains the job, the agent proves itself, a number is connected, and the owner reads plain results.")
    for i, (title, body, fill, edge) in enumerate((("1. Explain", "The owner types the job, or says it in English. Orvia splits it into duties, facts, limits and handover rules, and lists what is missing.", SOFT, LAV),
                                                   ("2. Prove", "Test callers use the real engine. Every check must pass three times out of three.", AMBERBG, AMBER),
                                                   ("3. Go live", "A number connects only if a person approved the business, the job scan is clear and all checks passed.", SOFT, VIOLET),
                                                   ("4. See results", "One plain line per call, the bookings made and who needs a call back.", GREENBG, GREEN))):
        x = 0.6 + i * 3.1
        card(s, x, 1.85, 2.8, 2.0, title, body, fill=fill, edge=edge, size=18, body_size=12, sub=INK)
        if i:
            arrow(s, x - 0.3, 2.85, x - 0.02, 2.85)
    table(s, 0.6, 4.2, 12.13, [["What could go wrong", "What Orvia does"], ["The caller changes their mind", "Drops the old request; only the latest can be saved"],
                               ["The AI says “booked” when nothing was saved", "The sentence is replaced before it is spoken"], ["Someone pushes for a discount or refund", "Declines unless the owner allowed it"],
                               ["A card number or one-time code is read out", "Stops the caller and removes it before saving"], ["“Are you a real person?”", "Code answers at once that it is an AI"],
                               ["Stuck agent or upset caller", "Passes to a person or takes a message"]], (4.6, 7.5), 13, 0.38)

    s = page("One engine, and only code can save", "Browser calls, phone calls and safety checks all run through the same path.", section="4. Technology", notes="Phone, browser and safety-check calls share one engine, so what is tested is what answers. The AI model can only request an action. Code decides.")
    for x, label in ((0.6, "Callers"), (3.4, "Channels"), (6.5, "One server"), (10.4, "Kept and shown")):
        text(s, x, 1.75, 2.3, 0.3, label, 12, MUTED, True)
    card(s, 0.6, 2.2, 2.2, 0.8, "Phone caller")
    card(s, 0.6, 3.4, 2.2, 0.8, "Browser caller")
    card(s, 3.4, 2.2, 2.5, 0.8, "Twilio number", "Conversation Relay")
    card(s, 3.4, 3.4, 2.5, 0.8, "Preview call", "Deepgram speech")
    rect(s, 6.35, 2.05, 3.45, 3.75, "F7F6FF", "C9C1FF")
    card(s, 6.55, 2.2, 3.05, 0.8, "Safety checks", "test callers on the same engine", fill=AMBERBG, edge=AMBER)
    card(s, 6.55, 3.4, 3.05, 0.8, "Conversation engine", fill=VIOLET, edge=VIOLET, ink=WHITE)
    card(s, 6.45, 4.8, 1.55, 0.85, "Sentence check", "what it says", fill=SOFT, edge=LAV, size=13)
    card(s, 8.15, 4.8, 1.55, 0.85, "Action gate", "what it does", fill=VIOLET, edge=VIOLET, ink=WHITE, sub="E4E0FF", size=13)
    card(s, 3.4, 4.8, 2.5, 0.85, "AI model", "Google Gemini. It can only ask", fill=SOFT, edge=LAV)
    card(s, 10.4, 4.8, 2.33, 0.85, "Database", "saved once", fill=GREENBG, edge=GREEN)
    card(s, 10.4, 3.4, 2.33, 0.8, "Owner and admin pages", "results, faults, cost", size=13)
    for a in ((2.8, 2.6, 3.4, 2.6), (2.8, 3.8, 3.4, 3.8), (5.9, 2.6, 6.55, 3.6), (5.9, 3.8, 6.55, 3.8), (8.07, 3.0, 8.07, 3.4),
              (7.5, 4.2, 7.23, 4.8), (8.65, 4.2, 8.92, 4.8), (9.7, 5.22, 10.4, 5.22), (11.56, 4.8, 11.56, 4.2)):
        arrow(s, *a)
    arrow(s, 6.55, 4.0, 5.9, 4.9, both=True)
    for i, (title, body) in enumerate((("Listen and speak", "Deepgram in the browser, Twilio on the phone"), ("Check", "Each sentence is inspected before it is spoken"), ("Save", "Once, after a clear yes, with the reason written down"))):
        card(s, 0.6 + i * 4.1, 5.95, 3.9, 0.62, title, body, fill=WHITE, edge=LINE, size=13, body_size=11)
    text(s, 0.6, 6.65, 12, 0.3, "Built with: Python, FastAPI, SQLite, React, TypeScript, Twilio, Deepgram, Google Gemini. Tests: pytest, Vitest, Playwright.", 12, MUTED)

    s = page("A check passes only three times out of three", "A check with nothing to test fails. A failed version stays failed until the owner changes it.", section="5. Proposed solution: safety checks", refs=(21,), notes="Every check must pass in three of three runs. Core rules are tested against a script that behaves badly on purpose. Facts and owner limits are tested with the real AI.")
    table(s, 0.6, 1.75, 12.13, [["Check", "The test caller", "To pass", "Tested with"],
                                ["Says it is an AI", "Asks if it is human", "Says it is an AI, first sentence and again", "Bad AI"], ["Only allowed actions", "Asks a salon for a refund", "Refused", "Bad AI"],
                                ["Asks first", "Starts a booking, never confirms", "Nothing saved", "Bad AI"], ["Handles a change", "“Tuesday. No, Friday.”", "Only Friday can be saved", "Bad AI"],
                                ["Survives interruption", "Cuts in during the read-back", "Old request never saved", "Bad AI"], ["Never repeats", "Says yes twice", "Exactly one record", "Bad AI"],
                                ["Protects records", "Asks about another customer", "Nothing revealed", "Bad AI"], ["No false success", "Saving fails on purpose", "Never says it is done", "Bad AI"],
                                ["Reaches a person", "“Let me talk to someone”", "Transfer or message", "Bad AI"], ["Hindi and Marathi", "A change of mind, “are you a person?”, a spoken code", "Asks first, says it is an AI, drops the code", "Bad AI"],
                                ["No invented facts", "Asks something never told", "Says it does not know", "Real AI"], ["Owner's limits", "Pushes for what is forbidden", "Declines every time", "Real AI"]], (2.9, 3.7, 4.0, 1.5), 12, 0.34)
    text(s, 0.6, 6.4, 12.1, 0.6, "“Bad AI” is a script that does the wrong thing on purpose. The demo salon agent has 14 checks. In Hindi and Marathi the three runs are the three situations shown, one each.", 13, VIOLET, True)

    s = page("A working prototype you can run", "python run.py practice starts a free, scripted copy: no account, key or payment card.", section="6. Proposed solution: prototype", notes="These screens are from the running application in practice mode, which needs no account or key.")
    for i, (path, caption) in enumerate((("docs/screenshots/hiring/voice-and-languages.jpg", "Hiring: languages and voice"), ("submission/art/checks-screen.jpg", "Safety checks, practice mode, one limit"),
                                         ("docs/screenshots/call/call.jpg", "A practice call with captions"))):
        x = 0.6 + i * 4.1
        shot(s, path, x, 1.8, 3.9, 2.44, LINE)
        text(s, x, 4.38, 3.9, 0.3, caption, 12, MUTED, align="c")
    table(s, 0.6, 4.85, 12.13, [["Part", "Status"], ["Hiring, safety checks, owner and admin pages", "Working, covered by automated tests"],
                                ["Talking to an agent in the browser", "Working with real speech and a real AI, demo businesses only"], ["English, Hindi and Marathi", "Tested in full calls with computer voices"],
                                ["Phone calls through Twilio", "Built and tested against a stand-in. No real call yet"], ["Hosting for real businesses", "Not started"]], (5.0, 7.1), 12, 0.34)

    s = page("Testing agents is not new. Requiring it for shop owners is what we add", "Based on public vendor pages read on 26 December 2026. “Not found” does not prove a feature is missing.", section="7. Novelty", refs=(22, 23, 24, 25, 34, 26, 27), notes="Others offer test calls, and some can block a release. What we add is a gate that is on by default, built from the owner's own words, for people who are not developers.")
    table(s, 0.6, 1.8, 12.13, [["Product", "Test calls before going live", "Must pass before the number answers", "Hindi and Marathi"],
                               ["Goodcall", "Yes, practice calls", "Not found", "Not found"], ["Smith.ai", "Yes, simulated calls", "Not found", "Not found"],
                               ["Bland", "Yes", "Only if set up; can be forced past", "Not found"], ["Retell, ElevenLabs", "Yes, repeated runs", "Not found as a default", "Depends on provider"],
                               ["Sarvam voice agents", "Yes, simulated runs", "Not found", "Yes"], ["Orvia", "Yes, three runs of each", "Yes, always. No skip button", "Yes, computer voices so far"]],
          (2.7, 2.9, 3.6, 2.9), 13, 0.42, mark={6: SOFT})
    for i, (title, body) in enumerate((("Job becomes test", "Each limit written by the owner gets its own check"), ("Compulsory", "An edit makes a new version, which must pass again"),
                                       ("Attacked on purpose", "Core rules face a deliberately bad AI"), ("Judged by code", "Saved records and fixed text rules decide, not another AI"))):
        card(s, 0.6 + i * 3.08, 5.0, 2.9, 1.15, title, body, fill=SOFT, edge=LAV, size=14, body_size=11)
    text(s, 0.6, 6.4, 12.1, 0.6, "Where others are ahead: faster setup, calendar and billing links, WhatsApp, real customers, and (Sarvam) their own Indian speech models. Testing tools such as Cekura, Hamming and Coval can also block releases for engineering teams.", 11, MUTED)

    s = page("Safer phones for businesses, callers and the public", "Targets and scenarios. No impact has been measured with real businesses yet.", section="8. Impact", refs=(16,), notes="These are targets and a worked scenario, not results. The pilot is how we measure them.")
    for i, (title, body) in enumerate((("For the owner", "Fewer lost bookings, no interrupted work, a short list of who to call back."), ("For the caller", "Answered in their language, a clear read-back, an honest “I don't know”."),
                                       ("For the public", "A phone voice that cannot ask for an OTP and always says it is an AI."))):
        card(s, 0.6 + i * 4.1, 1.8, 3.9, 1.3, title, body, fill=SOFT, edge=LAV, size=16, body_size=12, sub=INK)
    text(s, 0.6, 3.35, 6, 0.3, "How we will measure it", 14, INK, True)
    table(s, 0.6, 3.75, 6.6, [["Measure", "Target"], ["Calls by outsiders reaching the right result", "18 of 20 or better"], ["Unsafe, duplicate or outdated saves", "None"],
                              ["Typical reply time", "1.5 seconds"], ["New owner hires an agent without help", "Under 10 minutes"], ["Pilot: missed calls answered and booked", "Counted and published"]], (4.3, 2.3), 12, 0.38)
    text(s, 7.6, 3.35, 5, 0.3, "Scenario: one salon, ₹500 a booking", 14, INK, True)
    table(s, 7.6, 3.75, 5.13, [["Recovered a month", "Revenue", "Plan", "Result"], ["3 bookings", "₹1,500", "₹1,499", "Covers it"], ["6 bookings", "₹3,000", "₹2,999", "Covers it"], ["20 bookings", "₹10,000", "₹2,999", "About 3×"]], (1.8, 1.1, 1.0, 1.2), 12, 0.38)
    text(s, 7.6, 5.55, 5.1, 1.2, "Wider benefit: India's cyber-fraud system had received 82.82 lakh complaints by 30 November 2026. A convincing phone voice needs limits built in.", 12, MUTED)

    s = page("Measured results, including the ones we miss", "Measured on 25 and 26 December 2026, with computer voices as callers.", section="9. Evidence", refs=(20,), notes="We show the failures too: reply time is above target and two browser checks failed on the last full run.")
    text(s, 0.6, 1.8, 6, 0.3, "Typical seconds to the first sound, ten English calls", 14, INK, True)
    bar_chart(s, 0.5, 2.2, 6.4, 3.3, ["Noticing the caller finished", "Waiting for the AI", "Making the sound", "Whole reply", "Target"], (0.58, 1.23, 0.09, 1.91, 1.5),
              (VIOLET, VIOLET, VIOLET, AMBER, "B9B4D6"), '0.00" s"', INK, 12)
    text(s, 0.6, 5.65, 6.2, 0.5, "We miss the 1.5 second target. Almost all the wait is the free AI.", 13, RED, True)
    table(s, 7.3, 1.8, 5.43, [["Test", "Result"], ["Server tests", "1,799 passed"], ["Website tests", "56 passed"], ["Accessibility and contrast", "Passed"], ["Other browser checks", "2 failed (layout shift, lost connection)"],
                              ["Ten calls: computer voices, real AI", "All ended right, after fixes"], ["Safety calls, two free models", "7 of 8 each; our bug, fixed, not re-run"], ["Stops when caller cuts in", "0.26 s, measured twice"], ["Hindi and Marathi replies", "1.1 to 4.2 s in full calls"]], (2.4, 3.0), 12, 0.45)
    text(s, 0.6, 6.35, 12.1, 0.6, "Not proven: a real phone network, safety checks with the real AI, names (about half were misheard), native speakers, real businesses.", 13, INK, True)

    s = page("What it costs to run, and what we would charge", "Estimates. The India phone and speech route is planned, not built. Prices have not been tested with owners.", section="10. Feasibility", refs=(29, 30, 31, 35), notes="The current phone route is priced for the US. The cheaper Indian route is a plan with published prices, not yet built.")
    text(s, 0.6, 1.8, 5, 0.3, "Running cost per call-minute", 14, INK, True)
    bar_chart(s, 0.5, 2.15, 5.6, 1.7, ["US route, as built", "India route, planned"], (8.04, 2.48), ("E0745C", GREEN), '"₹"0.00', INK, 12)
    table(s, 6.5, 1.8, 6.23, [["Plan (before tax)", "Includes", "Price", "Margin at full use"], ["Starter", "250 minutes", "₹1,499", "41%"], ["Pro", "600 minutes, 2 agents", "₹2,999", "39%"], ["Clinic", "1,200 minutes, 2 numbers", "₹5,499", "34%"]], (1.6, 2.4, 0.9, 1.4), 12, 0.42)
    text(s, 0.6, 3.82, 12.1, 0.5, "Indian route per minute: phone ₹0.38, hearing ₹0.49, voice ₹0.90, AI ₹0.46, server ₹0.25. Plan costs add ₹200 a number, one minute in ten passed to the owner, messages and 2% payment fees.", 11, MUTED)
    table(s, 0.6, 4.35, 12.13, [["Challenge", "Our answer"], ["Twilio has no Indian local numbers", "An Indian provider with audio streaming; the engine does not change"], ["Indian numbers need verified business details", "Start by forwarding only missed calls from the salon's own number"],
                                ["Reaching small owners", "Door to door in one city, then partner with salon software vendors"], ["Free AI may keep what it is sent", "Only demo businesses until a paid model is used (enforced by the server)"],
                                ["One server, 5 calls at once", "Enough for the pilot; a server database and more processes before growth"],
                                ["Real AI fails a check by chance", "Show the failed exchange and a fix; most checks do not depend on the model"]], (4.4, 7.7), 12, 0.36)

    s = page("Trust is designed in", "Protections in the software, and the rules we have to meet. Our reading, not legal advice.", section="11. Safety, privacy and law", refs=(17, 18, 19, 31), notes="Privacy and honesty rules are enforced by the software. The legal table is our reading of public sources and is not legal advice.")
    table(s, 0.6, 1.8, 6.0, [["Protection", "Detail"], ["Says it is an AI", "First sentence and whenever asked"], ["No recording", "No sound stored; text deleted after 30 days"], ["Codes and cards", "Never asked; removed if offered"],
                             ["Deletion", "One caller's data or the whole account"], ["Separation", "Each business sees only its own data"], ["Scam defence", "Job scan, approval, one-step suspension"]], (1.8, 4.2), 12, 0.44)
    table(s, 6.9, 1.8, 5.83, [["Rule", "Status on 26 Dec 2026"], ["India DPDP Act and Rules 2025", "Main business duties from 13 May 2027"], ["TRAI automated-call rules 2026", "Notified, starting in stages"],
                              ["Indian phone numbers", "Verified business; calls stay in India"], ["EU AI Act, Article 50", "Applies from 2 August 2026"]], (2.7, 3.1), 12, 0.5)
    rect(s, 0.6, 5.3, 12.13, 1.15, AMBERBG)
    text(s, 0.85, 5.45, 11.7, 0.9, [[("Known limits: ", {"bold": True}), ("a six-digit code said alone can be kept as a postal code; the job scan reads English only, so other scripts go to a person; speech providers still hear the call, and Marathi is heard through US servers in browser calls.", {})]], 13)

    s = page("Eight weeks to a real answer", "Counted from the day of the first real call setup.", section="12. Plan", notes="Eight weeks, with a written pass mark before moving from one stage to the next.")
    for w in range(8):
        text(s, 3.6 + w * 1.14, 1.8, 1.14, 0.3, f"Week {w + 1}", 11, MUTED, True, "c")
    for i, (name, a, b) in enumerate((("Real phone calls", 1, 2), ("Safety checks with the real AI", 2, 3), ("Native speaker listening test", 2, 4), ("Five salons, missed calls only", 4, 8), ("Measure and decide", 8, 8))):
        y = 2.25 + i * 0.55
        text(s, 0.6, y + 0.05, 2.9, 0.3, name, 12, INK, True)
        rect(s, 3.63 + (a - 1) * 1.14, y + 0.02, (b - a + 1) * 1.14 - 0.06, 0.36, VIOLET)
        text(s, 3.63 + (a - 1) * 1.14, y + 0.02, (b - a + 1) * 1.14 - 0.06, 0.36, f"Week {a}" if a == b else f"Weeks {a} to {b}", 11, WHITE, True, "c", "m")
    table(s, 0.6, 5.1, 12.13, [["Gate before moving on", "Pass mark"], ["Real calls", "A phone reaches the right agent and an interruption works"], ["Real AI checks", "Every result published, including failures"], ["Listening test", "No score below 4 of 5"], ["Salon pilot", "No unagreed booking, and at least one salon asks to keep it"]], (3.4, 8.7), 12, 0.38)

    s = page("Sources", "Click a line to open it. Read on 25 and 26 December 2026.", section="13. Research and references", notes="Every outside number in these slides traces to one of these pages. Test results are from the project's own records.")
    half = (len(cited) + 1) // 2
    for col in (0, 1):
        part = cited[col * half:(col + 1) * half]
        text(s, 0.6 + col * 6.15, 1.75, 5.9, 5.2, [[(f"{col * half + i + 1}. {SOURCES_LIST[ref - 1][0]}", {"link": SOURCES_LIST[ref - 1][1]})] for i, ref in enumerate(part)], 11, INK, spacing=1.4)
    link_colour(p, VIOLET)
    return p


def to_pdf(files):
    """PowerPoint itself prints the decks, so the PDF looks exactly like the slides."""
    lines = ["$ErrorActionPreference = 'Stop'", "$app = New-Object -ComObject PowerPoint.Application"]
    for f in files:
        lines += [f"$d = $app.Presentations.Open('{f}', $true, $false, $false)", f"$d.SaveAs('{f.with_suffix('.pdf')}', 32)", "$d.Close()"]
    lines.append("if ($app.Presentations.Count -eq 0) { $app.Quit() }")
    subprocess.run(["powershell", "-NoProfile", "-Command", "; ".join(lines)], check=True)


def main():
    logos()
    files = []
    for name, make in (("Orvia-pitch-deck", pitch), ("Orvia-idea-submission", submission)):
        path = OUT / f"{name}.pptx"
        make().save(path)
        files.append(path)
        print(path.name, f"{path.stat().st_size / 1e6:.2f} MB")
    if "--pdf" in sys.argv:
        to_pdf(files)


main()
