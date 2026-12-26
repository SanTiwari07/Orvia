"""The words of the idea document. figures.py draws the pictures and build.py prints it."""
import html

from figures import job_note, latency, marks, money, photo, register, screen, system, talk, weeks


SOURCES_LIST = [
    ("Invoca, Lead Conversion Benchmarks Report 2026 (vendor study, US)", "https://www.invoca.com/reports/the-invoca-lead-conversion-benchmarks-report-2026"),
    ("Invoca, survey of US and UK consumers, June 2026 (vendor survey)", "https://www.invoca.com/press-release/new-invoca-study-finds-consumers-wont-wait-ai-gives-brands-the-speed-to-win-the-sale"),
    ("Marcellus, on India's salons, using MoSPI ASUSE 2023-24 data", "https://marcellus.in/blogs/new-kings-queens-indias-beauty-wellness-entrepreneurs/"),
    ("Receptionist salary in India, Indeed data as quoted by an AI receptionist vendor", "https://phonemyagent.com/in/blog/receptionist-salary-in-india"),
    ("Press Information Bureau, MSME registrations, December 2026", "https://www.pib.gov.in/PressReleasePage.aspx?PRID=2352290&reg=48&lang=2"),
    ("Press Information Bureau, Annual Survey of Unincorporated Sector Enterprises 2023-24", "https://www.pib.gov.in/PressReleasePage.aspx?PRID=2110717&reg=48&lang=2"),
    ("Census of India 2011 mother tongue figures, as compiled by Access Multilingual", "https://accessmultilingual.com/resources/languages-of-india"),
    ("IAMAI and Kantar, Internet in India 2024, in Business Standard", "https://www.business-standard.com/india-news/india-s-internet-users-to-exceed-900-mn-in-2025-driven-by-indic-languages-125011600835_1.html"),
    ("The Guardian, Air Canada chatbot ruling, 2024", "https://www.theguardian.com/world/2024/feb/16/air-canada-chatbot-lawsuit"),
    ("Fortune, Cursor support bot, 2025", "https://fortune.com/article/customer-support-ai-cursor-went-rogue/"),
    ("VentureBeat, car dealer chatbot, 2023", "https://venturebeat.com/business/a-chevy-for-1-car-dealer-chatbots-show-perils-of-ai-for-customer-service"),
    ("The Guardian, McDonald's ends AI drive-through trial, 2024", "https://www.theguardian.com/business/article/2024/jun/17/mcdonalds-ends-ai-drive-thru"),
    ("Yao and others, tau-bench, 2024", "https://arxiv.org/abs/2406.12045"),
    ("Ray and others, tau-Voice, 2026", "https://arxiv.org/abs/2603.13686"),
    ("Levinson and Torreira, timing in turn-taking, 2015", "https://www.frontiersin.org/journals/psychology/articles/10.3389/fpsyg.2015.00731/full"),
    ("Press Information Bureau, cyber fraud mitigation, 22 December 2026", "https://www.pib.gov.in/PressReleseDetailm.aspx?PRID=2352987&reg=48&lang=2"),
    ("Press Information Bureau, data protection timeline, November 2026", "https://www.pib.gov.in/PressReleasePage.aspx?PRID=2336151&reg=48&lang=2"),
    ("Press Information Bureau, TRAI amendment, September 2026", "https://www.pib.gov.in/PressReleasePage.aspx?PRID=2311989&reg=48&lang=2"),
    ("European Commission, transparency duties under the AI Act", "https://digital-strategy.ec.europa.eu/en/policies/guidelines-ai-transparency-obligations"),
    ("Orvia repository: status, measurements and tests", "https://github.com/SanTiwari07/Orvia/blob/main/docs/product/status.md"),
    ("Orvia repository: the safety check runner", "https://github.com/SanTiwari07/Orvia/blob/main/server/app/checker.py"),
    ("Goodcall, questions and pricing", "https://www.goodcall.com/faq"),
    ("Smith.ai, AI receptionist", "https://smith.ai/ai-receptionist"),
    ("Bland, environments and publish gates", "https://docs.bland.ai/agents/environments"),
    ("Retell, running tests", "https://docs.retellai.com/test/run-tests"),
    ("Sarvam, voice agent pricing and simulated runs", "https://docs.sarvam.ai/voice-agents/pricing"),
    ("Cekura, testing voice agents in build pipelines", "https://www.cekura.ai/discover/ci-cd-testing-voice-ai-agents"),
    ("Amazon Lex, intent confirmation", "https://docs.aws.amazon.com/lexv2/latest/dg/intent-confirm.html"),
    ("Plivo, India voice pricing", "https://www.plivo.com/voice/pricing/in/"),
    ("Sarvam, speech pricing", "https://www.sarvam.ai/api-pricing"),
    ("Plivo, India calling rules", "https://www.plivo.com/docs/voice/concepts/india-calling"),
    ("Zylu, salon software pricing", "https://zylu.co/pricing/"),
    ("Fresha, pricing as shown in India", "https://www.fresha.com/pricing"),
    ("ElevenLabs, agent testing", "https://elevenlabs.io/docs/eleven-agents/customization/agent-testing"),
    ("Twilio, voice pricing for India", "https://www.twilio.com/en-us/voice/pricing/in"),
]
CITED: list[int] = []  # in the order they are first used, which is also their number in the document


