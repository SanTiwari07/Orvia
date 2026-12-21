from book import *
def front(b):
    b.page(1,'Twilio Voice AI Hackathon','',bg=NAVY)
    b.rect(M,46,8,13,MINT)
    b.tag(M+16,46,'COMPETITION RESEARCH    /    2026-27',MINT,10.4)
    b.txt(R,46,'21 DEC 2026','Code',10.4,DIM,'right')
    b.rule(77,clr=SLATE)
    b.txt(M,106,'Twilio Voice AI','Ser',44.5,WHITE)
    b.txt(M,162,'Hackathon','Ser',44.5,WHITE)
    b.p(M,242,WID-30,'What to build, what the judges can verify and how to prove it in one phone call.','UI',17.3,23.3,DIM)
    b.rect(M,324,WID,291,'#183B44',SLATE)
    x=M+21
    b.tag(x,345,'RECOMMENDED BUILD    /    TRACK 1',MINT,9.8)
    b.txt(x,366,'Second Pickup','Ser',27.8,WHITE)
    b.p(x,410,WID-42,'“Wait, ten boxes total. Four are labelled for the next pickup.”','It',13.6,19,WHITE)
    for j,(name,vals) in enumerate([('PLANNED',(8,4,0)),('REPORTED',(6,4,2))]):
        y=454+46*j
        b.tag(x,y+8,name,DIM,8.8)
        start=x+82
        for k in range(12):
            if (j==1 and 6<=k<8):
                b.rect(start+k*27.4,y,23.8,24.5,None,PEACH,1.1)
                b.line(start+k*27.4+3,y+21,start+k*27.4+20.5,y+3.5,PEACH,.65)
            else:
                b.rect(start+k*27.4,y,23.8,24.5,MINT if k<8 else GOLD)
        b.txt(R-24,y+2,str(sum(vals[:2])),'SerBold',15.6,WHITE,'right')
    b.txt(x,551,'6 on this route','Med',10.8,MINT)
    b.txt(x+124,551,'2 short','Med',10.8,PEACH)
    b.txt(x+208,551,'4 still reserved','Med',10.8,GOLD)
    b.p(x,579,WID-42,'Synthetic example. The volunteer reports a shortage. The original plan stays intact.','UI',9.7,12.5,DIM,maxh=26)
    b.tag(M,658,'IN THIS REPORT',MINT)
    b.p(M,679,WID,'12 named judges    /    8 ideas    /    49 alternatives    /    184 public sources','Med',11.7,15,WHITE)
    b.p(M,714,WID-15,'Prepared for a student development team. Independent research and proposed designs. No affiliation with Twilio, Devpost or the organizations discussed.','UI',10.35,14.1,DIM)
    b.rule(770,clr=SLATE)
    b.tag(M,787,'READ THE DECISION   >',MINT,9.35,2)
    b.txt(R,787,'01   /   45','Code',9.35,WHITE,'right')
    b.end(800,810)

    y=b.page(2,'Build for the second volunteer','01    /    Decision brief','A donor has ten boxes on the floor. The first volunteer expects eight. Four are already set aside for someone else. The decision is what to report before either person leaves.','Executive summary')
    y=b.nums(y,[('85.5 / 100','Team assessment'),('64 hours','Two-person planning case'),('25 Jan 2027','Deadline at 17:00 Pacific')])+18
    y=b.h3(M,y,WID,'The recommendation')
    y=b.paragraph(y,'Build *Second* *Pickup* for Track 1. An inbound caller corrects a count mid-sentence. The agent asks how many boxes are actually marked for each run, reads back six for this volunteer and four reserved, then files one confirmed shortfall. The planned eight and four remain intact. A dispatcher owns the next decision. H01 U01')+17
    y=b.band(y,'The moment to film','Start the live call by second ten. Interrupt the first readback, watch the old draft disappear, then show that a second keypress cannot create a duplicate. A stranger should be able to dial again and try a different count. H01 H02','dark')+19
    y=b.pair(y,('Why this problem','412 Food Rescue warns that another volunteer can arrive to find nothing. Its app already handles simple edits. A study at the organization separates short supply from an earlier pickup. The opening is the uncertain handoff between two planned loads. U01 U02 C01'),('The decisive unknown','Can staff identify both lots, and do these exceptions cause repeat work? Ask for a recent anonymized example, a field list and a baseline. If the app handles the case cleanly, retire the pitch. No organization has confirmed demand.'))+18
    y=b.items(y,[('One backup','Keep My Return. Change just one fictional outbound trip by voice and prove the return and tomorrow’s bookings survived. Reuse the same correction and confirmation logic. U06 C12'),('Creative contender','The Third Bell gives two callers different clues through one remembered character. It leads on originality. Two-call pacing and inclusive play need more testing. U13 C17'),('Today’s action','Check eligibility, register, request the limited $25 code and confirm telephone access. The published fulfillment pause is December 23 to January 4. Do not rely on a free trial for Relay. H02 H03 H05')],102,10.15,gap=7.3)
    y=b.note(y+9,'These are planning scores. No project has been entered, no sponsor credit has been assumed and no live telephone performance has been measured. A02 A04')
    b.end(y)
    y=b.page(3,'How to use this report','01    /    Navigation','Choose a section below. In the PDF, teal source IDs open original pages or the public copy reviewed. Local analysis IDs jump to the relevant calculation or test.','Contents and evidence standard')
    index=[(1,'Cover'),(2,'Executive summary'),(4,'Hackathon intelligence'),(7,'Organizer and sponsor analysis'),(8,'Judge intelligence'),(12,'Previous winners'),(13,'Competitive landscape'),(14,'Real-world problem discovery'),(17,'Innovation concepts'),(21,'Technology integration'),(22,'Twelve perspectives'),(23,'Judge-oriented stress test'),(24,'Weighted decision analysis'),(26,'Top three project dossiers'),(35,'Technical architecture'),(38,'Implementation roadmap'),(40,'Final recommendation'),(41,'Source register'),(45,'Verification checklist')]
    top=y
    for col,group in enumerate([index[:10],index[10:]]):
        x=M+(HALF+G)*col
        for j,(n,ttl) in enumerate(group):
            y=top+j*26.5
            b.line(x,y,x+HALF,y)
            b.txt(x,y+7,f'{n:02}','Code',10.4,TEAL)
            b.fit(x+27,y+6,ttl,HALF-29,'Med',10.65,INK,minimum=9.9)
            b.link(n,x,y+1,HALF,25)
    y=top+264+8
    y=b.band(y,'Fast route for the team','Read pages 2, 6 and 40 together. Give the builder pages 26-28 and 35-39. Use pages 8-11 and 23 to rehearse. Pages 29 and 32 start the other two dossiers. Use the PDF attachments for the full source ledger, posts, scores and test sheets.')+17
    y=b.h3(M,y,WID,'What counts as evidence')
    y=b.items(y,[('Public record','Rules outrank event tips and replies. Public posts establish interests. A repository can establish implementation details. A marketing page establishes only what the publisher describes.'),('Judgment','Scores, proposed questions, buyer hypotheses and acceptance targets are our analysis. The online search is selective. It cannot prove uniqueness or predict a judge’s reaction.'),('Planning case','Two capable students, Python plus basic web and cloud skills, four eight-hour weeks each, ordinary laptops and phones, no GPU or proprietary data. India time is a planning convenience. No geography, age or account status is assumed for eligibility.'),('Test boundary','The team has no confirmed interview, production feed or pilot. Only the stated local checks ran. Numbers in scripts are synthetic. Search cutoff and source access date are 21 December 2026.')],100,9.95,gap=6)
    b.end(y)

