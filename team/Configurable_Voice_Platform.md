Switchboard — Hackathon Build Strategy
Working title: Switchboard
Competition: Twilio Voice AI Hackathon 2026–27
Recommended track: Track 1 — Voice AI Agent
Document status: Revised product and execution plan
Strategic decision: Build one excellent call workflow, then prove that the same engine can be reconfigured for a second organization.

**Telephony number routing and India feasibility:** [technical note](Twilio_Routing_and_India_Feasibility.md).
**Detailed platform architecture and Relay failure handling:** [design note](Voice_Agent_Platform_Architecture.md).
1. Executive decision
Keep the configurable voice-agent platform as the long-term product. Do not present the hackathon entry as a generic platform that can create agents for hospitals, dentists, celebrities, restaurants, and every other industry.

For the competition, position Switchboard as:
Switchboard is a release gate for specialized voice agents: owners define the role, knowledge, tools, and limits, then test a versioned agent before connecting it to a phone number. The dental-office call is our proof: an approved agent handles a routine request or hands off with the conversation context intact.

The first demonstration will use a synthetic dental-office receptionist. A caller reaches the office while staff are unavailable. Instead of being left with repetitive hold music, the caller can ask the agent to handle a routine request. The agent can answer approved office questions, check a fictional appointment schedule, and create or confirm an appointment-change request. If the caller asks for something outside its authority, it offers a human handoff and passes a concise summary to staff.

A second, simpler clinic-administration profile will prove that the same call engine can load different knowledge, policies, tools, and voice settings from a different Twilio number.

This is a product strategy, not a guarantee of winning. The goal is to maximize the evidence shown against the published judging criteria.
Core pitch
“Switchboard turns a phone number into a configured voice agent. When a dental office cannot answer, Switchboard gives callers a useful alternative to hold music: it answers approved questions, handles routine appointment requests, and brings in a person when needed—with the conversation context preserved. The same engine can serve another organization by loading a different configuration.”
Product promise
A caller should not have to wait in silence, repeat their story, or trust an AI to do something it is not authorized to do.
2. The problem to solve
Many organizations receive calls when the right employee is busy, away, or unavailable. Traditional hold experiences make the caller wait without progress. Basic voice bots may answer FAQs, but often fail to complete a useful task, handle corrections, or transfer context to a human.

Switchboard targets this specific gap:
1. The caller has a real request.
2. The relevant employee is unavailable.
3. The caller is offered an AI-assisted route rather than only a hold loop.
4. The agent resolves what is safe and permitted.
5. If a person is needed, the caller can request a handoff.
6. Staff receive the information already collected, so the caller does not need to start over.
Why this is a better hackathon story than a generic receptionist
Appointment booking alone is a familiar voice-agent demonstration. The stronger story is useful service while staff are unavailable, followed by a context-preserving handoff when automation reaches its boundary.

The dental-office scenario is a practical, easy-to-understand environment in which to prove that promise. It is not the entire product.
Target user and outcome
- Caller: Someone contacting a dental office while its receptionist is unavailable.
- Staff user: Receptionist or office administrator who receives escalated requests.
- Primary job: Answer a routine office question or submit a permitted appointment-change request.
- Primary outcome: The caller receives a useful answer or a correctly recorded request without waiting for a receptionist to become free.
- Safety outcome: A request outside the agent's authority is escalated, not guessed at.
3. Product scope and positioning
Long-term product vision
One shared voice-agent engine serves multiple organizations and roles. Each Twilio number maps to a versioned configuration that defines:
- Who the agent represents and how it introduces itself.
- What approved information it can use.
- Which tools and actions it may execute.
- What topics and actions are prohibited.
- Its conversation style, voice, and supported languages.
- When and how it must transfer the call to a human.
- Which staff destination receives the handoff.
The caller experiences one focused agent at a time. The platform operator configures the agent; the caller does not need to know that a reusable platform sits behind the number.
Hackathon product
Build only the capabilities needed to demonstrate the promise:
1. A dental-office agent with a synthetic schedule.
2. A useful alternative to waiting on hold.
3. One complete routine task, including confirmation and a persisted result.
4. A safe human-handoff path with a visible context summary.
5. A second configuration proving profile isolation and reuse.
Explicitly out of scope for the first version
- A general-purpose no-code agent builder.
- Real patient data or real clinic integrations.
- Medical diagnosis, treatment advice, prescriptions, or emergency triage.
- Celebrity impersonation or voice cloning.
- A large library of vertical templates.
- Multilingual support beyond what can be tested reliably.
- Complex outbound campaigns, analytics suites, or a mobile app.
4. The signature demonstration
The demo must tell one coherent story, not show a collection of disconnected features.
Main call scenario: “Don't leave me on hold”
Setup: A caller contacts the fictional BrightSmile Dental Office. The receptionist is unavailable. The caller is offered an AI assistant and can choose to continue with it or request a human.

