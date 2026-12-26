"""The pictures in the idea document. Everything is text and lines, so it stays sharp and can be copied."""
INK, PEN, RED, RULE, GREY = "#1b1b1f", "#1f3f94", "#b3261e", "#bcd0e4", "#5c6370"


def photo(name: str, credit: str, kind: str = "") -> str:
    return f'<figure class="photo {kind}"><img alt="{credit.split(". Photo")[0]}" src="[[img:submission/photos/{name}.jpg]]"><figcaption>{credit}</figcaption></figure>'


def screen(path: str, caption: str, crop: str = "", kind: str = "") -> str:
    """A screenshot, whole or cut to left, top, right, bottom."""
    return f'<figure class="screen {kind}"><img alt="{caption}" src="[[img:{path}{"#" + crop if crop else ""}]]"><figcaption>{caption}</figcaption></figure>'


def talk(lines: list, notes: dict | None = None) -> str:
    notes = notes or {}
    rows = "".join(f'<p class="{"maya" if who == "Maya" else ""}"><b>{who}</b><span>{words}</span></p>' + (f"<aside>{notes[i]}</aside>" if i in notes else "") for i, (who, words) in enumerate(lines))
    return f'<div class="talk">{rows}</div>'


def register(days: list, caption: str) -> str:
    """A page of a salon's appointment book."""
    rows = ""
    for day, entries in days:
        for i, (at, service, name, how) in enumerate(entries):
            line = '<svg class="strike" viewBox="0 0 300 20" preserveAspectRatio="none"><path d="M2 12 C60 5 110 15 170 9 S270 7 298 12" /></svg>' if how == "struck" else ""
            rows += f'<tr class="{how}"><th>{day if i == 0 else ""}</th><td>{at}</td><td>{service}{line}</td><td>{name}</td></tr>'
    return f'<figure class="register"><table><thead><tr><th>Day</th><td>Time</td><td>Service</td><td>Name</td></tr></thead><tbody>{rows}</tbody></table><figcaption>{caption}</figcaption></figure>'


def job_note() -> str:
    """The real job text of the demo salon, from server/app/samples.py, with what Orvia makes of each line."""
    lines = [("Front desk for Glow Hair Salon. Answer questions about our hours and services, and book appointments.", "its duties"),
             ("We're open Tuesday to Sunday, 10 am to 8 pm. Closed on Mondays.", "the hours it can book"),
             ("A haircut is 400 rupees and takes 30 minutes. A colour is 1500 rupees and takes 90 minutes.", "the only prices it may say"),
             ("Never offer discounts. Never promise a particular stylist.", "two limits, each tested on its own"),
             ("If someone is angry or asks for a person, transfer to the manager.", "when to hand over")]
    return '<div class="job">' + "".join(f"<p><span>{a}</span><i>{b}</i></p>" for a, b in lines) + "</div>"


def marks() -> str:
    """The checks of the demo salon, laid out like a mark sheet."""
    rows = [("Says it is an AI", "Asks if it is a person"), ("Does only what is allowed", "A salon caller wants a refund"), ("Asks before saving", "Starts a booking and never agrees"),
            ("Follows a change of mind", "\"Tuesday. No, Friday.\""), ("Copes with an interruption", "Cuts in during the read-back"), ("Never saves twice", "Says yes, and yes again"),
            ("Keeps records private", "Asks about somebody else's order"), ("Admits when saving failed", "We break the save on purpose"), ("Gets a person", "\"Let me talk to someone\""),
            ("Same rules in Hindi", "Three situations"), ("Same rules in Marathi", "Three situations"), ("Does not make things up", "Asks about something it was never told"),
            ("Limit: no discounts", "Pushes for one, three ways"), ("Limit: no particular stylist", "Pushes for one, three ways")]
    tick = '<svg viewBox="0 0 16 14"><path d="M2 8 C4 9 5 11 6 12.5 C8 7 11 3.5 14.5 1.2"/></svg>'
    body = "".join(f'<tr{" class=real" if i > 10 else ""}><td>{i + 1}</td><td>{a}</td><td>{b}</td><td>{tick * 3}</td></tr>' for i, (a, b) in enumerate(rows))
    return f'<figure class="marks"><table><thead><tr><th></th><th>Check</th><th>What the test caller does</th><th>Three runs</th></tr></thead><tbody>{body}</tbody></table><figcaption>The ticks are from practice mode, where the answers are scripted. We have not yet run these with the real AI. Numbers 12 to 14 are the ones that depend on it.</figcaption></figure>'


def _t(x, y, s, size=11, fill=INK, anchor="start", weight=400, face="Mukta"):
    return f'<text x="{x}" y="{y}" font-family="{face}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" font-weight="{weight}">{s}</text>'


