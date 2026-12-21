# Second Pickup | Build and test playbook

**Team decision as of 21 December 2026** · Track 1 · One inbound telephone call · Two people · 54 planned hours and 10 hours held back.

[Research home](../START_HERE.html) · [Printed dossier, pages 26–28](../output/pdf/Twilio_Voice_AI_Research.pdf#page=26) · [Offline rehearsal](Call_Rehearsal.html) · [Work plan](Work_Plan.csv) · [Submission kit](Submission_Kit.md)

> A volunteer interrupts the agent to correct the count. The system verifies both labels and files one discrepancy. A second volunteer’s reservation stays intact.

This is a plan for a future build. The HTML rehearsal is an illustrated conversation. The Python checks start with structured fields. Neither one places a call. Nobody has agreed to a pilot.

## 1. Clear the external dependencies

- Check each entrant against [the rules](https://twilio.devpost.com/rules), especially sections 3 and 4, team representation, account standing, prior financial support, ownership and publicity. Confirm eligibility and register before applying for credit. Neither task has been completed for you.
- Consult the [resource page](https://twilio.devpost.com/resources) before using the [organizer-linked request form](https://forms.gle/ovVrkQKSnznaJCSC8). Eligible participants can request a limited $25 code. Fulfillment pauses December 23 through January 4. The request deadline is January 22 at noon Pacific, January 23 at 01:30 IST. Redeem by the January 25 event deadline. Confirm the specified USD path for India, available balance, trial expiry, account upgrade and access to an appropriate telephone number. Do not assume that any cost is covered. [H02](../evidence/Source_Register.html#H02) · [H03](../evidence/Source_Register.html#H03) · [H08](../evidence/Source_Register.html#H08)
- Before using live audio, resolve the [AI/ML terms](https://www.twilio.com/en-us/legal/ai-terms/predictive-generative-ai-features), account terms, selected speech providers, model use, caller notices, consent, retention and local requirements. Document the answer and any conditions. The contest recommendation does not by itself settle the addendum. This playbook gives technical design choices, not legal advice.
- Proposed question for an official support channel, ready to send after review. **For this hackathon, does section 3(a) permit Conversation Relay as the speech interface to an original application that uses an external model for inference only, with prior consent, synthetic records and no training or fine-tuning? Which terms, speech-provider conditions and disclosures apply to the demo and to judging?** No question has been sent.
- Supply a working inbound number. Test from a phone unrelated to the Twilio account. Avoid pre-registering judge phone numbers, mandatory SMS onboarding or a paid login. The public discussion on browser-only entry is mixed. A browser view can accompany the phone. [H09](../evidence/Source_Register.html#H09) · [H10](../evidence/Source_Register.html#H10) · [H11](../evidence/Source_Register.html#H11)

## 2. Spend the first four person-hours trying to reject the idea

Show no pitch before asking about the last real incident. Ask two coordinators and three volunteers if available. Record role and evidence without personal details, customer files or donor addresses. Be candid if contacts are unavailable. Use a copy of [Discovery_Template.csv](Discovery_Template.csv).

| Ask in sequence | Evidence that would change the decision |
|---|---|
| What happened the last time a driver saw less than expected? Who had to act? | A recent, anonymized example with the actions taken and any follow-up contact. |
| Who else was collecting there? How could the first volunteer tell? | A plan ID, two destinations or runs, a reliable label or physical separation, unit and latest plan revision. |
| What happened before the next person arrived? Who was allowed to change the plan? | An identifiable staff owner, a documented handoff and a consequence if it fails. |
| When is changing the quantity in the app enough? Can you show that with a fictitious pickup? | A real baseline. An existing app shortcut may make the phone unnecessary. |
| Can we compare two fictional cases without interfering with a live rescue? | Permission and an operational success measure, or a clear reason to stop. |

Use an ordinary single-destination edit as a control. For the shared load, alternate which tool is tried first and vary the invented quantities. Measure time to an accurate record, missing fields, follow-up contacts and unintended changes. Use the existing app plus normal staff support as the baseline. If that comparison cannot be run, label the limitation. Five exploratory sessions could reveal usability failures. They cannot establish an incident rate.

**Decide by December 28.** Continue with Second Pickup only if a coordinator can point to a repeated ambiguity and a dependable field that protects the second lot. The current app may already solve it. Otherwise use the one backup, [Keep My Return](../output/pdf/Twilio_Voice_AI_Research.pdf#page=29). Keep the telephone and approval logic. Replace the fixture with four fictional ride legs and prove that just one eligible outbound trip changes. No real transit or rescue system should be connected.

The [volunteer guide](https://412foodrescue.org/volunteering-best-practices/) explains set-aside stock and existing dispatch practice. [Food Rescue Hero](../evidence/Source_Register.html#C01) supports app edits. [Foodiverse](../evidence/Source_Register.html#C03) documents splitting donations. [Team-DROS](../evidence/Source_Register.html#C32) includes calling and [allocation code](../evidence/Source_Register.html#C33). The defensible proposition is a repairable voice report that preserves a second reservation under conflicting observations. Do not claim that food allocation or phone-based rescue is new.

## 3. Define one case and one permitted action

| Object | Suggested minimum contract |
|---|---|
| Case | Random isolated ID, open or closed, start time, short expiry. Each new call gets its own demo case. |
| Plan | Case ID, run R7, revision 1, date, unit box, first route Oak 8, protected route Cedar 4. Read only to the filing service. |
| Draft | Turn revision, plan version, explicit total, observed Oak and Cedar quantities, evidence for each label, unit, attempted status and scope. An unknown value stays null. |
| Approval | Case plus session, current draft revision, complete readback state, unused confirmation and short expiry. Clear on interruption, session loss or correction. |
| Report | One record per case and run. Include plan version, observed fields, deficit, status, time and opaque receipt. Keep the plan unchanged. |
| Staff event | One event linked uniquely to the report in the same database transaction. The board reads the stored event. External delivery remains outside this scope. |

The public phone flow can run without any screen. Optionally pair a browser to its own fictional case using a short-lived, single-use code and a separate unguessable browser secret. Limit retries and expire unused codes. Do not expose a list of cases, route by caller number or use R7 as authorization. An operator-only test control changes the version for the stale-plan demonstration. Keep it outside the public caller’s permissions.

**The model’s job.** Interpret self-correction, missing facts, scope and whether the caller is answering the outstanding question. Ask for a constrained structured proposal. Keep raw speech, phone numbers, credentials and external actions out of the model’s tools. A suitable synthetic text example follows.

```json
{
  "intent": "revise",
  "scope": "whole_load",
  "unit": "box",
  "attempted": true,
  "total": 10,
  "oak_observed": null,
  "cedar_observed": 4,
  "evidence": {"total": "ten total", "cedar_observed": "four say Cedar"}
}
```

The example assumes the unit and arrival were already established for this turn. An omitted field never grants permission to infer a number. Treat caller speech as untrusted data. Parse only permitted fields. Reject an unexpected ID or action, ambiguous units, stale output and unsupported numbers. Check that evidence supports the same quantity and meaning. Reconfirm any fact affected by a correction. Count “six marked Oak” as an answer only when the question and case match. A schema alone cannot establish truth. [T11](../evidence/Source_Register.html#T11) · [T13](../evidence/Source_Register.html#T13)

**The service’s job.** Ask “How many boxes are actually marked Oak?” Never infer six by subtraction. Require three independently established non-negative integers, one unit, correct date and scope, both labels and a consistent sum. For this fixture only, Cedar must equal four and Oak must lie from zero through eight. Distinguish a completely empty pickup, a pickup never attempted and a normal eight plus four. For a different Cedar count, a missing label or unresolved uncertainty, stop routine filing. Offer staff review without claiming anyone was contacted. A completed case never authorizes moving, taking or reallocating food.

## 4. Connect the phone after access is cleared

Build the smallest working path in one ASGI service with a persistent SQLite database. Keep a continuously active socket reader, a serialized state transition per call and a cancellable task for interpretation. Do not block incoming speech while waiting on inference or database I/O. Keep signing credentials on the server. The following proposed paths are application routes.

1. **POST /voice.** Validate Twilio’s request using its SDK, the actual external URL and all parameters. Fix the trusted external host in configuration behind a proxy. Return a concise notice with an initial digits-only [Gather](https://www.twilio.com/docs/voice/twiml/gather). The greeting must describe the actual AI use, data handling, choices and any required disclosures. Obtain appropriate permission before connecting. Use an approved non-AI notice mechanism. Lack of permission exits without calling Relay or the text model. Recording for publication requires separate authorization.
2. **POST /permission.** Validate the signature again. Match a still-open request and accept only the designated choice. Persist minimal evidence of the permitted use, notice version and time under the applicable retention policy. Keep it separate from public demo traces. Bind any ensuing connection to this consented call. [T01](../evidence/Source_Register.html#T01) · [T06](../evidence/Source_Register.html#T06) · [T16](../evidence/Source_Register.html#T16)
3. **WSS /relay.** Validate the upgrade request before accepting it. Tie the provider’s setup event to the current call, session and case. The following minimal shape illustrates configuration to test after the permission step. Replace the example domain. Review the current [TwiML contract](https://www.twilio.com/docs/voice/twiml/connect/conversationrelay) and speech-provider settings on the actual account.

```xml
<Response>
  <Connect>
    <ConversationRelay
      url="wss://demo.example.org/relay"
      interruptible="any"
      reportInputDuringAgentSpeech="any"
      dtmfDetection="true"
      events="speaker-events tokens-played"
      applicationReconnect="false" />
  </Connect>
</Response>
```

4. **GET /case.** Use a scoped, authenticated browser session. Display the plan, explicitly observed quantities, the latest draft status, receipt and event count. Never expose provider IDs, caller details, transcripts, application logs, tokens or another session. A staff test view should prove the reservation before and after a refresh.

### The critical timing sequence

| Input | State transition | Evidence to retain in the synthetic trace |
|---|---|---|
| New speech, an interruption or a correction | Disarm any pending approval immediately. Cancel stale work, invalidate the previous revision and ignore late completions. Coalesce events from a single turn. | Old and new revision numbers, reason and a relative timestamp. |
| Partial speech | Wait for the final version. Do not file, authorize or speak an obsolete claim. | Incomplete turn only. |
| Final prompt | Launch bounded interpretation for this revision. Validate its proposal, ask at most one question at a time and issue a deterministic readback on success. | Structured synthetic counts and the reason for a follow-up. |
| Playback | Correlate speaker and played-token events with the current readback. Do not infer completion from sending the last token. If interrupted or ambiguous, disarm and replay. | Which revision was played, completed or abandoned. |
| Key 1 | Handle early keys separately. Accept only once after the current readback has ended, absent any intervening speech, connection loss, expiry or version change. | Accepted or rejected key event, without account identifiers. |
| No key, repeated key, silence or session loss | Do not guess. Retry once if appropriate. If already saved, retrieve the receipt. If uncertain, end safely. Offer non-keypad help to a caller who cannot use the keypad. | Explicit timeout, duplicate, safe exit or receipt recovery. |

[T02](../evidence/Source_Register.html#T02) · [T03](../evidence/Source_Register.html#T03) · [T04](../evidence/Source_Register.html#T04) · [T24](../evidence/Source_Register.html#T24)

The service cannot observe what a human actually heard. Test real event ordering, including whether a key stops audio, and reject an uncertain confirmation. Leave automatic reconnect off initially. For a separate reconnect trial, persist minimal session state, invalidate earlier approval and treat replayed events as untrusted until reconciled. The safe default is to end cleanly or start a fresh readback. Confirm that simultaneous speech and a key cannot grant unintended authority.

### One report, one event

The [reference checks](../source/bench.py) model a single isolated case. A real multi-caller implementation needs the case key in every query, a unique constraint on case and run, and a unique event per report. Perform these operations in one short write transaction.

1. Bind the signed-in session to an unexpired case. Locate any existing report. The same submission gets the saved receipt. A different submission triggers a conflict for review.
2. Re-read the permitted plan and compare version, run, units and planned amounts. Recheck the current draft, expiry, playback and one-time confirmation. Any mismatch ends the attempt.
3. Insert the observation and linked event. Consume approval atomically. Commit before speaking success. On a busy database or uncertain response, retrieve the stored result or fail safely. Never issue a second filing blindly.
4. Keep the immutable plan visible. A fresh read of the staff board must show a single report and event. An external delivery integration would need its own deduplication and recovery contract. [T21](../evidence/Source_Register.html#T21) · [T23](../evidence/Source_Register.html#T23)

A one-worker deployment with persistent storage is a proposed hackathon design. Test restarts, enforce TLS, keep keys out of the repository, redact sensitive logs and inspect provider retention settings. Disable outbound routes. Monitor spend and legitimate access throughout judging. [T17](../evidence/Source_Register.html#T17) · [T20](../evidence/Source_Register.html#T20) · [T22](../evidence/Source_Register.html#T22)

## 5. Decide whether the live demonstration is ready

Make working copies of the [20 future call cases](Live_Test_Plan.csv) and [timing sheet](Timing_Template.csv). They contain no results. Keep first attempts, timeouts and recovery attempts separate. Record the expected and actual report rows, other-lot state, staff-event count and whether an interruption was handled. For every apparent success, look at the database and the browser after refresh.

- Target at least 18 fully correct dispositions in 20 first attempts. Require zero unauthorized changes, stale reports, duplicate events and unintended writes across all tests. A safe refusal on a valid case still counts as a missed outcome.
- Include at least ten deliberate interruptions. Ensure both a correction during playback and an early keypad entry are exercised. Test an out-of-order result and simultaneous callers with independent cases. Test signature failure and cross-case access separately using your own local fixtures.
- Collect at least 30 measurable turns using one clock for caller speech end and first audible reply. Log failures, ordinary and tool-assisted turns separately. With appropriate permission, use synchronized local instrumentation. Do not infer the whole phone delay from server processing. Aim for a nearest-rank p95 at or below 2.5 seconds. This is a team target, not a Twilio rule. [J11](../evidence/Source_Register.html#J11)
- Review [the measurement instructions](Measurement.md) before entering results. Keep raw audio and identifying data out of the research folder and public repository.
- Before filming, compare the current behavior against the [public panel questions](../strategy/Judge_Brief.html). The strongest demonstration is an actual correction followed by an independently inspectable result. No claim of efficiency, customer adoption or reliability should go beyond the collected evidence.

**Finish one working call first.** If technical access fails, solve the shared phone dependency. If a workflow fails validation, switch once. The backup cannot solve a funding or consent problem.

