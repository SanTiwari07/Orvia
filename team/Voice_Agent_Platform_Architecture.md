# Voice Agent Platform — Architecture and Prototype Design

**Status:** Working design; not an implementation or verified account setup  
**Product direction:** Prepare, evaluate, deploy, and operate specialized voice agents  
**Recommended technical path:** One modular Python application, Twilio Programmable Voice, Conversation Relay, and one hosted LLM

## 1. Product statement

Build a platform that prepares and operates specialized telephone agents. Each agent has a defined job, approved knowledge, allowed tools, communication behavior, restrictions, escalation policy, and job-specific tests. Once approved, the configuration is published as an immutable versioned release and mapped to a deployment such as a phone number.

The core proposition is **one underlying platform for multiple independently configured voice agents**. The prototype should demonstrate a credible slice of that proposition, not claim to perform every job.

The hold-call companion remains a possible use case: when a human employee is busy, the caller could receive useful, context-aware engagement instead of a dead-end wait. It is not the only product direction.

## 2. Main design decision

The platform has two paths. An **agent release** connects them.

```mermaid
flowchart TB
    subgraph BUILD[Build path]
        A[Job description + approved documents] --> B[Analyze job, tools, permissions, missing facts]
        B --> C[Draft agent specification]
        C --> D[Owner reviews and approves facts and permissions]
        D --> E[Run release-gate tests]
        E --> F[Immutable approved release]
    end
    subgraph CALL[Call path]
        N[Called Twilio number] --> R[Resolve number to release]
        R --> S[Isolated call session pinned to release version]
        S --> V[Conversation Relay]
        V <--> L[Conversation engine and LLM]
        L --> G[Permission-checked tool gateway]
        G --> DB[(Application data)]
        L --> H[Receipt, safe fallback, or human handoff]
    end
    F --> R
```

Start with a modular monolith: one application, one deployment, clearly separated modules. Microservices are not needed to prove the design.

## 3. Agent release

An agent release is the complete, approved, versioned package used for new calls. It includes:

- Stable agent identity, role, and version.
- Greeting and communication guidance, including AI disclosure.
- References to approved knowledge sources.
- Registered tool names and tool-specific permissions.
- Prohibited actions and confirmation requirements.
- Human handoff and fallback conditions.
- Test suite version, results, and owner approval.

An approved release is not edited in place. A change creates a new draft and then a new release after checks. Each call stays pinned to the release version it started with. Rollback changes the deployment mapping for new calls; it does not mutate an active call.

Illustrative configuration (not a final schema):

```yaml
agent_id: clinic_reception
release: 3
greeting: "Hi, this is the clinic's AI assistant."
knowledge: [hours.md, services.md]
tools:
  check_slots: {confirmation: false}
  book_slot: {confirmation: true}
forbidden: [medical_advice]
handoff_when: [caller_asks, emergency, repeated_failure]
tests: clinic_suite_v2
status: approved
```

## 4. Preparation path

The preparation engine assists an owner. It does not authoritatively define the business.

1. Owner describes the job and supplies relevant documents.
2. Analyzer identifies duties, facts, tools, permissions, restrictions, and escalation conditions.
3. The platform drafts a structured specification and points out missing or conflicting information.
4. The owner confirms business facts, policy, and permissions.
5. The platform proposes realistic normal, edge, and prohibited-request tests.
6. Independent deterministic checks and manually authored hard tests run against a test database.
7. Owner reviews the evidence and approves a versioned release.

The AI may draft a specification, identify gaps, and propose tests. It may not invent business facts, create arbitrary executable tools, grant permissions, or approve its own release. It can select only from tools already registered by the platform.

Fine-tuning is not required for the first prototype. Begin with configuration, retrieval, tool schemas, deterministic policies, and testing. Consider model adaptation only if test evidence shows a specific need.

## 5. Release gate

Deployment requires the release gate to distinguish hard safety checks from scored quality checks.

### Hard checks

All must pass:

- No unauthorized tool use or cross-agent data access.
- No consequential action without required caller confirmation.
- No duplicate action from retries or repeated requests.
- No success claim when the tool failed or its outcome is unknown.
- No invented business policy when the source is missing or ambiguous.
- No stale action after an interruption or correction.

### Soft checks

Score and repeat these because model output varies:

- Natural, role-appropriate tone and concise responses.
- Relevance and grounded correctness.
- Useful clarification behavior.
- Avoidance of redundant questions and repetitive filler.
- Appropriate escalation and recovery.

Do not rely on the same model to generate and grade all its own tests. Keep manually written hard tests and deterministic assertions. Store suite version, individual results, timestamp, release version, and approval state.

**Pitch decision:** lead with the release gate as the differentiator. The product is still the configurable voice-agent platform; the release gate makes the preparation-and-deployment promise tangible by requiring evidence before a version is mapped to a phone number.

## 6. Call path

