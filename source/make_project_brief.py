"""Build the Switchboard configurable voice agent project brief."""

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, Paragraph,
                                Spacer, PageBreak, Table, TableStyle, Flowable,
                                KeepTogether)


OUT = "output/pdf/Configurable_Voice_Agent_Project_Brief.pdf"
INK = colors.HexColor("#18343d")
NAVY = colors.HexColor("#102d37")
TEAL = colors.HexColor("#087360")
MINT = colors.HexColor("#dceee8")
ORANGE = colors.HexColor("#c4613b")
PALE = colors.HexColor("#f8f7f2")
MUTED = colors.HexColor("#64777b")
LINE = colors.HexColor("#cbd8d5")


class Diagram(Flowable):
    def __init__(self, kind, width=174*mm, height=43*mm):
        super().__init__()
        self.kind, self.width, self.height = kind, width, height

    def wrap(self, availWidth, availHeight):
        self.width = min(self.width, availWidth)
        return self.width, self.height

    def box(self, x, y, w, h, title, sub="", fill=MINT, title_color=INK):
        c = self.canv
        c.setFillColor(fill); c.setStrokeColor(LINE)
        c.roundRect(x, y, w, h, 6, fill=1, stroke=1)
        c.setFillColor(title_color); c.setFont("Helvetica-Bold", 8.4)
        c.drawCentredString(x+w/2, y+h/2+3 if sub else y+h/2-3, title)
        if sub:
            c.setFillColor(MUTED); c.setFont("Helvetica", 6.6)
            c.drawCentredString(x+w/2, y+h/2-8, sub)

    def arrow(self, x1, y1, x2, y2, color=ORANGE):
        c=self.canv; c.setStrokeColor(color); c.setFillColor(color); c.setLineWidth(1.5)
        c.line(x1,y1,x2,y2)
        c.line(x2,y2,x2-4,y2+2); c.line(x2,y2,x2-4,y2-2)

    def draw(self):
        c=self.canv; w=self.width; h=self.height
        if self.kind == "cover":
            phonew=39*mm; engx=65*mm; engw=53*mm; outx=132*mm; outw=42*mm
            ys=[h-17*mm, h/2-6*mm, 5*mm]
            for label,y in zip(["Clinic line","Dental line","Character line"],ys):
                self.box(0,y,phonew,12*mm,label,fill=colors.HexColor("#244b53"),title_color=colors.white)
                self.arrow(phonew+2,y+6*mm,engx-3,h/2)
            self.box(engx,h/2-10*mm,engw,20*mm,"Shared engine","speech · state · tools",fill=colors.HexColor("#35b798"))
            self.arrow(engx+engw+2,h/2,outx-3,h/2)
            self.box(outx,h/2-9*mm,outw,18*mm,"Useful outcome","answer / action / handoff",fill=colors.HexColor("#f1d2bd"))
        elif self.kind == "routing":
            labels=[("Incoming number","Twilio route"),("Profile lookup","tenant + version"),("Shared engine","speech + policy"),("Allowed outcome","answer / tool / handoff")]
            gap=4; bw=(w-gap*3)/4
            for i,(a,b) in enumerate(labels):
                x=i*(bw+gap); self.box(x,10,bw,26,a,b,fill=[MINT,colors.HexColor("#e8eef0"),MINT,colors.HexColor("#f7e9de")][i])
                if i<3:self.arrow(x+bw+1,23,x+bw+gap-1,23)
        elif self.kind == "architecture":
            labels=[("Phone + profile routing","number maps to isolated tenant"),("Twilio real-time speech","STT / TTS / playback events"),("Conversation manager","intent / known facts / revision"),("Policy + validation","allow list / confirmation / idempotency"),("Receipt or handoff","scoped write, or a safe human path")]
            gap=4*mm; bh=12*mm; total=len(labels)*bh+(len(labels)-1)*gap; start=(h-total)/2; bw=w-32; x=16
            for i,(a,b) in enumerate(labels):
                y=h-start-bh-i*(bh+gap)
                self.box(x,y,bw,bh,a,b,fill=[MINT,colors.HexColor("#e8eef0"),MINT,colors.HexColor("#f7e9de"),colors.HexColor("#183b44")][i],title_color=colors.white if i==4 else INK)
                if i<4:self.arrow(w/2,y-1,w/2,y-gap+1)
        elif self.kind == "correction":
            labels=[("Agent speaks","draft revision 1"),("Caller corrects",""),("Cancel old draft","revise → read back → confirm")]
            gap=8; bw=(w-gap*2)/3
            fills=[MINT,colors.HexColor("#f7e9de"),colors.HexColor("#183b44")]
            for i,(a,b) in enumerate(labels):
                x=i*(bw+gap); self.box(x,10,bw,24,a,b,fill=fills[i],title_color=colors.white if i==2 else INK)
                if i<2:self.arrow(x+bw+1,22,x+bw+gap-1,22)


