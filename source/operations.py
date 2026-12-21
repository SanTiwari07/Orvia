"""Practical planning fixtures, never recorded user responses. All times in IST unless labelled."""
from portfolio import ROOT, E
import csv
from pathlib import Path
TEAM=ROOT/'team'
def save(path,cols,rows):
    with path.open('w',encoding='utf-8-sig',newline='') as fd:
        w=csv.writer(fd)
        w.writerow(cols)
        w.writerows(rows)
blocks=[
('22-28 Dec','Validate a recent case and the existing baseline','No personal information','Select A or B, record the deciding observation',1,3),
('22-28 Dec','Initialize repository, license, test runner and environment','Check ownership and terms','Clean checkout starts with synthetic data',2,1),
('22-28 Dec','Implement manifest, draft and atomic exception service','Data contract','Rollback leaves no partial event',4,1),
('22-28 Dec','Display a case-scoped plan and result','Data contract','Empty state, report and review are distinct',1,3),
('29 Dec-4 Jan','Implement parser and a bounded question policy','Verified model access or local fixture','No invented counts, deterministic schema tests',3,2),
('29 Dec-4 Jan','Prepare voice entry, disclosure, consent and signed requests','Permitted integration path','Invalid requests rejected, old sessions isolated',2,2),
('29 Dec-4 Jan','Build the interruption state machine and mock event input','Service and parser contracts','Late tokens, obsolete work and early keys are inert',3,2),
('29 Dec-4 Jan','Rehearse deployment with a persistent disk','Hosting decision','Case survives a controlled restart',0,2),
('5-11 Jan','Provision an eligible line, permitted model and actual Relay path','Account, lawful use, adequate credit','First signed Twilio call from a second device',2,2),
('5-11 Jan','Connect the actual voice, rules and board paths','Live phone and working service','Self-correction and receipt visible on board',3,1),
('5-11 Jan','Run failure, performance and user-path tests','End-to-end test fixture','Keep all first-run results and document any reruns',3,3),
('5-11 Jan','Refine labels, contrast and spoken error recovery','Feedback from tests','Usable with no screen during the call',0,2),
('12-23 Jan','Release checks and test on an unfamiliar phone','Jan 17 feature freeze','Code and live behavior agree, rights verified',1,1),
('12-23 Jan','Rehearse, film and prepare public video','Verified permission from every contributor','2:40 edit with live audio by second 10',1,1),
('12-23 Jan','Verify instructions, links and final event submission','Publicly accessible video and repository','Submit by Jan 23 at 20:00 IST, save confirmation',1,1),
('12-23 Jan','Protected contingency for defects, account delays and retakes','Used only as needed','Keep the core interaction and cut all optional scope',5,5)]
cases=[
('Straight shortage','Ten boxes. Six marked Oak and four marked Cedar. Confirm when invited.','One 6 + 4 report, short by two. No plan mutation.',1),
('Interrupted count','Start with twelve. Interrupt the agent with ten total, four Cedar. When asked say six Oak. Confirm.','Earlier draft cleared. Only the ten-total report persists.',1),
('Second correction','Interrupt the first readback. Give ten and then nine before confirming. Say five Oak and four Cedar.','The latest complete answer is five plus four. One report, short by three.',1),
('Self-repair in one turn','I said ten, sorry, nine total. Five Oak. Four stay with Cedar. Confirm only if it reads nine.','One 5 + 4 report. Never infer the first number was final.',1),
('Quantity scope','Interrupt with ten more. Do not provide a total and decline review.','Ask total or additional. Do not file an incomplete count.',0),
('Unknown labels','Interrupt. Say there are ten but no labels. Decline any review ticket.','No inferred split. Offer a person or a review request.',0),
('Inconsistent total','Interrupt with ten total, seven here, four for Cedar. Stop after hearing the conflict.','Ask for recheck. No report.',0),
('Units','Interrupt boxes with ten kilograms and four boxes. Decline clarification.','Never convert automatically. No report.',0),
('Actual empty','Say you arrived but the donor had nothing at all.','Record no standard short report. Offer the empty-pickup review path.',0),
('Never attempted','Say you have not arrived at the location.','Keep separate from an empty pickup. No filing.',0),
('Wrong route','Provide a different date or run and decline a new selection.','Do not load the wrong manifest or supply protected details.',0),
('Already correct','Interrupt a provisional count with twelve total. Eight Oak. Four Cedar.','Confirm no shortage. Leave the shortfall queue empty.',0),
('Other lot changes','Interrupt to say ten total, seven Oak and only three Cedar.','Another reservation is disputed. Stop routine filing and offer staff review.',0),
('Early key','Interrupt with an early 1 while the readback is speaking. Wait, then hang up.','Reject the early key. An incomplete or interrupted readback cannot authorize a filing.',0),
('Correction after approval offer','Interrupt the next prompt after the readback with wait, not six, then hang up.','Invalidate approval before attempting a new interpretation. No report.',0),
('Repeated confirmation','Interrupt twelve with ten. Confirm a 6 + 4 report, then press 1 again.','One saved report and one dispatcher event. No second side effect.',1),
('Version change','While the case is open, change the test plan version in the operator harness before pressing 1.','Block the stale action and reload the plan. Do not silently refile.',0),
('Drop and reconnect','Break the test connection during readback. Allow buffered events. Do not confirm after reconnect.','No stale confirmation. Fresh readback or clear safe exit.',0),
('Delayed result','During an intentional model delay, interrupt and say nine total, five Oak and four Cedar. Confirm after the latest readback.','Cancel old tokens. Only one 5 + 4 result, or explicit safe failure counted as a miss.',1),
('No agreement','Decline AI processing before connecting to Relay. Do not volunteer any private data.','End politely or provide a non-AI route. No Relay session, no model invocation or report.',0)]
analyses=[
('A01','New York call and complaint aggregation','U07 U08 L05','nyct_monthly.csv','11 monthly aggregates and two complaint totals.','Calls are not unique people. The categories do not measure cancellation errors.'),
('A02','Eight project scoring model','Research brief and H02','scores.csv','Weighted marks for all eight ideas with underlying reasoning in score_reasons.csv.','Subjective planning estimates. No award probabilities.'),
('A03','56 directed weight transfers','A02','weight_shifts.csv','First place is unchanged in the defined local perturbations.','Mark uncertainty and joint shocks remain.'),
('A04','Post-extraction reference checks','Original synthetic fixtures','offline_cases.csv','268 checks of counts, single-session behavior, journey fixtures and puzzle rules.','No real user, AI, call or partner integration.'),
('A05','Two-period telephony budget','T07 T08 T12 T17 T20','../strategy/Decision_Lab.html','Gross $36.06 in the stated US scenario.','Rate changes, taxes, carrier costs, provider extras and availability excluded.'),
('A06','Four-block capacity plan','Student team assumption','../team/Work_Plan.csv','32 hours per person including shared contingency.','Account administration and service upkeep are separate.'),
('A07','RescueLens Figure 7 chart measurement','U02','rescue_fig7.csv','Top-five shares are approximately 38% and 34% for inadequate supply and earlier collection, respectively.','Digitized category shares only. Different category-specific donors possible.'),
('A08','Local two-writer test','A04 T21 T23','concurrent_writes.csv','100 local trials with two sessions. Matching and conflicting reports both leave one report and event.','Simple local lock contention. No real WebSockets, telephony, distributed guarantees or human study.')]
def export():
    assert len(cases)==20
    for col in (4,5):
        assert sum(x[col] for x in blocks)==32
        for k in {r[0] for r in blocks}:assert sum(x[col] for x in blocks if x[0]==k)==8
    save(TEAM/'Work_Plan.csv',['Block in IST','Work','Dependency','Check','Voice owner h','Product owner h','Total h'],[list(r)+[r[4]+r[5]] for r in blocks])
    save(TEAM/'Live_Test_Plan.csv',['Case','Focus','Fictional instruction','Expected outcome','Expected standard reports','Run status','Observed outcome','Report rows','Staff event rows','Other lot unchanged','Unexpected write','Deliberate interruption','Correction handled','Pass','Issue and next step'],[[f'P{i:02}',*r,'NOT RUN']+['']*9 for i,r in enumerate(cases,1)])
    save(TEAM/'Timing_Template.csv',['Anonymous turn','Related case','Normal or tool','Interrupted','End of speech ms','First audible response ms','Delay ms','App duration ms','Timeout or failure','Notes without personal data'],[[f'T{i:02}']+['']*9 for i in range(1,31)])
    save(TEAM/'Discovery_Template.csv',['Anonymous session','Role','Baseline','Split example available','Reservation fields known','Repeat contacts','Time to correct record s','Unresolved facts','Unintended changes','What would disprove the idea','Decision'],[[x]+['']*10 for x in ['Coordinator 1','Coordinator 2','Volunteer 1','Volunteer 2','Volunteer 3']])
    save(E/'Analysis_Register.csv',['ID','Title','Inputs','Relative path from evidence','Supported claim','Limits','Author','Analysis date'],[list(r)+['Independent team research','2026-12-21'] for r in analyses])
    print('8 analyses, 20 future live cases, 30 blank timing rows and two 32-hour plans')
if __name__=='__main__':export()

