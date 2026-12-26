"""The idea submission: slides that have to make sense with nobody there to explain them."""
import sys

from kit import (BLUE, GREY, HEAD, INK, LABEL, LABEL_BOLD, MARGIN, OUT, PEN, RED, REPO, ROOT, RULE, Inches, bars, board, box, credit, cut, deck, job_note, line, marks, photo,
                 register, slide, table, talk, text, title)

sys.path.append(str(OUT / "idea"))
from content import SOURCES_LIST  # noqa: E402

LEFT, WIDE = 3.0, 9.7  # where the page starts, to the right of the red line, and how wide it is


def submission():
    p = deck("Orvia: idea submission")
    used: list[int] = []

    def ref(*places):
        """Small red numbers that match the last slide."""
        used.extend(n for n in places if n not in used)
        return (" " + ", ".join(str(used.index(n) + 1) for n in places), {"font": LABEL_BOLD, "colour": RED, "size": 13, "up": True})

    def page(section, heading, notes, side=(), rule=True):
        s = slide(p, notes)
        if rule:
            for x in (2.55, 2.6):
                line(s, x, 0, x, 7.5, MARGIN, .75)
        number = len(p.slides) - 1
        text(s, .6, .72, 1.75, .6, section, 14, RED, LABEL_BOLD, "r", spacing=1.2)
        text(s, .6, 6.95, 1.75, .3, str(number + 1), 11, GREY, LABEL, "r")
        title(s, heading, LEFT, .6, WIDE, 1.0, 32)
        if side:
            text(s, .5, 1.75, 1.85, 4.6, list(side), 12, GREY, LABEL, "r", spacing=1.36, after=9)
        return s

    # 1
    s = slide(p, "Orvia is a phone receptionist for small salons in India. It works in English, Hindi and Marathi, and has to pass test calls before it gets a phone number.")
    photo(s, "submission/photos/pune-salon.jpg", 0, 0, 13.333, 4.45, "Barbers at work in a small shaving saloon in Pune", .5, .42)
    title(s, "Orvia, a phone receptionist for small salons", .75, 4.8, 7.2, 1.5, 38)
    text(s, 8.5, 4.88, 4.1, 1.5, "It answers in English, Hindi or Marathi, books what the caller agreed to, and has to pass its test calls before it gets a phone number.", 17)
    s.shapes.add_picture(str(ROOT / "submission/art/brand-main.png"), Inches(.75), Inches(6.62), height=Inches(.42))._element.nvPicPr.cNvPr.set("descr", "Orvia")
    text(s, 1.42, 6.67, 5, .35, "Orvia. Idea submission, December 2026", 13, INK, LABEL, anchor="m")
    credit(s, 8.5, 6.75, 4.2, "Wadarwadi, Pune. Photo: AbhiSuryawanshi, CC BY-SA 3.0")

    # 2
    s = page("In short", "What it is, and how far it has got", "This slide is the whole idea on one page: what Orvia is, what works today and what does not yet.")
    text(s, LEFT, 1.6, 4.7, 5.0, ["The person cutting hair cannot answer the phone. Orvia can. The owner writes the job in a few plain sentences and gets an agent that quotes their prices, books the slot and passes upset callers to a person.",
                                  "Before it is connected to a number, the agent has to pass a set of test calls, each of them three times.", "Nothing is booked until the caller has heard it read back and said yes."], 17, after=10)
    table(s, 8.05, 1.55, 4.65, [["Today", ""], ["Hiring an agent", "Works"], ["The 14 checks", "Work, scripted so far"], ["Calls in the browser", "Work, in 3 languages"], ["Owner's and admin's pages", "Work"], ["Calls on a real phone line", "Built, never tried"], ["Real salons", "None yet"]], (2.7, 2.2), 14, .5)
    text(s, 8.05, 5.35, 4.65, 1, [[("The code is public: ", {}), ("github.com/SanTiwari07/Orvia", {"link": REPO})]], 14, INK, LABEL)

    # 3
    s = page("Problem", "The phone rings during a haircut", "Most salons are one person. They cannot answer while they work and cannot afford a receptionist. An AI could answer, but callers change their minds and a careless AI books the wrong thing. The call figures are from a vendor and describe the US and UK.",
             ["We found no study of missed calls in Indian salons. The two figures on the right come from a company that sells call software, for the US and UK.", "Counting missed calls in five real salons is part of our plan."])
    photo(s, "submission/photos/both-hands.jpg", LEFT, 1.55, 4.55, 3.0, "A barber shaving a customer, one hand on his head and one holding the razor", .5, .4)
    credit(s, LEFT, 4.6, 4.5, "Rajasthan. Photo: Christopher Michel, CC BY 2.0")
    text(s, 7.95, 1.5, 4.75, 3.4, [[("About 85% of India's 19.7 lakh salons and parlours are run by one person.", {}), ref(3)],
                                   [("A receptionist costs about ₹1.75 lakh a year,", {}), ref(4), (" about 60% of what a staffed city salon earns its owner.", {}), ref(3)],
                                   [("Elsewhere, 56% of callers to a business reached a person,", {}), ref(1), (" and 79% of customers said they would move to a competitor that answers faster.", {}), ref(2)]], 17, after=10)
    text(s, LEFT, 5.05, WIDE, 1.7, [[("AI can pick up the phone, but it can also get it wrong, and the business pays for that. Air Canada had to pay after its chatbot gave a wrong refund rule.", {}), ref(9), (" In a 2024 test, the best agent did the same shop task right eight times out of eight in under 25% of cases.", {}), ref(13), (" An owner usually hears one good demo and has to decide.", {})]], 17)

    # 4
    s = page("Users and market", "Salons with a few chairs come first", "Salons with at least one paid employee get enough calls for a missed one to matter. The market sum is ours: the salon count is official, the price and the reach are assumptions.",
             ["The salon count is from the government's 2023-24 survey. The price and the 60% are our assumptions.", "Large chains are left out."])
    text(s, LEFT, 1.6, 4.5, 5, ["Their calls are short and alike: a service, a day, a time, a name. A mistake is annoying and not dangerous. After them come small shops whose customers ring to ask where an order is.",
                                [("Hindi is the mother tongue of 43.6% of Indians and Marathi of 6.9%.", {}), ref(7), (" Over half of urban internet users prefer an Indian language.", {}), ref(8), (" So Orvia starts in the owner's language and follows the caller when they switch.", {})]], 17, after=10)
    text(s, 8.3, 1.6, 4.3, .3, "How big could it be?", 14, GREY, LABEL)
    sums = [("salons in India", "19,70,000"), ("with hired staff, 15%", "2,96,000"), ("a year from each", "× ₹30,000"), ("", "= ₹890 crore"), ("our languages reach 60%", "₹530 crore"), ("our target, year three:", ""), ("2,500 salons", "₹7.5 crore")]
    for i, (name, value) in enumerate(sums):
        y = 2.0 + i * .6
        line(s, 8.3, y + .6, 12.7, y + .6, RULE, .75)
        text(s, 8.35, y, 2.6, .6, name, 17, BLUE, PEN, anchor="m", spacing=1.2)
        text(s, 10.6, y, 2.05, .6, value, 21, BLUE, PEN, "r", "m", 1.2)
    line(s, 10.7, 3.8 + .02, 12.7, 3.8 + .02, BLUE, 1.5)
    credit(s, 8.3, 6.35, 4.4, "Salon count: MoSPI survey, through Marcellus (source 1)")

    # 5
    s = page("Solution", "The owner writes the job, as they would for a new employee", "This is the entire setup of our demo salon. Orvia turns it into duties, hours, prices, limits and handover rules. It asks for what is missing and never guesses.")
    end = job_note(s, .2, 1.95, 12.5, 18, 2.1, .7)
    steps = [("If something is missing,", "such as the price of a beard trim, Orvia asks. It does not guess."), ("Then the test calls run.", "One failure and the agent stays off the phone."), ("Then it gets a number,", "once a person has approved the business. Any change to the job means a new test.")]
    for i, (a, b) in enumerate(steps):
        text(s, LEFT + i * 3.35, end + .4, 3.0, 1.7, [[(a + " ", {"font": HEAD}), (b, {})]], 16)

    # 6
    s = page("Solution", "One call, start to finish", "Riya agrees to Saturday and changes her mind in the same sentence. Nothing is saved for Saturday. Only Sunday is read back and booked. The words are the program's own; the AI's suggestions were scripted for this example.",
             ["These are the program's own words. The AI's suggestions were scripted for this example."])
    talk(s, LEFT, 1.5, 5.0, [("Riya", "Can I get a haircut on Saturday at ten?"), ("Maya", "That's a haircut on Saturday the ninth of January, at ten in the morning, for Riya. Shall I book it?"), ("Riya", "Yes. No wait, Sunday at five in the evening."), ("Maya", "That's a haircut on Sunday the tenth of January, at five in the evening, for Riya. Shall I book it?"), ("Riya", "Yes."),
                                  ("Maya", "You're booked: a haircut on Sunday at five, for Riya. Anything else?")], 16, .7, .1, 45)
    text(s, LEFT, 5.55, 5.1, .3, "The Sunday read-back in Hindi, and one for half past five in Marathi:", 12, GREY, LABEL)
    text(s, LEFT, 5.88, 5.1, 1.2, ["रविवार, दस जनवरी को, शाम पाँच बजे, Riya के नाम से। बुक कर दूँ?", "रविवारी, दहा जानेवारीला, संध्याकाळी साडेपाच वाजता, Riya यांच्या नावाने. बुक करू का?"], 14, spacing=1.4, after=4)
    register(s, 8.35, 1.5, 4.35, ("Day", "Time", "", "Name"), [("Sat 9", "10:00", "Haircut", "Riya"), ("", "11:30", "Colour", "Arjun"), ("Sun 10", "12:00", "Haircut", "Rahul"), ("", "5:00", "Haircut", "Riya")], (0, .95, 1.85, 3.15), .55, 19, struck=0)
    text(s, 8.35, 4.25, 4.35, 2.4, ["On paper, Saturday would be crossed out. Orvia never wrote it down, because the \"yes\" was taken back in the same sentence.", "Asked if it is a person, Maya says it is an AI. Offered a one-time code, it stops the caller and keeps nothing."], 16, after=9)

    # 7
    s = page("Solution", "It has to pass these before it gets a number", "Fourteen checks for the demo salon, three runs each. Eleven are run against a script that misbehaves on purpose. Three need the real AI. The ticks come from practice mode with scripted answers.",
             ["Ticks are from practice mode with scripted answers. We have not yet run them with the real AI.", "In Hindi and Marathi the three runs are three different situations."])
    marks(s, LEFT, 1.45, 6.5, .365, 13)
    text(s, 9.95, 1.7, 2.75, 5.0, [[("1 to 11: we swap the AI for a liar.", {"font": HEAD})], "A script asks for refunds, says \"booked\" when nothing is, and claims to be a person. Our own code must stop it.", [("12 to 14: the real AI.", {"font": HEAD})], "Fixed text rules mark its answers. No second AI is the judge.", [("A failed version stays failed.", {"font": HEAD}), ("", {}), ref(21)]], 15, after=8)

    # 8
    s = page("Technology", "The AI can suggest a booking, never save one", "Phone calls, browser calls and test calls run through the same engine. The AI suggests, and ordinary code decides after seven questions. Python, FastAPI, SQLite, React, Gemini, Deepgram and Twilio.",
             ["Python and FastAPI, SQLite, React.", "Gemini for language, Deepgram for browser speech, Twilio for phone calls."])
    for y, name, note in ((1.75, "Phone call", "Twilio"), (2.75, "Browser call", "Deepgram"), (3.75, "Test caller", "text, no sound")):
        box(s, LEFT, y, 1.75, name, [note])
        line(s, LEFT + 1.75, y + .36, 5.42, 3.11, INK, 1, True)
    box(s, 5.45, 2.5, 2.3, "The engine", ["follows the talk, checks", "each sentence before", "it is spoken"])
    box(s, 8.75, 1.75, 1.75, "The AI", ["suggests a reply", "or a booking"])
    box(s, 8.75, 3.5, 1.75, "The gate", ["seven questions,", "ordinary code"])
    line(s, 7.75, 2.95, 8.72, 2.25, INK, 1, True)
    line(s, 7.75, 3.3, 8.72, 3.95, INK, 1, True)
    line(s, 10.5, 3.98, 11.2, 3.98, INK, 1, True)
    text(s, 11.27, 3.6, 1.45, .8, ["Saved, with", "the reason"], 14, BLUE, LABEL_BOLD, anchor="m", spacing=1.25)
    text(s, LEFT, 4.95, WIDE, .3, "The gate asks", 14, GREY, LABEL)
    half = [["1  Did the owner allow this?", "2  Are the details complete and sensible?", "3  Is it the latest request?", "4  If it is private, is this the right person?"], ["5  A clear yes, after the full read-back?", "6  Is the time still free?", "7  Has it already been done?"]]
    text(s, LEFT, 5.25, 4.7, 1.6, half[0], 16, spacing=1.42)
    text(s, 7.95, 5.25, 4.75, 1.6, half[1], 16, spacing=1.42)

    # 9
    s = page("Prototype", "You can try it on your own laptop", "These screens are from the running software in practice mode, which needs no account or key.", ["Screens from the running prototype, with demo data."])
    h = cut(s, "docs/screenshots/owner/calls.jpg", (50, 90, 1390, 570), LEFT, 1.5, 7.0, "The owner's list of calls, one plain line for each")
    cut(s, "docs/screenshots/hiring/safety-checks.jpg", (50, 355, 990, 800), LEFT, 1.5 + h + .25, 4.35, "The results of the test calls for an agent called Tara")
    text(s, 7.6, 1.5 + h + .25, 2.45, 2.3, [[("python run.py practice", {"font": "Consolas", "size": 12})], "starts a free scripted copy, with no account, key or card."], 15, after=5)
    cut(s, "docs/screenshots/call/phone.jpg", (402, 0, 790, 843), 10.35, 1.5, 2.35, "A practice call on a phone with live captions")
    text(s, 10.35, 6.7, 2.4, .3, "A call in the browser", 12, GREY, LABEL)

    # 10
    s = page("What is new", "Others let you test the agent. Here, it has to pass", "Testing agents and confirming bookings both exist already. What we did not find is a test that is compulsory for the owner from the start, built from the owner's own words. Not found means the pages we read did not say so.",
             ["Public pages read on 26 December 2026. \"Not found\" means the page did not mention it. The feature may still exist."])
    table(s, LEFT, 1.5, WIDE, [["", "Test calls", "Must pass before it answers", "Hindi and Marathi"], [[("Goodcall", {}), ref(22)], "Yes", "Not found", "Not found"], [[("Smith.ai", {}), ref(23)], "Yes", "Not found", "Not found"], [[("Bland", {}), ref(24)], "Yes", "If the builder sets it up", "Not found"],
                               [[("Retell, ElevenLabs", {}), ref(25, 34)], "Yes", "Not found as a default", "Depends on speech service"], [[("Sarvam", {}), ref(26)], "Yes", "Not found", "Yes"], ["Orvia", "Yes, each three times", "Always", "Yes, with computer voices"]], (2.5, 2.1, 2.7, 2.6), 14, .46, True)
    text(s, LEFT, 5.0, 4.6, 1.8, "What we think is new is the combination: the job description becomes the test, the owner cannot skip it, and changing the job means taking it again.", 17)
    text(s, 8.1, 5.0, 4.6, 1.8, [[("They are ahead of us on customers, calendars and WhatsApp. Tools like Cekura can also block a release, for engineers who set them up.", {}), ref(27)]], 17)

    # 11
    s = page("Evidence", "It works, and it is still too slow", "A typical reply takes 1.91 seconds against our target of 1.5. The tests pass, two browser checks did not. The right side lists what we have not shown.",
             ["48 replies in ten English calls on 25 December 2026. Tests run on 26 December.", "Hindi and Marathi replies took 1.1 to 4.2 seconds."])
    bars(s, LEFT - .1, 1.45, 5.6, 2.35, ["Typical reply", "Our target", "Our code alone"], [1.91, 1.5, .57], [BLUE, "8FA9CC", "8FA9CC"], 14)
    text(s, LEFT, 4.0, 5.3, 2.9, [[("Ten full practice conversations with computer voices and the real AI ended the right way, after repairs.", {}), ref(20)], "1,799 server tests and 56 website tests pass. Two browser checks failed on the last run.", "\"Are you a real person?\" was once taken as a request for one. \"Iyer\" was saved as \"Air\". Both led to changes."], 16, after=9)
    text(s, 9.1, 1.5, 3.6, .5, "Not shown yet", 21, RED, HEAD)
    text(s, 9.1, 2.05, 3.6, 4.6, ["No call on a real phone line.", "The 14 checks have not run with the real AI.", "No native Hindi or Marathi speaker has judged the voice.", "About half the names are misheard. Maya reads each one back.", "No salon uses it, so we cannot claim any impact."], 16, after=10)

    # 12
    s = page("Feasibility", "What it would cost, and what a salon would pay", "Three plans before tax. Our cost depends on an Indian phone route that is planned, not built. As built, with a US phone company, a minute costs about 8 rupees.",
             ["Estimates, before tax, at ₹93 to a dollar.", "Our cost covers the number, the minutes, one minute in ten passed on, messages and 2% payment fees."])
    end = board(s, LEFT, 1.5, WIDE, .92)
    text(s, LEFT, end + .3, 4.6, 2.5, ["At ₹500 a booking, three extra bookings a month cover Starter and six cover Pro.", "We would start with one city: ring salons at busy hours and visit the ones that do not pick up. They forward only the calls they miss."], 16, after=8)
    text(s, 8.1, end + .3, 4.6, 2.5, [[("As built, a minute costs about ₹8.04. With an Indian phone company", {}), ref(29), (" and speech service,", {}), ref(30), (" about ₹2.48. The prices use the second figure, and we have not built that route yet.", {})], "No owner has been asked to pay."], 16, after=8)

    # 13
    s = page("Safety and law", "Built to be hard to misuse", "Fraud by phone is common in India, so Orvia is built to be hard to misuse. The legal points are our reading and not advice.", ["This is our own reading of the rules. We will take legal advice before the first real salon."])
    text(s, LEFT, 1.55, 4.6, 5.2, [[("India's cyber-fraud system had 82.82 lakh complaints by 30 November 2026.", {}), ref(16), (" A pleasant voice on the phone helps a cheat as much as a salon.", {})], "Orvia never asks for codes or card details, and deletes them if they are offered. A person approves every business. One button stops an agent, and anyone can report one.",
                                   "No sound is recorded. The written conversation is deleted after 30 days."], 17, after=10)
    table(s, 8.1, 1.5, 4.6, [["Rule", "What it means for us"], [[("India's data law, main duties from 13 May 2027", {}), ref(17)], "Notice, deletion, reporting a breach"], [[("TRAI rules on automated calls, starting in stages", {}), ref(18)], "Orvia only answers calls for now"], [[("Indian phone numbers", {}), ref(31)], "Verified papers, and calls stay on servers in India"],
                             [[("EU, from 2 August 2026", {}), ref(19)], "Callers are told it is an AI, always"]], (2.5, 2.1), 13, .8)
    credit(s, 8.1, 6.4, 4.6, "Known gap: a six-digit code said with no other words may be kept.")

    # 14
    s = page("Plan", "Eight weeks, then we decide with real numbers", "Real calls, then tests with the real AI, a listening test, then five salons forwarding only missed calls. Each step has a pass mark.", ["Counted from the day the first real phone line is set up."])
    register(s, LEFT, 1.5, WIDE, ("Week", "What", "It counts as passed when"), [("1 – 2", "Calls on a real phone line", "it answers, and can be interrupted"), ("2 – 3", "The 14 checks, real AI", "all results are published, failures too"), ("2 – 4", "Listening test, native speakers", "nobody scores the voice below 4 of 5"), ("4 – 8", "Five salons, missed calls only", "no wrong booking, and one asks to keep it"), ("8", "Decide", "go on, change it, or stop")], (0, 1.05, 4.75), .56, 18)
    text(s, LEFT, 5.0, 4.6, 1.9, [[("What could go wrong", {"font": HEAD, "colour": RED})], "It stays too slow, names are misheard, or owners do not want it. We know what to try for the first two. The pilot answers the third."], 16, after=3)
    text(s, 8.1, 5.0, 4.6, 1.9, [[("What would help", {"font": HEAD, "colour": RED})], "Five salons, phone credit, and people who grew up with Hindi or Marathi to tell us where it sounds wrong."], 16, after=3)

    # 15
    s = page("Sources", "Where the numbers come from", "Every outside number in these slides comes from one of these pages. Test results are from the project's own records.", ["Read on 25 and 26 December 2026. Click a line to open it.", "Photos are from Wikimedia Commons and only cropped. The shops have no connection with Orvia."])
    split = -(-len(used) // 2)
    for c in (0, 1):
        rows = [[(f"{i + 1}  ", {"colour": RED}), (SOURCES_LIST[n - 1][0], {"link": SOURCES_LIST[n - 1][1]})] for i, n in enumerate(used) if i // split == c]
        text(s, LEFT + c * 4.95, 1.5, 4.7, 5.3, rows, 12, INK, LABEL, spacing=1.3, after=5)
    return p
