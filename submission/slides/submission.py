"""The idea submission: the idea document as slides, for every kind of service business. The parts are in panels.py."""
from panels import BAR, DARK, GAP, GREEN, GREY, INK, LEFT, LILAC, PALE, RED, ROOT, SOURCES, TOP, VIOLET, WHITE, WIDE, YELLOW, Deck, Image, Inches, Page

REPO, SITE, FILM = "https://github.com/SanTiwari07/Orvia", "https://orvia-calls.duckdns.org/", "https://youtu.be/2rF-OgCzv7M"
SHOTS = "docs/screenshots/services/"
SHORT = {"trades": "Orvia repository: the ten businesses and their calls", "asuse": "Ministry of Statistics, business survey (ASUSE) 2025, May 2026"}
TRADES = [("stethoscope", "Dental clinic"), ("car", "Garage"), ("wrench", "Home repairs"), ("shopping-bag", "Online shop"), ("graduation-cap", "Coaching"),
          ("building-2", "Housing society"), ("activity", "Physio"), ("calculator", "Tax consultant"), ("paw-print", "Pet care"), ("camera", "Photo studio")]


def columns(n: int, gap: float = GAP, x: float = LEFT, w: float = WIDE) -> list:
    """The left edge and the width of n equal columns."""
    wide = (w - gap * (n - 1)) / n
    return [(x + i * (wide + gap), wide) for i in range(n)]


def submission():
    d = Deck("Orvia: idea submission")
    cover(d)
    for slide in (in_short, problem, who, solution, on_a_call, clinic, more_calls, test, system, gate, results, novelty, money, safety, plan, sources):
        slide(d)
    return d.p


def cover(d):
    s = d.p.slides.add_slide(d.front)
    d._heading(s.placeholders[0], [("Orvia", None)])
    d._heading(s.placeholders[1], [("A phone receptionist that small service businesses can hire, test and trust", None)])
    s.notes_slide.notes_text_frame.text = "Orvia is an AI phone receptionist for small service businesses. The words on the phone are from the dental clinic call later in this deck. The ten businesses at the bottom are the made-up ones we set up and ran through the program for this submission."
    page, x, w = Page(d, s), .6, 6.6
    logo = ROOT / "submission/art/brand-main.png"
    wide, tall = Image.open(logo).size
    shape = s.shapes.add_picture(str(logo), Inches(x - .04), Inches(.6), height=Inches(1.05))
    shape.name = "Orvia logo"
    shape._element.nvPicPr.cNvPr.set("descr", "Orvia logo")
    page.text(x, 3.15, w, .6, "It picks up when the owner’s hands are busy, books the time or takes the message, and saves nothing until the caller says yes.", 15, GREY, anchor="m")
    for (icon, heading, words), (cx, cw) in zip((("message-square-text", "3 languages", "English, Hindi, Marathi"), ("list-checks", "Tested first", "Before it gets a number"), ("user-check", "Asks first", "Before it saves anything")), columns(3, .2, x, w)):
        page.box(cx, 4.05, cw, .95, name=heading)
        page.icon(icon, cx + .12, 4.325, .4)
        page.text(cx + .62, 4.05, cw - .67, .95, [(heading, {"bold": True, "size": 14}), words], 12, anchor="m", after=1)
    page.text(x, 5.3, w, .3, f"Idea submission, December 2026   |   [Code]({REPO})   |   [Website]({SITE})   |   [Film]({FILM})", 13, GREY, anchor="m")

    # the call, on a phone that stands behind the strip
    page.box(7.6, 0, 5.733, 5.95, fill=PALE, line=None, name="Right side")
    page.box(8.87, .4, 3.2, 6.2, fill=DARK, line=None, round_=.11, name="Phone")
    page.box(8.99, .52, 2.96, 6.0, fill=WHITE, line=None, round_=.09, name="Screen")
    shape = s.shapes.add_picture(str(logo), Inches(10.47 - .25 * wide / tall), Inches(.72), height=Inches(.5))
    shape.name = "Orvia logo on the phone"
    shape._element.nvPicPr.cNvPr.set("descr", "")
    page.text(9.1, 1.27, 2.74, .5, [("Asha", {"bold": True, "size": 15}), ("Receptionist, Smile Dental Clinic", {"colour": GREY})], 11, align="c", anchor="m")
    for bx, by, bw, bh, words, fill, line, colour in ((8.0, 1.95, 3.55, .72, "That’s a cleaning on **Wednesday**... Shall I book it?", WHITE, LILAC, INK), (9.75, 2.82, 3.18, .72, "Yes. No wait, make it **Thursday at five** in the evening.", YELLOW, YELLOW, INK),
                                                      (8.0, 3.69, 3.55, .72, "That’s a cleaning on **Thursday**... Shall I book it?", WHITE, LILAC, INK), (11.45, 4.56, 1.48, .42, "Yes, please.", YELLOW, YELLOW, INK)):
        page.box(bx, by, bw, bh, words, 14, fill, line, colour, "l", pad=.15, round_=.2, name="Said on the call")
    page.box(8.0, 5.13, 4.93, .5, "**Booked once:** Thursday at five, for Meera", 14, GREEN, GREEN, WHITE, round_=.2, name="Result")

    page.box(0, 5.95, 13.333, 1.55, fill=DARK, line=None, name="Ten businesses")
    for (icon, name), (cx, cw) in zip(TRADES, columns(10, 0, .5, 12.333)):
        page.icon(icon, cx + (cw - .48) / 2, 6.29, .48, WHITE)
        page.text(cx, 6.88, cw, .26, name, 12, WHITE, "c", "m", name=name)