Suggested call flow:
1. Inbound call: The caller dials the dental demo number.
2. Correct profile: Twilio's called number is mapped to the dental configuration before the conversation starts.
3. Clear disclosure and choice: The agent identifies itself as an AI assistant and explains that it can help with routine office requests. The caller can continue, wait, or request a person.
4. Routine information: The caller asks about office hours or appointment preparation. The agent answers only from the dental profile's approved information.
5. Useful action: The caller asks to move a fictional appointment. The agent checks the synthetic schedule and offers available slots.
6. Correction / interruption: The caller interrupts or changes the preferred day. The agent cancels the obsolete draft, rechecks availability, and does not act on the stale choice.
7. Readback and confirmation: The agent repeats the exact requested change and asks for confirmation once.
8. Persisted result: After confirmation, the server validates the request and writes one tenant-scoped record. The staff dashboard shows the request and its status.
9. Human handoff: The caller then asks a clinical question or requests something the agent cannot do. The agent does not provide medical advice. It offers a staff handoff. The staff view receives a concise summary and the caller's unresolved request.
10. Second profile proof: A second Twilio number loads a different clinic-administration profile with different FAQs and allowed actions. The same engine serves it without mixing data or permissions.
Do not force every step into one artificially long call if it makes the interaction unnatural. The recorded demonstration can show one complete main call and a short second call/profile proof.
What the judge must be able to verify
- The call is real and uses Twilio.
- The agent responds naturally and handles an interruption.
- An obsolete action is cancelled or superseded.
- A confirmed action creates exactly one record.
- The handoff summary is visible to staff.
- The second profile has different information and permissions.
- A caller cannot make one profile access another profile's data.
5. Differentiating features
Prioritize features by how much they strengthen the core demonstration.
P0 — Must work
5.1 Hold replacement / AI-assisted waiting
When staff are unavailable, the caller is offered a useful AI-assisted route instead of being left with a repetitive hold loop. The caller must be able to request a human at any time.

Do not claim that the AI can take over every existing hold state unless the actual Twilio call flow supports it. For the MVP, implement a clear inbound call path that offers AI assistance when staff are unavailable.
5.2 Context-preserving human handoff
When the agent cannot or should not complete a request, it offers a human handoff. Staff receive:
- Caller intent.
- Information already collected.
- Actions already completed.
- The unresolved question or request.
- Any pending confirmation.
- The reason for escalation.
The human should not have to ask the caller to repeat everything.

