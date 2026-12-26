"""Builds the idea document.

    python submission/idea/build.py

Prints submission/Orvia-idea-document.pdf with Chrome. The words are in content.py, the pictures in figures.py.
It prints twice: the first time only to learn which page each section starts on.
"""
import base64
import io
import re
from pathlib import Path

import pymupdf
from PIL import Image
from playwright.sync_api import sync_playwright

from content import BODY

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / "submission" / "Orvia-idea-document.pdf"
FONTS = ROOT / "submission" / "fonts"


def uri(path: str) -> str:
    """A file from the repository, carried inside the page. "file.jpg#0 0 90 90" is cut to those corners."""
    path, _, crop = path.partition("#")
    file = ROOT / path
    data, kind = file.read_bytes(), {".png": "image/png", ".jpg": "image/jpeg", ".svg": "image/svg+xml"}[file.suffix]
    if crop:
        out = io.BytesIO()
        Image.open(file).convert("RGB").crop(tuple(map(int, crop.split()))).save(out, "JPEG", quality=92)
        data = out.getvalue()
    return f"data:{kind};base64,{base64.b64encode(data).decode()}"


def face(family: str, name: str, weight: int) -> str:
    return f"@font-face{{font-family:{family};font-weight:{weight};src:url(data:font/ttf;base64,{base64.b64encode((FONTS / name).read_bytes()).decode()})}}"


FACES = "".join(face(*f) for f in (("Halant", "Halant-Regular.ttf", 400), ("Halant", "Halant-Medium.ttf", 500), ("Halant", "Halant-SemiBold.ttf", 600), ("Mukta", "Mukta-Regular.ttf", 400),
                                   ("Mukta", "Mukta-Medium.ttf", 500), ("Mukta", "Mukta-SemiBold.ttf", 600), ("Kalam", "Kalam-Regular.ttf", 400)))