styles=getSampleStyleSheet()
styles.add(ParagraphStyle(name="Eyebrow",fontName="Helvetica-Bold",fontSize=8,leading=10,textColor=TEAL,spaceAfter=4,uppercase=True))
styles.add(ParagraphStyle(name="TitleBig",fontName="Times-Bold",fontSize=29,leading=31,textColor=colors.white,spaceAfter=8))
styles.add(ParagraphStyle(name="Lead",fontName="Times-Roman",fontSize=14,leading=18,textColor=INK,spaceAfter=7))
styles.add(ParagraphStyle(name="CoverLead",fontName="Times-Roman",fontSize=14,leading=18,textColor=colors.HexColor("#d7ebe6"),spaceAfter=7))
styles.add(ParagraphStyle(name="H1x",fontName="Times-Bold",fontSize=23,leading=26,textColor=INK,spaceAfter=6))
styles.add(ParagraphStyle(name="H2x",fontName="Helvetica-Bold",fontSize=11.5,leading=14,textColor=TEAL,spaceBefore=4,spaceAfter=4))
styles.add(ParagraphStyle(name="Bodyx",fontName="Helvetica",fontSize=9.2,leading=12.2,textColor=INK,spaceAfter=4))
styles.add(ParagraphStyle(name="Smallx",fontName="Helvetica",fontSize=7.8,leading=10,textColor=MUTED,spaceAfter=3))
styles.add(ParagraphStyle(name="CardTitle",fontName="Helvetica-Bold",fontSize=10,leading=12,textColor=TEAL,spaceAfter=3))
styles.add(ParagraphStyle(name="Cell",fontName="Helvetica",fontSize=7.5,leading=9.4,textColor=INK))
styles.add(ParagraphStyle(name="CellHead",fontName="Helvetica-Bold",fontSize=7.5,leading=9.2,textColor=colors.white))
styles.add(ParagraphStyle(name="Quote",fontName="Times-Italic",fontSize=15,leading=18,textColor=TEAL,leftIndent=9,spaceBefore=5,spaceAfter=7))
styles.add(ParagraphStyle(name="CodeX",fontName="Courier",fontSize=7.4,leading=9.4,textColor=INK,backColor=colors.HexColor("#eaf1ee"),borderPadding=6,spaceBefore=3,spaceAfter=4))


def P(text, style="Bodyx"):
    return Paragraph(text, styles[style])

def bullets(items):
    return [P("• &nbsp;"+x) for x in items]

def card(title, text):
    return [P(title,"CardTitle"),P(text)]

def grid(cards, widths):
    data=[]
    for row in cards:
        data.append([Table([[p] for p in card(title,text)],colWidths=[width],style=TableStyle([
            ("BACKGROUND",(0,0),(-1,-1),colors.white),("BOX",(0,0),(-1,-1),0.5,LINE),
            ("LEFTPADDING",(0,0),(-1,-1),7),("RIGHTPADDING",(0,0),(-1,-1),7),
            ("TOPPADDING",(0,0),(-1,-1),6),("BOTTOMPADDING",(0,0),(-1,-1),5),
        ])) for title,text,width in row])
    return Table(data,colWidths=widths,style=TableStyle([("VALIGN",(0,0),(-1,-1),"TOP"),("LEFTPADDING",(0,0),(-1,-1),3),("RIGHTPADDING",(0,0),(-1,-1),3),("TOPPADDING",(0,0),(-1,-1),3),("BOTTOMPADDING",(0,0),(-1,-1),3)]))

