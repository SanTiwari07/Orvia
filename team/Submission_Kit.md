# Second Pickup | Submission kit

[Research home](../START_HERE.html) · [Build playbook](Build_Playbook.md) · [Panel briefing](../strategy/Judge_Brief.html) · [Official rules](https://twilio.devpost.com/rules) · [Organizer resources](https://twilio.devpost.com/resources)

**Use this copy only when it matches the build.** These are drafts for a proposed entry. There is no current phone number, public repository, submitted project or demo video. Replace planned behavior with the actual experience and remove every unsupported claim.

## Before building

**Credit request draft**

> Track 1. We plan to build Second Pickup with Twilio Conversation Relay. A food-rescue volunteer can correct a shared pickup count by phone, verify the labels for both destinations and file one confirmed discrepancy in a synthetic dispatch queue.

The organizer asks for the track and a specific short description. Confirm the current [application process](https://twilio.devpost.com/updates/48119-office-hours-dec-8-your-twilio-promo-code). Verify rights and permissions before any public recording.

**One-sentence team brief**

> Protect the next pickup. Let a volunteer interrupt the agent, check both sets of labels and prove that one report was filed without changing anyone’s allocation.

## Draft Devpost text for a working build

**Project name**  
Second Pickup

**Tagline**  
When a food pickup comes up short, one call can protect the next volunteer’s share.

**Inspiration**  
A volunteer may arrive at a donor that has prepared food for more than one rescue. A simple quantity change can be handled in an app. We focused on a harder question. If the volunteer sees ten boxes and four have another destination, what can dispatch safely record? [412 Food Rescue’s volunteer guidance](https://412foodrescue.org/volunteering-best-practices/) describes this shared-pickup setting. Our example uses fictional labels and counts.

**What it does**  
The volunteer can interrupt a spoken count, give a correction and hear the updated result. The agent asks how many boxes are actually marked for each route. A single confirmation files a discrepancy. The dispatcher sees the original plan beside the reported quantities. No reservation changes. If a label is missing or a plan is stale, the agent leaves the decision to a person.

**How it works**  
Twilio handles the telephone and the speech interface. The model interprets phrases such as “ten total” and “ten more.” Application rules check the labels and arithmetic. A correction invalidates the old draft. A database transaction stores the approved observation and its staff event together.

**The difficult part**  
A caller can start correcting the agent while an earlier response is already on its way. An answer can be well formed and still refer to the wrong version. We separate what was planned, what was observed and what the caller most recently confirmed.

**Evidence and limits to add after testing**  
Name the model, selected Twilio product, tested paths, build version and real phone setup. State how many first attempts reached the correct result, how many timed out, how many were interrupted and what happened to the protected quantity. Give the measured timing sample and failures together. Identify the weakest real example. If no trial with a network occurred, say that demand and time savings remain untested. Do not attribute saved food, avoided journeys or customer support to the demo.

**What comes next**  
Compare the tool with the existing app plus dispatcher support for a consented, fictional split case. Check whether a coordinator gets the information needed for a decision with fewer repeat contacts. Stop if the baseline works as well.

## Test instructions for a reviewer

Replace the first line with your live number in international format and any working access link. Check permissions and make the entry usable by someone who has never met the team. Verify these exact steps on a second phone before publication.

1. Dial the published demonstration line. Listen to the notice and choose whether to proceed. Use only the fictional information in this test.
2. Say “I see twelve boxes.” While the agent is speaking, say “Wait, ten total. Four say Cedar.”
3. When asked about Oak, answer “Six are marked Oak.” Wait through the new readback. Confirm once, then repeat the key.
4. Listen for one receipt and the unchanged four for Cedar. Open the optional paired staff view. The plan is eight and four. The observation is six and four. The queue contains one report for two missing boxes.
5. Start a new call with “Nine total. Five Oak and four Cedar.” Check that the shortage is three. The original case must remain isolated.
6. On another call, say “I can see ten but there are no labels.” Check that no ordinary shortage is filed. End the call.

## Film a 160-second public demonstration

| Time | What the viewer should see or hear | What it proves |
|---|---|---|
| 0:00–0:10 | A real connected phone, “Synthetic manifest / demo queue,” and the two rows. “Watch the four boxes reserved for Cedar.” Start real speech by second ten. | The problem, person and protected quantity are visible immediately. |
| 0:10–0:35 | Twelve, a real interruption, ten total and four for Cedar. Keep the audio continuous. | The agent stops the obsolete answer and listens. |
| 0:35–1:02 | Agent asks for the marked Oak boxes. Caller verifies six. Let the readback finish. | The system does not infer ownership from subtraction. |
| 1:02–1:30 | Confirm, repeat the key, refresh the receipt and show one report and one dispatch event. | One observable change and the unaffected reservation. |
| 1:30–1:55 | A second labelled test call with unmarked boxes. Show the refusal and the empty ordinary queue for that case. | A genuine failure case and the human boundary. |
| 1:55–2:18 | A compact flow from Twilio to a versioned draft and an atomic database write. Point to the live, redacted trace. | Real integration and the team’s engineering contribution. |
| 2:18–2:40 | State the measured outcomes and one limitation. Show the working entry point and licensed repository. | Reproducibility and honesty about what is still unknown. |

Keep authentic audio intelligible. Caption numbers, label edited cuts and distinguish any replay from the live sequence. Do not show credentials, real caller details, the private console, other users’ records or a synthetic image presented as working telephony. A close-up of a real receipt is more useful than a long introduction.

## Five hard questions to rehearse

**Why add a phone when the app already changes quantities?**  
A normal edit should stay in the app. The experiment begins when two lots and a correction must be explained. Compare follow-up contacts and missing information against app plus staff. If there is no improvement, the business case fails.

**Why use AI for ten minus four?**  
The difficult part is understanding whether ten was an additional amount, a correction or a total. The caller supplies the labelled quantities. Code handles arithmetic and filing rights.

**What if the last word is wrong?**  
Disarm pending confirmation when speech resumes. Ask a focused question. A prior key or stale response cannot authorize the new draft. Demonstrate the failure case on the submitted build.

**What proves this is useful to someone else?**  
A staff member receives the plan, observation, discrepancy and unresolved issue. That proves a usable record exists in the demo. Only baseline testing with staff can establish that it reduces repeat work.

**Could the system tell a volunteer to take another pantry’s food?**  
It has no allocation tool or authority to approve a pickup. Its task is to record a discrepancy and preserve the plan. When the evidence is inadequate, it should stop and refer the decision to staff.

## Final checks

- [ ] Re-read [the rules](https://twilio.devpost.com/rules) and [current updates](https://twilio.devpost.com/updates). Confirm original work, ownership, any previous support or changes, team authority, track, eligibility and consent.
- [ ] Publish a clean repository on an allowed host with a detectable open-source license for the team’s work, dependencies, third-party rights, synthetic fixtures and no secrets. Document what was started before the contest, if anything. Do not automatically reuse code from an example with unclear licensing.
- [ ] Provide installation steps, exact runtime and dependency versions, an example environment file containing names only, webhook setup, account requirements, consent behavior, tests, reset path, storage, known limits and instructions for a reviewer. Test the instructions from a clean checkout.
- [ ] Test the live number and reviewer flow independently. Include any required testing credentials through the event’s intended fields. No personal login, advance SMS authorization or paid entitlement should be required from reviewers.
- [ ] Verify English text or translations and public YouTube playback under three minutes. Clear all voice, asset, music and mark rights. Review from a signed-out device.
- [ ] Freeze features January 17. Film by January 20. Recheck January 22. Target final submission by **January 23, 2027 at 20:00 IST**. Verify the submitted state and retain confirmation. The official cutoff is **January 25 at 17:00 Pacific**, or **January 26 at 06:30 IST**.
- [ ] Keep the submitted service, instructions and funds available through judging, scheduled to end February 16 at 17:00 Pacific, or February 17 at 06:30 IST. Monitor costs and availability. Observe the post-deadline change restrictions and any organizer instructions.

This checklist does not itself register, submit, provision, contact or schedule anything.