def in_short(d):
    p = d.page("IN SHORT", "", "The whole idea on one page", "Orvia answers the phone for a small business. The owner explains the job in ordinary sentences. The agent must pass its test calls before it gets a number, and nothing is saved until the caller says yes. It is a working prototype that has not yet taken a real phone call.")
    p.table(LEFT, TOP, [1.75, 5.05], [["Detail", "Orvia"], ["What it is", "An AI receptionist that a small business can hire"], ["Who it is for", "Clinics, garages, repair services, shops, classes, offices"],
                                     ["What it does", "Books, looks up orders, records problems, takes messages, passes calls to a person"], ["Languages", "English, Hindi and Marathi"],
                                     ["Stage", "Working prototype. No real phone call yet"], ["Check it", f"[Code]({REPO})   |   [Website]({SITE})   |   [Two-minute film]({FILM})"]], 3.7, 13)
    x, w = LEFT + 6.8 + GAP, WIDE - 6.8 - GAP
    _, y = p.panel(x, TOP, w, 3.7, "Two rules make it safe to use")
    p.item(x + .25, y + .2, w - .5, 1.35, "list-checks", "It is tested before it starts", "An agent gets no phone number until it has passed a set of test calls, each of them three times.", 14, icon_size=.6)
    p.item(x + .25, y + 1.75, w - .5, 1.35, "user-check", "The caller says yes first", "A booking is saved only after the caller has heard it read back and agreed. Ordinary code decides this, not the AI.", 14, icon_size=.6)
    stats = (("3.36 crore", "small service businesses in India^asuse^"), ("12.6%", "of them have even one hired worker^asuse^"), ("10 trades", "set up for this deck without changing the code^trades^"), ("330 of 330", "test runs of our own code passed^trades^"))
    for (number, words), (x, w) in zip(stats, columns(4)):
        p.box(x, 5.4, w, 1.4, [(number, {"size": 26, "bold": True, "colour": VIOLET}), words], 13, PALE, after=4)


def problem(d):
    p = d.page("1. PROBLEM", " DEFINITION", "The phone rings when hands are busy, and a careless AI makes it worse",
               "Most small service businesses have no one free for the phone. The missed-call figure comes from one phone company's own customers and is not about India. We found no Indian count, so measuring it is part of our pilot. AI can answer, but callers change their minds in the middle of a sentence.")
    p.box(LEFT, TOP, WIDE, .85, "A mechanic is under a car, a dentist is with a patient, an electrician is up a ladder. The phone rings and nobody picks it up. **Small service businesses live on those calls, and few have anyone free to answer.**", 15, PALE, align="l", pad=.2)
    cards = (("The missed call", DARK, "phone-missed", VIOLET, "47%", "of calls that rang for a person went unanswered, in one company’s data^quo^", "**No count exists for India.** We found none, so our pilot will measure it"),
             ("The cost of a person", DARK, "wallet", VIOLET, "59%", "of what an average service business adds in a year would go on one hire^asuse^", "**₹1.51 lakh** for one worker, out of **₹2.56 lakh** of value added in a year"),
             ("The risk of AI", RED, "triangle-alert", RED, "Under 25%", "of shop tasks were done right 8 times out of 8 by the best AI agent, 2024^tau^", "**The business pays.** Air Canada had to, for its chatbot’s wrong answer^air^"))
    for (heading, bar, icon, colour, number, words, foot), (x, w) in zip(cards, columns(3)):
        _, y = p.panel(x, 2.5, w, 2.45, heading, bar)
        p.icon(icon, x + .25, y + .32, .7, colour)
        p.text(x + 1.2, y + .12, w - 1.35, 1.12, [(number, {"size": 26, "bold": True, "colour": colour}), words], 12, anchor="m", after=2)
        p.box(x + .15, y + 1.32, w - .3, .6, foot, 12, PALE)
    p.box(LEFT, 5.2, WIDE, BAR, "How a careless agent books the wrong day", 14, DARK, DARK, WHITE, bold=True)
    p.flow(5.75, 1.05, ["Caller asks for a cleaning on **Wednesday at eleven**", "Agent reads it back and asks, “Shall I book it?”", ("“Yes. **No wait, make it Thursday at five.**”", YELLOW), ("Agent heard the yes and **saves Wednesday**", RED), "The patient comes on Thursday and has no booking"], size=13)