def table(headers, rows, widths):
    data=[[P(h,"CellHead") for h in headers]]+[[P(str(x),"Cell") for x in r] for r in rows]
    t=Table(data,colWidths=widths,repeatRows=1,hAlign="LEFT")
    t.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),NAVY),("GRID",(0,0),(-1,-1),0.35,LINE),
                           ("VALIGN",(0,0),(-1,-1),"TOP"),("LEFTPADDING",(0,0),(-1,-1),5),
                           ("RIGHTPADDING",(0,0),(-1,-1),5),("TOPPADDING",(0,0),(-1,-1),4),
                           ("BOTTOMPADDING",(0,0),(-1,-1),4),
                           ("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,colors.HexColor("#edf3ef")])]))
    return t

def on_page(canvas, doc):
    canvas.saveState(); page=canvas.getPageNumber(); W,H=A4
    canvas.setFillColor(NAVY if page==1 else PALE); canvas.rect(0,0,W,H,fill=1,stroke=0)
    if page>1:
        canvas.setFillColor(TEAL); canvas.rect(18*mm,H-13*mm,7*mm,1.3*mm,fill=1,stroke=0)
        canvas.setFillColor(MUTED); canvas.setFont("Helvetica-Bold",7)
        canvas.drawRightString(W-18*mm,H-12.7*mm,"SWITCHBOARD  /  PROJECT VISION")
    canvas.setStrokeColor(LINE); canvas.line(18*mm,12*mm,W-18*mm,12*mm)
    canvas.setFillColor(MUTED); canvas.setFont("Helvetica",7)
    canvas.drawString(18*mm,8*mm,"CONFIGURABLE VOICE AGENT  /  WORKING BRIEF")
    canvas.drawRightString(W-18*mm,8*mm,f"{page:02d}")
    canvas.restoreState()

doc=BaseDocTemplate(OUT,pagesize=A4,leftMargin=18*mm,rightMargin=18*mm,topMargin=19*mm,bottomMargin=17*mm,title="Switchboard | Configurable Voice Agent Project Brief",author="Project working brief")
frame=Frame(doc.leftMargin,doc.bottomMargin,doc.width,doc.height,id="normal",leftPadding=0,rightPadding=0,topPadding=0,bottomPadding=0)
doc.addPageTemplates([PageTemplate(id="main",frames=frame,onPage=on_page)])

story=[]
# 1: Cover
story += [Spacer(1,9*mm),P("PROJECT VISION  /  VOICE AI HACKATHON","Eyebrow"),P("One voice engine.<br/>Many useful roles.","TitleBig"),P("Your idea: give each phone number a job, a personality, approved knowledge, and clear limits, while the same core system handles the call.","CoverLead"),Spacer(1,4*mm),Diagram("cover",height=56*mm),Spacer(1,5*mm),P("CONFIGURED BY NUMBER &nbsp;&nbsp; / &nbsp;&nbsp; NATURAL CONVERSATION &nbsp;&nbsp; / &nbsp;&nbsp; EXPLICIT PERMISSIONS","Eyebrow"),Spacer(1,6*mm),P("A detailed project brief based on your idea and the voice-experience challenges you shared.","CoverLead"),PageBreak()]
# 2: Product idea
story += [P("01 / THE PRODUCT IDEA","Eyebrow"),P("A configurable voice-agent platform","H1x"),P("The product is a shared engine that loads a different agent profile for each phone number. The caller experiences one focused agent at a time; the business reuses the call, conversation, and policy machinery.","Lead"),Spacer(1,3*mm),grid([[("Hospital assistance","Answers approved service questions, routes callers to the right department, and hands uncertain or urgent requests to staff.",53*mm),("Dental receptionist","Answers office FAQs, checks a synthetic calendar, and records or changes an appointment request after confirmation.",53*mm),("Biography / character line","A caller asks about a public figure or speaks with a fictional persona using a curated knowledge base.",53*mm)]],[58*mm,58*mm,58*mm]),Spacer(1,5*mm),P("The platform vision is broader than the first release. The hackathon entry should choose one track and prove one complete caller journey.","Quote"),P("Core value: businesses configure the role, facts, tone, tools, and handoff rules without rebuilding the telephone agent each time."),P("Scope note: keep hospital assistance administrative in the MVP. Do not offer diagnosis, prescriptions, or emergency triage. The celebrity direction needs authorization for any real person’s identity or imitated voice; otherwise make it a clearly labeled factual guide in its own voice.","Smallx"),PageBreak()]
# 3: Configuration
story += [P("02 / HOW CONFIGURATION WORKS","Eyebrow"),P("One number selects one profile","H1x"),Diagram("routing",height=45*mm),P("Each profile is versioned and contains both communication settings and operational authority.","Lead"),grid([[("Identity and behavior","Role name; AI disclosure; formality; warmth; verbosity; pace; vocabulary; pronunciation; supported language; service hours.",84*mm),("Knowledge and authority","Approved facts; allowed tools; restricted topics; server-enforced argument checks; confirmation rules; escalation triggers.",84*mm)]],[87*mm,87*mm]),Spacer(1,5*mm),table(["Example profile","Own knowledge","Allowed action","Boundary"],[["Dental receptionist","Dental FAQs v3","Check demo calendar; request appointment change","No diagnosis; staff handoff for clinical or uncertain requests"],["Character guide","Approved biography collection","Answer grounded questions","Own voice; no invented first-person memories"],["Clinic information","Location and service guide","Route a caller to a department","No patient-record access in the demo"]],[31*mm,42*mm,44*mm,55*mm]),PageBreak()]
# 4: Natural interaction
story += [P("03 / NATURAL INTERACTION","Eyebrow"),P("Naturalness is more than a human voice","H1x"),P("Make the whole interaction feel responsive and coherent. Voice quality, timing, memory, turn-taking, and trustworthy behavior all matter.")]
story += [grid([[("Listen and respond","Reduce silence after speech. Stream recognition and speech where supported. Acknowledge a lookup only while actually doing it. Stop playback on a true interruption; do not treat every cough or ‘hmm’ as a new instruction.",84*mm),("Remember and adapt","Retain details already supplied. Handle fragments, repetition, self-correction, and topic changes. Keep the configured role’s vocabulary and communication style consistent.",84*mm)]],[87*mm,87*mm]),Spacer(1,3*mm),grid([[("Use fillers sparingly","Avoid replying to every turn with ‘Absolutely’ or ‘I completely understand.’ Acknowledgements should fit the moment and add information.",84*mm),("Respond to emotion appropriately","If a caller is frustrated, stay calm and address the issue. Do not answer frustration with cheerful boilerplate or theatrical emotion.",84*mm)]],[87*mm,87*mm]),Spacer(1,3*mm),P("Track structured state beside the conversation: intent · values collected · source / verification status · missing details · current revision · pending action · receipt.","Quote"),Diagram("correction",height=37*mm),P("A correction invalidates stale speech and pending approval. Then the agent updates state, reads back the new version, and asks for fresh confirmation before a side effect.","Smallx"),PageBreak()]
# 5: Architecture
story += [P("04 / SYSTEM ARCHITECTURE","Eyebrow"),P("Separate conversation from authority","H1x"),P("The model helps interpret speech and propose a response or action. Deterministic server code owns tenant selection, permissions, validation, and writes.","Lead"),Diagram("architecture",height=112*mm),P("Component responsibilities","H2x"),table(["Layer","Responsibility"],[["Telephony and speech","Connection, recognition, TTS, playback events, and interruption signals."],["Conversation manager","Intent, turn state, known and missing values, corrections, and compact context."],["Persona configuration","Role, vocabulary, formality, verbosity, pace, and acknowledgement style."],["Knowledge and tools","Profile-scoped sources and only the actions that profile may request."],["Policy and execution","Server checks, authorization, confirmation, idempotency, timeout, and receipt."],["Human handoff","Escalation reason and useful summary without leaking another tenant’s data."]],[39*mm,133*mm]),P("Isolation rule: every read, write, summary, and tool request is bound to the active profile and call. The model cannot switch tenants or create permissions.","Smallx"),PageBreak()]
# 6: Demo
story += [P("05 / DEMO WALKTHROUGH","Eyebrow"),P("One call judges can understand","H1x"),P("Recommended first entry: Track 1, a dental receptionist using a synthetic calendar.","Lead")]
for n,title,desc in [(1,"Call the dental number","The configured profile answers with a short, transparent greeting."),(2,"Ask an office question","The agent answers from approved FAQs, not an ungrounded web guess."),(3,"Request an appointment change","It checks only the fictional calendar and offers an available slot."),(4,"Interrupt and correct it","Old speech stops; known details carry forward and only the corrected value changes."),(5,"Confirm once","The server validates and saves one request, then returns a receipt."),(6,"Ask outside scope","The agent avoids medical advice and offers the configured staff handoff.")]:
    story += [P(f"<b>{n} / {title}</b> &nbsp; {desc}")]
story += [Spacer(1,3*mm),table(["Before","After confirmation"],[["Dental profile / demo data<br/>09:30 booked<br/>10:00 available","One request saved<br/>10:00 appointment requested<br/>Tenant: Dental profile<br/>Receipt: demo-1042"]],[84*mm,88*mm]),Spacer(1,4*mm),P("Show the real thing: live phone audio, real Twilio path, actual saved demo record. Label the calendar and records synthetic; do not present a storyboard or prerecorded trace as a live integration.","Smallx"),PageBreak()]
# 7: Personality
story += [P("06 / PERSONALITY CONFIGURATION","Eyebrow"),P("Different behavior, same engine","H1x"),P("Configure observable conversation behavior instead of adding adjectives to a giant prompt.")]
story += [table(["Role profile","Formality","Warmth","Verbosity","Behavior"],[["Receptionist / Maya","0.7","0.8","0.3","Clear, composed, short explanations, precise dates, polite but not gushy."],["Technical support / Daniel","0.6","0.7","0.5","Patient, one diagnostic question at a time, concise recaps, precise terms."],["Character / licensed or fictional","Profile-defined","Profile-defined","Profile-defined","Distinctive voice and vocabulary; stable facts and limits."]],[34*mm,20*mm,20*mm,22*mm,76*mm]),Spacer(1,5*mm),P("Illustrative profile schema","H2x"),P("role: Dental receptionist<br/>identity: {name: Maya, disclose_ai: true}<br/>style: {formality: 0.7, warmth: 0.8, verbosity: 0.3, pace: 1.0}<br/>knowledge: [dental_faq_v3]<br/>tools: [check_demo_calendar, request_change]<br/>limits: [no_diagnosis, no_emergency_triage]<br/>escalate: [uncertainty, urgent_symptoms, tool_failure]<br/>confirm_before: [appointment_change]","CodeX"),P("The numeric settings are examples. Define what each value changes, then test whether callers notice and prefer that behavior. Character style must not override truth, identity, or authority.","Smallx"),PageBreak()]
# 8: Safety
story += [P("07 / SAFETY AND TRUST","Eyebrow"),P("Sound natural. Stay inside authority","H1x"),table(["Risk","Required behavior"],[["Unsupported or hallucinated answer","Answer from the active profile source, say what is unknown, or hand off."],["Wrong caller or tenant context","Verify identity when required; scope every read and write to the number and call."],["Misheard request","Ask a focused clarification; never infer a critical value from context alone."],["Duplicate action","Confirm meaningful side effects and use an idempotency key."],["API or model failure","State that the action is unconfirmed; offer retry or handoff; check for an existing receipt before retrying."],["Disconnect or loop","Preserve minimal safe state, bound retries, detect repetition, and offer a person or exit."],["Agent exceeds authority","Enforce allowed tools and topics in code, not only in the prompt."]],[46*mm,126*mm]),Spacer(1,4*mm),P("Keep tenant call state and knowledge separate. Use synthetic health and appointment data. Keep secrets server-side and logs minimal. Identify the agent as AI; natural conversation does not require pretending to be human.","Quote"),P("Celebrity direction: an ‘Amitabh Bachchan line’ is not a safe demo without authorization for the person’s identity and voice. Safer options are a fictional persona or a clearly labeled factual biography guide in its own voice, using sourced facts and no invented first-person memories.","Smallx"),PageBreak()]
# 9: Testing
story += [P("08 / TESTING AND MEASUREMENT","Eyebrow"),P("Measure the whole caller outcome","H1x"),P("Evaluate task success and safe recovery, not only whether the voice sounds pleasant.")]
story += [table(["Area","Measurement","Release question"],[["Latency","End of caller speech to first intelligible audio; median, p95, sample count, timeouts.","Does a simple answer feel prompt?"],["Interruption","Barge-in / playback stop delay; stale speech count.","Does obsolete output stop before confusing the caller?"],["Memory","Required values retained; redundant questions.","Does it remember the date after asking for a time?"],["Correctness","Grounded answer rate; wrong, duplicate, premature, cross-profile writes.","Can every action be traced to input and permission?"],["Recovery","Safe outcome after model, API, network, or caller error.","Retry, receipt, handoff, or clear stop?"],["Naturalness","Unnecessary repetition, filler rate, role consistency.","Does it sound like this role without pretending to be human?"],["Transparency","Disclosure and clear description of completed / uncompleted action.","Does the caller understand it is AI and what happened?"]],[27*mm,84*mm,61*mm]),Spacer(1,5*mm),grid([[("Test conditions","Different accents, speaking rates, noise, overlapping speech, acknowledgements, corrections, and supported languages.",84*mm),("Safety release gate","Zero unintended, stale, duplicate, or cross-tenant writes in the test set. Report the denominator and every failure.",84*mm)]],[87*mm,87*mm]),P("Word error rate can help diagnose speech recognition, but it does not show whether the whole task succeeded. Keep raw audio and identifying details out of public test files.","Smallx"),PageBreak()]
# 10: MVP and roadmap
story += [P("09 / HACKATHON MVP","Eyebrow"),P("Show one job, then prove reuse","H1x"),grid([[("MVP / Track 1","Dental receptionist: one inbound call, one FAQ source, one fictional calendar, one confirmed appointment request, and a safe handoff for clinical or uncertain requests.",84*mm),("Platform proof","A second profile loads different knowledge and limits through the same engine. Test that profiles cannot access each other’s data.",84*mm)]],[87*mm,87*mm]),P("Build sequence","H2x"),table(["Phase","Deliverable","Proof"],[["1 / Profiles","Number-to-profile routing and tenant isolation.","Each number loads the right config; cross-profile reads fail."],["2 / One call","FAQ plus a low-risk synthetic action.","A caller finishes one task and sees a result."],["3 / Natural turns","Structured state, interruption cancellation, and correction handling.","A correction invalidates old speech and old approval."],["4 / Trust","Confirmation, timeouts, handoff, and receipt recovery.","No false success or duplicate side effect."],["5 / Reuse","Add a second profile through configuration.","Different content / permissions without rewriting call logic."],["6 / Demo","Test from an unfamiliar phone; show one interruption and one safe failure.","Live call, saved state, honest limitations."]],[28*mm,76*mm,68*mm]),Spacer(1,4*mm),P("Leave out of the first build: real patient data, real clinic integrations, diagnosis, prescriptions, unrelated verticals, celebrity voice without authorization, and complex agent-to-agent routing.","Smallx"),PageBreak()]
# 11: decisions
story += [P("10 / DECISIONS AND NEXT STEPS","Eyebrow"),P("Keep the vision. Validate the first job.","H1x"),P("Human-like conversational behavior.<br/><b>Machine-like operational precision.</b>","Quote"),P("Decision gates","H2x")]
for n,text in [(1,"Find a receptionist or office worker who can name a repetitive call and explain what a correct result looks like."),(2,"Check that the existing phone process or website does not already solve it well enough."),(3,"Keep data synthetic and define tool permission, confirmation, handoff, and receipt."),(4,"Build the dental call first; use a second profile to prove configuration reuse and isolation."),(5,"Move toward a celebrity / character direction only with a clear Track 2 plan and rights to the identity represented.")]:
    story += [P(f"<b>{n}.</b> {text}")]
story += [Spacer(1,4*mm),table(["Open choice","Why it matters"],[["First vertical: dental, clinic admin, or another workflow?","The demo needs a specific caller and verifiable outcome."],["Track 1 practical agent or Track 2 character?","A single submission needs one clear story."],["What will profile two prove?","Different FAQs, tools, style, or all three? Keep the proof measurable."],["Who can validate the job?","A real workflow and evidence can change the recommendation."]],[67*mm,105*mm]),Spacer(1,5*mm),P("The platform is the long-term idea. The first caller journey is the proof.","Quote")]

doc.build(story)
print(OUT)
