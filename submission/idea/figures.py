"""The logo and the drawing in the idea document. Chrome turns them into pictures for the Word file."""
import base64
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
INK, GREY, VIOLET, LINE = "#101426", "#555C78", "#5535E8", "#C9C6DC"


def logo() -> str:
    """The logo and the name, for the cover."""
    mark = base64.b64encode((ROOT / "brand/logo-main.svg").read_bytes()).decode()
    return f"""<div id=art style="display:inline-flex;align-items:center;gap:6px;color:{INK};font-size:34px;font-weight:600;line-height:56px;padding-right:4px">
    <img style="height:56px" src="data:image/svg+xml;base64,{mark}">Orvia</div>"""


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
        for name, html, scale in (("logo", logo(), 5), ("system", system(), 4)):
            page = browser.new_page(viewport={"width": 900, "height": 1200}, device_scale_factor=scale)
            page.set_content(f"<style>{faces} body{{margin:0;font-family:Mukta}} text{{font-family:Mukta}}</style>{html}")
            page.evaluate("document.fonts.ready")
            done[name] = folder / f"{name}.png"
            page.locator("#art").screenshot(path=done[name])
        browser.close()
    return done