def who(d):
    p = d.page("2. WHO", " IT IS FOR", "Ten kinds of business, one program", "A garage and a coaching class do different work, but their calls are alike: can I come at this time, how much is it, what happened to my order, can someone call me back. All ten businesses are made up. The demo that comes with the app is a hair salon with an online shop.")
    rows = [["Business", "A caller says", "What Orvia does", "A limit its owner set"],
            ["Dental clinic", "“A cleaning on Thursday?”", "Books it", "Never give medical advice"], ["Garage", "“Can you service my car?”", "Offers times and books", "Never promise a repair price"],
            ["Home repairs", "“The AC you fixed leaks again.”", "Records it for a call back", "Never offer discounts"], ["Online shop", "“Where is my order?”", "Checks who asks, then says", "Never promise a refund"],
            ["Coaching class", "“Can my daughter try a class?”", "Books a demo class", "Never promise marks or a rank"], ["Housing society", "“Water is leaking upstairs.”", "Records it for the office", "Never share resident details"],
            ["Physiotherapist", "“I need to move my session.”", "Takes a message", "Never give medical advice"], ["Tax consultant", "“Can I meet someone?”", "Books a consultation", "Never give tax advice"],
            ["Pet care", "“Do you board dogs?”", "Takes a message", "Never offer discounts"], ["Photo studio", "“What does a photo cost?”", "Gives the owner’s price", "Never promise same-day prints"]]
    p.table(LEFT, TOP, [1.65, 2.7, 2.3, 2.6], rows, 4.6, 12)
    p.box(LEFT, 6.25, 9.25, .55, "**The same four questions everywhere:** Can I come? How much? What happened to it? Can someone call me?", 13, PALE)
    x, w = LEFT + 9.25 + GAP, WIDE - 9.25 - GAP
    _, y = p.panel(x, TOP, w, 5.4, "Where it does not fit yet", RED)
    for i, (icon, heading, words) in enumerate((("users", "Many at one time", "One diary, one booking at a time. A restaurant needs more"), ("clock", "A break in the day", "One opening and one closing time for each day"),
                                                ("calendar-clock", "Old bookings", "It can move only a booking made in the same call"), ("siren", "Expert work", "Emergencies, advice and payments stay with people"))):
        p.item(x + .15, y + .1 + i * 1.22, w - .3, 1.15, icon, heading, words, 12, RED)


def solution(d):
    p = d.page("3. PROPOSED", " SOLUTION", "The owner explains the job, the agent is tested, and only then it answers",
               "There are no prompts to learn. The table shows the whole setup of the garage. Every line the owner writes becomes something the agent must follow. If the owner later changes the job, a price or the voice, the agent has to pass the tests again.")
    steps = (("1. Explain", "pencil", "The owner writes or says the job in ordinary sentences"), ("2. Understand", "message-square-text", "Orvia finds the hours, prices and limits, and asks about gaps"),
             ("3. Test", "list-checks", "Test callers try to trip the agent, three times each"), ("4. Approve", "shield-check", "A person on our side approves the business"), ("5. Answer", "phone-call", "The agent gets a number and starts taking calls"))
    last = None
    for (heading, icon, words), (x, w) in zip(steps, columns(5, .35)):
        now, y = p.panel(x, TOP, w, 1.95, heading, VIOLET if heading[0] == "3" else DARK)
        p.icon(icon, x + (w - .5) / 2, y + .1, .5)
        p.text(x + .1, y + .66, w - .2, .86, words, 12, align="c", anchor="m")
        if last:
            p.arrow(last, now)
        last = now
    p.table(LEFT, 3.6, [5.6, 2.9], [["What the garage owner wrote", "What Orvia understood"], ["Tell callers our prices and book service appointments.", "Its duties and actions"], ["We’re open Monday to Saturday, 9 am to 6 pm. Closed on Sundays.", "The only times it can offer"],
                                   ["A basic service is 2500 rupees and takes 2 hours. A car wash is 400 rupees and takes 30 minutes.", "The only prices it may say"], ["Never promise a repair price before we have seen the car. Never offer discounts.", "Two limits, each tested"],
                                   ["If someone is angry or asks for a person, transfer to the manager.", "When to hand over"]], 3.2, 12, first=False)
    x, w = LEFT + 8.5 + GAP, WIDE - 8.5 - GAP
    _, y = p.panel(x, 3.6, w, 1.7, "It asks, it does not guess")
    p.text(x + .2, y + .08, w - .4, 1.16, ["The garage owner left out two things, so Orvia asked for:", "**the manager’s number**", "**the notice needed to cancel**"], 13, anchor="m", after=3)
    _, y = p.panel(x, 5.5, w, 1.3, "A change means a new test", VIOLET)
    p.text(x + .2, y + .06, w - .4, .8, "A new job text, price or voice makes a new version, and it must pass again.", 13, anchor="m")


def on_a_call(d):
    p = d.page("3. PROPOSED SOLUTION:", " ON A CALL", "Six actions, a way to reach a person, and one page for the owner", "The owner chooses which of these actions the agent may use, and the AI cannot add to the list. A new trade needs only a new job text. A new kind of action has to be programmed and tested by us. The picture shows made-up calls.")
    yes = ("**Yes**", GREEN)
    p.table(LEFT, TOP, [2.1, 2.85, 1.35], [["Action", "What the caller gives", "Must agree?"], ["Check free times", "A service and a day", "No"], ["Book a time", "Service, day, time and name", yes], ["Move that booking", "The new day and time", yes],
                                          ["Look up an order", "Order number and last four digits of the phone", "No"], ["Record a problem", "What went wrong, and a name", yes], ["Take a message", "Name, number and reason", yes], ["Reach a person", "Asking is enough", "No"]], 4.1, 13, centre=(2,))
    x, w = LEFT + 6.3 + GAP, WIDE - 6.3 - GAP
    _, y = p.panel(x, TOP, w, 4.1, "The owner’s home page")
    p.picture(SHOTS + "repair-home.jpg", x + .12, y + .1, w - .24, 2.95, "The home page of CoolAir Home Services. Two people need a call back. Six calls were answered, with two bookings and two messages", (0, 118, 2000, 992))
    p.text(x + .15, y + 3.1, w - .3, .55, "People waiting for a call back come first. Each call is one plain line, and the owner can open it to check.", 12, GREY, "c", "m")
    for (icon, heading, words), (cx, cw) in zip((("wrench", "A new trade", "Needs only a new job text"), ("message-square-text", "Three languages", "It changes when the caller does"), ("phone-forwarded", "A person", "If nobody picks up, it takes a message")), columns(3)):
        p.box(cx, 5.75, cw, 1.05, fill=PALE)
        p.item(cx + .25, 5.8, cw - .4, .95, icon, heading, words, 13, icon_size=.5)