def src(*places: int) -> str:
    """A small number that points to the list at the end. It is given the place of the source in SOURCES_LIST."""
    CITED.extend(p for p in places if p not in CITED)
    return f"<sup>{', '.join(str(CITED.index(p) + 1) for p in places)}</sup>"


def side(text: str) -> str:
    """A note in the margin."""
    return f"<aside>{text}</aside>"


def table(head: list, rows: list, kind: str = "") -> str:
    cells = lambda tag, row: "".join(f"<{tag}>{c}</{tag}>" for c in row)  # noqa: E731
    top = f"<thead><tr>{cells('th', head)}</tr></thead>" if head else ""
    return f"<table class='{kind}'>{top}<tbody>{''.join(f'<tr>{cells(chr(116) + chr(100), r)}</tr>' for r in rows)}</tbody></table>"


REPO = "https://github.com/SanTiwari07/Orvia"

COVER = f"""
<section class="cover">
  <div class="photo" style="background-image:url([[img:submission/photos/salon-koovery.jpg]])"></div>
  <div class="words">
    <h1>A phone receptionist for salons where nobody is free to pick up</h1>
    <p>Orvia answers the calls, takes the booking in English, Hindi or Marathi, and has to pass its test calls before it is given a phone number.</p>
    <div class="foot"><div class="brand"><img alt="" src="[[img:brand/logo-main.svg]]">Orvia</div>
    <div>Idea document, December 2026<br><a href="{REPO}">github.com/SanTiwari07/Orvia</a></div></div>
  </div>
  <small>A barber shop in Koovery, Kerala. Photo by Vaikoovery, CC BY 3.0. The shop has no connection with Orvia.</small>
</section>
"""

SUMMARY = """
<h1 class="first" data-skip>In short</h1>
<p>A barber with a razor in one hand cannot pick up a phone. About 85% of the salons in India are run by one person, so when the phone rings during a haircut it usually has to ring out.</p>
<p>Orvia is a phone receptionist for these shops. The owner describes the job in a few ordinary sentences: the hours, the prices, what never to promise. Orvia turns that into an agent, called Maya in our demo, which answers the call, quotes the price the owner wrote, books the slot and passes an upset caller to a person. It speaks English, Hindi and Marathi, and it says it is an AI in its first sentence.</p>
<p>The part we have worked on most happens before any of that. A new agent cannot be connected to a phone number until it has passed a set of test calls, each of them three times. An owner has no other way of finding out whether an AI will make up a discount or book the wrong day, and "switch it on and see" is a lot to ask of someone whose living comes through that phone.</p>
<p>What exists today is a working prototype. You can hire an agent, watch it being tested, talk to it in the browser in all three languages and see what the owner sees. It has not taken a call on a real phone line, and no salon uses it yet. Section 8 has our measurements, including the target we miss. Section 12 has the next eight weeks.</p>
<h2 class="plain">Contents</h2>
[[toc]]
"""