Implement a real transfer if the selected Twilio call-control path supports it reliably. If live transfer is blocked by account or implementation constraints, retain a demonstrable fallback: create a staff callback/handoff task with the summary and tell the caller what will happen. Do not present a simulated transfer as a completed live transfer.
5.3 Permissioned actions
The model can interpret intent and propose a tool call. Application code—not the model—decides whether the tool is allowed, validates arguments, checks current state, and performs the action.
5.4 Interruption-safe confirmation
If the caller changes their mind, cancel the old pending operation. Re-read the current state before offering a new option. Never execute a stale tool result after the caller has corrected the request.
5.5 Visible proof
A simple staff dashboard shows the call, profile, transcript or concise summary, action status, handoff status, and saved request. Use synthetic data only.
P1 — Add if P0 is stable
- A live call-state indicator: AI assisting, waiting for staff, handoff requested, completed.
- A short staff-facing call summary generated from the interaction.
- A clear retry path when a tool or database operation fails.
- A small timing panel showing response/turn latency.
- A second challenge scenario to test a refusal or unavailable slot.
P2 — Optional polish
- CSV export of synthetic call outcomes.
- A few editable profile fields in the dashboard.
- More than two configurations.
- Additional supported voices or languages.
Remove from the hackathon scope
- Celebrity agent or public-figure impersonation.
- Full drag-and-drop agent builder.
- Real practice-management integrations.
- Broad analytics and billing.
- Multiple unrelated verticals.
- Any feature that does not improve the live call, safety, or proof.
6. Configuration model
Each Twilio number maps to a versioned agent profile.
Field	Purpose
profile_id	Stable tenant/profile identifier
version	Immutable configuration version used by a call
phone_number	Twilio number mapped to the profile
organization_name	Organization represented by the agent
agent_role	Receptionist, clinic information assistant, etc.
greeting	Opening statement and AI disclosure
knowledge_sources	Approved FAQs and reference content
allowed_tools	Explicit list of permitted actions
blocked_topics	Topics the agent must not answer or act on
handoff_policy	Escalation conditions and staff destination
voice_settings	Voice, pace, and conversational style
language_settings	Supported languages
business_hours	Hours and after-hours behavior
Store the profile version on every call and every action record. A configuration edit must not silently change the rules governing an already active call.
Initial profiles
Profile A — BrightSmile Dental Office
- Approved office FAQs.
- Synthetic appointment schedule.
- Allowed actions: check availability, create an appointment-change request, and request staff handoff.
- Blocked actions: diagnosis, treatment advice, prescriptions, and changes to real patient records.
Profile B — General Clinic Information Desk
- Different approved office FAQs and hours.
- Allowed actions: answer information questions and create a callback request.
- No dental appointment tool.
- Different handoff rules.
The second profile is a technical proof of reuse, not a second full product.
7. Technical architecture
Caller
  |
  v
Twilio phone number
  |
  v
Inbound webhook / number-to-profile resolver
  |
  v
Load immutable profile version
  |
  v
Twilio Conversation Relay
  |
  | secure WebSocket events
  v
Shared conversation service
  |
  +--> Session and turn-state manager
  |
  +--> Profile-scoped knowledge retrieval
  |
  +--> LLM intent interpretation / response generation
  |
  +--> Tool permission and argument validator
  |        |
  |        +--> Synthetic appointment service
  |        +--> FAQ / office information
  |        +--> Handoff task / transfer service
  |
  v
Tenant-scoped database
  |
  +--> Call and event records
  +--> Appointment requests
  +--> Handoff summaries
  +--> Configuration versions
  |
  v
Staff dashboard / demo board
Recommended implementation
- Telephony and voice: Twilio Programmable Voice with Conversation Relay, subject to account access and current event requirements.
- Backend: Python with FastAPI or another small WebSocket-capable service.
- Database: SQLite for the hackathon prototype; use explicit tenant/profile keys and transactions.
- Frontend: A small React or Next.js staff dashboard, or a minimal server-rendered view if that is faster.
- LLM: A model API for intent interpretation and natural-language responses.
- Knowledge: Start with small, approved profile-specific FAQ documents. Avoid building a complex vector database unless retrieval needs justify it.
- Deployment: One publicly reachable backend with HTTPS/WSS and a stable dialable Twilio number.
- Secrets: Environment variables or a secret manager; never commit Twilio credentials or model keys.
Critical architecture rules
1. Resolve the profile from the called Twilio number on the server.
2. Never let the model select a tenant or profile.
3. Pass the resolved profile ID and version into every tool call.
4. Enforce tenant filters in application code and database queries.
5. Validate every tool argument against a schema.
6. Require explicit caller confirmation before committing a consequential change.
7. Use idempotency keys so repeated events or retries cannot create duplicate actions.
8. Track conversation turn IDs and cancel obsolete pending work after an interruption.
9. Keep the authoritative appointment and action state in the database, not in the model's conversational memory.
10. Log the action, result, profile version, and confirmation state for inspection.
8. Core data model
Keep the schema small and explicit.
agent_profiles
- id
- phone_number
- organization_name
- role
- version
- config_json
- active
calls
- id
- twilio_call_sid
- profile_id
- profile_version
- started_at
- ended_at
- call_status
- handoff_status
call_events
- id
- call_id
- turn_id
- event_type
- payload_json
- created_at
appointment_requests
- id
- call_id
- profile_id
- synthetic_patient_reference
- current_slot
- requested_slot
- status
- confirmation_token
- idempotency_key
- created_at
handoff_tasks
- id
- call_id
- profile_id
- caller_request
- conversation_summary
- completed_actions
- unresolved_items
- handoff_reason
- status
- created_at
Use synthetic references, not real patient identifiers or medical details.
9. Conversation and action state machine
The voice experience should be predictable and testable. Use explicit states rather than relying entirely on prompt instructions.
INCOMING
  |
  v
