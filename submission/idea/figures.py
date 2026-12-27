"""The two drawings in the idea document. Chrome turns them into pictures for the Word file."""
import base64
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
INK, GREY, VIOLET, PALE, LINE = "#101426", "#555C78", "#5535E8", "#EFECFD", "#C9C6DC"

CALLS = [  # what callers say in section 4, and what the owner is left with
    ("Can you service my car on Saturday?", "Garage", "Booked for noon"),
    ("Make it Thursday at five.", "Dental clinic", "Booked for Thursday"),
    ("Water is leaking on the second floor.", "Housing society", "Ticket opened"),
    ("एसी सर्विस चाहिए।", "Home repairs", "Booked for Wednesday"),
    ("Where is my order?", "Online shop", "On its way"),
    ("डेमो क्लास पाहिजे.", "Coaching class", "Booked for Friday"),
    ("Do you board dogs?", "Pet care", "Message taken"),
]


def cover() -> str:
    """A whole page: the logo at the top and the calls at the bottom. The title goes over it as real text."""
    logo = base64.b64encode((ROOT / "brand/logo-one-colour.svg").read_text("utf-8").replace(VIOLET, "#fff").encode()).decode()
    rows = "".join(f"<tr><td class=said>{said}</td><td class=who>{who}</td><td class=done>{done}</td></tr>" for said, who, done in CALLS)
    return f"""<style>
    #art {{ width: 794px; height: 1123px; background: {VIOLET}; position: relative; color: #fff }}
    #art img {{ position: absolute; left: 76px; top: 66px; height: 60px }}
    #art b {{ position: absolute; left: 146px; top: 76px; font-size: 28px; font-weight: 600; line-height: 40px }}
    table {{ position: absolute; left: 83px; width: 628px; top: 590px; border-collapse: collapse; color: #fff }}
    td {{ border-top: 1px solid #8B74F2; padding: 8px 0 7px; line-height: 1.35; vertical-align: baseline }}
    .said {{ font-size: 21px; font-weight: 500 }} .who {{ font-size: 14px; color: #DAD3FF; width: 122px }} .done {{ font-size: 14px; font-weight: 600; width: 150px }}
    </style><div id=art><img src="data:image/svg+xml;base64,{logo}"><b>Orvia</b><table>{rows}</table></div>"""


def system() -> str:
    """Who talks to whom. One unit is one point on the page."""
    out = []

    def text(x, y, words, size=9, fill=GREY, weight=400, anchor="start"):
        out.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" font-weight="{weight}" text-anchor="{anchor}">{words}</text>')

    def box(x, y, w, h, title, *notes, strong=False):
        out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="5" fill="{VIOLET if strong else "#fff"}" stroke="{VIOLET if strong else LINE}"/>')
        top = y + h / 2 - len(notes) * 6 + 4
        text(x + w / 2, top, title, 11, "#fff" if strong else INK, 600, "middle")
        for i, note in enumerate(notes):
            text(x + w / 2, top + 13 + i * 12, note, 9, "#E6E1FF" if strong else GREY, 400, "middle")

    def arrow(*points):
        out.append(f'<polyline points="{" ".join(f"{x},{y}" for x, y in points)}" fill="none" stroke="{INK}" stroke-width="1" marker-end="url(#a)"/>')

    box(0, 84, 104, 40, "Phone call", "through Twilio")
    box(0, 132, 104, 40, "Browser call", "through Deepgram")
    box(0, 180, 104, 40, "Test caller", "the safety checks")
    box(158, 84, 134, 136, "Conversation engine", "keeps track of the call,", "picks the language,", "checks each sentence", "before it is spoken", strong=True)
    box(158, 0, 134, 40, "The AI", "Google Gemini")
    box(366, 84, 104, 58, "The gate", "seven questions,", "ordinary code", strong=True)
    box(366, 178, 104, 42, "Database", "has the last word")
    box(366, 0, 104, 40, "The owner’s pages", "results and calls")
    for y in (104, 152, 200):
        arrow((104, y), (156, y))
    arrow((210, 84), (210, 42)); text(203, 60, "the job, the facts", 9, anchor="end"); text(203, 71, "and the limits", 9, anchor="end")
    arrow((240, 40), (240, 82)); text(247, 66, "a suggestion")
    arrow((292, 100), (364, 100)); text(328, 94, "a request", anchor="middle")
    arrow((366, 126), (294, 126)); text(328, 139, "yes, or no", anchor="middle"); text(328, 150, "and why", anchor="middle")
    arrow((418, 142), (418, 176)); text(412, 163, "save", anchor="end")
    arrow((470, 199), (484, 199), (484, 20), (472, 20))
    return f"""<svg id=art width="488" height="222" viewBox="-1 -1 488 223"><defs><marker id="a" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0 L8 4 L0 8 z" fill="{INK}"/></marker></defs>{"".join(out)}</svg>"""


def draw(folder: Path) -> dict:
    """Saves each drawing as a PNG in the folder."""
    faces = "".join(f"@font-face{{font-family:Mukta;font-weight:{weight};src:url(data:font/ttf;base64,{base64.b64encode((ROOT / 'submission/fonts' / f'Mukta-{name}.ttf').read_bytes()).decode()})}}"
                    for name, weight in (("Regular", 400), ("Medium", 500), ("SemiBold", 600)))
    done = {}
    with sync_playwright() as play:
        browser = play.chromium.launch(channel="chrome")
        for name, html, scale in (("cover", cover(), 3), ("system", system(), 4)):
            page = browser.new_page(viewport={"width": 900, "height": 1200}, device_scale_factor=scale)
            page.set_content(f"<style>{faces} body{{margin:0;font-family:Mukta}} text{{font-family:Mukta}}</style>{html}")
            page.evaluate("document.fonts.ready")
            done[name] = folder / f"{name}.png"
            page.locator("#art").screenshot(path=done[name])
        browser.close()
    return done