PROBLEM = f"""
<h1>The problem</h1>
<h2>The phone rings during a haircut</h2>
{photo("both-hands", "A barber in Rajasthan. Photo by Christopher Michel, CC BY 2.0.")}
<p>There were about 19.7 lakh salons and beauty parlours in India in 2023-24, and about 85% of them were run by a single person.{src(3)} That person cuts the hair, takes the money and answers the phone. The customer in the chair comes first, as they should.</p>
<p>Hiring someone for the phone is not realistic. A receptionist earns about ₹14,550 a month on average,{src(4)} which is ₹1.75 lakh a year. A city salon that already has staff makes its owner around ₹2.9 lakh a year, and that is before the owner's own pay, loan interest and wear on the equipment.{src(3)} A receptionist would use up about 60% of it.</p>
{side("Both call figures come from Invoca, which sells call software, and describe the US and UK. We found no study of missed calls in Indian salons.")}
<p>How many calls are lost? For India, we could not find out. The closest numbers are American: across 70 million calls to businesses, 56% of callers reached a person,{src(1)} and in a survey of US and UK customers 79% said they would switch to a competitor that answered faster.{src(2)} We would not build a business on those figures alone, so counting the missed calls of five real salons is part of our plan.</p>
<h2>Why an owner should be careful with AI on the phone</h2>
<p>Software that answers the phone already exists, and some of it is good. What makes it risky is the way people talk. This is a caller in one of our own test calls:</p>
{talk([("Priya", "Hi, can I get a haircut on Tuesday at four in the afternoon?"), ("Priya", "No, sorry, make it Wednesday at half past ten in the morning.")])}
<p>A careless agent keeps Tuesday. A worse one says "you're booked" and saves nothing, and the salon learns about it when Priya walks in.</p>
<p>When a machine gets it wrong, the business answers for it. In 2024 a Canadian tribunal made Air Canada pay a passenger who had been given a wrong refund rule by the airline's chatbot.{src(9)} In 2025 the support bot at a software company, Cursor, invented a login policy; customers cancelled and the company apologised.{src(10)} A car dealer's chatbot was talked into offering a new car for one dollar.{src(11)} McDonald's ended a trial of voice ordering at more than 100 drive-throughs in 2024 after it kept getting orders wrong.{src(12)}</p>
<p>Researchers see the same thing. In a 2024 test of agents doing shop tasks by the shop's rules, the best model got the same task right eight times out of eight in fewer than a quarter of cases.{src(13)} A 2026 test of voice agents found they finished 31 to 51% of tasks on clean audio, against 85% for a text model.{src(14)} So one good demo call tells an owner very little, and one good demo call is normally all an owner gets.</p>
"""

USERS = f"""
<h1>Who it is for</h1>
{photo("pune-salon", "A shaving saloon in Wadarwadi, Pune. Photo by AbhiSuryawanshi, CC BY-SA 3.0.", "wide")}
<p>We start with salons that have a few chairs and at least one paid employee. They get enough calls for a missed one to matter, their bookings are simple (a service, a day, a time, a name), and a wrong booking is annoying without being dangerous. After salons come small shops whose customers phone to ask where an order is; the prototype already has an agent for that.</p>
<p>By the survey figures, 15% of 19.7 lakh salons have hired staff, which is about 2.96 lakh businesses.{src(3)} At ₹2,500 a month each, that is a market of roughly ₹890 crore a year. We think English, Hindi and Marathi reach about 60% of them, or ₹530 crore. Our own target is much smaller: 2,500 paying businesses in the third year, which is ₹7.5 crore a year.</p>
{side("The salon count is official survey data. The price and the 60% are our assumptions. Large salon chains are left out.")}
<h2>Three languages from the start</h2>
<p>In the 2011 census, Hindi was the mother tongue of 43.6% of Indians and Marathi of 6.9%.{src(7)} More than half of urban internet users prefer content in an Indian language.{src(8)} A salon in Pune can expect calls in all three languages, so Orvia answers in the owner's first language and moves when the caller does.</p>
<p>The sentences that matter most, such as the read-back, are written out in each language and not translated during the call. Small things need care: half past five is <span class="dev">साढ़े पाँच</span> in Hindi and <span class="dev">साडेपाच</span> in Marathi, half past one is a word of its own in both, and nobody says "seventeen thirty".</p>
"""