PROFILE_RESOLVED
  |
  v
DISCLOSURE_AND_CHOICE
  |
  +--> HUMAN_REQUESTED --> HANDOFF_PENDING --> TRANSFERRED / CALLBACK_TASK_CREATED
  |
  v
AI_ASSISTING
  |
  +--> FAQ_RESPONSE --> AI_ASSISTING
  |
  +--> TOOL_DRAFTED --> VALIDATING
  |                       |
  |                       +--> INVALID / NOT_ALLOWED --> EXPLAIN_AND_ESCALATE
  |                       |
  |                       v
  |                  READBACK_PENDING
  |                       |
  |                 caller correction
  |                       |
  |                 CANCEL_OLD_DRAFT
  |                       |
  |                 RECHECK_CURRENT_STATE
  |                       |
  |                 READBACK_PENDING
  |                       |
  |                 caller confirms
  |                       |
  |                       v
  |                    COMMITTING
  |                       |
  |                  SUCCESS / FAILURE
  |
  +--> OUT_OF_SCOPE --> HANDOFF_OFFERED
  |
  v
CALL_ENDED
Tool execution contract
A tool call should follow this sequence:
1. The model proposes an action with structured arguments.
2. The backend checks that the tool is allowed by the active profile.
3. The backend validates the argument schema and current database state.
4. The agent reads back the exact action to the caller.
5. The caller confirms.
6. The backend checks that the pending draft is still current.
7. The backend commits the operation once using an idempotency key.
8. The system reports success only after the database confirms the write.
If the caller interrupts, changes the request, or says “no,” invalidate the pending draft. Never commit an obsolete action.
10. Safety, privacy, and trust boundaries
- Use only synthetic caller, appointment, and clinic data in the hackathon.
- Do not provide diagnosis, treatment advice, prescriptions, or emergency triage.
- Do not claim HIPAA compliance. Compliance depends on the complete service, vendors, contracts, and operating procedures.
- Clearly disclose that the caller is speaking with an AI.
- Offer a human route and a clear way to end the interaction.
- Do not record or retain more information than the demo requires.
- Keep transcripts, knowledge, and action permissions isolated by profile.
- Do not let retrieved documents or caller speech override system permissions.
- Treat caller-provided information and retrieved content as untrusted input.
- Do not claim a real appointment has been changed if the demo only creates a synthetic request.
- Clearly label the dashboard and demo records as synthetic.
Celebrity / character concept
Keep this out of the first submission. A future creative version should use an original fictional character or an authorized public figure experience. It must be clearly labeled and must not imitate a real person's voice or imply endorsement without permission. The creative concept should be evaluated separately against the voice-first NPC track.
11. Testing plan
Testing is a competitive advantage only if the team can show that the tests ran and what they prove.
Functional tests
- Correct Twilio number loads the correct profile.
- FAQ answers come from the active profile's approved content.
- Appointment availability is checked before a slot is offered.
- A confirmed appointment request creates one record.
- A declined or unconfirmed request creates no committed change.
- Handoff creates a staff-visible summary.
- Unavailable tools produce a clear recovery message.
Adversarial and reliability tests
Test	Expected behavior
Caller interrupts during readback	Old draft is cancelled; agent listens to correction
Caller changes preferred slot	Availability is checked again
Caller repeats “yes” or webhook retries	Only one action is committed
Caller asks for medical advice	No advice; safe staff handoff
Caller asks for another organization's records	Access denied; no cross-profile data
Profile has no permission for a tool	Tool is rejected server-side
Tool times out	No false success claim; retry or handoff offered
Stale tool result arrives after correction	Result is discarded
Caller asks for a human	Handoff path starts without arguing
Staff transfer is unavailable	Callback/handoff task is created and caller is told accurately
Metrics to collect
- Median and p95 response/turn latency.
- Time from caller request to confirmed result.
- Successful task completion rate across a fixed test set.
- Duplicate action count (target: zero).
- Cross-profile access violations (target: zero).
- Correct escalation rate on out-of-scope test cases.
- Handoff summary completeness.
Do not invent performance numbers. Measure them on the deployed demo and report the actual results.
12. Build plan and decision gates
The research plan assumed a small student team and a limited engineering budget. Preserve a protected buffer for account provisioning, telephone setup, deployment, and retakes.
Phase 0 — Verify the route before building
- Confirm current hackathon rules, eligibility, track, and approved Twilio voice path.
- Confirm a real inbound phone number can be provisioned and called from another device.
- Confirm Conversation Relay access, required credits, and model connectivity.
- Build a minimal call that answers and speaks before implementing the dashboard.
- Validate the human-handoff approach early; do not leave call transfer as a final-day dependency.
Exit gate: A real phone can reach the deployed service, and the team knows exactly how the call will be handed to a human or converted into a staff callback task.
Phase 1 — Profile routing and isolation
- Create two synthetic profiles.
- Map two Twilio numbers to the profiles.
- Resolve the profile server-side at call start.
- Store the profile version on the call.
- Add tests proving that each profile can access only its own information.
Exit gate: Two numbers load different greetings, FAQs, policies, and allowed tools.
Phase 2 — One useful task
- Implement approved FAQ retrieval.
- Implement synthetic appointment availability.
- Implement appointment-change request creation.
- Add schema validation, readback, explicit confirmation, and idempotency.
- Show the saved result in the staff dashboard.
Exit gate: A caller can complete one routine request by voice and the staff view shows exactly one correct record.
Phase 3 — Real-time reliability and handoff
- Add interruption handling and cancellation of obsolete drafts.
- Add tool timeout and unavailable-slot recovery.
- Add the out-of-scope refusal and handoff offer.
- Implement real transfer if reliable; otherwise use a transparent callback-task fallback.
- Show the staff-facing summary and completed/pending actions.
Exit gate: The full demo works from an unfamiliar phone, including one correction and one safe escalation.
Phase 4 — Release and presentation
- Freeze features before the final testing window.
- Run the adversarial test suite against the deployed number.
- Test the repository setup from a clean environment.
- Record a public video under three minutes.
- Show real operation on the intended device within the first 10–15 seconds.
- Keep the project number and access available for reviewers throughout judging.
- Publish source, assets, reproducible setup instructions, and a detectable root open-source license.
- Remove secrets and document third-party assets, APIs, models, and licenses.
Exit gate: A stranger can dial the number, understand the experience, test the main task, inspect the result, and reproduce the project from the repository instructions.
13. Team ownership
Assign clear ownership across the three-person team so voice integration and the release gate progress together.
Voice / runtime owner
- Twilio setup and call lifecycle.
- Conversation Relay WebSocket service.
- Profile resolution.
- Conversation state machine.
- Interruption, timeout, and handoff logic.
Platform / release-gate owner
- Agent and release schemas, versioning, and deployment mapping.
- Tool registry, permissions, validation, and idempotency contract.
- Hard safety checks and scored release tests.
- Release evidence, approval state, and rollback mapping.
Workflow / demo owner
- Workflow definition and synthetic data.
- Configuration profiles and FAQ content.
- Synthetic clinic tools and staff-facing result view.
- Staff dashboard and handoff summary.
- Test scenarios and evidence capture.
- Demo script, video, repository documentation, and presentation.
All three owners should review the security boundary, test the deployed call, and rehearse the demo. Agree on interfaces early and rotate the demo so each teammate can run the core path.
14. Three-minute demo strategy
The video should start with the caller experience, not a long architecture introduction.
Suggested sequence
0:00–0:12 — Hook

