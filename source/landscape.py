from book import *
def panel_pages(b):
    configs=[
    ('Can the caller change the result?','All twelve people on these pages are confirmed on the event roster at the research cutoff. Each practice question is inferred from public work. It is not a quotation. H01 H02','Public posts, carefully attributed','The detailed advice on wiring up tools in the launch thread came from another account. Anthony’s reply expresses encouragement. Kumar’s December posts link to a real sample showing why a dashboard alone is a weak differentiator. J32 J29 J30 J31'),
    ('Can the system recover cleanly?','Evidence of a working telephone experience includes what happens after a mistake. Prepare one live failure and a short reproducible test for each technical claim. H01 H02','What the organizers actually answered','Okenwa’s public replies discuss trial expiry, depleted credit and the inability to share judges’ numbers. His 2024 dialer workshop is independently documented by Directus. The talk transcript is machine-generated. H08 H11 J25 J27 J28'),
    ('Would someone keep using it?','These leaders have spoken about supervision, context, customer outcomes or adoption. A measured improvement in one task is more persuasive than a projected market size. H01','Limits of the evidence','Singh’s 2025 judging role is separately documented. Earlier voting roles for the other eleven remain unverified. Older talks, posts and event participation show experience. They establish no private views or endorsement of these ideas. J23')]
    for k,(title,sub,closing,body) in enumerate(configs):
        y=b.page(8+k,title,'04    /    Judge intelligence',sub,f'Confirmed panel   /   {1+k*4:02} to {4+k*4:02}')
        start=y
        for j,(name,role,links,work,q,a,_,__) in enumerate(panel.judges[4*k:4*k+4]):
            yy=start+127*j
            b.rule(yy)
            b.tag(M,yy+11,f'{k*4+j+1:02}',RUST,10)
            b.txt(M+29,yy+8,name,'Ser',15.25,NAVY)
            b.fit(R,yy+12,role,243,'Med',9.2,GRAY,'right',minimum=8.9)
            cur=b.p(M+29,yy+33,WID-29,work+' '+links,'UI',10.25,13.9)
            cur=b.p(M+29,cur+6,WID-29,q,'Med',10.45,13.9,TEAL)
            b.tag(M+29,cur+5,'DEMO',RUST,8.5)
            cur=b.p(M+61,cur+3,WID-61,a,'UI',10.1,13.7)
            if cur>yy+124:b.issue(f'judge {name} over by {cur-yy-124:.1f}')
        y=b.band(start+512,closing,body,size=9.95,pad=12)
        b.end(y)
    y=b.page(11,'What to put on screen','04    /    Judge intelligence','Give every reviewer something concrete to verify. These are production notes for the team. The official scoring criteria remain the same for all reviewers. H01 H02','Judge-to-project alignment')
    content=[]
    for i,(name,role,refs,work,q,a,bb,c) in enumerate(panel.judges):
        short=['Chen','Kumar','Dellavecchia','Chresfield','Files','Kamp','Carpenter','Okenwa','Borden','O’Dower','Singh','Thompson'][i]
        r=['J01','J03','J33','J08','J09','J10','J12','O03','J15','J17','J19','J21'][i]
        content.append([short+'\n'+r,a,bb,c])
    y=b.table(y,['Judge','A   Second Pickup','B   Keep My Return','C   The Third Bell'],content,[17.2,29,27,26.8],size=9.18,lh=11.7,pad=5.4)+15
    y=b.band(y,'What we could verify on social channels','The companion brief traces nine Twitter or X items across four accounts through eight public copies and one embedded tweet. Direct X access was unavailable. Six LinkedIn posts, public event replies, talks, articles and transcripts supply other evidence. Private conversations were outside scope. J04 J13 J14 J18 J19 J24 J26','dark',size=9.7,pad=12)
    b.end(y)