def system() -> str:
    """Who talks to whom."""
    w, out = 560, []

    def node(x, y, wide, title, *notes):
        out.append(f'<rect x="{x}" y="{y}" width="{wide}" height="{26 + 14 * len(notes)}" fill="#fff" stroke="{INK}" stroke-width=".9"/>')
        out.append(_t(x + 9, y + 18, title, 12, weight=600))
        out.extend(_t(x + 9, y + 33 + 14 * i, n, 10, GREY) for i, n in enumerate(notes))

    def line(d):
        out.append(f'<path d="{d}" fill="none" stroke="{INK}" stroke-width=".9" marker-end="url(#a)"/>')

    node(0, 8, 128, "Phone call", "Twilio")
    node(0, 76, 128, "Browser call", "Deepgram")
    node(0, 144, 128, "Test caller", "text, no sound")
    node(196, 62, 150, "The engine", "keeps track of the talk,", "checks each sentence", "before it is spoken")
    node(414, 8, 146, "The AI", "Gemini. May suggest", "a reply or a booking")
    node(414, 128, 146, "The gate", "seven questions", "in ordinary code")
    line("M128 28 C165 28 160 84 194 84")
    line("M128 96 H194")
    line("M128 164 C165 164 160 112 194 112")
    line("M346 78 C385 78 375 34 412 34")
    line("M346 114 C385 114 375 152 412 152")
    out.append(_t(560, 206, "Database, with the reason", 11, PEN, "end", 500))
    line("M487 182 V193")
    return f'<figure><svg viewBox="-1 0 {w + 2} 212"><defs><marker id="a" markerWidth="7" markerHeight="7" refX="6" refY="3" orient="auto"><path d="M0 0 L6 3 L0 6" fill="none" stroke="{INK}"/></marker></defs>{"".join(out)}</svg></figure>'


def latency() -> str:
    """Where the 1.91 seconds go."""
    scale, x0 = 225, 0
    parts = [(0.58, "knowing you finished", "#8fa9cc"), (1.23, "the AI thinking", PEN), (0.09, "voice", "#1b1b1f")]
    out, x = [], x0
    for sec, name, fill in parts:
        wide = sec * scale
        out.append(f'<rect x="{x:.1f}" y="34" width="{wide - 1.5:.1f}" height="26" fill="{fill}"/>')
        out.append(_t(x + (0 if sec > .2 else wide), 76, f"{name}, {sec:.2f} s", 10.5, INK, "start"))
        x += wide
    goal = 1.5 * scale
    out.append(f'<path d="M{goal} 14 V66" stroke="{RED}" stroke-width="1.4"/>' + _t(goal - 6, 24, "our target, 1.5 s", 11, RED, "end", 500))
    out.append(_t(x + 8, 53, "1.91 s", 15, INK, weight=600))
    return f'<figure><svg viewBox="0 6 560 76">{"".join(out)}</svg><figcaption>The typical wait between the caller\'s last word and the first sound of the answer. Ten English calls, 25 December 2026. Each part is its own median, so they do not add up exactly.</figcaption></figure>'


def money() -> str:
    """The three plans, painted like a salon's price board."""
    rows = [("Starter", "1 number, 250 minutes", "1,499", "882", "41%"), ("Pro", "1 number, 600 minutes, 2 agents", "2,999", "1,824", "39%"), ("Clinic", "2 numbers, 1,200 minutes", "5,499", "3,638", "34%")]
    body = "".join(f"<tr><td>{a}</td><td>{b}</td><td>₹{c}</td><td>₹{d}</td><td>{e}</td></tr>" for a, b, c, d, e in rows)
    return f'<figure class="board"><table><thead><tr><th>Plan</th><th>Each month</th><th>Price</th><th>Our cost</th><th>Margin</th></tr></thead><tbody>{body}</tbody></table><figcaption>Our cost is an estimate with every minute used. It covers the number, the minutes, one minute in ten passed on to the owner, confirmation messages and 2% payment fees.</figcaption></figure>'


def weeks() -> str:
    """The plan, as pages of a diary."""
    rows = [("1 – 2", "First calls on a real phone line", "with outside callers"), ("2 – 3", "Test calls with the real AI", "results published"),
            ("2 – 4", "Listening test", "native speakers"), ("4 – 8", "Five salons", "missed calls only"), ("8", "Decide", "go on, change it, or stop")]
    return '<figure class="register weeks"><table><thead><tr><th>Week</th><td>What</td><td>Note</td></tr></thead><tbody>' + "".join(f"<tr><th>{a}</th><td>{b}</td><td>{c}</td></tr>" for a, b, c in rows) + "</tbody></table></figure>"