CSS = FACES + """
@page { size: A4; margin: 21mm 0 22mm 0 }
@page cover { margin: 0 }
* { box-sizing: border-box }
html { font: 10.6pt/1.5 Halant, serif; color: #1b1b1f; -webkit-print-color-adjust: exact }
body { margin: 0; padding: 0 21mm 0 56mm }
p { margin: 0 0 2.6mm; orphans: 3; widows: 3 }
a { color: inherit; text-decoration-color: #9aa7b8; text-underline-offset: 2px }
b { font-weight: 600 }
.dev { font-family: Halant }
code { font: 9pt Consolas, monospace }
sup { font: 500 6.6pt/0 Mukta; color: #b3261e; margin-left: .4mm; vertical-align: 1.2mm }

h1 { font: 600 21pt/1.12 Halant; margin: 13mm 0 4mm; break-after: avoid }
h1.first { margin-top: 0; break-before: page }
.n { font: 500 21pt/1.12 Halant; color: #b3261e; height: 0; margin: 13mm 0 -13mm -17mm; width: 9mm; text-align: right; break-after: avoid }
h2 { font: 600 12.6pt/1.25 Halant; margin: 5.5mm 0 1.6mm; break-after: avoid }

/* margin notes */
aside { float: left; clear: left; width: 34mm; margin: .8mm 0 3mm -46mm; font: 7.9pt/1.36 Mukta; color: #555c68 }
figure { margin: 3.5mm 0 4.5mm; break-inside: avoid }
figcaption { font: 7.9pt/1.36 Mukta; color: #555c68; margin-top: 1.4mm }
figure svg { width: 100%; display: block }
.photo img { width: 100%; display: block; height: 62mm; object-fit: cover; object-position: 50% 30% }
.photo.wide { margin-left: -46mm } .photo.wide img { height: 72mm; object-position: 50% 45% } .photo.wide figcaption { margin-left: 46mm }
.screen.wide { margin-left: -46mm } .screen.wide figcaption { margin-left: 46mm }
.screen img { width: 100%; display: block; border: .25mm solid #c9ced6 }
.photo.tall img { height: 84mm; object-position: 50% 0 }

/* cover */
.cover { page: cover; height: 297mm; width: 210mm; margin: 0 -21mm 0 -56mm; position: relative; break-after: page; overflow: hidden }
.cover .photo { height: 165mm; background-size: cover; background-position: 62% 60% }
.cover .words { padding: 11mm 21mm 0 21mm }
.cover h1 { font: 600 34pt/1.06 Halant; margin: 0 0 6mm; max-width: 166mm; text-wrap: balance }
.cover p { font-size: 13pt; line-height: 1.42; max-width: 132mm; margin: 0 }
.cover .foot { position: absolute; left: 21mm; right: 21mm; bottom: 17mm; display: flex; justify-content: space-between; align-items: flex-end; font: 9.4pt/1.5 Mukta; text-align: right }
.cover .brand { font: 600 19pt/1 Halant; display: flex; align-items: center; gap: 2.4mm } .cover .brand img { height: 9.5mm }
.cover small { position: absolute; top: 166.5mm; right: 21mm; font: 7pt Mukta; color: #777e8a }

/* contents */
.toc { list-style: none; margin: 0; padding: 0; font: 10.6pt/1.72 Halant }
.toc li { display: flex; gap: 2mm } .toc i { font-style: normal; width: 7mm; color: #b3261e } .toc u { text-decoration: none; flex: 1; border-bottom: .25mm dotted #aab4c2; margin: 0 1mm 1.9mm } .toc a { text-decoration: none }

/* what was said */
.talk { margin: 2.6mm 0 4mm } .talk p { display: grid; grid-template-columns: 15mm 1fr; margin: 0 0 1.5mm; line-height: 1.42; break-inside: avoid }
.talk b { font: 600 8.6pt/1.72 Mukta; color: #b3261e } .talk .maya b { color: #1f3f94 }
.talk aside { margin-top: -5.6mm }

/* the appointment book */
.register table { width: 100%; border-collapse: collapse; border-top: .3mm solid #7f9dbd; border-bottom: .3mm solid #7f9dbd; table-layout: fixed }
.register td, .register th { height: 8.6mm; padding: 0 2.6mm; border-bottom: .2mm solid #bcd0e4; text-align: left; vertical-align: middle; font-weight: 400 }
.register th { width: 25mm; border-right: .3mm solid #d0635c; font: 400 11.4pt Kalam; color: #1f3f94 }
.register td { font: 400 12.6pt/1 Kalam; color: #1f3f94; border-right: .2mm solid #bcd0e4; position: relative } .register td:last-child { border-right: 0 }
.register td:nth-child(2) { width: 21mm }
.register thead td, .register thead th { font: 500 8pt Mukta; color: #555c68; height: 6mm; border-bottom: .3mm solid #7f9dbd }
.register .struck { color: #1f3f94 } .register .struck td { overflow: visible }
.strike { position: absolute; left: -20mm; top: 1.8mm; width: 78mm !important; height: 5mm; overflow: visible; z-index: 2 } .strike path { fill: none; stroke: #1f3f94; stroke-width: 1.5; vector-effect: non-scaling-stroke }
.weeks td { font-size: 11.4pt } .weeks th { width: 18mm } .weeks td:nth-child(2) { width: 62mm }

/* the owner's note */
.job { margin: 3mm 0 4.5mm; border: .25mm solid #b9c0ca; padding: 4.5mm 5mm 2.5mm; break-inside: avoid }
.job p { margin: 0 0 2.3mm; position: relative; font: 400 11.2pt/1.42 Kalam; color: #1f3f94 }
.job i { position: absolute; right: calc(100% + 14mm); top: .4mm; width: 26mm; font: 500 8pt/1.35 Mukta; color: #b3261e; text-align: right }
.job i::after { content: ""; position: absolute; left: calc(100% + 1.2mm); top: 2mm; width: 10.4mm; border-top: .25mm solid #b3261e }

table { width: 100%; border-collapse: collapse; margin: 2.5mm 0 4mm; font: 8.8pt/1.38 Mukta; break-inside: avoid }
th { text-align: left; font-weight: 500; color: #555c68; padding: 0 3mm 1.2mm 0; border-bottom: .3mm solid #1b1b1f }
td { padding: 1.3mm 3mm 1.3mm 0; border-bottom: .2mm solid #d5d9df; vertical-align: top }
.status td:first-child { width: 62% }
.marks table { margin-bottom: 0 } .marks td { padding: .95mm 3mm .95mm 0 } .marks td:first-child { color: #555c68; width: 7mm } .marks td:last-child { width: 23mm; padding-right: 0; white-space: nowrap }
.marks svg { width: 4.3mm; height: 3.8mm; display: inline-block; margin-right: 2.2mm; vertical-align: -.4mm } .marks path { fill: none; stroke: #b3261e; stroke-width: 1.7; stroke-linecap: round }
.marks tr:nth-child(3n) svg:nth-child(2) { transform: rotate(-9deg) } .marks tr:nth-child(4n+1) svg:first-child { transform: rotate(7deg) scale(1.08) } .marks tr:nth-child(5n+2) svg:last-child { transform: rotate(-6deg) scale(.92) }
.board { background: #f3c93a; padding: 4mm 5mm 3.4mm } .board table { margin: 0; font: 500 10.4pt/1.4 Halant } .board th { font: 500 8pt Mukta; color: #1b1b1f } .board td { border-color: #b8901a } .board td:first-child { font-weight: 600; color: #b3261e; font-size: 12pt } .board tr:last-child td { border: 0 } .board td:nth-child(3) { font-weight: 600; font-size: 12pt } .board figcaption { color: #3b3320 }
ul { margin: 0 0 3mm; padding-left: 4.5mm } li { margin-bottom: 1.3mm } li::marker { color: #b3261e }
.gate { columns: 1; margin: 0 0 3mm; padding-left: 6mm } .gate li { margin-bottom: .5mm }
.sources { font: 7.6pt/1.36 Mukta; padding-left: 5mm; margin: 0 0 0 -46mm; columns: 2; column-gap: 9mm } .sources li { margin-bottom: .6mm; overflow-wrap: anywhere; break-inside: avoid } .photos { font: 8pt/1.42 Mukta; margin-top: 4mm }
"""