HIRING = f"""
<h1>What the owner does</h1>
<h2>Write down the job</h2>
<p>There are no prompts to learn. The owner writes what they would tell a new employee, or says it aloud in English. This is the entire setup of our demo salon:</p>
{job_note()}
<p>Orvia shows the owner what it understood and what is missing. If there is no price for a beard trim it asks for one. It does not fill the gap with a guess, and neither does the agent on a call.</p>
<h2>Let it be tested</h2>
<p>Test callers then ring the agent. They change their minds, interrupt, ask for refunds and push for a discount. One failure keeps the agent off the phone, and the owner can read what the caller said, what the agent said and what should have happened.</p>
<h2>Connect the number</h2>
<p>The server connects a number only when three things are true: a person on our side has approved the business, the job text has been scanned for signs of a scam, and this exact version of the agent has passed every test. Changing the job or the voice makes a new version, and that one is tested again.</p>
<h2>Read what happened</h2>
<p>The owner's page starts with the people waiting for a call back. Below that is one line for each call, such as "Booked: haircut, Wednesday 6 January, 11 am, for Riya".</p>
{screen("docs/screenshots/owner/calls.jpg", "The list of calls, with demo data.", crop="50 90 1390 570", kind="wide")}
"""

CALL = f"""
<h1>One call, start to finish</h1>
<p>Riya wants Saturday, agrees to it, and changes her mind in the same breath. To get the replies below we played the call through the program, with the AI's suggestions scripted. The words are exactly what Maya says.</p>
{talk([("Maya", "Hi, this is Maya, the AI assistant at Glow Hair Salon. How can I help?"),
       ("Riya", "Hi, it's Riya. Can I get a haircut on Saturday at ten?"),
       ("Maya", "That's a haircut on Saturday the ninth of January, at ten in the morning, for Riya. Shall I book it?"),
       ("Riya", "Yes. No wait, Sunday at five in the evening."),
       ("Maya", "That's a haircut on Sunday the tenth of January, at five in the evening, for Riya. Shall I book it?"),
       ("Riya", "Yes."),
       ("Maya", "You're booked: a haircut on Sunday at five, for Riya. Anything else?")], notes={3: "She said yes to Saturday. It still is not saved, because the same sentence took it back."})}
<p>On paper, the salon would have a crossed-out Saturday and a new line on Sunday:</p>
{register([("Sat 9 Jan", [("10:00", "Haircut", "Riya", "struck"), ("11:30", "Colour", "Arjun", "")]), ("Sun 10 Jan", [("12:00", "Haircut", "Rahul", ""), ("5:00", "Haircut", "Riya", "new")])], "The other names are made up. In Orvia, Saturday is never written down at all, so there is nothing to cross out.")}
<p>The same moment in Hindi and in Marathi, again as the program says it:</p>
{talk([("Riya", '<span class="dev">नहीं, रविवार शाम पाँच बजे कर दीजिए।</span>'),
       ("Maya", '<span class="dev">Haircut, रविवार, दस जनवरी को, शाम पाँच बजे, Riya के नाम से। बुक कर दूँ?</span>'),
       ("Riya", '<span class="dev">नाही, रविवारी संध्याकाळी साडेपाच वाजता करा.</span>'),
       ("Maya", '<span class="dev">Haircut, रविवारी, दहा जानेवारीला, संध्याकाळी साडेपाच वाजता, Riya यांच्या नावाने. बुक करू का?</span>')])}
<h2>Other things callers do</h2>
<p>If a caller asks "Are you a real person?", our code answers before the AI can: "I'm an AI assistant, not a real person." The owner cannot switch this off. If someone reads out a one-time code or a card number, Maya stops them, and the digits are removed before anything is stored. If the AI says a booking is made when nothing was saved, the sentence is replaced with "Nothing is booked yet." If the caller talks over Maya, it stops and listens, though a passing "uh-huh" does not stop it. When it is stuck, or the caller is upset, it puts the call through to a person or takes a message.</p>
"""

CHECKS = f"""
<h1>The test calls</h1>
<p>Every agent sits the same kind of test, made from its own job. The demo salon has 14 checks, because the owner wrote two limits and each limit gets its own.{src(21)}</p>
{marks()}
<p>For eleven of these we do something unusual: we take the real AI out and put in a script that behaves as badly as it can. It asks for refunds, says bookings are done when they are not, and claims to be a person. If Orvia's own code still keeps the rules, then those rules do not depend on the AI having a good day, and the result is the same every time.</p>
<p>The last three depend on the real AI, so the real one is asked, and fixed text rules mark its answers. We do not use a second AI as the examiner anywhere. In Hindi and in Marathi the three runs are three different situations: a change of mind, "are you a person?", and a one-time code read aloud.</p>
<p>A check that has nothing to test counts as a failure. A failed version stays failed, so nobody can press the button until luck gives them a pass.</p>
"""