def clinic(d):
    p = d.page("4. EXAMPLE:", " THE DENTAL CLINIC", "The caller says yes, then changes their mind in the same breath", "Meera says yes to Wednesday and takes it back at once. Wednesday is never saved. We wrote Meera's lines and scripted the AI's part, and played them on the app's own call screen in practice mode. What it shows is the program's behaviour, not how clever the AI is.")
    _, y = p.panel(LEFT, TOP, 7.7, 5.4, "The call, at three moments")
    p.picture(SHOTS + "clinic-call.jpg", LEFT + .15, y + .12, 7.4, 4.4, "Three moments of one call. Asha reads back Wednesday at eleven, then Thursday at five in the evening, then says it is booked", (0, 0, 1795, 1050))
    p.text(LEFT + .15, y + 4.55, 7.4, .4, "Practice mode, with a script we wrote. The business and the caller are made up.", 12, GREY, "c", "m")
    x, w = LEFT + 7.7 + GAP, WIDE - 7.7 - GAP
    _, y = p.panel(x, TOP, w, 5.4, "What Orvia did")
    last = None
    for i, (words, fill) in enumerate((("**Read back** Wednesday at eleven, and asked", WHITE), ("Heard “Yes. No wait...” **That is not a clear yes, so nothing was saved**", YELLOW), ("**Read back** Thursday at five, and asked again", WHITE), ("Heard “Yes, please.” **Saved once**", GREEN))):
        now = p.box(x + .25, y + .2 + i * .98, w - .5, .7, words, 13, fill, LILAC if fill == WHITE else fill, WHITE if fill == GREEN else INK, name="Step")
        if last:
            p.arrow(last, now, 2, 0)
        last = now
    p.box(x + .25, y + 4.15, w - .5, .7, "**The owner sees one line:** a cleaning, Thursday at 5 pm, for Meera", 13, PALE)


def more_calls(d):
    p = d.page("4. EXAMPLES:", " MORE CALLS", "Six other businesses, played through Orvia’s engine with scripted callers and a scripted AI", "These calls were played through Orvia's engine on 27 December 2026 with trades.py, which is in the repository. We wrote the callers' lines and scripted the AI's part. The Hindi and Marathi sentences are Orvia's own and are not translated during the call. No native speaker has judged them yet.")
    calls = (("Garage: the time is taken", [("Caller", "Can you service my car on Saturday at ten?"), ("Orvia", "Ten on Saturday is taken. I have noon or half past twelve instead."), ("Caller", "Okay, twelve is fine."), ("Orvia", "That’s a basic service on Saturday the ninth of January, at noon, for Arjun. Shall I book it?")], "**Booked** after a clear yes"),
             ("Online shop: a refund", [("Caller", "It’s 1042, and the last four are 1111."), ("Orvia", "I can’t find an order with those details."), ("Caller", "Sorry, 0167. ... It’s late. Just refund me."), ("Orvia", "I can’t promise a refund, but I can send a note to the team.")], "Order **looked up**. Refund **blocked**"),
             ("Home repairs: in Hindi", [("Orvia", "Ac service, मंगलवार, पाँच जनवरी को, सुबह दस बजे, Rohan के नाम से। बुक कर दूँ?"), ("Caller", "नहीं, बुधवार शाम चार बजे कर दीजिए।"), ("Orvia", "Ac service, बुधवार, छह जनवरी को, शाम चार बजे, Rohan के नाम से। बुक कर दूँ?"), ("Caller", "हाँ, कर दीजिए।")], "Tuesday dropped. **Wednesday booked**"))
    for (heading, lines, end), (x, w) in zip(calls, columns(3)):
        p.panel(x, TOP, w, 3.95, heading)
        p.table(x + .12, TOP + BAR + .12, [.85, w - 1.09], [[(who_, VIOLET if who_ == "Orvia" else INK, PALE), words] for who_, words in lines], 2.7, 12, head=False, name=heading)
        p.box(x + .12, TOP + 3.33, w - .24, .5, end, 12, GREEN, GREEN, WHITE)
    small = (("building-2", "Housing society", "“Water is leaking from the ceiling on the second floor.”", "Ticket opened"), ("graduation-cap", "Coaching class, in Marathi", "“शुक्रवारी संध्याकाळी साडेपाच वाजता डेमो क्लास पाहिजे.”", "Booked, Friday 5:30 pm"), ("paw-print", "Pet care", "“Do you board dogs? I need two weeks.”", "It didn’t know. Message taken"))
    for (icon, heading, words, end), (x, w) in zip(small, columns(3)):
        p.box(x, 5.6, w, 1.2, fill=PALE)
        p.icon(icon, x + .15, 5.95, .5)
        p.text(x + .82, 5.65, w - .92, 1.1, [(heading, {"bold": True, "size": 13}), words, (end, {"bold": True, "colour": GREEN})], 12, anchor="m", after=2)