def titles() -> list[str]:
    return [t for tag, t in re.findall(r"<h1([^>]*)>(.*?)</h1>", BODY.split("</section>", 1)[1]) if not tag or "unnumbered" in tag]


def toc(pages: dict) -> str:
    rows = [f'<li><i>{"" if t == "Sources" else n}</i><span>{t}</span><u></u>{pages.get(t, "")}</li>' for n, t in enumerate(titles(), 1)]
    return f'<ol class="toc">{"".join(rows)}</ol>'


def page(pages: dict) -> str:
    number = iter(range(1, 99))
    body = re.sub(r"<h1>(?=[A-Z])", lambda m: f'<div class="n" aria-hidden="true">{next(number)}</div><h1>', BODY.split("</section>", 1)[1].replace("[[toc]]", toc(pages)))
    body = re.sub(r"\[\[img:([^\]]+)\]\]", lambda m: uri(m[1]), BODY.split("</section>", 1)[0] + "</section>" + body)
    body = "".join(part if part.startswith("<") else curly(part) for part in re.split(r"(<[^>]*>)", body))
    return f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Orvia: idea document</title><style>{CSS}</style></head><body>{body}</body></html>'


def curly(text: str) -> str:
    """Typed quotes become printed ones."""
    text = re.sub(r'(^|[\s(])"', r"\1“", text).replace('"', "”")
    return re.sub(r"(^|[\s(])'", r"\1‘", text).replace("'", "’")


def print_it(html: str) -> bytes:
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome")
        tab = browser.new_page()
        tab.set_content(html, wait_until="load")
        tab.evaluate("document.fonts.ready")
        pdf = tab.pdf(prefer_css_page_size=True, print_background=True, tagged=True, outline=True)
        browser.close()
    return pdf


def find_pages(pdf: bytes) -> dict:
    listed = pymupdf.open(stream=pdf).get_toc()
    return {t: next(at for _, title, at in listed if title.startswith(t)) for t in titles()}


def finish(pdf: bytes) -> None:
    """The red margin line and the page number, on every page but the cover."""
    doc = pymupdf.open(stream=pdf)
    mm = 72 / 25.4
    for n, sheet in enumerate(doc, 1):
        if n == 1:
            continue
        wide = sheet.search_for("Marcellus, on India")  # the list of sources uses the whole width, so the line stops above it
        for x in (49, 49.9):
            sheet.draw_line((x * mm, 0), (x * mm, wide[0].y0 - 3 * mm if wide else 297 * mm), color=(.85, .47, .44), width=.5, overlay=False)
        sheet.insert_font("hal", str(FONTS / "Halant-Medium.ttf"))
        sheet.insert_text((189 * mm - pymupdf.Font(fontfile=str(FONTS / "Halant-Medium.ttf")).text_length(str(n), 10), 284 * mm), str(n), fontname="hal", fontsize=10, color=(.1, .1, .12))
        sheet.insert_text((56 * mm, 284 * mm), "Orvia", fontname="hal", fontsize=10, color=(.1, .1, .12))
    doc.set_metadata({"title": "Orvia: idea document", "author": "Orvia", "subject": "A phone receptionist for small salons", "creator": "", "producer": ""})
    doc.set_toc([[level, title[: len(title) // 2] if title[: len(title) // 2] * 2 == title else title, at] for level, title, at in doc.get_toc() if at > 1 and level == 1 or level == 2])  # Chrome writes some titles twice
    doc.subset_fonts()
    doc.save(OUT, garbage=3, deflate=True)
    print(OUT.name, len(doc), "pages", OUT.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    finish(print_it(page(find_pages(print_it(page({}))))))