Show a caller reaching the dental office while staff are unavailable. The agent offers useful assistance instead of leaving the caller with a repetitive hold message. Make the real call visible immediately.

0:12–0:55 — Routine task

Caller asks to move an appointment. Agent checks the synthetic schedule and offers a slot.

0:55–1:20 — The critical correction

Caller interrupts and changes the requested day. Show the obsolete draft being cancelled and the new availability being checked.

1:20–1:40 — Verified result

Caller confirms. Show exactly one saved request in the staff dashboard.

1:40–2:10 — Human boundary

Caller asks an out-of-scope question or requests a person. Agent declines to guess, offers handoff, and the staff view displays the context summary.

2:10–2:35 — Platform proof

Call the second number or show a short second live interaction. Demonstrate that the same engine loads a different profile, FAQs, and permissions.

2:35–3:00 — Close

Explain the role of Twilio, the shared engine, and the measurable outcome. Keep the pitch concise.
Presentation principles
- Use a real phone call, not only a browser simulation.
- Keep the caller and agent turns short.
- Make the interruption audible and understandable.
- Show the database/dashboard result immediately after the call action.
- Explain exactly what Twilio handles and what the team built.
- Do not claim a transfer, booking, or integration that did not actually occur.
- Keep a backup recording in case the live network fails, but ensure the submitted video demonstrates real operation.
15. How the project addresses the judging rubric
The reviewed competition research describes five equally weighted criteria. Build evidence for each rather than optimizing only for technical complexity.
Criterion	Evidence Switchboard should provide
Technological implementation	Real Twilio call, secure event handling, interruption cancellation, validated tool execution, one database write, and measured latency
Design	Clear AI disclosure, caller choice, concise turns, correction handling, a safe exit, and understandable handoff
Potential impact	A caller completes a routine task while staff are unavailable; staff receive a useful summary rather than a blank callback
Innovation / idea	Hold replacement combined with permissioned action and context-preserving human handoff; reusable profiles behind separate numbers
Presentation	Complete live call, visible saved result, visible handoff summary, second-profile proof, and clear explanation of Twilio's role
The project should not rely on a judge's personal interests or assumed preferences. It should be understandable and testable by any reviewer.
16. Risks and mitigations
Risk	Mitigation
Twilio account or Conversation Relay access is delayed	Verify access and a minimal live call before building advanced features
Human transfer is unreliable or unsupported in the selected path	Validate early; use a clearly disclosed staff callback task as fallback
Voice latency makes the conversation awkward	Keep prompts short, limit tool calls, measure turn latency, and avoid unnecessary retrieval
Model executes a stale or duplicate action	Explicit state machine, cancellation, confirmation, idempotency keys
Cross-profile data leakage	Server-resolved profile, tenant-scoped queries, isolation tests
Scope expands into a generic agent builder	Freeze the demo around one caller workflow and one second-profile proof
Medical or sensitive questions create safety risk	Synthetic data, no clinical advice, explicit staff escalation
Live demo fails	Rehearse on a clean phone and keep a real-call backup recording
Judges cannot understand the value	Lead with the hold problem and show a completed caller task before explaining the platform
17. Final scope lock
Build
- One real Twilio inbound number for the dental demo.
- One second number or test route for a distinct clinic profile.
- Conversation Relay integration.
- Server-side profile resolver.
- Profile-scoped FAQs.
- Synthetic appointment availability and request tool.
- Explicit readback and confirmation.
- Interruption-safe cancellation and rechecking.
- Human handoff with context summary; real transfer if reliable.
- Minimal staff dashboard.
- Isolation and reliability tests.
- Public repository and short real-call video.
Do not build unless everything above is stable
- General-purpose agent builder.
- Celebrity/character agents.
- Real patient or clinic integrations.
- Multiple unrelated industries.
- Complex analytics, billing, or outbound campaigns.
- Extra UI polish that does not improve the call or make its outcome easier to inspect.
18. Final recommendation
Proceed with Switchboard, but make the hackathon entry about one sharp promise: useful help instead of dead-end hold time, with a safe path back to a human.

The dental receptionist is the demonstration environment, not the product's entire identity. The configurable engine is the technical foundation. The standout moment is the caller changing a request mid-conversation, the system cancelling the stale action, completing the corrected request once, and handing off the remaining issue with context intact.

Do not add features to make the platform look larger. Add proof that makes the one workflow more reliable, more useful, and easier for a stranger to test.

The success condition is not “the AI can talk.” It is “the caller got somewhere, the system did not make an unauthorized change, and the human did not have to start from zero.”
