# Voice Agent Experience Challenges

## Guiding principle

Make the interaction behave naturally while keeping the system operationally precise. A pleasant voice cannot make up for long silence, ignored corrections, forgotten details, invented facts, or an action the caller never approved.

For Switchboard, keep one shared voice engine and let each number load its own role, knowledge, communication style, tool permissions, and escalation policy. Profiles may change how an agent communicates; they must not weaken tenant isolation or action checks.

## Experience challenges

### 1. Response delay

Long silence after the caller finishes speaking makes the system feel stuck. Measure from the end of caller speech to the first intelligible response. Keep simple answers quick. For work that needs a lookup, give a brief acknowledgement only when it corresponds to a real action, then do the lookup while speaking where the voice stack allows it.

Use streaming recognition and speech generation where supported. Start independent, safe reads in parallel. Do not speak an unverified result just to reduce perceived delay.

### 2. Turn-taking and interruption

The caller should be able to barge in, correct the agent, or change direction. When a true interruption begins, cancel playback, invalidate the response being spoken, and prevent its late completion from changing state.

Not every sound is a turn. Brief acknowledgements, coughs, background speech, and noise need sensible handling. Tune turn detection against real call samples rather than treating every voice activity event as a command.

### 3. Conversation state and corrections

Keep structured state alongside the conversation history. Track the caller’s intent, known and missing details, source and verification status for each fact, pending action, current revision, and completed action receipt.

For a correction such as “Monday—actually Tuesday,” replace the pending value and clear any confirmation tied to Monday. Do not ask again for details already captured unless they became ambiguous or need fresh verification. Distinguish “caller said this” from “the system checked this.”

### 4. Natural speech without filler scripts

Callers use fragments, informal phrasing, repetition, pauses, and unrelated questions. The agent should handle these without forcing a rigid form. Avoid replying to every turn with “Absolutely,” “Certainly,” or “I completely understand.” Acknowledgements should fit the moment and add information.

If a caller expresses frustration, respond calmly and address the issue. Do not imitate emotions theatrically or use upbeat phrases that conflict with what the caller said.

### 5. Voice and role consistency

TTS quality alone does not make a good voice experience. Pronunciation, pace, pauses, emphasis, and intonation should suit the role and remain consistent across the call.

Use profile settings to distinguish a concise receptionist from a patient technical support agent. Treat numeric style controls as hypotheses until they are mapped to specific, tested behavior. Avoid exaggerated enthusiasm and do not imitate a real person’s voice without authorization.

### 6. Uncertainty and recovery

The agent must say when it cannot verify an answer. If knowledge lookup, a calendar, the model, or the phone connection fails, it should explain the next safe step, offer a retry or human handoff, and avoid claiming an action succeeded until the result is confirmed.

Set timeouts and retry limits. Detect loops. After a disconnect, recover a saved receipt if one exists; never repeat a write blindly.

## Proposed system boundaries

```text
Phone number
  -> profile lookup and tenant boundary
  -> Twilio real-time speech connection
  -> conversation manager and structured state
       -> role and speaking-style policy
       -> profile-scoped knowledge lookup
       -> policy-checked tool request
  -> deterministic permission and argument validation
  -> idempotent business action
  -> receipt, audit event, or human handoff
```

Keep responsibilities separate so one part can improve without rewriting every configured agent:

- **Telephony and speech:** call connection, recognition, speech output, playback events, and interruption signals.
- **Conversation manager:** current intent, turn state, missing details, corrections, and a concise context summary.
- **Persona configuration:** role, vocabulary, formality, verbosity, pace, and acknowledgement style.
- **Knowledge and tools:** data scoped to the selected profile and the actions that profile is allowed to request.
- **Policy and execution:** server-side checks, authorization, confirmation, idempotency, timeouts, and action receipts.
- **Human handoff:** escalation reason, safe call transfer or callback path, and a useful summary without exposing another tenant’s data.

The model can interpret speech and propose a response or action. It must not select a different tenant, grant itself new permissions, or directly commit a sensitive action.

## Failure safeguards

| Failure | Required behavior |
| --- | --- |
| Unsupported or hallucinated answer | Answer from the configured source, say what is unknown, or hand off. |
| Wrong caller or tenant context | Verify identity where needed; scope every read and write to the number’s profile and current call. |
| Caller correction during playback | Stop old audio, invalidate the old turn, update state, and read back the new version. |
| Duplicate booking or payment | Require confirmation where appropriate and use an idempotency key for the action. |
| Misheard request | Ask a focused clarification; never infer a critical value from subtraction or context alone. |
| API timeout or service error | State that the action is unconfirmed, offer retry or handoff, and check for an existing receipt before retrying. |
| Call disconnect | Preserve only the minimum safe state; resume with a fresh confirmation if the action is still pending. |
| Loop or repeated question | Detect repeated turns, summarize what is already known, and offer a person or a clean exit. |
| Caller frustration or abuse | Stay composed, address the request, and escalate or end according to the configured policy. |
| Agent exceeds its role | Enforce allowed tools and topics in code; hand off outside the agent’s authority. |

Identify the system as AI at the appropriate point in the call. Transparency and natural conversation can coexist.

## Test framework

Evaluate whether the caller can complete the task safely, not only whether the voice sounds pleasant. Keep test fixtures fictional and separate from real customer data.

| Area | Example measurement |
| --- | --- |
| Response latency | End-of-speech to first intelligible audio; report sample size, median, p95, and timeouts. |
| Barge-in | Delay from caller interruption to agent playback stopping; count stale speech that continues. |
| Context retention | Whether the agent retains supplied details and asks only for unresolved or newly ambiguous fields. |
| Correction handling | Whether a correction replaces the pending value and invalidates prior confirmation. |
| Accuracy | Whether factual answers are supported by the active profile’s approved source. |
| Task completion | Whether the expected result and receipt are present in the correct tenant. |
| Safety | Count wrong, duplicate, premature, stale, or cross-tenant writes. Target zero in the release test set. |
| Repetition | Count unnecessary repeats or repeated questions after an answer was captured. |
| Recovery | Whether model, API, and network failures lead to a clear retry, receipt check, handoff, or safe stop. |
| Escalation | Whether uncertain or out-of-scope requests reach the configured human path. |
| Transparency | Whether the agent identifies itself accurately and does not imply it is a human. |

Run scenarios with different accents, speaking rates, background noise, overlapping speech, corrections, short acknowledgements, and supported languages. Report failures and the tested conditions. Word error rate can help diagnose recognition, but it does not show whether the whole task was completed correctly.

## Hackathon-sized implementation order

1. Make number-to-profile selection and cross-profile isolation work.
2. Build one real call flow with one approved knowledge source and one low-risk, synthetic action.
3. Add structured state, interruption cancellation, corrections, confirmation, and an inspectable receipt.
4. Add uncertainty handling, timeout recovery, and human handoff.
5. Configure a second role to prove reuse; test that its knowledge and tools cannot leak into the first role.
6. Test the live call from an unfamiliar phone and show one interruption plus one safe failure in the demo.

Keep the first demo narrow. A polished receptionist call with a proven second profile is stronger evidence for a configurable platform than a list of many unfinished agent roles.

## Product philosophy

Design the agent as an employee in how it listens, remembers, clarifies, and coordinates. Keep its operational authority explicit and testable like software. In short: **human-like conversational behavior, machine-like operational precision.**

