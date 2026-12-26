"""Builds the idea document.

    python submission/idea/build.py

Writes idea.html next to this file, then prints it with Chrome to submission/Orvia-idea-document.pdf.
Every picture and diagram is made from the files in this repository, so the text stays real text.
"""
import base64
import html
from pathlib import Path

from playwright.sync_api import sync_playwright

from content import BODY  # the words live in content.py

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / "submission" / "Orvia-idea-document.pdf"


def uri(path: str) -> str:
    """A file from the repository, carried inside the page."""
    file = ROOT / path
    kind = {".png": "image/png", ".jpg": "image/jpeg", ".svg": "image/svg+xml", ".woff2": "font/woff2"}[file.suffix]
    return f"data:{kind};base64,{base64.b64encode(file.read_bytes()).decode()}"


# Diagrams ------------------------------------------------------------------------------------------------

INK, MUTED, VIOLET, SOFT, LINE, GREEN, GREENBG, RED, REDBG, AMBER, AMBERBG = (
    "#101426", "#626a84", "#5535e8", "#eeebff", "#d9d6f0", "#0b6b4b", "#dcf6ea", "#b42323", "#fdeaea", "#8a5a00", "#fff3d6")
TONES = {"plain": ("#ffffff", LINE, INK), "soft": (SOFT, "#b9adff", INK), "main": (VIOLET, VIOLET, "#ffffff"),
         "good": (GREENBG, GREEN, INK), "bad": (REDBG, RED, INK), "warn": (AMBERBG, "#e0a526", INK)}


def box(x, y, w, h, title, note="", tone="plain", size=12.5):
    fill, edge, ink = TONES[tone]
    notes = [n for n in note.split("|") if n]
    lines = title.split("|")
    total = len(lines) * (size + 2) + len(notes) * 13
    top = y + (h - total) / 2 + size - 1
    out = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="9" fill="{fill}" stroke="{edge}" stroke-width="1.2"/>']
    for i, line in enumerate(lines):
        out.append(f'<text x="{x + w / 2}" y="{top + i * (size + 2)}" text-anchor="middle" font-size="{size}" font-weight="650" fill="{ink}">{html.escape(line)}</text>')
    for i, line in enumerate(notes):
        colour = "#e4e0ff" if tone == "main" else MUTED
        out.append(f'<text x="{x + w / 2}" y="{top + len(lines) * (size + 2) + i * 13}" text-anchor="middle" font-size="10.5" fill="{colour}">{html.escape(line)}</text>')
    return "".join(out)


def arrow(points, label="", dashed=False, colour="#8b84b8", at=None):
    d = "M" + " L".join(f"{x},{y}" for x, y in points)
    dash = ' stroke-dasharray="4 4"' if dashed else ""
    out = f'<path d="{d}" fill="none" stroke="{colour}" stroke-width="1.4"{dash} marker-end="url(#tip)"/>'
    if label:
        (x, y) = at or ((points[0][0] + points[-1][0]) / 2, (points[0][1] + points[-1][1]) / 2 - 6)
        out += f'<text x="{x}" y="{y}" text-anchor="middle" font-size="10.5" fill="{MUTED}">{html.escape(label)}</text>'
    return out


def text(x, y, words, size=11, colour=MUTED, anchor="start", weight=400):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{colour}" text-anchor="{anchor}" font-weight="{weight}">{html.escape(words)}</text>'


def svg(w, h, parts, label):
    return (f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{html.escape(label)}">'
            f'<defs><marker id="tip" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">'
            f'<path d="M0,0 L10,5 L0,10 z" fill="#8b84b8"/></marker></defs>{"".join(parts)}</svg>')


def fig_today():
    p = [text(0, 12, "Today", 12, INK, weight=700), text(0, 100, "With Orvia", 12, VIOLET, weight=700)]
    today = [("Phone rings", "plain"), ("Hands are busy", "plain"), ("Nobody answers", "bad"), ("Caller tries|someone else", "bad"), ("Owner never|finds out", "bad")]
    orvia = [("Phone rings", "plain"), ("Agent answers|and says it is AI", "soft"), ("Reads the booking|back", "soft"), ("Caller says yes", "good"), ("Owner sees one|clear line", "good")]
    for row, items in ((20, today), (108, orvia)):
        for i, (label, tone) in enumerate(items):
            p.append(box(i * 140, row, 118, 48, label, tone=tone, size=11.5))
            if i:
                p.append(arrow([(i * 140 - 22, row + 24), (i * 140 - 2, row + 24)]))
    return svg(680, 160, p, "Today a busy salon misses the call. With Orvia the call is answered, confirmed and shown to the owner.")