def precedents(b):
    y=b.page(12,'What earlier winners made clear','05    /    Previous winners','No completed earlier edition of this exact competition was verified. These comparators share either the sponsor or the voice medium. Their awards provide examples, not a recipe.','Two comparable contests')
    y=b.h3(M,y,WID,'Twilio Challenge on DEV   /   June 2024')
    y=b.paragraph(y,'The published rules used technology, usability and user experience, accessibility and creativity. The announcement names four winners. Credits below follow the public submission bylines, which may omit collaborators. W01 W02',size=10.2)+12
    y=b.table(y,['Project and public credit','Interaction and implementation','What the submission made easy to see'],rows(r'''HealthLingo\nMohamed Ashiq Sultan\nOverall prize  W03|A multilingual WhatsApp consultation flow uses GPT-4o agents. The entry links an explanatory video.|Two people face a language barrier. The user situation explains why translation matters.
Recycling comes to WhatsApp\nAnsh Saini\nImpactful Innovators  W04|A text or picture question uses Twilio Messaging, Cloud Vision and GPT-3.5. A demonstration is linked in GitHub.|A familiar object produces an understandable answer. Try the same economy with the boxes.
Xpenser\nAmit Wani\nTwilio Times Two  W05|WhatsApp expense intake connects to a portal with Functions, Verify and Gemini. The entry links a video.|Multiple services have distinct jobs. The portal makes the effect of a message inspectable.
Dungeons and Twilio\nDanny Sebastián Díaz Padilla\nEntertaining Endeavors  W06|WhatsApp, Functions and Sync maintain an AI-led adventure with generated content. A video file is linked.|A remembered choice has an entertainment payoff. Demonstrate what the next call inherits.'''),[30,35,35],size=9.45,pad=7.1)+18
    y=b.h3(M,y,WID,'ElevenLabs worldwide hackathon   /   February 2025')
    y=b.paragraph(y,'GibberLink by Anton Pidkuiko and Boris Starkov took the global prize. Two conversational agents begin a hotel-booking exchange. They are deliberately prompted to switch to ggwave data-over-sound when they recognize another agent. The repository links a video and decoder. W07 W09',size=10.35)+9
    y=b.paragraph(y,'The published criteria included impact, technical implementation, creativity and pitches. The audible switch made the mechanism easy to recognize. For this event, let the caller cut off a stale sentence and show the affected data. W08 H02',size=10.35)+15
    y=b.band(y,'What the comparison can support','All five entries expose an interaction and its result. The transfer is a demo principle. There is no matched set of losing projects or score sheets to establish why they won. Linked recordings were assessed through project descriptions where playback was unavailable.','light',size=9.8,pad=12)
    b.end(y)
    y=b.page(13,'What public entries already do','06    /    Competitive landscape','Public project descriptions tied to this event show several well-developed patterns. This is a selected scan of visible work. It cannot establish final submission counts, ranking or implementation quality.','Current competition signals')
    y=b.table(y,['Already visible','What the team describes','Implication for this entry'],rows(r'''Food discovery\nFreeMeals  C06|A caller finds food programs with Conversation Relay and Gemini.|A food-related phone agent is already present. Show the operational exception before a delivery.
Staffing\nCovered  C07|Parallel calls help replace a home-care worker and a shared record tracks events.|Calling several people or displaying a ledger is insufficient differentiation.
Call navigation\nHold For You  C30|An agent navigates menus and transfers when a human answers.|An inbound workflow avoids the need to initiate or bridge external calls.
Structured intake\nSpeakEase AI  C31|A language model extracts fields into a server-validated structure.|Show what happens when a validly shaped result is still wrong for this plan.
Booking\nyurtSpace  C28|A business receptionist books calls. Waitlist work is described as a future step.|Avoid a general scheduler. Show how conflicting changes affect one particular record.
Fraud support\nSecond Opinion  C25|A caller describes a suspicious request and receives red flags and advice.|A rehearsal needs evidence of a later independent decision, with consent.
Phone fiction\nCrossed Line  C14\nAlibi Line  C15|Interruptible drama and questioning fictional suspects already appear in project pages.|Memory or detective role-play alone is weak. Test a puzzle requiring both players’ information.
Switchboard\nCHRONOS-9  C16|The builder describes keypad puzzles, persistent consequences and return calls.|Make two people’s contributions necessary, then let a judge test both roles independently.'''),[27.5,35.5,37],size=9.65,pad=6.8)+17
    y=b.h3(M,y,WID,'What could make the demonstration distinctive')
    y=b.pair(y,('For an action agent','Demonstrate a specific promise that survives interruption. The viewer sees what changed, what stayed intact and what the agent refused to infer.'),('For a character','Create an interaction that depends on the caller. A clue carried across two roles gives the character a practical reason to remember and react.'),size=10.1)+13
    y=b.note(y,'The field guide expands 49 comparisons, distinguishing shipped behavior, project descriptions and proposed differences. Cold Case Hotline is another useful phone-fiction comparison. C19')
    b.end(y)