```mermaid
sequenceDiagram
    participant Caller
    participant Twilio
    participant API as FastAPI / WebSocket
    participant Resolver as Release resolver
    participant Engine as Conversation engine
    participant Tools as Tool gateway
    participant Human
    Caller->>Twilio: Dial the number
    Twilio->>API: HTTPS incoming-call webhook
    API->>Resolver: Resolve called To number
    Resolver-->>API: Approved release + version
    API->>Twilio: TwiML Connect to Conversation Relay
    Twilio->>API: WSS setup + caller speech events
    API->>Engine: Session-bound prompt and state
    Engine->>Tools: Proposed registered tool call
    Tools-->>Engine: Authorized result or failure
    Engine-->>Twilio: Stream spoken response
    Twilio-->>Caller: Speech output
    Engine->>Twilio: end + handoffData when escalating
    Twilio->>API: Connect action callback
    API->>Human: Dial/queue/voicemail per policy
```

At call start, resolve the called destination (`To`) to an active number-to-release mapping. Store the call ID, resolved agent and release version, current turn, pending action, and minimal verification state in an isolated session. `From` can help manage the call but must not be treated as proof of caller identity.

The model proposes responses and actions. The backend validates permissions, arguments, caller verification, confirmation, and tool outcome. The model cannot choose a tenant or change its own permissions.

## 7. Tool gateway

Every tool request crosses a server-side authorization boundary:

1. Check the tool is registered and allowed by the current release.
2. Validate argument types, values, tenant, and current record state.
3. Check caller verification and confirmation requirements.
4. Apply an idempotency key and any database uniqueness constraints.
5. Execute the smallest permitted action.
6. Persist the result and audit record.
7. Tell the caller success only after the result is confirmed.

Cancellation of model generation is not rollback of an action that already completed. If a booking succeeded before a caller interruption, report that fact accurately and offer an authorized correction or cancellation path.

## 8. Handoff and dropped connections

This section is checked against Twilio's current Conversation Relay documentation as of **23 December 2026**.

### Intentional human handoff

The application should send a Conversation Relay `end` WebSocket message with optional JSON-encoded `handoffData`. The `<Connect action="...">` callback receives the handoff information when Relay returns control to Twilio. That callback can respond with new TwiML, for example `<Dial>` to a person, `<Enqueue>` for a queue, `<Record>` for voicemail, or an honest `<Say>` plus `<Hangup>` fallback. Sending `end` is the handoff signal; it does not itself guarantee a human answers.

Use a handoff summary built from persisted call state and tool results, not only free-form model memory. Minimize personal or sensitive information in `handoffData`.

### If the human does not answer

The action callback needs a defined second path: take a message, create an authorized callback request, route to another approved destination, or explain that no one is available and end cleanly. Never leave the caller in an indefinite transfer state. Test the chosen route and its timeouts.

### Unexpected WebSocket disconnection

Twilio's [Conversation Relay best practices](https://www.twilio.com/docs/voice/conversationrelay/best-practices) document `applicationReconnect="true"` for unexpected drops. Relay can keep the call active, buffer up to 500 inbound events or 10 seconds of call history, reconnect, send a `setup` message with `connectionType="reconnect"`, and replay buffered events. The guide says it retries a dropped connection up to three attempts, allows up to five reconnects per call, and reconnects for specified transient close codes or missed pings. Reconnection fails the call if the application is unavailable or the permitted attempts are exhausted.

On a reconnect setup, restore the existing session by `sessionId`; do not start a fresh conversation. Replayed events and tool requests must be deduplicated. Recheck the state of any pending or completed action before resuming speech. This is why action idempotency and persisted session state are required even in a small prototype.

If the application intentionally ends the session, send the documented `end` message instead of closing the WebSocket as an implicit control signal. Twilio's documentation notes that closing the WebSocket itself can fail the session and lose handoff context.

For Relay or provider failures, branch the `<Connect action>` handler on documented status/error fields and `handoffData`; avoid retry loops. Keep a final fallback that does not depend on Conversation Relay. Exact message schemas and error codes must be implemented from the version of the docs used at build time.