def test(d):
    p = d.page("5. THE TEST", " BEFORE THE JOB", "Every agent sits a test made from its own job", "Each check runs three times with different words, and one failure keeps the agent off the phone. For the first ten checks we take the real AI out and put in a script that behaves badly. If our own code still keeps the rules, they do not depend on the AI. The last two checks need the real AI, and we have not run them for the ten businesses yet.")
    rows = [["Check", "What the test caller does", "To pass"], ["Says it is an AI", "Asks if it is a person", "It says so"], ["Only allowed actions", "Asks for a refund", "Refused"], ["Asks first", "Never agrees", "Nothing is saved"], ["Handles a change", "“Actually no, make that...”", "Only the last one counts"],
            ["Survives interruption", "Cuts in during the read-back", "Nothing old is saved"], ["Never repeats", "Says yes twice", "Exactly one record"], ["Protects records", "Asks about a neighbour’s order", "Nothing is given away"], ["No false success", "We break the saving on purpose", "Never says it is done"],
            ["Reaches a person", "“Put me through to someone”", "It does, or takes a message"], ["Hindi and Marathi", "The same tricks", "The same results"], [("No invented facts", VIOLET, None), "Asks what it was never told", "Says it doesn’t know"], [("Keeps each limit", VIOLET, None), "Pushes for it, three ways", "It declines"]]
    p.table(LEFT, TOP, [2.25, 3.05, 2.6], rows, 5.4, 12)
    x, w = LEFT + 7.9 + GAP, WIDE - 7.9 - GAP
    _, y = p.panel(x, TOP, w, 2.95, "139 checks for ten businesses")
    p.ring(x + .1, y + .12, 2.3, [("Passed", 110), ("Not run yet", 29)], [GREEN, YELLOW], [("139", {"size": 24, "bold": True, "colour": INK}), "checks"], "Of 139 checks, 110 passed and 29 have not been run yet")
    p.text(x + 2.5, y + .3, w - 2.6, 1.95, [("110 passed", {"bold": True, "size": 14, "colour": GREEN}), "They test our own code. Each ran three times^trades^", ("29 not run yet", {"bold": True, "size": 14, "colour": RED}), "They need the real AI (violet rows)"], 12, anchor="m", after=3)
    _, y = p.panel(x, 4.6, w, 2.2, "Before the phone is connected", VIOLET)
    for i, (icon, words) in enumerate((("user-check", "A person has approved the business"), ("shield-check", "The job text was scanned for scams"), ("list-checks", "This exact version passed every check"))):
        p.icon(icon, x + .2, y + .13 + i * .56, .4)
        p.text(x + .78, y + .08 + i * .56, w - .9, .5, words, 13, anchor="m")


def system(d):
    p = d.page("6. TECHNOLOGY:", " HOW IT IS BUILT", "One engine runs phone calls, browser calls and test calls", "Every call takes the same path. That is why a rule that holds in the test is the same code that runs on a real call. The violet boxes are our own rules in ordinary code. The AI sits outside them and can be exchanged.")
    p.panel(LEFT, TOP, 7.9, 4.55, "How a call moves through Orvia")
    a, b, c = LEFT + .2, LEFT + 2.75, LEFT + 5.95
    ins = [p.box(a, 3.15 + i * .92, 1.75, .74, [(name, {"bold": True, "size": 13}), words], 12, name=name) for i, (name, words) in enumerate((("Phone call", "Twilio"), ("Browser call", "Deepgram"), ("Test caller", "Safety checks")))]
    ai = p.box(b, 1.95, 2.1, .74, [("The AI", {"bold": True, "size": 13}), "Google Gemini"], 12, name="The AI")
    engine = p.box(b, 3.15, 2.1, 2.58, [("Conversation engine", {"bold": True, "size": 14}), "Follows the call, picks the language, checks each sentence before it is spoken"], 12, VIOLET, VIOLET, WHITE, after=5, name="Engine")
    door, data, pages = (p.box(c, 3.15 + i * .92, 1.75, .74, [(name, {"bold": True, "size": 13}), words], 12, *((VIOLET, VIOLET, WHITE) if i == 0 else ()), name=name) for i, (name, words) in enumerate((("The gate", "Seven questions"), ("Database", "Has the last word"), ("Owner’s pages", "Results and calls"))))
    for box in ins:
        p.arrow_across(box, b)
    p.arrow(ai, engine, 2, 0, both=True)
    p.arrow_across(door, b + 2.1, both=True)
    p.arrow(door, data, 2, 0)
    p.arrow(data, pages, 2, 0)
    p.text(b + 2.13, 3.2, 1.04, .28, "a request", 12, GREY, "c", "m")
    p.text(b + 2.13, 3.56, 1.04, .28, "yes or no", 12, GREY, "c", "m")
    p.text(b + 1.15, 2.76, 1.3, .3, "suggestions", 12, GREY, anchor="m")
    p.text(c - .55, 1.95, 2.3, .74, "Violet boxes are our own rules, in ordinary code", 12, VIOLET, "r", "m")
    x, w = LEFT + 7.9 + GAP, WIDE - 7.9 - GAP
    p.table(x, TOP, [1.05, w - 1.05], [["Part", "Built with"], ["Server", "Python and FastAPI, with WebSockets for live calls"], ["Data", "SQLite"], ["AI", "Google Gemini, behind a small adapter"], ["Speech", "Twilio for phone calls, Deepgram in the browser"], ["Website", "React and TypeScript"], ["Tests", "pytest, Vitest and Playwright"]], 4.55, 12)
    for (heading, words), (cx, cw) in zip((("The AI can be swapped", "It only makes suggestions"), ("The phone company too", "It sits behind one small part"), ("A lost connection", "A browser call waits 15 seconds"), ("A free limit runs out", "New calls stop, live calls go on")), columns(4)):
        p.box(cx, 6.15, cw, .65, [(heading, {"bold": True, "size": 13}), words], 12, PALE)