def problems(b):
    y=b.page(14,'The boxes belong to two routes','07    /    Real-world problem discovery','412 Food Rescue tells volunteers that stock at the same donor may be reserved for other rescues. Taking too much can leave another volunteer empty-handed or exceed a recipient’s capacity. U01','Food rescue   /   strongest opportunity')
    y=b.steps(y,[('01   Plan','Dispatch lists the amount for each rescue.'),('02   Arrive','More than one lot may be visible at the donor.'),('03   Resolve','Use the app for a simple edit. Call when uncertain.'),('04   Report','Confirm a shortfall before the next pickup.')],85)+8
    y=b.note(y,'Steps 1-3 summarize the documented workflow. Step 4 is the proposed intervention. The examples use boxes to make the arithmetic visible. Real programs may also require measured weight. U01 U03')+17
    y=b.h3(M,y,WID,'Evidence for a narrow exception')
    y=b.items(y,[('Volunteer side','The app already prompts for amounts and supports adjustments at pickup and drop-off. Volunteers can call or text dispatch. A donor facing no stock or more than expected is told to call. Another network also provides human support. U01 U05 U30'),('Field research','RescueLens analyzed a 412 Food Rescue database covering over 200,000 trips and 14,439 written feedback entries. It distinguishes inadequate supply from someone arriving earlier and processes prior-day feedback. Comments are selective. They are not 14,439 errors. U02'),('Separate network','A Food Rescue US interview reports roughly 12,000 pickups a month and 7-12% last-minute substitutions by site. That is staffing evidence from a different network. It cannot be used to size a quantity problem. U04'),('Data distinction','A Missouri reporting guide treats an attempted pickup with no donation differently from a never-attempted pickup. That distinction is worth testing locally before choosing status codes. U29')],107,10.05,gap=7.3)
    import analyze_rescue
    shares=analyze_rescue.analyze(analyze_rescue.saved())
    b.rect(M,y+7,WID,100,WHITE,LINE)
    b.txt(M+12,y+15,'Share of comments attributed to the top five donors in each category','Bold',10.5,NAVY)
    for z,(name,col) in enumerate([('Inadequate food',TEAL),('Earlier pickup',RUST)]):
        yy=y+35+z*17
        b.txt(M+12,yy,name,'Med',9.75,INK)
        b.chartbar(M+122,yy+1,WID-192,shares[name]/100,col,8,FAINT)
        b.txt(R-15,yy-1.3,f'~{shares[name]:.0f}%','Code',10.4,col,'right')
    b.note(y+71,'Estimated from Figure 7, with donors ranked separately. These are shares of comments within each category. They cannot tell us how often rescues go wrong. Start pilot interviews at sites with repeat reports. U02 A07',M+12,WID-24,size=9.05)
    y+=108
    y=b.band(y+11,'The strongest argument against building it','The app supports a quantity edit and a call to a trained person. The proposed voice path must reduce the need to repeat a complicated explanation or prevent a wrong report. If a local dispatcher cannot show that problem, stop. C01 U01','warn',size=10.15,pad=13)
    b.end(y)
    y=b.page(15,'A return ride is a separate promise','07    /    Real-world problem discovery','An Access-A-Ride policy separates the outward and return legs. A 2008 Pennsylvania review found a different agency automatically cancelling a return after a no-show. It is a historical failure example, not a current New York allegation. U06 U09 U10','Mobility   /   public data analysis')
    with (E/'nyct_monthly.csv').open(encoding='utf-8-sig') as f: data=list(csv.DictReader(f))
    y=b.nums(y,[('7,313,437','Reservation calls received'),('6,983,275','Reservation calls picked up'),('95.49%','Picked up across 11 months')])+14
    b.rect(M,y,WID,219,WHITE,LINE)
    b.txt(M+14,y+12,'Average speed of answer','Bold',12.15,INK)
    b.txt(R-14,y+15,'SECONDS   /   JAN-NOV 2026','Code',8.75,GRAY,'right')
    xa=M+43;xb=R-48;top=y+50;bottom=y+169;step=(xb-xa)/10
    for val in [0,100,200,300,400]:
        ypos=bottom-(bottom-top)*val/400
        b.txt(xa-10,ypos-4,str(val),'Mono',8.2,GRAY,'right')
        b.line(xa,ypos,xb+15,ypos,LINE,.5)
    for j,mo in enumerate('Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov'.split()):
        b.txt(xa+step*j,bottom+7,mo,'Med',8.5,GRAY,'center')
    for s,col,xx in [('control',RUST,0),('reservations',TEAL,1)]:
        pts=[(xa+step*k,bottom-(bottom-top)*int(v[s+'_avg_speed_s'])/400) for k,v in enumerate(data)]
        for a,z in zip(pts[:-1],pts[1:]):b.line(*a,*z,col,1.8)
        for j,(a,z) in enumerate(pts):
            if xx:b.dot(a,z,2.5,col)
            else:b.rect(a-2.3,z-2.3,4.6,4.6,col)
        for k in [2,10]:
            a,z=pts[k]
            if k==2 and xx:b.txt(a,z+8,str(data[k][s+'_avg_speed_s']),'Code',9.2,col,'center')
            else:b.txt(a+8,z+(2 if xx else -12),str(data[k][s+'_avg_speed_s']),'Code',9.2,col)
    b.dot(M+23,y+201,3,TEAL);b.txt(M+33,y+196,'Reservations','Med',9.4,TEAL)
    b.rect(M+146,y+198.5,5,5,RUST);b.txt(M+159,y+196,'Transit Control','Med',9.4,RUST)
    b.txt(R-14,y+196,'MTA / NY Open Data','UI',9.1,GRAY,'right',link='U07')
    y+=229
    y=b.note(y,'U07 A01   Average answer times fell after their March peak. Control received 4,874,780 calls and answered 4,392,068. The difference between received and picked up is not a count of people, abandoned trips or avoidable delays.')+15
    y=b.pair(y,('What is measurable','Across the same months, two complaint categories list 1,776 for travel planning and 1,856 for same-day services. They cannot be joined to calls or used as a wrong-leg error rate. Uncategorized records are excluded. U08 A01'),('What to investigate','Existing IVR already selects a trip. Rider guidance describes recording and transmission errors. An online worry about cancellation adds context only. Test whether a spoken self-correction improves confidence over a scoped menu. C12 U11 U12'),size=10.15)+14
    y=b.band(y,'A defensible claim','A busy system gives the team a reason to examine the workflow. It does not prove a need for automation. The proposed demonstration proves a correct change in one fixture. Never claim to reduce waits from these data.','light',size=10.15,pad=12)
    b.end(y)
    y=b.page(16,'Who else gets left out?','07    /    Real-world problem discovery','Start with the person missing from the main transaction. A second volunteer, a returning rider and a game partner can each lose something when the first interaction looks successful.','Shared play and wider opportunity scan')
    y=b.h3(M,y,WID,'The case for a cooperative phone game')
    y=b.paragraph(y,'A mixed-vision play study interviewed ten blind adults, ran two group interviews with young people and received 140 valid responses from people with visual impairments plus 17 from sighted co-players. It describes exclusion from group play. An RNIB study involved over 500 blind and partially sighted participants. U13 U14',size=10.3)+9
    y=b.paragraph(y,'Give two players genuinely different information. Ask each to explain their contribution without a visual cue. Existing research on asymmetric roles motivates that choice. A report of a silent start in an audio game suggests testing the first seconds. Neither finding proves demand. U15 U31',size=10.3)+15
    y=b.h3(M,y,WID,'Other workflows worth screening')
    y=b.table(y,['Area','Documented opening','Reason to narrow or set aside'],rows(r'''Freight and small fleets|Drivers reported detention at 39.3% of stops in a 2023 study. U16|Time on site and payable delay differ. A phone record cannot settle a dispute. U17 C20
Manufacturing and learning|Preparation, exchange and cross-checking are distinct handover activities. U18|Practice on a harmless fictional order. Avoid live industrial or energy-system decisions. L01
Agriculture and rural services|Kisan Call Centre already supports busy-line workflows and callbacks. U19|Local terminology can be lost. Validate the gap with an advisor before adding another service. C22
Financial safety|FTC material connects calls with high-loss reports for older adults. U20 U21|A rehearsal is plausible. Real learning transfer requires careful testing. U27 U28
Healthcare operations|A study reports 14,717 acceptances from 177,311 digital offers, about 8.3%. U22|The 2018 offers were not a voice trial. A voice waitlist is already marketed. C27
Water, climate and science|CrowdHydrology tested reporting measurements by SMS. U32|A simple text can preserve a reading with fewer speech errors. No field partner is confirmed.
Government and disasters|NYC limits post-filing corrections. Preparedness plans address phone capacity. U24 U23|No agency write access is established. Do not depend on an AI line during a real emergency.
Work and daily life|A bilingual timekeeping tool exists. Some people find calls difficult. U25 U26|A phone can be a barrier itself. Give users a text or assisted alternative and test their preference.'''),[22.5,34.5,43],size=9.25,lh=11.85,pad=5.6)
    y=b.note(y+10,'For a closer comparison of each of the eight retained proposals, see the expanded field guide and the competitor matrix attached to this PDF.')
    b.end(y)