def fig_hire():
    steps = [("1  Explain", "Say or type the job|in your own words", "soft"), ("2  Prove", "Test callers try to|trip the agent up", "warn"),
             ("3  Go live", "A number is connected|only after a pass", "main"), ("4  See results", "Bookings, messages,|who to call back", "good")]
    p = []
    for i, (title, note, tone) in enumerate(steps):
        p.append(box(i * 176, 0, 148, 74, title, note, tone, 13.5))
        if i:
            p.append(arrow([(i * 176 - 26, 37), (i * 176 - 2, 37)]))
    p.append(arrow([(250, 74), (250, 100), (74, 100), (74, 76)], "Fails a check? Fix it and run again. It stays off the phone.", at=(300, 116)))
    return svg(678, 122, p, "Four steps: explain the job, prove it, go live, see results. A failed check keeps the agent off the phone.")


def fig_system():
    p = [text(4, 12, "Callers", 11, weight=700), text(176, 12, "Channels", 11, weight=700), text(372, 12, "One server", 11, weight=700), text(560, 12, "What is kept", 11, weight=700)]
    p += [box(0, 30, 130, 46, "Phone caller"), box(0, 100, 130, 46, "Browser caller")]
    p += [box(172, 30, 150, 46, "Twilio number", "Conversation Relay"), box(172, 100, 150, 46, "Preview call", "Deepgram speech")]
    p.append('<rect x="362" y="20" width="160" height="300" rx="12" fill="#f7f6ff" stroke="#c9c1ff" stroke-dasharray="5 4"/>')
    p += [box(374, 34, 136, 52, "Conversation|engine", tone="main", size=12), box(374, 108, 136, 50, "Sentence check", "before it is spoken", "soft"),
          box(374, 180, 136, 50, "Action gate", "code decides", "main"), box(374, 252, 136, 54, "Safety checks", "use the same engine", "warn")]
    p += [box(172, 180, 150, 50, "AI model", "Google Gemini|can only ask", "soft")]
    p += [box(560, 180, 118, 50, "Database", "bookings, messages", "good"), box(560, 34, 118, 52, "Owner pages", "results, who needs|a call back"),
          box(560, 108, 118, 50, "Admin pages", "faults, cost")]
    p += [arrow([(130, 53), (170, 53)]), arrow([(130, 123), (170, 123)]), arrow([(322, 53), (372, 56)]), arrow([(322, 123), (348, 123), (348, 72), (372, 72)]),
          arrow([(372, 80), (340, 80), (340, 196), (324, 196)]), arrow([(442, 86), (442, 106)]), arrow([(442, 158), (442, 178)]),
          arrow([(510, 205), (558, 205)], "saves once", at=(534, 174)), arrow([(442, 252), (442, 232)], "tests", True, at=(458, 246)),
          arrow([(619, 180), (619, 160)]), arrow([(678, 205), (692, 205), (692, 60), (680, 60)])]
    return svg(700, 330, p, "Calls come by phone or browser into one server. The engine asks the AI, checks each sentence, and only the action gate can save.")


def fig_change():
    who = [("Caller", 80), ("Engine", 300), ("AI model", 470), ("Action gate", 610)]
    p = []
    for name, x in who:
        p.append(box(x - 55, 0, 110, 30, name, tone="soft", size=12))
        p.append(f'<path d="M{x},30 L{x},318" stroke="#cfcbe8" stroke-width="1" stroke-dasharray="3 4"/>')
    steps = [
        (52, 80, 300, "“Saturday at ten…”"), (74, 300, 470, "words and facts"), (96, 470, 610, "asks to book Saturday"),
        (130, 80, 300, "“…or can you do Sunday evening?”"), (152, 610, 300, "Saturday request dropped"), (184, 470, 610, "asks to book Sunday 5 pm"),
        (206, 610, 300, "details checked, read-back"), (228, 300, 80, "“Haircut, Sunday at five. Shall I book it?”"), (262, 80, 300, "“Yep.”"),
        (284, 300, 610, "a clear yes, for this exact request"), (308, 610, 300, "saved once"),
    ]
    for y, a, b, label in steps:
        p.append(arrow([(a, y), (b - 4 if b > a else b + 4, y)], label, at=((a + b) / 2, y - 5)))
    return svg(680, 322, p, "A caller changes from Saturday to Sunday. The Saturday request is dropped and only Sunday is saved, after a yes.")