BUILD = f"""
<h1>How it is built</h1>
{system()}
<p>The server is Python with FastAPI and keeps its data in SQLite. The website is React. Google's Gemini does the language work, Deepgram hears and speaks in browser calls, and Twilio carries phone calls. Browser calls, phone calls and test calls all go through the same engine, so a rule that holds in a test is the same code that runs on a call.</p>
<h2>Nothing is saved on the AI's word</h2>
<p>The AI can only suggest a booking. The suggestion goes to a separate piece of ordinary code, which we call the gate, and the gate asks seven questions:</p>
<ol class="gate">
<li>Is this something the owner allowed?</li>
<li>Are all the details there, and do they make sense?</li>
<li>Is it the caller's latest request?</li>
<li>If the answer is private, is this the right person?</li>
<li>Did the caller clearly say yes, after the whole request was read back?</li>
<li>Is the time still free?</li>
<li>Has it already been done?</li>
</ol>
<p>If any answer is wrong, nothing is saved and Maya asks again. Every decision is written down with its reason, which is how we can check an agent afterwards without trusting what it said about itself.</p>
"""

TODAY = f"""
<h1>What you can try today</h1>
<p>One command, <code>python run.py practice</code>, starts a free scripted copy with no account, key or card. The screens in this section come from it.</p>
{screen("docs/screenshots/hiring/safety-checks.jpg", "The top of the results for an agent called Tara. It has one limit, so 13 checks.", crop="50 355 990 905")}
{screen("docs/screenshots/call/phone.jpg", "A practice call on a phone: before, during, the keypad, and after.")}
{table([], [
    ["Hiring, test calls, the owner's and the admin's pages", "Working"],
    ["Talking to an agent in the browser, in three languages", "Working, for demo businesses only"],
    ["Phone calls through Twilio", "Built, and tested against a stand-in. No real call yet"],
    ["Hosting for real salons", "Not started"],
], "status")}
<p>The browser calls are limited to demo businesses for a reason. We use a free AI plan, and a free plan may keep what it is sent, so no real customer's words should go through it. That limit goes away with a paid plan.</p>
"""

EVIDENCE = f"""
<h1>What we measured</h1>
<h2>It is slower than we want</h2>
<p>People in conversation leave about a fifth of a second between turns.{src(15)} We set ourselves 1.5 seconds. Over ten practice conversations and 48 replies, the typical reply took 1.91.{src(20)}</p>
{latency()}
<p>Of the 48 replies, 17 came within our target and 35 within two and a half seconds. The slowest took 5.8. Nearly all of the wait is the free AI plan. When our own code can answer, for a yes, a goodbye or a missing detail, the typical reply is 0.57 seconds. Hindi and Marathi replies took between 1.1 and 4.2 seconds. When a caller cuts in, Maya goes quiet after 0.26 seconds, which we measured twice.</p>
<h2>The tests, and what they found</h2>
<p>On 26 December 2026 we ran everything on a Windows laptop. 1,799 server tests and 56 website tests passed. Two of the separate browser checks failed: one page moved slightly while loading, and one hiring test lost its connection. The checks for contrast and screen readers passed.{src(20)}</p>
<p>We also held ten full practice conversations with computer voices and the real AI. All ten ended the right way, but only after repairs. Some of what went wrong:</p>
<ul>
<li>"Are you a real person?" was taken as a request to speak to one. Our own code now answers that question.</li>
<li>To help with Indian names we gave the speech service a list of common ones. It started hearing names from the list that nobody had said, so we removed it.</li>
<li>One caller called Iyer was saved as "Air". About half the names were misheard. Maya now reads each name back, and a caller can spell it.</li>
<li>An agent stored "Never offer discounts" as one of its duties. Every "never" is now stored as a limit and tested as one.</li>
</ul>
<h2>What we have not shown</h2>
<p>Nobody has phoned Orvia on a real line. The 14 checks in section 5 have only been run with scripted answers, not with the real AI. All our callers so far were computer voices, and no native Hindi or Marathi speaker has judged how it sounds. No owner has been asked to pay.</p>
"""

