"""The pitch deck: eleven slides for someone who is talking. The words to say are in the notes."""
from kit import BLUE, HEAD, INK, LABEL, RED, REPO, ROOT, Inches, bars, board, credit, cut, deck, job_note, line, marks, photo, register, slide, table, talk, text, title


def pitch():
    p = deck("Orvia: pitch deck")

    s = slide(p, "Orvia is a phone receptionist for small salons. It answers in English, Hindi or Marathi. Before it gets a phone number it has to pass test calls. The photo is a barber shop in Koovery, Kerala. The shop has nothing to do with us.")
    photo(s, "submission/photos/salon-koovery.jpg", 5.3, 0, 8.033, 7.5, "A barber cutting a customer's hair in a small shop with red chairs and film posters on the wall", .55, .5)
    s.shapes.add_picture(str(ROOT / "submission/art/brand-main.png"), Inches(.75), Inches(.7), height=Inches(.55))._element.nvPicPr.cNvPr.set("descr", "")
    text(s, 1.5, .7, 2.5, .55, "Orvia", 24, INK, HEAD, anchor="m", spacing=1.1)
    title(s, "A phone receptionist for salons where nobody is free to pick up", .75, 1.95, 4.2, 3.0, 34)
    text(s, .75, 5.0, 3.9, 1.2, "It speaks English, Hindi and Marathi, and it is tested before it gets a number.", 17)
    credit(s, .75, 6.95, 4.4, "Barber shop in Koovery, Kerala. Photo: Vaikoovery, CC BY 3.0")

    s = slide(p, "There are 19.7 lakh salons and parlours in India, and about 85 percent are one person. They cannot answer while they work. A receptionist costs about 14,550 rupees a month. That is about 60 percent of what a city salon with staff earns its owner before their own pay, so nobody is hired. Sources: government survey 2023-24 through Marcellus, and Indeed pay data.")
    photo(s, "submission/photos/both-hands.jpg", 0, 0, 13.333, 4.35, "A barber shaving a customer, one hand on his head and one holding the razor", .5, .32)
    title(s, "Both hands are busy when the phone rings", .75, 4.75, 5.3, 1.7, 36)
    text(s, 6.6, 4.8, 6.0, 1.9, ["About 85% of India's 19.7 lakh salons are run by one person.", "A receptionist costs about ₹1.75 lakh a year. That is 60% of what a staffed city salon earns its owner, so the phone is left to ring."], 18, after=7)
    credit(s, .75, 7.0, 5, "Barber in Rajasthan. Photo: Christopher Michel, CC BY 2.0")
    credit(s, 6.6, 7.0, 6, "MoSPI survey 2023-24, via Marcellus; Indeed pay data; our arithmetic")

    s = slide(p, "This is the hard part. Riya says yes to Saturday and changes her mind in the same breath. On paper you would cross Saturday out. A careless AI has already booked it. In Orvia Saturday is never saved, because the same sentence took it back. The words on the left are what our program says; the AI's suggestions were scripted for this example.")
    title(s, "She said yes to Saturday, then she said Sunday")
    y = talk(s, .75, 1.75, 5.2, [("Maya", "That's a haircut on Saturday the ninth of January, at ten in the morning, for Riya. Shall I book it?"), ("Riya", "Yes. No wait, Sunday at five in the evening."), ("Maya", "That's a haircut on Sunday the tenth of January, at five in the evening, for Riya. Shall I book it?"), ("Riya", "Yes."),
                                 ("Maya", "You're booked: a haircut on Sunday at five, for Riya. Anything else?")], 17, gap=.15, chars=46)
    text(s, .75, y + .2, 5.1, .9, "A careless agent books Saturday at the first \"yes\". Orvia never writes it down.", 18, RED, HEAD, spacing=1.25)
    register(s, 6.6, 1.75, 6.0, ("Day", "Time", "Service", "Name"), [("Sat 9 Jan", "10:00", "Haircut", "Riya"), ("", "11:30", "Colour", "Arjun"), ("", "", "", ""), ("Sun 10 Jan", "12:00", "Haircut", "Rahul"), ("", "5:00", "Haircut", "Riya"), ("", "", "", ""), ("", "", "", "")], (0, 1.6, 2.6, 4.35), .6, 22, struck=0)
    credit(s, 6.6, 6.4, 6, "How it would look in a paper book. Names are made up.")

    s = slide(p, "When the machine gets it wrong, the business answers for it. Air Canada had to pay. Cursor lost customers. The dealer's chatbot was taken down. McDonald's ended its trial. And in research, the best agent got the same shop task right eight times out of eight in under a quarter of cases. So one good demo call tells an owner very little.")
    title(s, "Others have already paid for what their AI said")
    cases = [("Air Canada, 2024", "The chatbot gave a wrong refund rule. A tribunal made the airline pay."), ("Cursor, 2025", "The support bot invented a login policy. Customers cancelled."), ("A car dealer, 2023", "The chatbot was talked into offering a new car for one dollar."), ("McDonald's, 2024", "Voice ordering kept getting orders wrong. The trial ended at 100+ outlets.")]
    for i, (who, what) in enumerate(cases):
        y = 1.9 + i * 1.1
        line(s, .75, y, 7.7, y)
        text(s, .75, y + .17, 2.5, .8, who, 19, RED, HEAD, spacing=1.2)
        text(s, 3.3, y + .17, 4.4, .85, what, 17, spacing=1.3)
    text(s, 8.8, 1.75, 4.0, 1.4, "< 25%", 80, BLUE, HEAD, spacing=1.1)
    text(s, 8.8, 3.25, 3.75, 2.5, "of shop tasks were done right eight times out of eight by the best agent in a 2024 test. One good demo call proves very little.", 18)
    credit(s, .75, 6.95, 11.8, "The Guardian; Fortune; VentureBeat; tau-bench (Yao and others, 2024)")

    s = slide(p, "This is the entire setup of our demo salon. The owner types what they would tell a new employee. Orvia works out the hours, the prices, the limits and when to hand over. If something is missing, such as the price of a beard trim, it asks. It does not guess.")
    title(s, "The owner writes the job the way they would tell a new employee")
    end = job_note(s, .2, 2.05, 12.4, 20, 2.2, .45)
    text(s, 2.85, end + .3, 9.75, 1.0, "That is the whole setup of our demo salon. If the owner forgot the price of a beard trim, Orvia asks for it. It never fills in a guess.", 18)

    s = slide(p, "Then we ring the agent and try to trip it up. Fourteen checks for this salon, three runs each. One failure and it does not get a phone number. For eleven of them we swap the AI for a script that lies on purpose. If our own code still keeps the rules, we do not have to hope the AI behaves. To be clear, these ticks come from practice mode with scripted answers. Running them with the real AI is the next step.")
    title(s, "Then we ring it and try to trip it up")
    marks(s, .75, 1.5, 7.6, .36, 13)
    text(s, 9.1, 1.75, 3.5, 4.8, [[("One failure, no phone number.", {"font": HEAD, "colour": RED, "size": 20})], "In checks 1 to 11 we swap the AI for a script that lies: it claims to be a person and says \"booked\" when nothing is saved. Our code has to stop it.", "Checks 12 to 14 ask the real AI.", "Change the job, and the agent sits the test again."], 17, after=11)
    credit(s, .75, 7.0, 9, "Ticks are from practice mode with scripted answers. Not yet run with the real AI.")

    s = slide(p, "This is what the owner gets: one plain line for each call, and who is waiting for a call back. On the right is a practice call in the browser. Anyone can start this copy for free with one command.")
    title(s, "What the owner reads at the end of the day")
    h = cut(s, "docs/screenshots/owner/calls.jpg", (50, 90, 1390, 570), .75, 1.75, 8.55, "The owner's list of calls, one plain line for each")
    text(s, .75, 1.75 + h + .3, 8.3, 1.6, ["One line for each call, and a mark beside the people who need a call back. The owner never has to write a prompt.", [("python run.py practice", {"font": "Consolas", "size": 15}), (" starts this copy on any laptop, with no account or key.", {})]], 17, after=8)
    cut(s, "docs/screenshots/call/phone.jpg", (402, 0, 790, 843), 9.95, 1.75, 2.35, "A practice call on a phone with live captions")
    credit(s, .75, 7.0, 8, "Screens from the running prototype, with demo data")

    s = slide(p, "Testing agents is not new, and confirming a booking is not new. We read the public pages of the others on 26 December 2026. They offer test calls. We did not find one where passing is compulsory for the owner from the start. Not found means the pages did not say so. They are ahead of us on customers, calendars and WhatsApp.")
    title(s, "Others let you test the agent. Here, it has to pass")
    table(s, .75, 1.85, 11.8, [["", "Test calls", "Must pass before it answers", "Hindi and Marathi"], ["Goodcall", "Yes", "Not found", "Not found"], ["Smith.ai", "Yes", "Not found", "Not found"], ["Bland", "Yes", "If the builder sets it up; can be forced past", "Not found"], ["Retell, ElevenLabs", "Yes", "Not found as a default", "Depends on the speech service"],
                               ["Sarvam", "Yes", "Not found", "Yes"], ["Orvia", "Yes, each three times", "Always", "Yes, tested with computer voices"]], (2.2, 2.2, 4, 3.4), 16, .52, True)
    text(s, .75, 5.85, 11.4, .9, "They are ahead of us on customers, calendars and WhatsApp. What we add is a test that an ordinary shop owner cannot skip, made from their own words.", 18)
    credit(s, .75, 7.0, 11, "Public pages read on 26 December 2026. \"Not found\" means the pages did not mention it.")

    s = slide(p, "We are slower than we want. A typical reply takes 1.91 seconds, against our target of 1.5. Most of that is the free AI plan. When our own code can answer it takes 0.57. All ten full practice conversations ended the right way, after repairs. And here is what we have not shown: no real phone call, no real salon, no native speaker, and the safety tests have not run with the real AI.")
    title(s, "It works, and it is still too slow")
    bars(s, .6, 1.6, 6.9, 3.0, ["Typical reply", "Our target", "When our code answers"], [1.91, 1.5, .57], [BLUE, "8FA9CC", "8FA9CC"], 15)
    text(s, .75, 4.9, 6.5, 1.9, ["Ten full practice conversations with computer voices and the real AI all ended the right way, after repairs.", "1,799 server tests and 56 website tests pass. Two browser checks failed on the last run."], 17, after=8)
    text(s, 8.4, 1.7, 4.2, .5, "Not shown yet", 24, RED, HEAD)
    text(s, 8.4, 2.35, 4.2, 4.2, ["Nobody has called it on a real phone line.", "The 14 checks have not run with the real AI.", "No native Hindi or Marathi speaker has judged the voice.", "About half the names are misheard. Maya reads each one back.", "No salon uses it."], 18, after=11)
    credit(s, .75, 7.0, 11, "48 replies in ten English calls, 25 December 2026. Tests run 26 December 2026")

    s = slide(p, "A salon would pay a monthly fee. Three plans, before tax. Our cost is an estimate for an Indian phone route that we have planned but not built, at about 2.48 rupees a minute. At 500 rupees a booking, three extra bookings a month cover the first plan. We have not asked an owner to pay yet. There are about 2.96 lakh salons with hired staff in India.")
    photo(s, "submission/photos/painted-shopfront.jpg", 8.95, 0, 4.383, 3.6, "A small painted hairdresser's shop at night with its services written on the doors", .4, 0)
    title(s, "What a salon would pay", w=7.6)
    end = board(s, .75, 1.75, 7.65)
    text(s, .75, end + .35, 7.4, 1.4, "At ₹500 a booking, three extra bookings a month pay for Starter.", 24, INK, HEAD, spacing=1.2)
    text(s, 8.95, 4.0, 3.7, 2.8, ["About 2.96 lakh Indian salons have hired staff. We want 2,500 of them by year three.", "No owner has been asked to pay yet."], 18, after=10)
    credit(s, .75, 7.0, 8, "Before tax. Cost assumes an Indian phone route that is planned, not built. Photo: runran, CC BY-SA 2.0")

    s = slide(p, "Eight weeks. Real phone calls first, then the 14 checks with the real AI, a listening test with native speakers, and then five salons that forward only the calls they miss. At the end we decide with real numbers. What we need is five salons, phone credit, and people who grew up speaking Hindi or Marathi.")
    photo(s, "submission/photos/waiting.jpg", 8.5, 0, 4.833, 7.5, "A barber reading a newspaper in his empty shop, waiting for customers", .82, .5)
    title(s, "Five salons in eight weeks", w=7.4)
    register(s, .75, 1.75, 7.1, ("Week", "What", "Note"), [("1 – 2", "Calls on a real phone line", "outside callers"), ("2 – 3", "The 14 checks, real AI", "results published"), ("2 – 4", "Listening test", "native speakers"), ("4 – 8", "Five salons", "missed calls only"), ("8", "Decide", "go on, change, stop")], (0, 1.1, 4.7), .58, 19)
    text(s, .75, 5.3, 7.1, 1.3, [[("What we need: ", {"font": HEAD, "colour": RED}), ("five salons willing to forward their missed calls, phone credit, and people who grew up with Hindi or Marathi to tell us where it sounds wrong.", {})]], 18)
    text(s, .75, 6.93, 4, .3, [[("github.com/SanTiwari07/Orvia", {"link": REPO})]], 14, INK, LABEL)
    credit(s, 5.0, 7.0, 3.3, "Varanasi. Photo: Jorge Royan, CC BY-SA 3.0", align="r")
    return p