def fig_gate():
    asks = ["Is this action on the agent’s list?", "Are the details complete and valid?", "Is this still the caller’s latest request?",
            "Is it the right person, if records are private?", "Did the caller clearly say yes after the read-back?", "Is it still available?", "Has it already been done?"]
    p = [box(0, 130, 112, 58, "The AI asks|to book", tone="soft", size=12), arrow([(112, 159), (148, 159)])]
    for i, q in enumerate(asks):
        y = i * 45
        p.append(f'<rect x="152" y="{y}" width="330" height="34" rx="8" fill="#fff" stroke="{LINE}"/>')
        p.append(f'<circle cx="171" cy="{y + 17}" r="10" fill="{VIOLET}"/>' + text(171, y + 21, str(i + 1), 11, "#fff", "middle", 700))
        p.append(text(190, y + 21, q, 11.8, INK))
        if i < 6:
            p.append(arrow([(317, y + 34), (317, y + 44)]))
    p += [box(540, 260, 132, 58, "Saved, once", "and written down", "good"), arrow([(482, 287), (538, 289)], "all yes", at=(510, 281))]
    p += [box(540, 92, 132, 66, "Not saved", "the reason is written|down, and the caller|is told plainly", "bad"), arrow([(482, 125), (538, 125)], "any no", at=(510, 118))]
    return svg(674, 324, p, "The action gate asks seven questions. All must be yes before anything is saved.")


def bars(rows, unit, width=680, colour=VIOLET, label_w=250, fmt="{}", top=None, gap=30):
    top = top or max(v for _, v, *_ in rows)
    p = []
    for i, row in enumerate(rows):
        name, value = row[0], row[1]
        c = row[2] if len(row) > 2 else colour
        y = i * gap
        w = max(2, (width - label_w - 90) * value / top)
        p.append(text(label_w - 10, y + 15, name, 11.5, INK, "end"))
        p.append(f'<rect x="{label_w}" y="{y + 3}" width="{w}" height="17" rx="4" fill="{c}"/>')
        p.append(text(label_w + w + 8, y + 16, fmt.format(value) + unit, 11.5, INK, weight=650))
    return svg(width, len(rows) * gap, p, ", ".join(f"{r[0]} {r[1]}{unit}" for r in rows))


def fig_latency():
    return bars([("Noticing the caller has finished", 0.58), ("Waiting for the AI’s first words", 1.23), ("Making the first sound", 0.09),
                 ("Typical reply, first sound", 1.91, "#e0a526"), ("Our target", 1.5, "#b9b4d6")], " s", fmt="{:.2f}")


def fig_cost():
    return bars([("Built today: US Twilio route", 8.04, "#e0745c"), ("Planned: Indian phone and speech", 2.48, "#0b6b4b")], " a minute", fmt="₹{:.2f}", top=8.04, gap=34)