def event(b):
    y=b.page(4,'Work back from the deadline','02    /    Hackathon intelligence','Twilio sponsors the online competition. Devpost, Inc. administers it. The legal schedule uses Pacific time. India is 13 hours 30 minutes ahead during this window. H01 H02','Dates, eligibility and ownership')
    y=b.table(y,['Milestone','Pacific standard time','India standard time'],rows('''Open|1 Dec 2026, 09:00|1 Dec 2026, 22:30
Credit request closes|22 Jan 2027, 12:00|23 Jan 2027, 01:30
Internal submission target|23 Jan 2027, 06:30|23 Jan 2027, 20:00
Register, enter and redeem by|25 Jan 2027, 17:00|26 Jan 2027, 06:30
Judging starts under the rules|4 Feb 2027, 09:00|4 Feb 2027, 22:30
Judging ends|16 Feb 2027, 17:00|17 Feb 2027, 06:30
Winners announced|19 Feb 2027, 14:00|20 Feb 2027, 03:30'''),[39,30,31],size=9.55,pad=5.8,highlight=(4,))+9
    y=b.note(y,'The schedule widget gives 10:00 for the judging start. Use the earlier 09:00 from the rules. Keep testing access live from submission through the end. The internal target provides 58.5 hours of margin. H02 H06')+17
    y=b.h3(M,y,WID,'Eligibility is individual, even on a team')
    y=b.paragraph(y,'Each person must be of legal majority where they live. Eligible individuals, teams and existing organizations may enter. Appoint an authorized eligible representative. No fixed team-size cap was located in the reviewed rules. India is not expressly listed as an exclusion. That alone cannot establish eligibility. H02',size=10.1)+10
    y=b.paragraph(y,'Screen every member against section 3. Exclusions include prohibited jurisdictions, Brazil, Quebec, Russia, Crimea, Cuba, Iran and North Korea, sanctions, promotion entities and certain personnel, family and household ties, judges, employers, affiliates and actual or apparent conflicts. H02',size=10.1)+14
    y=b.h3(M,y,WID,'Agree on ownership before committing code')
    y=b.items(y,[('Original work','Start fresh or explain significant changes after December 1. Keep a dated log. Check prior financial or preferential support from Twilio or Devpost, contractual work, licenses and other conflicts. H02'),('Code and AI','Build on permitted open source and document your original contribution. No blanket rule on AI coding tools was located. Review provenance, permissions and generated code. The team must own its work. H02 L04'),('Rights retained','Entrants retain IP and grant a broad, perpetual worldwide sublicensable promotional, educational and marketing license. Contributor publicity rights extend through the event and three more years. Clear voices, music, images, marks and data. H02')],92,size=9.7,gap=5.6)
    b.end(y)
    y=b.page(5,'What makes an eligible entry','02    /    Hackathon intelligence','First pass the viability check for the theme and required Twilio technology. The five criteria below then carry equal weight. Each maps to 20 points in a 100-point illustration. H02 H04','The official rubric')
    y=b.table(y,['Criterion','Weight','Proof in the proposed live call'],rows('''Technological implementation|20%|Show the actual interruption, the cancelled operation and one database change. Measure turn delay.
Design|20%|Let a volunteer change their mind. Use brief turns, a fitting voice, a clear retry and a safe way out.
Potential impact|20%|Name the next volunteer. Check whether the dispatcher can act without a second call.
Innovation / idea|20%|Show how the other pickup stays protected even after the caller changes the total.
Presentation|20%|Play one complete live call, explain Twilio’s contribution and let the audience inspect the result.'''),[28,13,59],size=9.85,pad=6,highlight=(1,))+10
    y=b.note(y,'Ties follow this sequence, then a vote if still tied. The rules allow panel changes, multiple rounds, peers or automated analysis. No project should rely on reaching one particular judge. H02')+16
    y=b.h3(M,y,WID,'Package a stranger can test')
    y=b.items(y,[('Working call','Use one of four approved paths and an AI backend. Supply the project number. The rules also allow an outbound trigger for testing. Include any required credentials. Keep access unrestricted and free for reviewers throughout judging. H01 H02'),('Open repository','GitHub, GitLab or Bitbucket. Publish source, assets and reproducible instructions. Add a detectable root open-source license for your work, check the repository page, exclude keys and name third-party rights. H02 L04'),('Public video','Upload a public YouTube demonstration under three minutes. Show real operation on the intended device by second 10-15. Explain the user, outcome and Twilio role. Judges may rely solely on submitted material. H01 H02'),('Submission','Include the working link, text and testing instructions in English or with translations. Architecture diagram optional. Check that the final version shows as submitted. After close, changes require narrow organizer permission. H02')],104,size=9.88,gap=6)
    y=b.band(y+9,'Prize pool  /  US$30,000','Each track awards $7,500 and $3,000. Six $1,500 honorable mentions span both tracks. One prize per project. Entries must be substantially different. Agree on distribution. Return winner forms within ten business days of issue and check local tax obligations. H02','light',size=9.65,pad=11)
    b.end(y)
    y=b.page(6,'Get a working number early','02    /    Hackathon intelligence','The credit and the telephone line are separate dependencies. Start both while the team can still change course. No account, identity check, payment or application has been submitted.','Developer Q&A and credit access')
    y=b.band(y,'1   /   Register, then request','A registered eligible entrant may request one $25 code, first come while available. Allow three business days. Fulfillment pauses December 23 to January 4. The January 22 noon Pacific request cutoff leaves little recovery time. For India, the event specifies USD. H02 H03 H05','dark')+12
    y=b.band(y,'Copy-ready project description  /  use only if accurate','Track 1. Second Pickup uses Twilio Conversation Relay to help food-rescue volunteers report a short pickup by phone. When a caller corrects the count, it verifies which boxes belong to another pantry, reads the numbers back and files one confirmed exception in a demo dispatch queue.','light')+13
    for j,(t,k) in enumerate([('Join on Devpost','H01'),('Request credit','CREDIT'),('Office hours','CHAT'),('Jan 7 build','JAN7')]):
        x=M+j*(WID+9)/4
        b.rect(x,y,(WID-27)/4,26,WHITE,LINE)
        b.txt(x+(WID-27)/8,y+7,t,'Med',9.6,TEAL,'center')
        b.link(k,x,y,(WID-27)/4,26)
    y+=41
    y=b.items(y,[('Verification','Devpost’s credit check can involve Didit, a government ID and selfie. This is distinct from entering the event and Twilio’s own number verification. Use official flows only. An existing account must be active and in good standing. H12 H13 H14 H02'),('Upgrade','Trials run for 30 days with limited units, including 75 voice minutes. Trial routing is restricted. Relay and Agent Connect require upgrade. Okenwa describes applying the promo during upgrade before expiry. An upgraded account uses Billing > Add Funds > Promo Code. H02 H03 H08 T09 T10'),('After January 25','Dani Ratner, the event manager, distinguishes expiration of the unredeemed code from already-applied credit. Keep money for judging. Okenwa warns callers hear an error at zero. Check actual balance and number availability. H07 H08'),('Browser question','Rishab Kumar’s public reply allows a browser voice demo with clear Twilio usage. The manager also asks for a dialable number. Provide an inbound line and optional browser access. Judge numbers will not be pre-shared for SMS checks. H09 H10 H11 H12')],104,size=10.1,gap=8.6)
    y=b.note(y+10,'Event sessions in India time start Dec 21 at 19:30, Jan 7 at 20:30 for the Gemini build, Jan 13 at 10:30, Jan 18 at 19:30 and Jan 22 at 01:30. The Dec 8 recording is referenced in Discord and was not reviewed. No separate named mentor roster was verified. H03 H04')
    b.end(y)
    y=b.page(7,'Where Twilio should matter','03    /    Organizer and sponsor analysis','Use the telephone network to expose a hard interaction. If the connection cannot stop an obsolete answer, the rest of this design has little value.','Sponsor strategy and technology choice')
    y=b.pair(y,('Twilio','In May, Twilio emphasized carrying context across conversations. November announcements highlighted turn-taking, service continuity, voice quality and supervision. A reference architecture places business state outside the model. O01 O02 O04'),('Devpost','Devpost runs the contest process, collects the entry and supports evaluation. Its wider judging interviews explain why a working demonstration needs to be easy to inspect. Treat this event’s rules as decisive. H02 O05 O06'))+17
    y=b.h3(M,y,WID,'Four allowed routes')
    y=b.table(y,['Path','Twilio provides','Team responsibility and decision'],rows('''Conversation Relay|Recognition, speech synthesis, turn handling and interruptions.|Send text over a secure WebSocket. Keep tools and state in Python. First choice for this project.
Agent Connect|A way to connect agent frameworks to Twilio channels.|Useful for an existing agent or a live speech model. Kumar’s example handles call and tool events. J31
Media Streams|Raw audio over WebSockets, including a bidirectional option.|Own the audio bridge, encoding, stop behavior and model. Larger engineering and testing budget. T25
Elastic SIP Trunking|Telephone-network connectivity through SIP.|Use with an existing SIP-capable platform. Adds dependencies without helping the quantity check.'''),[23,30,47],size=9.9,pad=6.7,highlight=(1,))+10
    y=b.note(y,'The event recommends the first two routes. There is no named model vendor requirement in the reviewed rules. Twilio’s developer guide by Nathaniel Okenwa compares the four architectures. H02 H03 O03')+15
    y=b.pair(y,('Track 1   /   Voice AI Agent','A telephone agent must do something useful. A supported user correction, an observable write and a recoverable error make the value clear. The volunteer should be able to finish without seeing the screen. H01 H03'),('Track 2   /   Voice-First NPC','A distinct persona should respond to speech, improvise and, where valuable, recall prior events. The Third Bell makes remembered clues part of the puzzle. A decorative persona would add little. H01 H03'))+15
    y=b.band(y,'What the sponsor could reuse','Open a small test suite demonstrating interruption, stale results, a repeated confirmation and recovery on a real call. Publish a timing breakdown and a safe synthetic fixture. This gives another developer a concrete reason to choose the voice stack. It earns no automatic bonus.','light',size=10.15,pad=12)
    b.end(y)

