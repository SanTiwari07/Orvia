from book import *
def portfolio_pages(b):
    profiles=[
      ('Food rescue','A driver at a shared donor revises twelve boxes to ten. The agent asks which boxes belong to each rescue. It files a two-box shortfall for dispatch while the other four stay reserved.','Tie the corrected report to a specific plan version. Stop if volunteers cannot see reliable lot labels.','U01 U02 C01 C33'),
      ('Accessible mobility','A rider interrupts a cancellation to keep the ride home. The agent identifies only the morning leg. A read-only view proves the afternoon and both trips tomorrow remain booked.','A standard phone menu already handles selection. Compare clarity when a rider changes course.','U06 U09 C09 C12'),
      ('Cooperative play','Two callers help an eccentric switchkeeper, Moss, restore a town’s missing sounds. A second phone call adds the one clue the first caller could not access. The reward is audible.','Only the story can improvise. An exact solver decides the ending. A demanding two-call setup could spoil the fun.','U13 U15 C14 C17'),
      ('Freight operations','A parked driver corrects arrival to 08:14. A synthetic gate record says 08:36. The phone agent labels the 22-minute discrepancy and asks what documentation a clerk should look for.','Do not certify detention or issue invoices. Another voice product already separates event and report times.','U16 U17 C20 C37'),
      ('Training and handover','The learner hands over fourteen gift kits. A fictional rookie repeats forty. The player must catch the error and explain it. A fact card shows the repaired detail.','The smallest rehearsal. An instructor must validate transfer to a second card. Keep all live worker and safety decisions out.','U18 C21 C41 C42'),
      ('Rural service intake','A farmer switches between Hindi and English and corrects a unit. The agent keeps the original word and flags an unresolved conversion for an advisor. The caller approves the brief.','Ask a local specialist to check language. Limit to one language if needed. Never give agronomic instructions.','U19 C22 C45 C47'),
      ('Financial education','An adult opts into a clearly fictional practice call. The character pauses when asked. The learner describes how to check a doubtful message through a channel they choose independently.','No real identities or private details. Evaluate a later benign scenario. Several existing drills already cover the central idea.','U20 U27 U28 C23 C24'),
      ('Nonclinical scheduling','Two synthetic callers want an earlier appointment. One hold expires before confirmation. A server clock and a single transaction let only one person claim the opening.','Preserve existing bookings. Waitlist calling already exists and an integration needs policy review. This exceeds the budget.','U22 C27 C49 C50')]
    for n in range(2):
        text=['Each design starts from a failure in an existing workflow. Effort estimates cover one demonstration, tests and packaging before contingency. A complete entry requires the shared phone stack on page 21.','Four more ideas address different audiences. A smaller implementation does not guarantee a clearer demonstration. The two scenarios above 64 hours would need an immediate scope cut.'][n]
        top=b.page(17+n,['One action the caller can verify','Where the alternatives fall short'][n],'08    /    Innovation concepts',text,['Portfolio   /   A to D','Portfolio   /   E to H'][n])
        for i in range(n*4,n*4+4):
            d,story,test,links=profiles[i]
            y=top+(i%4)*143
            b.rule(y)
            b.rect(M,y+12,31,31,NAVY if i not in (0,1,2) else TEAL)
            b.txt(M+15.5,y+17.4,P.letters[i],'Ser',18,WHITE,'center')
            b.txt(M+44,y+9,P.names[i],'Ser',16.7,NAVY)
            b.tag(M+44,y+34,d,GRAY,8.9)
            b.txt(R,y+13,'TRACK '+str(P.tracks[i])+'   /   '+str(P.hours[i])+' H','Code',9.5,TEAL,'right')
            z=b.p(M+44,y+52,WID-44,story,'UI',10.3,14.2)
            z=b.p(M+44,z+5,WID-44,test+' '+links,'Med',9.75,13.3,GRAY)
            if z>y+138:b.issue('concept '+str(i)+' too long '+str(round(z-y,1)))
        y=top+572
        y=b.note(y+5,'The full concept guide supplies user, buyer, implementation, risks, optional scope, future use and rejected assumptions for all eight. A02')
        b.end(y)
    y=b.page(19,'What the existing code already does','09    /    Novelty audit','The clearest counterexample is an open repository containing Twilio calls and split allocation. That rules out a sweeping novelty claim. The remaining question concerns the interrupted pickup itself. C05 C32 C33','Competitive comparison   /   Second Pickup')
    y=b.table(y,['Alternative and user','Documented advantage','What this project has to prove'],rows(r'''Food Rescue Hero\nVolunteer and dispatcher\nU01 C01 C52|In-app changes, staff help, notes, flags, change tracking and partner reporting already fit the job.|A contact involving two lots needs fewer clarifications when recorded together. Compare directly with the app plus staff.
Food Rescue US\nSite coordinator\nC02 U04|App-based coordination and human support help cover rescue work and substitutions.|The driver is present but the supply changed. A shortage record should generate different follow-up.
Foodiverse\nAdministrator  C03|Manual splits assign charities based on acceptance and capacity.|Check what the volunteer sees against an earlier split. Do not redistribute donations.
MealConnect\nDonor and nonprofit  C04|An offer can include photos, details and a pickup window before nonprofit review.|A confirmed mismatch after arrival can help the partner reconcile a previous offer.
Team-DROS\nNGO and volunteer\nC05 C32 C33|The code includes real and mock Twilio calling branches and distinguishes partial from full allocations.|Demonstrate stale-call rejection, explicit labelled counts and one durable report against an immutable reservation.
RescueLens\nProgram staff  U02|A daily system classifies volunteer feedback and helps organizers prioritize it.|Test immediate reporting while someone can still inspect the labels. Never claim the system lacks other live functions.
Food Rescue Robot\nDispatch  C51|Rails models link donors, recipients, volunteers, logs and schedules.|An authorized export might work. A public data model alone does not grant access to a current schedule.'''),[26,34.5,39.5],size=9.43,pad=6.05,highlight=(5,))+13
    y=b.band(y,'The precise claim to defend','A caller can interrupt a proposed count, explicitly verify a protected second lot and leave one consistent exception for staff. Search did not establish whether an incumbent already handles this exact sequence. Describe the behavior you can demonstrate.','dark',size=10,pad=12)+9
    y=b.h3(M,y+3,WID,'What to inspect in the open repository')
    y=b.paragraph(y,'At revision 160fee6, the calling module declares a mock path near line 43. Its real path creates a call near line 216 and notes a simulated wait or mock transcription. The matching module deducts accepted servings and distinguishes partial and full allocation at lines 70-98. These are code observations. No NGO was called. C32 C33',size=9.92)+10
    y=b.note(y,'Also compare FreeMeals for caller-side discovery and AidStrand for rescue coordination. C06 C36')
    b.end(y)
    y=b.page(20,'Strong substitutes for both finalists','09    /    Novelty audit','A substitute can be an existing menu, a person or a game on another device. The public material supports the listed capabilities. Capability gaps remain hypotheses until tested.','Competition   /   Mobility and cooperative play')
    y=b.h3(M,y,WID,'Keep My Return   /   familiar action, stricter proof')
    y=b.table(y,['Alternative','What already works or is advertised','Test the proposed difference'],rows(r'''Access-A-Ride  C12|An IVR identifies a trip by letter and confirms cancellation.|Can callers repair a changing request with equal precision and less doubt?
Spare AI Voice  C08|Booking, confirmations and caregiver questions for transit callers.|Check whether both legs are named after an interruption.
TripMaster IVA  C09|Spoken scheduling, cancellation and status tied to operations.|Make a changed version refuse a stale confirmation.
UniBook Frankie  C10|Booking, cancellation and dispatch integration for riders.|Separate “keep my return” from “cancel my return.”
Replicant  C11|A vendor case describes status and cancellation at NJ TRANSIT.|Show a row-level audit instead of assuming a scale advantage.
RidePilot  C13|An open scheduling stack documents Postgres and PostGIS.|Build reproducible fixtures without access to a live carrier.'''),[25,38,37],size=9.3,lh=11.8,pad=5.4)+17
    y=b.h3(M,y,WID,'The Third Bell   /   both partners must be useful')
    y=b.table(y,['Alternative','What already works or is described','Test the proposed difference'],rows(r'''Crossed Line  C14|Interruptible phone drama, remembered state and multiple characters.|Require a fact supplied by a different role.
CHRONOS-9  C16|Persistent switchboard choices, callbacks and keypad puzzles.|Show what one partner alone cannot solve.
Tick Tock  C17|Two devices provide incomplete information to collaborating players.|Convey both roles through sequential telephone calls.
Twilio hotline  C18|A C# phone tree already makes a playable escape room.|Accept a spoken paraphrase and react in character.
Evidence 111  C34|Branching audio fiction uses swipe choices and immersive sound.|Support labelled cues, replay and no mandatory screen action.
The Owl Job  C35|Sound and a voice-activated hint character drive puzzles.|Make role permissions persist across callers.'''),[25,38,37],size=9.3,lh=11.8,pad=5.4)+13
    y=b.note(y,'The attached comparison matrix covers at least five alternatives per concept, including the five lower-ranked options. Lack of public documentation is not evidence that a competitor lacks a feature.')
    b.end(y)
    y=b.page(21,'How the call becomes a verified action','10    /    Technology integration','A real inbound call and a real state change are the center of the prototype. Use invented operating records so a reviewer can challenge the behavior without touching anyone’s actual service.','The smallest credible system')
    y=b.steps(y,[('1   Telephone','Signed webhook, disclosure and keypad consent.'),('2   Relay','Twilio converts audio to events and text to speech.'),('3   FastAPI','Validate the session. Extract a proposal in a new turn.'),('4   Rules','Compare with the stored plan. Ask for anything missing.')],89)+10
    y=b.steps(y,[('5   Readback','Server builds a short sentence from known fields.'),('6   Confirm','Only accept the current request after playback.'),('7   SQLite','In one transaction, re-check state and save the result.'),('8   Proof','Read the receipt. Refresh one case on a browser view.')],89)+11
    y=b.note(y,'Flow for action agents A and B. C replaces the readback and filing step with the character’s reply and a permitted puzzle transition. The story engine still owns the outcome. T01 T02 T03 T16 T21 T23')+16
    y=b.h3(M,y,WID,'Minimum implementation')
    y=b.items(y,[('AI role','Use a supported structured-output text model such as Gemini 3.1 Flash-Lite if available. Parse statements, uncertainty and self-corrections. Validate types and source words. Reject values that conflict with the plan or exceed the allowed domain. T11 T13'),('Cloud and data','One always-on web process with a mounted database, a signed voice webhook and a secure WebSocket. A small HTML view polls only a case-scoped read endpoint. Keep logs free of phone numbers, raw transcript and full prompts. T06 T19 T20'),('What to leave out','No GPU, camera, custom device, predictive model, geolocation, blockchain or distributed queue is needed to prove a correction. An ordinary phone and laptop are enough. A real deployment would add authorized data feeds and access controls.'),('Other paths','For TAC or raw audio, test event ordering and playback cancellation separately. Bidirectional Media Streams uses 8 kHz mu-law. A clear can produce marks for discarded audio, so a mark alone cannot certify that the caller heard it. T25 J31')],103,size=9.95,gap=6.6)
    y=b.band(y+11,'Starter code audit','The linked Python README refers to Gemini 2.5 Flash. The inspected server pins gemini-3.5-flash-lite at line 85 and uses a synchronous model call. No root license was visible in that snapshot. Write fresh async code or check an explicitly licensed example. T14 T15 T26 L04','warn',size=9.9,pad=12)
    b.end(y)