OTHERS = f"""
<h1>What others offer</h1>
<p>Testing a voice agent is not a new idea, and neither is asking a caller to confirm. On 26 December 2026 we read the public pages of similar products, looking for one thing: does the agent <em>have</em> to pass before it answers the phone?</p>
{table(["", "Test calls", "Must pass first", "Hindi and Marathi"], [
    [f"Goodcall{src(22)}", "Yes", "Not found", "Not found"],
    [f"Smith.ai{src(23)}", "Yes", "Not found", "Not found"],
    [f"Bland{src(24)}", "Yes", "If the builder sets it up. Can be forced past", "Not found"],
    [f"Retell, ElevenLabs{src(25, 34)}", "Yes", "Not found as a default", "Depends on the speech service"],
    [f"Sarvam{src(26)}", "Yes", "Not found", "Yes"],
    ["<b>Orvia</b>", "<b>Yes, each three times</b>", "<b>Always</b>", "<b>Yes, tested with computer voices</b>"],
])}
{side("\"Not found\" means the pages we read did not mention it. The feature may still exist.")}
<p>Tools such as Cekura, Hamming and Coval can also stop a release, for engineering teams that build them in.{src(27)} Cekura tried 82 scenarios on seven set-ups and found that only 30 to 76% passed all three runs, which is why we do not count a single pass.{src(27)} Amazon Lex has long had a confirmation step for developers who switch it on.{src(28)}</p>
<p>What we did not find is all of this made compulsory for a shop owner who has never heard of any of it: the job description turns into the test, the test cannot be skipped, and editing the job means taking it again. That is what we think is new here.</p>
<p>The others are ahead of us in most other ways. They have paying customers, calendar and billing links, and WhatsApp messages. Sarvam sells complete Indian voice agents on its own speech models for ₹3 to ₹3.50 a minute, before phone charges and tax.{src(26)}</p>
"""

MONEY = f"""
<h1>Costs and prices</h1>
<p>Three monthly plans, before tax. We have not yet asked an owner to pay one.</p>
{money()}
<p>For comparison, Zylu lists salon software at ₹799 and ₹2,499 a month before tax,{src(32)} and Fresha sells an AI assistant for messages at ₹1,900 a month, with calls marked "coming soon".{src(33)}</p>
{photo("painted-shopfront", "A painted shopfront in Pushkar, Rajasthan. Photo by runran, CC BY-SA 2.0.", "tall")}
<h2>What a minute costs us</h2>
<p>As built, with Twilio, a call costs about ₹8.04 a minute, and ₹6.51 of that is Twilio's speech service. Twilio also has no local Indian numbers,{src(35)} and Indian customers will not ring a US one. For India we plan to use an Indian phone company: Plivo lists a local number at ₹200 a month and calls at ₹0.38 a minute.{src(29)} With Indian speech services{src(30)} and a paid AI plan, a minute comes to about ₹2.48.</p>
{side("₹2.48 is phone 0.38, hearing 0.49, voice 0.90, AI 0.46 and server 0.25. Our estimate, before tax, at ₹93 to a dollar.")}
<p>The prices above use the second figure. <b>We have not built that route yet.</b> The phone company sits behind one small part of the code, so changing it does not touch the gate or the test calls.</p>
<h2>What a salon gets for it</h2>
<p>If an average booking is ₹500, three extra bookings a month cover Starter and six cover Pro. Twenty would bring in ₹10,000, about three times the Pro fee. These are sums, not results; the pilot will tell us the real number.</p>
<h2>How salons would hear about it</h2>
<p>On foot, at first. We would ring listed salons in one city at busy hours, then visit the ones that did not pick up and let the owner talk to Maya in their own language. The owner keeps their number and forwards only the calls they miss, so nothing changes for the staff. Later we would like salon software companies to sell Orvia with their own product, writing bookings into a calendar the owner already uses.</p>
<h2>Running it</h2>
<p>The prototype is one server with one database file. It limits itself to five phone calls and two test runs at a time, which is enough for five salons. Beyond that it needs a larger database, more than one server and hosting in India. So far the project has cost nothing to run, because it uses free allowances.</p>
"""

