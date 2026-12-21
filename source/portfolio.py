"""Decision inputs. All scores and estimates are analyst hypotheses, never event scores."""
from itertools import permutations,product
from collections import Counter
from pathlib import Path
import csv,json
ROOT=Path(__file__).resolve().parents[1]
E=ROOT/'evidence'
weights=(20,15,15,15,15,10,5,5)
criteria=['Official fit','Problem evidence','Differentiation','Demo clarity','Feasibility','Technical depth','Adoption','Reliability & trust']
short=['Fit','Pain','New','Demo','Build','Tech','Use','Safe']
official=['Implementation','Design','Impact','Innovation','Presentation']
names=['Second Pickup','Keep My Return','The Third Bell','Dock Clock','Relief Shift','Field Brief','Break the Script','Slot Steward']
letters="ABCDEFGH"
tracks=[1,1,2,1,2,1,2,1]
hours=[54,50,60,52,47,68,55,72]
rates=[
[9,8,8,10,8,9,7,8],
[9,9,6,9,9,8,6,6],
[9,7,9,9,7,8,5,8],
[7,8,5,7,8,7,5,6],
[8,7,7,8,8,7,6,8],
[8,7,6,8,5,7,6,5],
[8,8,5,8,7,7,5,5],
[7,8,4,7,5,8,5,4]]
shadow=[
[9,9,8,8,10],[8,9,9,6,9],[8,9,7,9,9],[7,7,7,5,7],
[7,8,7,7,8],[7,8,7,6,8],[7,8,7,5,8],[8,7,7,4,7]]
# confidence concerns public evidence of the underlying workflow. Risk and effort concern delivery.
traits=[
('Med-high','Medium','Medium','Medium','Existing products, but a meaningful gap remains'),
('High','Medium','High','Medium','Common idea with differentiated implementation potential'),
('Medium','High','Medium','High','Apparently underexplored in the searches conducted'),
('Med-high','Medium','High','Medium','Novelty not established'),
('Medium','Low-med','Med-high','Medium','Common idea with differentiated implementation potential'),
('Medium','High','High','High','Novelty not established'),
('Med-high','High','High','Medium','Saturated concept with weak differentiation'),
('High','High','High','High','Saturated concept with weak differentiation')]
verdict=[
'Build if staff can identify split loads and need a timely exception. An ordinary count edit belongs in the app.',
'Keep ready if rescue validation fails. Limit the change to one fictional leg with visible proof of everything left intact.',
'The most distinctive creative bet. Room continuity and a blind playtest matter more than adding a second puzzle.',
'Set aside. A timestamp plus a spoken account already exists. A fleet must value a discrepancy report.',
'Smallest low-stakes simulation. Keep the rehearsal rubric transparent. Its abstract payoff weakens a very short demo.',
'Hold until a local advisor can validate language and handoffs. Narrow to one language to recover time.',
'A serious problem with direct drill competitors. Training transfer and participant safety demand specialist input.',
'Avoid. A real voice waitlist already exists. Governance and integration outweigh what a synthetic slot can prove.']
why=[
['A live mid-sentence correction changes a real tool action. The app could still be quicker.',
'Volunteer instructions and a deployed study document two related failure types. Exact split exceptions remain uncounted. U01 U02',
'Another route’s stock survives an interrupted report. Manual splits and Twilio NGO calls already exist. C03 C32 C33',
'In one shot 12 becomes 10, six are reported and four remain protected. A second press produces no duplicate.',
'One synthetic manifest and one transaction fit. Phone setup, audio races and testing leave limited slack.',
'Turn epochs, explicit confirmation, stale-plan checks and one durable write show business logic beyond transcription.',
'A coordinator can review a small exception card. Sites still need a trustworthy reservation feed and owner. C01',
'An inbound report leaves the plan untouched. Poor transcription and provider data handling remain risks. L01'],
['Specific caller, clear repair and a visible effect. A conventional IVR is a strong baseline.',
'A policy and a historical audit document the failure mechanism, alongside current operational data. Its current frequency is unknown. U06 U07 U09',
'Leg isolation can distinguish the demo, although agencies already have scoped cancellations. C09 C12',
'One red outbound tile and three untouched tiles explain the result. Timing rules need extra narration.',
'One local trip table and a deterministic cutoff are easy to build. Real scheduling access is outside scope.',
'Transactional versioning and a second read verify scope. Rule logic is small relative to the voice integration.',
'A transit operator is identifiable. Procurement, accessibility, policy, identity and integration all need work. C11',
'A real wrong cancellation would be consequential. Even a sandpit needs clear boundaries and a review path. L01'],
['The NPC reacts to corrections and another call changes what it knows. Pacing is harder to tune.',
'Research supports the barriers in shared play. It does not establish demand for phone puzzles. U13 U14 U15',
'Each voice unlocks partial information. The pairing of asymmetric play with a returning phone character stood out. C14 C17 C34',
'Two calls and one solved motif are easy to hear. A slow partner switch risks losing the viewer.',
'Two roles, session recovery and accessible sound require more rehearsal than a single business action.',
'Role-limited context, replay, versioned room events and a solver create inspectable world state.',
'Clubs and event hosts are plausible channels. No observed retention, distribution partner or willingness to pay.',
'Invented settings and limited shared state reduce data risk. Room collisions and unwanted content require checks.'],
['A driver can correct a timeline by voice. A document upload still matters for settlement.',
'Industry data and a public audit establish delays and weak attribution. Demand for this reconciliation is unknown. U16 U17',
'A competing phone product already separates report and arrival time. The possible difference is a contradiction queue. C20',
'An implausible time triggers a second question and an evidence card. Rules take time to explain.',
'A single facility timezone and two fabricated records fit the budget. Document verification is excluded.',
'The timeline validator is testable, though mostly conventional interval arithmetic.',
'Fleet managers may already use freight portals and geofence apps. A parallel record needs an owner. C37 C39',
'Location and disputes are sensitive. A driver must be parked, and the tool cannot certify a claim.'],
['Conversational practice gives a character a reason to push back. The exercise can sound like a quiz.',
'Preparation, exchange and cross-checks are documented. No measured error rate for this practice fixture. U18',
'A rookie repeats one wrong detail on purpose so the player has to repair it. Handover role-play already exists. C41 C42',
'A reversed item count becomes an audible correction, then a checklist. Immediate payoff depends on delivery.',
'One controlled scene is the smallest scope. Model consistency and the coaching rubric require tests.',
'An authored fact set and evidence-based replay anchor the model. State transitions are simple.',
'Existing training meetings offer distribution. A supervisor must validate realism and fair feedback.',
'Fictional non-critical packing tasks avoid operational decisions. No worker ranking or identity store.'],
['A multilingual handoff can be natural. The final advisor action cannot be shown without a partner.',
'Government documentation establishes queues, voicemail and languages. Incomplete cases are a hypothesis. U19',
'Local language advice and callbacks exist. An explicit unresolved-field slip is a modest addition. C22 C45',
'A corrected local unit and a bilingual slip are visible. Non-speakers need subtitles and context.',
'Two languages, vocabulary and independent review exceed the base time box. One reviewed language is possible.',
'Schema validation and bilingual normalization help. Recognition and unit errors compound.',
'A staffed help desk might adopt a structured intake. No integration access or partner has been confirmed.',
'Bad conversion or accidental advice could affect livelihoods. Sensitive farm details require handling limits.'],
['A reactive character can rehearse exiting a pressure situation. Consent and debrief must fit the call.',
'Official data documents reported losses and a field experiment examined a different intervention. U20 U21 U27',
'Live or simulated scam practice already exists. An independent verification decision adds a narrow variation. C23 C24 C48',
'A caller stops a scene and explains an independent check. A successful hang-up is hard to debrief.',
'One tightly authored scene fits. Safety review, exit controls and transfer testing require care.',
'Turn-specific evidence and refusal handling are inspectable. A scripted version may be equally useful.',
'Libraries are a possible channel. Facilitator review, trust and access would be new dependencies.',
'Confusion or distress can cause harm. A visible practice label, narrow scene and stop command are essential.'],
['A phone action fits Track 1. The idea is familiar and the hard part is institutional integration.',
'Historical scheduling data establishes a workflow and adoption. It cannot isolate a voice advantage. U22',
'A matching and calling product exists. Explaining a hold race adds limited distinction. C27 C49',
'Two callers contend for one slot. Proving fairness needs more explanation than showing a booking.',
'Reliable concurrent holds, privacy and a second caller exceed the time box at planned scope.',
'Unique holds and expiration under contention yield good technical tests. Calendar APIs stay synthetic.',
'Scheduling vendors control access. A pilot requires front-desk ownership, fairness review and secure integration.',
'Clinical-adjacent scheduling, inequity and consent create the largest governance burden. Use only simulated records. L01']]
def score(row,ws=weights):
    return sum(a*b for a,b in zip(row,ws,strict=True))/10