def fig_market():
    p = []
    rows = [(0, 680, "#e9e6ff", INK, "19.7 lakh salons and parlours in India", "about 85% are run by one person"),
            (90, 500, "#c9c1ff", INK, "3.09 lakh with staff, or in organised chains", "TAM about ₹926 crore a year"),
            (180, 330, "#8f7bf2", "#fff", "1.85 lakh reachable in our languages", "SAM about ₹555 crore a year"),
            (270, 170, VIOLET, "#fff", "2,500 in year three", "₹7.5 crore a year")]
    for y, w, fill, ink, a, b in rows:
        x = (680 - w) / 2
        p.append(f'<rect x="{x}" y="{y // 1.5}" width="{w}" height="52" rx="10" fill="{fill}"/>')
        p.append(text(340, y // 1.5 + 22, a, 12.5, ink, "middle", 700))
        p.append(text(340, y // 1.5 + 40, b, 11, ink, "middle"))
    return svg(680, 234, p, "Market: 19.7 lakh salons, 3.09 lakh with staff, 1.85 lakh reachable, 2,500 in year three.")


def fig_plan():
    rows = [("Real phone calls", 1, 2, "Twilio test call, then an Indian number"), ("Safety checks with the real AI", 2, 3, "publish every result"),
            ("Native speaker listening test", 2, 4, "Hindi and Marathi"), ("Five salons, missed calls only", 4, 8, "the owner keeps their number"),
            ("Measure and decide", 8, 8, "against the pass marks")]
    p = []
    for w in range(1, 9):
        p.append(text(214 + (w - 1) * 58 + 29, 12, f"Week {w}", 10.5, anchor="middle"))
        p.append(f'<path d="M{214 + (w - 1) * 58},18 L{214 + (w - 1) * 58},{24 + len(rows) * 34}" stroke="#e5e2f5"/>')
    for i, (name, a, b, note) in enumerate(rows):
        y = 26 + i * 34
        p.append(text(204, y + 15, name, 11.5, INK, "end", 600))
        p.append(f'<rect x="{216 + (a - 1) * 58}" y="{y + 2}" width="{(b - a + 1) * 58 - 4}" height="20" rx="5" fill="{VIOLET}"/>')
        after = 216 + b * 58
        if after + len(note) * 5.4 < 690:
            p.append(text(after + 4, y + 16, note, 10.5))
        elif 216 + (a - 1) * 58 - 8 - len(note) * 5.4 > 214:
            p.append(text(216 + (a - 1) * 58 - 8, y + 16, note, 10.5, anchor="end"))
        else:
            p.append(text(216 + (a - 1) * 58 + 8, y + 16, note, 10.5, "#fff"))
    return svg(690, 30 + len(rows) * 34, p, "Eight week plan: real calls, checks with the real AI, listening test, five salons, then measure.")


FIGURES = {"today": fig_today, "hire": fig_hire, "system": fig_system, "change": fig_change, "gate": fig_gate,
           "latency": fig_latency, "cost": fig_cost, "market": fig_market, "plan": fig_plan}

CSS = """
@font-face { font-family: Inter; src: url(%(inter)s) format('woff2'); font-weight: 100 900; }
@font-face { font-family: Inter; src: url(%(inter_ext)s) format('woff2'); font-weight: 100 900; unicode-range: U+0100-02FF, U+20A0-20CF; }
@page { size: A4; margin: 17mm 17mm 18mm; }
@page cover { margin: 0; }
* { box-sizing: border-box; }
html { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
body { margin: 0; font-family: Inter, 'Nirmala UI', 'Segoe UI', sans-serif; color: #101426; font-size: 9.9pt; line-height: 1.52; }
h1 { font-size: 19pt; line-height: 1.2; margin: 0 0 3mm; letter-spacing: -0.015em; color: #241a78; }
h2 { font-size: 12pt; margin: 5.5mm 0 2mm; letter-spacing: -0.005em; color: #3920b8; }
h3 { font-size: 10pt; margin: 3.5mm 0 1mm; }
p { margin: 0 0 2.6mm; }
ul, ol { margin: 0 0 3mm; padding-left: 5mm; }
li { margin-bottom: 1.1mm; }
a { color: #3920b8; text-decoration: none; }
sup { font-size: 6.6pt; color: #5535e8; line-height: 0; }
.page { break-before: page; }
.tight td { padding-top: 1.35mm; padding-bottom: 1.35mm; }
.tight td:last-child { white-space: nowrap; }
.lead { font-size: 11.3pt; line-height: 1.55; }
table { width: 100%%; border-collapse: collapse; margin: 1mm 0 3.5mm; font-size: 8.8pt; line-height: 1.4; }
th { text-align: left; background: #eeebff; padding: 1.8mm 2.2mm; font-weight: 650; }
td { border-bottom: 0.6pt solid #e5e2f5; padding: 1.7mm 2.2mm; vertical-align: top; }
tr { break-inside: avoid; }
td:first-child { font-weight: 600; }
figure { margin: 2.5mm 0 4mm; break-inside: avoid; }
figure svg { width: 100%%; height: auto; display: block; font-family: Inter, sans-serif; }
figure img { width: 100%%; display: block; border: 0.6pt solid #dcd9ef; border-radius: 2.5mm; }
figcaption { font-size: 7.9pt; color: #626a84; margin-top: 1.6mm; line-height: 1.4; }
.two { display: grid; grid-template-columns: 1fr 1fr; gap: 5mm; }
.three { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 4mm; }
.stats { display: grid; grid-template-columns: repeat(4, 1fr); gap: 3mm; margin: 2mm 0 4mm; }
.stat { border: 0.8pt solid #d9d6f0; border-radius: 3mm; padding: 2.6mm 3mm; break-inside: avoid; }
.stat b { display: block; font-size: 17pt; line-height: 1.15; color: #5535e8; letter-spacing: -0.02em; }
.stat span { display: block; font-size: 7.8pt; line-height: 1.35; color: #626a84; margin-top: 0.8mm; }
.note { background: #f6f5ff; border-left: 2.4pt solid #5535e8; border-radius: 0 2mm 2mm 0; padding: 2.6mm 3.6mm; margin: 2mm 0 3.5mm; break-inside: avoid; }
.note p:last-child { margin: 0; }
.honest { background: #fff6e0; border-left-color: #e0a526; }
.cover { page: cover; height: 297mm; position: relative; background: #fff; }
.cover .art { height: 128mm; background: #07061a; position: relative; overflow: hidden; }
.cover .art img { width: 100%%; height: 100%%; object-fit: cover; object-position: 72%% 50%%; }
.cover .brand { position: absolute; left: 17mm; top: 16mm; display: flex; gap: 3mm; align-items: center; color: #fff; font-size: 17pt; font-weight: 750; }
.cover .brand img { width: 11mm; height: 11mm; object-fit: contain; }
.cover .inner { padding: 11mm 17mm 0; }
.cover h1 { font-size: 27pt; line-height: 1.14; color: #101426; margin-bottom: 4mm; }
.cover h1 span { color: #5535e8; }
.cover table { font-size: 9.2pt; margin-top: 6mm; }
.cover td { padding: 2mm 2mm 2mm 0; }
.cover td:first-child { width: 36mm; color: #626a84; font-weight: 500; }
.toc { columns: 2; column-gap: 8mm; font-size: 9.2pt; padding: 0; list-style: none; }
.toc li { border-bottom: 0.6pt solid #e5e2f5; padding-bottom: 1mm; }
.sources { font-size: 7.8pt; line-height: 1.42; padding-left: 6mm; }
.sources li { margin-bottom: 1mm; overflow-wrap: anywhere; }
"""


def main():
    fonts = "web/node_modules/@fontsource-variable/inter/files/"
    css = CSS % {"inter": uri(fonts + "inter-latin-wght-normal.woff2"), "inter_ext": uri(fonts + "inter-latin-ext-wght-normal.woff2")}
    body = BODY
    for name, make in FIGURES.items():
        body = body.replace(f"[[fig:{name}]]", make())
    while "[[img:" in body:
        start = body.index("[[img:")
        end = body.index("]]", start)
        body = body[:start] + uri(body[start + 6:end]) + body[end + 2:]
    assert "[[" not in body, body[body.index("[["):][:60]
    page = f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Orvia: idea document</title><style>{css}</style></head><body>{body}</body></html>'
    (HERE / "idea.html").write_text(page, encoding="utf-8")
    footer = ('<div style="width:100%;font:7pt Segoe UI,sans-serif;color:#8a90a8;padding:0 17mm;display:flex;justify-content:space-between">'
              '<span>Orvia: idea document</span><span class="pageNumber"></span></div>')
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome")
        tab = browser.new_page()
        tab.set_content(page, wait_until="load")
        tab.evaluate("document.fonts.ready")
        tab.pdf(path=str(OUT), prefer_css_page_size=True, print_background=True, display_header_footer=True,
                header_template="<span></span>", footer_template=footer, tagged=True, outline=True)
        browser.close()
    print(OUT, f"{OUT.stat().st_size / 1e6:.2f} MB")


main()