def strategy(b):
    y=b.page(22,'Twelve ways to challenge the idea','11    /    Multi-perspective assessment','The names identify analytical prompts from the brief. The judgments are ours. None of these individuals was consulted or is being quoted.','Three finalists   /   twelve perspectives')
    parts=rows(r'''Peter Thiel\nDifference|Protect the next pickup, whose owner is absent.|Prove the spared leg after a repair.|Both callers have necessary information.
Alex Karp\nInstitutions|Dispatch owns the report. The recipient sets capacity.|The operator owns trip continuity.|A host should support both players.
Warren Buffett\nEconomics|Value fewer follow-up minutes after review cost.|Benchmark against the agency’s existing menu.|Compare host fees to call and writing costs.
Elon Musk\nFirst principles|One plan, one observation and one transaction.|Change one ID. Read both legs back.|Six orders and two clues are enough.
Jeff Bezos\nCustomer need|Distinguish all visible stock from my boxes.|Give me confidence I can get home.|Let me help without a sighted partner.
Steve Jobs\nSimplicity|Say “six here, four reserved.”|Name the trip home last.|Let “again” replay one clue.
Jensen Huang\nComputing|Interpret the words once. Verify totals in code.|Resolve references with AI. Apply policy in code.|Permit only known facts in improvised lines.
Charlie Munger\nFailure|The app already wins on simple edits.|An IVR may be clearer and safer.|A single-player shortcut ruins cooperation.
Naval Ravikant\nLeverage|Reuse correction tests across donor systems.|Reuse a paired-leg test kit.|Reuse the solver with original new sounds.
Satya Nadella\nAdoption|Use a permitted manifest and staff inbox.|Start in a scheduler sandbox.|Give the host an accessible join route.
Ray Dalio\nExternal forces|Test repeat exceptions at busy sites.|Local cutoffs and no-show rules vary.|Calling costs can limit a group’s access.
Brian Chesky\nExperience|Normalize correcting a mistake politely.|State what is still booked.|Let Moss admit a mistake and play the reward.''')
    y=b.table(y,['Perspective','A   Second Pickup','B   Keep My Return','C   The Third Bell'],parts,[23,27,25,25],size=9.15,lh=11.8,pad=5.35)+13
    y=b.band(y,'Consolidated reading','A combines a visible technical challenge with an overlooked second stakeholder. B is easier to switch to but competes with mature systems. C is the boldest creative idea, with the tightest schedule. The attachment expands all 96 judgments.','light',size=10,pad=11)
    b.end(y)
    y=b.page(23,'Objections worth rehearsing','12    /    Judge-oriented stress test','These are the five hardest objections to each finalist. The separate stress-test table answers 14 questions for each of the eight candidates, including demand, adoption and compliance.','Red-team review')
    sets=[('A    Second Pickup',[
    ('“The app does this.”','Use it for one number. Test whether two linked counts and a correction reduce repeat work. U01 C01'),
    ('“Are there many cases?”','Unknown. Ask for a month of anonymous exception counts before making a frequency claim. U02'),
    ('“Food split by AI exists.”','Agreed. The claim concerns an interrupted report against a separate reservation. C32 C33'),
    ('“Why trust the model?”','It cannot allocate. Require observed labels, matching quantities, fresh confirmation and a current plan.'),
    ('“Who receives the report?”','An actual demo queue receives it. Real staff and a live integration remain unconfirmed.')]),
    ('B    Keep My Return',[
    ('“An IVR selects a ride.”','Use its letter-based selection as the baseline. Test a mid-sentence reversal. C12'),
    ('“How common is this error?”','No such claim. Totals are calls across tasks. Wrong-leg frequency is unknown. U07 A01'),
    ('“Why this cutoff?”','A dated policy motivates the example. Use a fictional clock and route exceptions to staff. U06'),
    ('“What if I am late?”','Make no automated change or penalty. Show an unresolved request for a person.'),
    ('“Is an agency connected?”','No. Prove that three untouched synthetic rows remain intact. Assess adoption separately.')]),
    ('C    The Third Bell',[
    ('“Another phone mystery?”','Both roles have insufficient facts individually. Show the solver and two role-specific calls. C14 C17'),
    ('“Can one judge play?”','Yes. Let the reviewer take both roles successively or choose a clearly marked practice partner.'),
    ('“What if I miss a sound?”','Name every cue, accept replay and offer text equivalents. Test with intended players. U14'),
    ('“Can the model cheat?”','Limit it to authorized reactions. Reveal a fact only through a valid transition in the room.'),
    ('“Will people return?”','Unknown. Measure voluntary returns separately from the second call required by the script.')])]
    for no,(title,body) in enumerate(sets):
        y=b.h3(M,y,WID,title,12.3)
        y=b.items(y,body,147,size=9.55,gap=4.25,lh=12.1)+13
    b.end(y-10)
    y=b.page(24,'A lead that depends on the evidence','13    /    Weighted decision analysis','Each mark is 1-10. Multiply it by the column weight, divide by ten and sum the eight results. This is a participant decision model, separate from the official rubric. It cannot predict a win. A02','Team model   /   100 points')
    head=['Candidate','Fit','Pain','New','Demo','Build','Tech','Use','Safe','Total']
    d=[['Weight']+[str(x)+'%' for x in P.weights]+['100%']]
    for i in P.rank():
        d.append([P.letters[i]+'  '+P.names[i],*map(str,P.rates[i]),f'{P.score(P.rates[i]):.1f}'])
    y=b.table(y,head,d,[26,7,7.4,7.5,8.9,8.7,8.4,7.1,8,11],size=9.2,pad=4.85,lh=12.7,highlight=(2,),minrow=27,aligns=['left']+['center']*9)+10
    y=b.note(y,'Fit = official alignment. Pain = evidence and significance. New = differentiation. Demo = clarity. Build = feasibility. Tech = engineering credibility. Use = adoption. Safe = reliability, privacy and compliance.')+16
    y=b.h3(M,y,WID,'Why the leaders score this way')
    y=b.items(y,[('A    85.5','Strong fit and a ten-point demo. The 8 for evidence reflects a documented split risk without an incident rate. The 9 for engineering rests on stale-result handling and one atomic write. Integration uncertainty limits adoption to 7. U01 U02'),('B    81.5','The policy and workflow are clear. A small fixture is feasible. Existing IVR selection and voice vendors lower originality to 6. Real-world cancellation and identity risks lower trust to 6. U06 C08 C12'),('C    80.5','Distinct roles and the missing sound are memorable. The build depends on pacing and reliable re-entry. A 5 for adoption reflects the lack of return behavior or buyer evidence. U13 C17')],79,size=9.98,gap=6.7)
    y=b.band(y+10,'Check the arithmetic','A earns 18 + 12 + 12 + 15 + 12 + 9 + 3.5 + 4 = 85.5. The attached rationale table explains all 64 marks. The offline calculator lets the team revise both marks and weights.','dark',size=10,pad=12)
    b.end(y)
    y=b.page(25,'How the ranking can change','13    /    Weighted decision analysis','A survives small changes in priorities. The order of B and C is less stable. A genuine failure of the problem hypothesis matters more than fine-tuning the weights. A03','Sensitivity and counterexample')
    y=b.nums(y,[('56 of 56','A leads after a 5-point transfer'),('2.5 to 5.0','Range of A’s lead, in points'),('38 / 9 / 9','B leads C / tied / C leads B')])+15
    y=b.paragraph(y,'Move five percentage points from each criterion to each other criterion once. All 8 × 7 directed changes preserve a 100% total and nonnegative weights. Marks stay fixed. This test does not model simultaneous errors in multiple assumptions.',size=10.15)+13
    y=b.band(y,'A plausible reversal','If no reliable split workflow exists, change A’s fit from 9 to 8, evidence from 8 to 6, innovation from 8 to 7, demo from 10 to 9 and adoption from 7 to 5. Its score becomes 76.5. B leads with 81.5. These changes are an explicit stress scenario.','warn',size=10.05,pad=12)+16
    y=b.h3(M,y,WID,'The event criteria can favor a different runner-up')
    table=[]
    for i in sorted(range(8),key=lambda x:(-sum(P.shadow[x]),tuple(-k for k in P.shadow[x]))):
        table.append([P.names[i],*map(str,P.shadow[i]),f'{2*sum(P.shadow[i])}',P.traits[i][0],P.traits[i][1]])
    y=b.table(y,['Project','Tech','Design','Impact','Idea','Pitch','/100','Evidence','Risk'],table,[23,7.9,10,10,8,8,8.1,13,12],size=9.1,lh=11.6,pad=4.6,highlight=(1,),aligns=['left']+['center']*8)+10
    y=b.note(y,'Independent illustrative marks, each weighted 20%. Tech means implementation. Pitch means presentation. These are unobserved outcomes, not judge scores. Evidence confidence refers to the workflow and risk to delivery. H02')+14
    y=b.pair(y,('Best and most practical','A is first. B is the sole backup because most of the call, confirmation and audit code can be reused. E is the lowest-stakes, smallest rehearsal at 47 hours.'),('Boldest and weakest','C is the dark horse, most differentiated and highest creative upside at high delivery risk. Avoid H. The voice waitlist already has close substitutes and a difficult adoption path. C27'),size=9.75)
    b.end(y)