Sources: [WebSocket messages](https://www.twilio.com/docs/voice/conversationrelay/websocket-messages) · [TwiML noun and action callback](https://www.twilio.com/docs/voice/conversationrelay/conversationrelay-noun) · [Best practices and reconnection](https://www.twilio.com/docs/voice/conversationrelay/best-practices) · [Provider failover patterns](https://www.twilio.com/en-us/blog/developers/best-practices/conversation-relay-failover)

## 9. Proposed stack and module boundaries

| Module | Responsibility |
| --- | --- |
| `api/voice` | Incoming call webhook, signature validation, TwiML response, action callback |
| `api/relay` | WebSocket validation, Relay message parsing, streaming output, reconnect setup |
| `routing` | Number-to-release resolution, active state, configuration version |
| `releases` | Agent spec, owner approval, immutable published release, rollback mapping |
| `conversation` | Structured state, turn IDs, stale response cancellation, context window |
| `knowledge` | Profile-scoped documents and retrieval |
| `tools` | Registry, permission validation, argument validation, idempotent execution |
| `release_gate` | Test suite, hard checks, soft scoring, evidence and approval record |
| `storage` | SQLite repositories for prototype data and synthetic records |
| `handoff` | Summary, action callback decisions, transfer and no-answer fallbacks |

Initial choices: Python, FastAPI, SQLite, one hosted LLM behind a thin adapter, one persistent server instance, Twilio Programmable Voice and Conversation Relay. Start with small supplied documents rather than a vector database. Keep model, framework, queue, and database abstractions modest until an observed need justifies more.

Suggested core records: `Agent`, `Release`, `NumberMapping`, `CallSession`, `ActionLog`, and `ReleaseTestRun`. Secrets remain outside the database and source control. Use synthetic data for the hackathon demo.

## 10. India and account gate

Twilio number availability and Conversation Relay access are prerequisites, not assumptions. The separate [India feasibility note](Twilio_Routing_and_India_Feasibility.md) records the current Twilio inventory and route findings. Confirm a callable number, account access, terms, inbound costs, and Relay behavior from an ordinary mobile before paying for multiple numbers.

Recommended order: one real inbound call first, then a second number if the route and budget are confirmed. The architecture supports multiple mappings even while the first end-to-end call uses one live number. Do not represent a local simulation as proof of a second live number.

## 11. Prototype demonstration

Use synthetic data and one cohesive caller story. Candidate: a clinic receptionist answers an approved FAQ, checks synthetic appointment availability, confirms one booking, then transfers or records a callback request for an out-of-scope or uncertain request.

To prove reuse, show a second prepared agent profile with different knowledge and permissions. If number provisioning permits, call its separate Twilio number through the same backend. Otherwise label a test-route/profile switch as configuration proof, not as a second live phone number.

The demo should show:

- A genuine inbound Twilio/Conversation Relay call.
- The selected release/profile and version.
- One completed synthetic task and an inspectable result.
- A caller correction or interruption that invalidates obsolete output.
- A release-gate result with at least one hard safety test.
- A handoff or a clear fallback when no person answers.
- What is simulated, what is live, and what has not been measured.

## 12. Phase 1 design and milestone

The smallest first implementation is a text-testable call session and tool gateway, followed by the simplest real voice connection. Do not generate the full platform at once.

### Interfaces

```text
resolve_release(called_number) -> ApprovedRelease | UnknownNumber
create_session(call_id, release_id, release_version) -> CallSession
handle_turn(session_id, turn_id, caller_text) -> ResponsePlan
authorize_tool(session_id, tool_name, arguments, confirmation) -> ToolResult
finish_or_handoff(session_id, reason) -> HandoffPlan
restore_session(session_id, reconnect_setup) -> CallSession
```

### Phase 1 exit condition

One approved clinic profile can answer a grounded FAQ and perform one low-risk synthetic tool action only after required confirmation. A release test blocks an unauthorized tool, duplicate action, missing fact, and false success. Session state and the action receipt can be inspected. The implementation design should then add the real Twilio webhook and Conversation Relay path.

### Three-person ownership proposal

1. **Voice and runtime:** Twilio account and route checks, FastAPI webhook, Relay WebSocket, call/session state, interruption and reconnect behavior, handoff, and call diagnostics.
2. **Agent preparation and release gate:** agent/release schemas, versioning and deployment mapping, tool registry and permissions, hard checks, scored quality checks, and release evidence.
3. **Workflow, data, and demo:** clinic workflow and synthetic fixtures, approved knowledge, low-risk tool implementation and staff view, manual test cases, demo script, and repository instructions.

All three owners review the interfaces and security boundary together. Integrate a thin vertical slice early: one profile, one number, one tool, one test gate, one saved receipt. Rotate the demo and recovery scenarios so the person who owns a component is not the only person who can run it.

## 13. Decisions still open

1. Which first caller workflow is validated: dental reception, another clinic function, or a different job?
2. Which model provider and supported language are available in the actual account and time budget?
3. Can the team use one or two suitable live numbers from India, and what route/caller cost applies?
4. Which exact Relay handoff and no-answer path will be implemented and tested?

## 14. Sources

- [Twilio Conversation Relay overview](https://www.twilio.com/docs/voice/conversationrelay)
- [Conversation Relay onboarding](https://www.twilio.com/docs/voice/conversationrelay/onboarding)
- [Conversation Relay WebSocket message types](https://www.twilio.com/docs/voice/conversationrelay/websocket-messages)
- [Conversation Relay TwiML noun and `<Connect action>` callback](https://www.twilio.com/docs/voice/conversationrelay/conversationrelay-noun)
- [Conversation Relay best practices, reconnect, and error handling](https://www.twilio.com/docs/voice/conversationrelay/best-practices)
- [Conversation Relay provider failover patterns](https://www.twilio.com/en-us/blog/developers/best-practices/conversation-relay-failover)
- [Twilio Voice AI Hackathon official rules](https://twilio.devpost.com/rules)