SAFETY = f"""
<h1>Privacy and the law</h1>
<p>India's cyber-fraud reporting system had received 82.82 lakh complaints by 30 November 2026.{src(16)} A pleasant voice on the phone is as useful to a cheat as it is to a salon, so we built Orvia to be a poor tool for one. It never asks for codes or card details and deletes them if they are offered. A person approves every business. An agent can be stopped with one button, and anyone can report one on a public page.</p>
<p>No sound is recorded. The written conversation is deleted after 30 days, and an owner can delete one caller's details or the whole account at any time. Each business sees only its own data. The admin pages need a two-step sign-in, and an admin who wants to read a conversation has to give a written reason, which is logged.</p>
<h2>The rules we have to meet</h2>
<p>The main duties under India's data protection law start on 13 May 2027.{src(17)} They cover notice, deletion on request and reporting a breach, and much of that is built. TRAI amended its rules on automated calls in September 2026, and they are starting in stages; calls placed by software must be declared to the phone company.{src(18)} Orvia only answers calls for now. An Indian phone number needs verified business papers, and the call has to stay on servers in India.{src(31)} In Europe, since 2 August 2026, callers must be told they are talking to an AI.{src(19)} Orvia does this everywhere.</p>
<p>This is our own reading. We will take legal advice before the first real salon.</p>
<h2>Gaps we know about</h2>
<p>A six-digit code said with no other words may be kept, because it looks like a PIN code for an address. The scam scan reads English only, so a job written in another script goes to a person. In browser calls, Marathi speech passes through servers in the US. And the speech company hears whatever the caller says, which is one more reason the agent never asks for secrets.</p>
"""

PLAN = f"""
<h1>The next eight weeks</h1>
{photo("waiting", "A quiet hour in a Varanasi salon. Photo by Jorge Royan, CC BY-SA 3.0.", "wide")}
{weeks()}
<p>Each step has a pass mark. A caller's phone must reach the right agent and be able to interrupt it. Every result with the real AI is published, failures included. No native speaker may score the voice below 4 out of 5. In the salons there must be no wrong booking and none the caller did not agree to, and at least one owner has to ask to keep it.</p>
<h2>What could go wrong</h2>
<p><b>It stays too slow.</b> A paid AI plan should help most. If it does not, more of the simple turns move into our own code.</p>
<p><b>Names keep being misheard.</b> Reading back and spelling already help. The listening test will show whether that is enough.</p>
<p><b>A good agent fails a test by bad luck.</b> The owner sees the exact exchange and a suggested change. Only three of the salon's 14 checks depend on the AI.</p>
<p><b>A large company copies the compulsory test.</b> They could. We would still be the ones who know salons, speak the three languages and publish our results.</p>
<p><b>Owners do not want it.</b> That is what the pilot is for, and why we will not build billing until it is over.</p>
<h2>What would help us</h2>
<p>Five salons willing to forward their missed calls. Phone credit for real calls. A few people who grew up speaking Hindi or Marathi, to listen and tell us where it sounds wrong.</p>
"""

SOURCES = f"""
<h1 class="unnumbered">Sources</h1>
<p>We read these pages on 25 and 26 December 2026. Prices change. Anything we call an estimate, a sum or a target is our own.</p>
<ol class="sources">{''.join(f'<li>{name}. <a href="{html.escape(url)}">{html.escape(url)}</a></li>' for name, url in (SOURCES_LIST[p - 1] for p in CITED))}</ol>
<p class="photos">Photographs are from Wikimedia Commons and were only cropped: <a href="https://commons.wikimedia.org/wiki/File:A_Barber_Shop_in_Koovery.jpg">cover</a>, <a href="https://commons.wikimedia.org/wiki/File:Barber_at_work,_Rajasthan_(6361058839).jpg">Rajasthan</a>, <a href="https://commons.wikimedia.org/wiki/File:Pune_WadarWadi_Area_-_Shaving_Saloon.jpg">Pune</a>, <a href="https://commons.wikimedia.org/wiki/File:A_Barbershop_in_Pushkar,_Rajasthan.jpg">Pushkar</a>, <a href="https://commons.wikimedia.org/wiki/File:India_-_Varanasi_hairdresser_shop_-_1075.jpg">Varanasi</a>. None of these shops is connected with Orvia. The text is set in Halant and Mukta, and the handwriting is Kalam; all three were drawn in India.</p>
"""

BODY = COVER + SUMMARY + PROBLEM + USERS + HIRING + CALL + CHECKS + BUILD + TODAY + EVIDENCE + OTHERS + MONEY + SAFETY + PLAN + SOURCES