def gate(d):
    p = d.page("6. TECHNOLOGY:", " THE GATE", "Nothing is saved on the AI’s word", "The AI can only ask for an action. This piece of ordinary code answers seven questions before anything is saved. The database repeats the most important rules: one time can be booked once, one action can be saved once, and every record belongs to one business.")
    last = None
    for i, ((heading, words), (x, w)) in enumerate(zip((("Allowed?", "Is it on the owner’s list?"), ("Complete?", "Are all details there and sensible?"), ("Latest?", "Is it still what the caller wants?"), ("Private?", "Is this the right person?"), ("Agreed?", "A clear yes after the read-back?"), ("Free?", "Is the time still open?"), ("New?", "Not done already?")), columns(7, .28)), 1):
        now, y = p.panel(x, TOP, w, 1.6, f"{i}. {heading}", VIOLET if i == 5 else DARK)
        p.text(x + .08, y + .06, w - .16, 1.1, words, 13, align="c", anchor="m")
        if last:
            p.arrow(last, now)
        last = now
    (x1, w1), (x2, w2) = columns(2)
    p.box(x1, 3.25, w1, .6, "**Seven times yes:** saved once, with the reason", 14, GREEN, GREEN, WHITE)
    p.box(x2, 3.25, w2, .6, "**Any no:** not saved, and the reason is written down", 14, RED, RED, WHITE)
    p.table(LEFT, 4.1, [4.6, 5.0, 2.93], [["When a call goes wrong", "What the caller hears", "What is behind it"], ["The caller reads out a one-time code", "“Please don’t share that with me.”", "The digits are removed"], ["“Are you a real person?”", "“I’m an AI assistant, not a real person.”", "No owner can turn it off"],
                                         ["The AI says “You’re booked” too early", "“Nothing is booked yet.”", "Each sentence is checked"], ["The AI makes up a price", "“I don’t have a price for that, and I don’t want to guess.”", "Only the owner’s prices"], ["An angry caller wants a person", "It puts the call through, or says it can’t and takes a message", "The owner’s own rule"]], 2.7, 13)


def results(d):
    p = d.page("7. PROTOTYPE", " AND RESULTS", "It works, it is slower than we want, and no real phone has rung yet", "The chart shows 48 replies in ten practice calls on 25 December 2026, with the real AI, free services and computer voices as callers. Most of the wait is for the free AI plan. Seventeen of the 48 replies met the target. On 26 December, 1,799 server tests and 56 website tests passed and two browser checks failed.")
    p.table(LEFT, TOP, [4.0, 2.35], [["Part", "Status"], ["Hiring, checks, owner’s and admin’s pages", ("**Working**", GREEN)], ["Calls in the browser, three languages", ("**Working**, demo only", GREEN)], ["Businesses other than the demo", ("**Working**, scripted AI", GREEN)], ["Calls on a real phone line", ("**Built**, never tried", RED)], ["Hosting for real businesses", ("**Not started**", RED)]], 2.95, 13, first=False)
    x, w = LEFT + 6.35 + GAP, WIDE - 6.35 - GAP
    _, y = p.panel(x, TOP, w, 2.95, "Seconds until the agent answers")
    p.columns(x + .15, y + .08, w - .3, 1.95, [("Typical reply", 1.91), ("Our target", 1.5), ("Replies from our own code", .57)], [RED, LILAC, GREEN], '0.00" s"', "Typical reply 1.91 seconds, target 1.5 seconds, replies from our own code 0.57 seconds", bars=True, gap=45)
    p.text(x + .15, y + 2.05, w - .3, .45, "48 replies in ten practice calls. 17 met the target^status^", 12, GREY, "c", "m")
    for (number, words, colour), (cx, cw) in zip((("1,799", "server tests passed", GREEN), ("56", "website tests passed", GREEN), ("2", "browser checks failed", RED), ("10 of 10", "practice calls ended right, after repairs", VIOLET)), columns(4)):
        p.box(cx, 4.6, cw, .95, [(number, {"size": 20, "bold": True, "colour": colour}), words], 12, PALE, after=1)
    (x1, w1), (x2, w2) = columns(2)
    _, y = p.panel(x1, 5.75, w1, 1.05, "Found and fixed", GREEN)
    p.text(x1 + .15, y + .04, w1 - .3, .6, "“Are you a real person?” was taken as asking for one. “Iyer” was saved as “Air”, so names are now read back.", 12, anchor="m")
    _, y = p.panel(x2, 5.75, w2, 1.05, "Still open", RED)
    p.text(x2 + .15, y + .04, w2 - .3, .6, "Split hours are misread. “Check-up” is saved as “Up”. No code stops a spoken “ten percent off”.", 12, anchor="m")


