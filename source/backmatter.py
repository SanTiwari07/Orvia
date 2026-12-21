from book import *
def shortdate(s):
    if len(s)<=16:return s
    if 'revised' in s:return 'rev. 2025-10-30'
    if 'updated 2026' in s:return 'upd. 2026-12-11'
    if 'updated monthly' in s:return 'monthly'
    if '2020-08-03' in s:return '2020-08-03'
    m=re.search(r'\d{4}-\d\d-\d\d',s)
    if m:return m[0]
    return s[:20]
def pub(k,v):
    title=v['publisher'].replace(' / public X mirror',' · X copy').replace(' / LinkedIn',' · LinkedIn').replace(' / GitHub',' · GitHub').replace('Devpost / project authors','Devpost · project page').replace('Twilio / ','Twilio · ').replace(' / ',' · ')
    replacements={'U29':'Food Bank · Central & Northeast Missouri','U11':'Disability Rights Education & Defense Fund','U13':'ACM ASSETS · author copy','U14':'RNIB','U27':'University of Groningen','J23':'Twilio Investor Relations','H01':'Devpost · Twilio','L01':'Twilio · Legal'}
    return replacements.get(k,title)
def source_pages(b):
    parts=[
      ('Event, organizer and panel','H covers rules and replies, O covers the organizations and J covers the public panel. Click any row to open the reviewed source. All public sources were accessed on 21 December 2026.'),
      ('Public posts, awards and projects','J includes dated public X copies. The source register supplies the original post links for comparison. W identifies other contests and winners. C covers product and project precedents.'),
      ('Alternatives and technical notes','C includes product pages, code and case studies. T identifies technical documentation and inspected examples. A project author’s description is not an independent test.'),
      ('Technology, field research and terms','T covers implementation. U includes workflow documents, academic studies, government data and anecdotes. L covers terms and policy. Open the evidence before reusing any data.')]
    chunks=[list(sources.items())[k:k+46] for k in range(0,len(sources),46)]
    assert list(map(len,chunks))==[46,46,46,46]
    for k,(title,sub) in enumerate(parts):
        y=b.page(41+k,title,'18    /    Source register',sub,'Public sources   /   '+str(1+k*46).zfill(3)+' to '+str(46*(k+1)).zfill(3))
        top=y-5
        rh=23.85
        for i,(key,v) in enumerate(chunks[k]):
            x=M+(i//23)*(HALF+G)
            y=top+rh*(i%23)
            b.rule(y,x,HALF)
            b.txt(x+1,y+4,key,'Code',9.05,TEAL)
            b.fit(x+28,y+2.35,v['short'],HALF-29,'Med',9.5,NAVY,minimum=8.7)
            b.fit(x+28,y+13.3,pub(key,v)+'    /    '+shortdate(v['published']),HALF-29,'UI',7.77,GRAY,minimum=6.85)
            b.link(key,x,y+.3,HALF,rh-.7)
        y=top+23*rh+9
        if k==0:
            t='These are short labels. The embedded source register supplies the exact title or a descriptive post label, publisher, dates, URL, claim and limitation. The searchable HTML version is in the evidence folder.'
        elif k==1:
            t='The attached public_conversations.csv separates nine X items, six LinkedIn posts and seven Devpost replies from our interpretation. No private messages or private Discord histories were accessed.'
        elif k==2:
            t='Technical pages change. The team should verify current prices, provider access, licenses, model IDs and consent settings before the first live call. The full register notes known retrieval and login limits.'
        else:
            t='Local analysis   A01 transit aggregation   A02 scores   A03 sensitivity   A04 offline cases   A05 costs   A06 schedule   A07 donor concentration   A08 concurrent writes. Select an ID to jump to the analysis.'
        y=b.note(y,t,size=9.1)
        b.end(y)
def checklist(b):
    y=b.page(45,'What still needs to be true','19    /    Verification checklist','The research can support a build decision. Live access, rights, customer evidence and call quality must still be established by the team. P0 items can block the entry.','Final checks   /   21 December 2026')
    y=b.h3(M,y,WID,'Before registration')
    y=b.paragraph(y,'Read the current rules and check every entrant, membership, majority, geography, support conflicts, representative and ownership. Confirm Track 1, an approved voice path, the pass/fail gate and five equally weighted criteria. H01 H02',size=10.35)+13
    y=b.h3(M,y,WID,'Before development')
    y=b.paragraph(y,'Validate the two-lot workflow and data access. Confirm credit, provisioning, applicable terms, model access and a live phone route. Pick the primary or the backup. Freeze the single use case, consent flow and acceptance tests. H03 L01',size=10.35)+13
    y=b.h3(M,y,WID,'Before presentation')
    y=b.paragraph(y,'Test from an unfamiliar phone, exercise failure cases, inspect saved state and rehearse the objections. Review all rights and English materials. From a clean device, open the public video, clone the licensed repository and verify the submitted version and number. Keep access funded. H02',size=10.35)+15
    y=b.table(y,['Claim or assumption','Status on Dec 21','Evidence still needed','Priority'],rows(r'''Dates, tracks and rubric|Published  H02|Recheck amendments and Devpost before entry.|P0
Team is eligible|Unverified|Member review, authority and rights log.|P0
Real phone and permitted use|Unverified|Answer on terms, consent record, funded line and call from another device. L01|P0
Repeated two-lot problem|Partial  U01 U02|Anonymized example, reliable labels, owner and current baseline.|P0
Correction is safe|Local only  A04|Recorded outcomes for live interruption, retry, failure and race tests.|P0
Call improves the workflow|Hypothesis|Compare complete reports, time, follow-ups and errors versus app plus staff.|P1
Panel alignment|Inferred  H01|Follow the published rubric. No endorsement or scoring preference inferred from a post.|P1
Price and adoption|Unverified  A05|Operator cost and integration estimates, permission and buyer feedback.|P2'''),[26,22,41,11],size=9.43,lh=12.1,pad=5.1,highlight=(4,))+14
    y=b.band(y,'Team call','Build Second Pickup if the reservation is real and visible. Otherwise use Keep My Return. Prove one correction on a real call and show exactly what stayed unchanged.','dark',size=10.35,pad=12)
    b.end(y)

