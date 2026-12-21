"""Analytical prompts supplied by the brief, not people consulted or quoted."""
labels=[
('Peter Thiel','Differentiation','Which part is overlooked?'),
('Alex Karp','Institutions','Who owns the operational consequence?'),
('Warren Buffett','Economics','What would pay for it?'),
('Elon Musk','First principles','What is the smallest mechanism?'),
('Jeff Bezos','Customer need','What is the job at this moment?'),
('Steve Jobs','Simplicity','What should the caller hear or see?'),
('Jensen Huang','Computing','Where is inference actually needed?'),
('Charlie Munger','Inversion','What would make the idea unnecessary or unsafe?'),
('Naval Ravikant','Leverage','What can be reused at low marginal cost?'),
('Satya Nadella','Adoption','How would it enter an existing workflow?'),
('Ray Dalio','System forces','Which external conditions change the result?'),
('Brian Chesky','Experience','What makes the exchange feel trustworthy?')]
columns=[
'''Protect the next pickup, the person absent from the call.
Dispatch owns the exception. A recipient sets capacity.
Count minutes spent on repeat contacts, then subtract review cost.
One observed split, one plan and one transaction suffice.
A volunteer needs to distinguish visible stock from their own.
Say “six here, four reserved” in one breath.
Parse ambiguous words once. Check quantities in code.
No labelled split or existing app friction means no case.
Reuse a manifest adapter and correction tests across sites.
Export to the dispatcher’s inbox with the current route ID.
Volume spikes may concentrate at a few donors. Test there first.
A calm readback makes correcting yourself feel ordinary.''',
'''Prove the trip home is intact after a changed request.
An operator owns the record and service continuity.
Compare repeat confirmation calls with the agency baseline.
Update one trip ID and independently re-read both legs.
The rider wants certainty about getting home.
Name the direction, the time and the remaining ride.
Resolve references by voice. Keep cutoffs in a policy table.
If the existing IVR is clearer, ship only the regression test.
Reuse the paired-leg test across agency adapters.
Start in a scheduling sandbox with a rider advisory group.
Local cutoff and no-show rules vary by operator and date.
Speak the preserved ride last so it is easy to remember.''',
'''Each player knows a fact the other needs.
A host should support equal participation across visual access.
Test a hosted episode fee against two calls and authoring time.
Six permutations and two clues make one verifiable answer.
Both players should contribute without a sighted helper.
Name every sound and let “again” repeat just one clue.
Constrain improvisation to authorized scene facts.
If a player can skip the partner, co-operation disappears.
A reusable solver supports new original sound sets.
Hand the host a dial-in code and optional text instructions.
Call charges and cross-region access can limit group play.
Let Moss admit a mistake and pay it off with a shared motif.''',
'''Expose a mismatch between the gate log and the report.
A fleet clerk owns evidence before any payment dispute.
Value fewer missing-document contacts, never assumed fees won.
Keep three times distinct and show their sources.
A parked driver needs a record before details fade.
Ask for one conflicting time, then stop.
Parse a self-correction. Compare intervals deterministically.
A geofenced portal may already settle the same question.
Reuse a small site-log adapter and discrepancy template.
Attach to a claim portal only with carrier permission.
Different detention contracts change what counts as evidence.
Tell the driver what remains unverified without implying fault.''',
'''Make the trainee catch an intentional misunderstanding.
A trainer decides which check-back belongs in the drill.
Compare facilitator time per successful second attempt.
Seed one harmless reversed fact in one script.
A learner needs practice correcting someone politely.
One audible error and one corrected recap are enough.
Recognize equivalent phrasing, then compare the answer card.
A scripted read-through may teach the same lesson faster.
Reuse graded facts with new instructor-authored cards.
Run during an existing workshop without linking HR records.
A new packing process can invalidate the scenario.
A fallible fictional teammate lets learners practice without shame.''',
'''Keep unresolved local units visible through a handoff.
An advisor desk owns final interpretation and advice.
Count return calls avoided per complete intake.
Pair a verbatim unit with a separate reviewed interpretation.
A farmer should only need to explain the situation once.
Ask directly about one unclear term.
Use a local glossary before any model-based translation.
If field terminology varies, an automatic conversion is dangerous.
Review one glossary for many calls in a district.
Test an export with a local advisor before seeking an API.
Seasonal peaks and public language support affect need.
Repeat the original word and invite a correction without blame.''',
'''Practice the independent action after ending a conversation.
A facilitator must set consent and support boundaries.
Measure cost per learner who later chooses a safe channel.
One fictional pause followed by an independent choice.
The learner wants a way to end a pressured exchange.
Explain that this is practice and make stop immediate.
Only classify the learner’s stated verification decision.
A distressing simulation destroys the intended trust.
Share reviewed scene cards without storing identities.
An educator can run the exercise after a safety review.
Public awareness and changing fraud patterns date examples.
Praise a deliberate pause. Avoid fear, shame and surprise.''',
'''Make a losing hold visible and explain what was preserved.
The scheduler owns access and ordering policy.
Compare cost per filled slot with existing text offers.
Use one expiring claim and an atomic uniqueness constraint.
A caller needs certainty that an existing appointment remains.
Give a precise remaining time and a clear release option.
Parse accept or defer. A server clock owns expiry.
Unfair ordering or an existing calendar feature defeats it.
A reusable hold test may outlive the voice front end.
Use an approved queue and sandbox before calendar access.
Rules and availability change faster than static scripts.
Explain an expired hold gently and confirm the original time.''']
assess=[v.splitlines() for v in columns]
assert all(len(a)==len(labels)==12 for a in assess) and len(assess)==8
questions=['Is the problem real?','Is demand established?','Why should this exist?','What already solves it?','What is distinctive?','Why use AI?','Can a prototype work?','Is the design credible?','How does it fail?','What can we measure?','Who can adopt it?','Does it fit the time?','Does it fit the rules?','What will convince a technical judge?']
answers=[v.splitlines() for v in [
'''Yes. Split pickups and quantity adjustments appear in volunteer guidance. U01
Dispatch already accepts calls. Need for automation and the cross-pickup rate are unknown. U30
A missing box and another pantry’s protected stock demand different follow-up.
The app, a person, Foodiverse and NGO call software cover much of the work. C01 C03 C05
Repair one live statement while preserving a separate reservation and one receipt.
Interpret “ten total” versus “ten more” and request missing labels. The database owns the counts.
The local fixture exercises the guarded write. Voice and field relevance await testing.
A version check, invalidated turn and one transaction are ordinary inspectable mechanisms.
Unclear labels or mismatched units block filing. Offer an explicit review request.
Count valid reports, unintended writes, time to a correct disposition and repeat questions.
A dispatcher with a reliable manifest export. No partner has been secured.
54 planned hours plus 10 hours of reserve if provisioning and rights clear early.
Track 1 with a live Twilio call, AI interpretation and a real report. Full entry gates still apply. H02
Interrupt twice, then show the stale draft, one row and the untouched plan.''',
'''Yes. The policy separates legs. A historical audit found a related failure. U06 U09
Calls show substantial service use. Specific cancellation pain at a current operator is unmeasured. U07
The caller needs proof of what stayed booked after changing their mind.
Agency IVR and multiple live voice vendors already cover trip choices. C08 C09 C12
Expose one changed row and all excluded trips after a conversational correction.
Resolve phrases like “just the one going there.” A policy table decides eligibility.
The four-trip state check runs locally. Speech, policy access and rider usability remain open.
Use one rider fixture, a fixed policy clock and a unique operation key.
If a target is ambiguous, the cutoff is crossed or the version changed, do nothing and offer review.
Count wrong-leg changes, preserved returns, correct confirmations and time versus IVR.
Test with a rider advisory group and a sandbox operator before any integration.
50 planned hours plus 14 in reserve if the shared voice path is ready.
Track 1 if the Twilio line and fictional change work as shown. Real service is out of scope. H02 L01
Reject “cancel my day,” accept “only outbound,” then re-read tomorrow’s untouched tickets.''',
'''Shared play barriers are documented, with unequal access to some games. U13 U14
An audience exists for audio fiction. Demand for this precise phone format is unmeasured. C34
Give both partners a necessary role using ordinary speech and time-separated calls.
Phone mystery games, sound puzzles and asymmetric games already exist. C14 C17 C19 C35
A character keeps the first partner’s permitted fact and makes the later clue useful.
React to guesses and paraphrases in character. The solver decides the answer.
The two-clue puzzle has one solution. Room isolation, voice acting and timing remain untested.
Six orders, two role tickets, a versioned room and a constrained character are sufficient.
Replay, labelled cues and a recoverable room support retries. Reject cross-room input.
Count two-sided participation, unassisted solutions, replays and voluntary returns.
Try with consenting adult play groups. Get feedback from players with varied visual access.
60 hours leaves only four in reserve. Drop extra rooms, episodes and callbacks.
Track 2 requires a responsive persona on a real call. Use original or cleared sounds. H02
Demonstrate an impossible shortcut, a second active role and the one audible solution.''',
'''Driver detention and weak attribution are documented. U16 U17
There are products and reports of delays. Evidence for demand for a discrepancy note is missing.
Separate recollection from corroboration before a payment dispute.
A voice recorder, phone receptionist and carrier portals already help. C20 C37 C38
Compare three timestamps and ask what explains a conflict.
Spoken time changes may be ambiguous. Software performs the comparison.
A small gate-log fixture is possible with ordinary timestamps.
One timezone, source labels and a local report limit the claim.
Leave unresolved times open and never make a payment recommendation.
Measure incomplete evidence and staff callbacks against a manual report.
A fleet office could review an attachment after approving the data source.
52 planned hours allow one facility. Omit GPS, invoices and live integrations.
Track 1 if a parked caller reaches a real AI tool and the team meets H02.
Change the spoken time and show an independent log that never changes.''',
'''Handover guidance describes the need for cross-checks. U18
Training products exist. No evidence that this exact drill improves learning. C41
Rehearse a correction without touching warehouse operations.
Checklists, XR training and role-plays cover the general task. C21 C41 C42
A rookie deliberately misstates one harmless detail to prompt a repair.
Allow multiple polite corrections and respond in character.
One scripted seed and a constrained character fit a small build.
A fixed card permits objective feedback on a single fact.
If understanding fails, replay slowly and offer an unscored round.
Measure correction on the next unseen card and facilitator time.
A trainer can validate an original script outside personnel systems.
47 planned hours with a narrow exercise and one rubric.
Track 2 if the character reacts naturally on the call. Keep training fictional. H02
Use two different phrasings and show the same verifiable corrected fact.''',
'''Call queues and advisory workflows exist. Missing information is plausible. U19
A public service already operates. Demand for added structuring needs local validation.
Help an advisor recognize exactly which local unit remains uncertain.
Bharat-VISTAAR, KCC and FarmerChat offer relevant help. C22 U19 C47
Preserve an unresolved word rather than silently converting it.
Interpret a code-switch and elicit a clarification without inventing advice.
Possible with one reviewed language and desk, fragile in a wider scope.
A glossary, two separate unit fields and human review constrain ambiguity.
Leave a field open and hand it to a person. No conversions on guesses.
Count clarification calls and bilingual field agreement with human reviewers.
An extension office could test a CSV brief after granting permission.
68 hours exceeds capacity. Remove unreviewed languages and keep a single call path.
Track 1 prototype only, with English submission translations and no risky recommendations. H02 L01
A changed unit survives intact on the advisor view with uncertainty marked.''',
'''Public reports record financial harm and phone-first incidents. U20 U21
Education tools exist. Actual transfer from rehearsal is uncertain. U27
Allow a learner to pause, exit and practice checking independently.
Scam Vaccine, HangUp! and role-play tools already do similar work. C23 C24
The measurable endpoint is identifying an independent source after stopping.
Accept varied ways of exiting the role-play. Limit the agent’s language to benign choices.
One safe adult training scene is technically small.
A state machine can stop immediately and prevent any real external action.
Terminate on discomfort. Do not retain personal details or call another party.
Score a later fictional choice, never infer financial losses prevented.
A facilitator and adult volunteers would need to review the approach.
55 planned hours before independent safety review. A live deployment is excluded.
Track 2 only with clear consent, a fictional responsive persona and compliant content. H02 L01
An unexpected request to stop ends the scene before any other line.''',
'''Scheduling offers and low uptake in one historical sample are documented. U22
Existing products establish a category. There is no proof of unmet phone demand. C27
Explain what happens to a caller whose temporary hold expires.
Waitlist calling, texts and phone scheduling exist. C27 C49 C50
An expired hold and preserved original booking can be shown together.
Use language to repair a choice. Never delegate priority or fairness to a model.
A synthetic database demonstration is possible. Operational readiness is remote.
A lease and conditional update can constrain the race.
A conflicting or stale hold makes no change and offers staff review.
Count duplicate claims, successful releases and preserved originals.
A service desk with explicit queue policy could test a simulation.
72 planned hours exceeds scope. Remove concurrency to fit and much of its value goes away.
Track 1 only for a benign synthetic workflow with full entry compliance. H02 L01
Reproduce a simultaneous request, print a single winning hold and preserve the other booking.''']]
assert len(answers)==8 and all(len(r)==len(questions)==14 for r in answers)