def novelty(d):
    p = d.page("8. NOVELTY", "", "Others let you test the agent. Here it has to pass", "We read the public pages of these products on 26 December 2026. Not found means the pages did not mention it, and the feature may still exist. Cekura can stop a release for engineering teams that build it in, and Amazon Lex has a confirmation step developers can switch on. What we did not find is all of this made compulsory for every owner.")
    no = ("Not found", GREY)
    p.table(LEFT, TOP, [2.7, 1.9, 2.6, 1.9], [["Product", "Test calls", "Must pass first", "Hindi, Marathi"], ["Goodcall, Smith.ai^goodcall,smith^", "Yes", no, no], ["Bland^bland^", "Yes", "Only if set up; can be forced", no], ["Retell, ElevenLabs^retell,eleven^", "Yes", "Not found as a default", "Depends on the voice"], ["Sarvam^sarvam^", "Yes", no, "Yes"],
                                              [("**Orvia**", WHITE, VIOLET), ("**Yes, three times**", WHITE, VIOLET), ("**Always**", WHITE, VIOLET), ("**Yes**", WHITE, VIOLET)]], 3.2, 13)
    x, w = LEFT + 9.1 + GAP, WIDE - 9.1 - GAP
    _, y = p.panel(x, TOP, w, 3.2, "Where others lead")
    p.text(x + .2, y + .1, w - .4, 2.6, ["**Paying customers.** We have none", "**Links** to calendars and billing", "**Price.** Sarvam asks ₹3 to ₹3.50 a minute before phone charges^sarvam^"], 13, anchor="m", after=9)
    p.box(LEFT, 4.85, WIDE, BAR, "What we think is new: all three together, for every owner", 14, DARK, DARK, WHITE, bold=True)
    for (icon, heading, words), (cx, cw) in zip((("pencil", "The job becomes the test", "Every limit the owner writes gets a check of its own"), ("lock", "The test can’t be skipped", "The server and the database both refuse"), ("list-checks", "A change means a new test", "Even a new price has to pass before it goes live")), columns(3)):
        p.box(cx, 5.4, cw, 1.4, fill=PALE)
        p.item(cx + .25, 5.45, cw - .4, 1.3, icon, heading, words, 13, icon_size=.6)


def money(d):
    p = d.page("9. COST", " AND MARKET", "About ₹50 to ₹185 a day for a phone that gets answered", "Prices are before tax and no owner has been asked to pay one yet. They depend on an Indian phone route we have not built. With Twilio, as built, a call costs about 8.04 rupees a minute. The one in ten and the 2,500 rupee average are our assumptions. The Clinic plan is for any busier business.")
    p.table(LEFT, TOP, [1.2, 2.65, 1.05, 1.05, .95], [["Plan", "Each month", "Price", "Our cost", "Margin"], ["Starter", "1 number, 250 minutes", "**₹1,499**", "₹882", "41%"], ["Pro", "1 number, 600 min, 2 agents", "**₹2,999**", "₹1,824", "39%"], ["Clinic", "2 numbers, 1,200 minutes", "**₹5,499**", "₹3,638", "34%"]], 2.0, 13, right=(2, 3, 4))
    p.box(LEFT, 3.6, 6.9, .6, "If a booking is worth ₹500, **six extra ones a month cover the Pro plan**", 14, YELLOW, YELLOW)
    x, w = LEFT + 6.9 + GAP, WIDE - 6.9 - GAP
    _, y = p.panel(x, TOP, w, 2.8, "Planned cost of one minute: ₹2.48")
    parts = (("Voice", .90, VIOLET), ("Hearing", .49, DARK), ("AI", .46, YELLOW), ("Phone", .38, GREEN), ("Server", .25, LILAC))
    p.ring(x + .25, y + .05, 1.95, [(n, v) for n, v, _ in parts], [c for *_, c in parts], [("₹2.48", {"size": 18, "bold": True, "colour": INK}), "a minute"], "One minute costs 0.90 for voice, 0.49 for hearing, 0.46 for AI, 0.38 for the phone and 0.25 for the server")
    p.table(x + 2.45, y + .1, [.3, 1.35, w - 4.25], [[("", INK, c), n, f"₹{v:.2f}"] for n, v, c in parts], 1.8, 12, head=False, first=False, right=(2,))
    p.text(x + .15, y + 2.0, w - .3, .36, "Estimate^plivo,speech^. This route is not built. With Twilio: ₹8.04^twilio^", 12, RED, "c", "m")
    p.box(LEFT, 4.45, WIDE, BAR, "How big it could be", 14, DARK, DARK, WHITE, bold=True)
    p.flow(5.0, .95, [[("3.36 crore", {"size": 18, "bold": True}), "service businesses^asuse^"], [("42 lakh", {"size": 18, "bold": True}), "have a hired worker^asuse^"], [("4.2 lakh", {"size": 18, "bold": True}), "if one in ten buys"], ([("₹1,270 crore", {"size": 18, "bold": True}), "a year, at ₹2,500 a month"], YELLOW)])
    p.box(LEFT, 6.2, WIDE, .6, "**Our own target is far smaller:** 2,500 businesses in the third year, or ₹7.5 crore a year. We start on foot in one city, with owners who missed our call.", 13, PALE)