def rank(ws=weights,table=rates):
    return sorted(range(8), key=lambda i:-score(table[i],ws))
def downshift(i,row):
    alt=list(rates)
    alt[i]=row
    return [score(r) for r in alt]
def check():
    assert len(names)==len(letters)==len(traits)==len(rates)==len(why)==len(shadow)==len(hours)==8
    assert sum(weights)==100 and all(len(x)==8 for x in rates+why)
    assert all(len(x)==5 for x in shadow)
    assert all(1<=q<=10 for r in rates+shadow for q in r)
    assert rank()[:3]==[0,1,2]
def sensitivity():
    ans=[]
    for a,b in permutations(range(8),2):
        w=list(weights)
        w[a]-=5
        w[b]+=5
        assert min(w)>=0 and sum(w)==100
        vals=[score(r,w) for r in rates]
        rr=rank(w)
        ans.append([criteria[a],criteria[b],*w,*vals,vals[rr[0]]-vals[rr[1]],' > '.join('='.join(letters[j] for j in rr if vals[j]==s) for s in sorted(set(vals),reverse=True))])
    return ans
def exports():
    check()
    rows=sensitivity()
    def write(name,values):
        with (E/name).open('w',encoding='utf-8-sig',newline='') as out:csv.writer(out).writerows(values)
    write('scores.csv',[['ID','Concept','Track',*criteria,'Team total /100',*['Indicative '+c for c in official],'Rubric scenario /100','Evidence','Risk','Saturation','Complexity','Scope h before buffer','Novelty','Verdict']]+[[letters[i],n,tracks[i],*rates[i],score(rates[i]),*shadow[i],score(shadow[i],[20]*5),*traits[i][:4],hours[i],traits[i][4],verdict[i]] for i,n in enumerate(names)])
    write('score_reasons.csv',[['ID','Name','Criterion','Weight','Score','Points','Reason']]+[[letters[i],names[i],c,weights[j],rates[i][j],rates[i][j]*weights[j]/10,why[i][j]] for i in range(8) for j,c in enumerate(criteria)])
    write('weight_shifts.csv',[['From -5 pp','To +5 pp',*criteria,*names,'Lead gap','Ordering']]+rows)
    delta=[r[11]-r[12] for r in rows]
    print([(letters[i],score(rates[i]),score(shadow[i],[20]*5)) for i in rank()])
    print('shifts',len(rows),'lead gap min/max',min(r[-2] for r in rows),max(r[-2] for r in rows),'B>C / B=C / C>B',sum(d>0 for d in delta),delta.count(0),sum(d<0 for d in delta))
    print(Counter(r[-1] for r in rows))
    print('A weaker',downshift(0,[8,6,7,9,8,9,5,8]))
if __name__=='__main__':exports()