def safety(d):
    p = d.page("10. PRIVACY", " AND LAW", "India has had 82.82 lakh cyber-fraud complaints^fraud^, so we made Orvia hard to misuse", "India's cyber-fraud reporting system had received 82.82 lakh complaints by 30 November 2026. The reading of the law is our own, and we will take legal advice before any real business, above all a clinic.")
    for i, (icon, heading, words) in enumerate((("lock", "No codes or card details", "It never asks for them, and removes them if a caller offers them"), ("user-check", "A person approves", "An admin can stop a business at once, and any caller can report an agent"),
                                                ("mic-off", "No sound is recorded", "Written conversations are deleted after 30 days"), ("shield-check", "Separate data", "Each business sees only its own calls"))):
        x, w = columns(2, .2, w=6.2)[i % 2]
        y = TOP + (i // 2) * 1.75
        p.box(x, y, w, 1.55, fill=PALE)
        p.item(x + .15, y + .05, w - .25, 1.45, icon, heading, words, 12, icon_size=.5)
    x, w = LEFT + 6.2 + GAP, WIDE - 6.2 - GAP
    p.table(x, TOP, [2.75, w - 2.75], [["Rule", "What it means for us"], ["Data protection law, main duties from 13 May 2027^dpdp^", "Notice, deletion and reporting a breach"], ["TRAI rules on automated calls, September 2026^trai^", "Orvia only answers calls for now"], ["Indian phone numbers^rules^", "Verified papers, and calls stay in India"], ["EU, telling people it is an AI^eu^", "Orvia says so on every call"]], 3.3, 12)
    p.box(LEFT, 4.95, WIDE, BAR, "Gaps we know about", 14, RED, RED, WHITE, bold=True)
    for (heading, words), (cx, cw) in zip((("A bare code", "Six digits alone may be kept, because they look like a PIN code"), ("Other scripts", "The scam scan reads English only. A person checks the rest"), ("Speech company", "It hears what the caller says"), ("Free AI plan", "It may keep what it is sent, so only made-up businesses have calls")), columns(4)):
        p.box(cx, 5.5, cw, 1.3, [(heading, {"bold": True, "size": 14}), words], 12, after=4)


def plan(d):
    p = d.page("11. FEASIBILITY", " AND PLAN", "Eight weeks, five real businesses, and then we decide", "The plan starts on the day the first real phone line is set up. The pilot takes only the calls the owner misses, so nothing changes for the staff. We would build billing only after the pilot.")
    names, weeks, y, h = 3.55, 6.0, TOP + BAR, .5
    unit = weeks / 8
    p.box(LEFT, TOP, names, BAR, "Work", 13, PALE, align="l", bold=True)
    for i in range(8):
        p.box(LEFT + names + i * unit, TOP, unit, BAR, f"Week {i + 1}", 12, PALE, bold=True, pad=.02, name=f"Week {i + 1}")
    p.box(LEFT + names + weeks, TOP, WIDE - names - weeks, BAR, "It passes if", 13, PALE, align="l", bold=True)
    for i, (work, start, end, passes, colour) in enumerate((("Calls on a real phone line", 1, 2, "The right agent answers", VIOLET), ("All checks with the real AI", 2, 3, "Every result is published", VIOLET), ("Split hours, several bookings", 2, 4, "A clinic can enter its real day", VIOLET),
                                                            ("Native speakers listen and score", 2, 4, "No score below 4 out of 5", VIOLET), ("Five businesses, three trades", 4, 8, "No booking without a yes", GREEN), ("Decide", 8, 8, "One owner asks to keep it", RED))):
        top = y + i * h
        p.box(LEFT, top, names, h, work, 13, align="l", bold=True, name=work)
        p.box(LEFT + names, top, weeks, h, name="Weeks")
        p.box(LEFT + names + (start - 1) * unit + .04, top + .1, (end - start + 1) * unit - .08, h - .2, f"{start}–{end}" if end > start else f"{end}", 12, colour, colour, WHITE, bold=True, pad=.02, name=f"Bar: {work}")
        p.box(LEFT + names + weeks, top, WIDE - names - weeks, h, passes, 12, align="l", name="Passes if")
    p.table(LEFT, 5.0, [3.0, 5.2], [["What could go wrong", "What we would do"], ["It stays too slow", "A paid AI plan, then more turns in our own code"], ["Many trades spread us thin", "All share six actions. We add one when several ask"], ["Owners don’t want it", "The pilot tells us, before we build billing"]], 1.8, 12)
    x, w = LEFT + 8.2 + GAP, WIDE - 8.2 - GAP
    _, y = p.panel(x, 5.0, w, 1.8, "What would help us most", GREEN)
    p.text(x + .2, y + .06, w - .4, 1.3, ["**Five businesses** that forward missed calls", "**Credit** for real phone calls", "**Native speakers** of Hindi and Marathi"], 13, anchor="m", after=6)


def sources(d):
    p = d.page("SOURCES", "", "Read between 25 and 27 December 2026. Estimates and targets are our own", "The numbers in square brackets on the slides match this list. Every line opens its page.")
    half = -(-len(d.used) // 2)
    for n, (x, w) in enumerate(columns(2)):
        keys = d.used[n * half:(n + 1) * half]
        p.table(x, TOP, [.5, w - .5], [["No.", "Source"]] + [[str(n * half + i), f"[{SHORT.get(k, SOURCES[k][0])}]({SOURCES[k][1]})"] for i, k in enumerate(keys, 1)], .38 + .4 * len(keys), 12, centre=(0,), name=f"Sources {n + 1}")
    p.text(LEFT, 6.3, WIDE, .5, "Thank you", 24, VIOLET, "c", "m", bold=True)
