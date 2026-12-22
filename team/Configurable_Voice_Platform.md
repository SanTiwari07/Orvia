# Configurable Voice Platform

## The idea

One voice-agent engine can serve different organizations and roles. Each Twilio number loads a configuration that defines who the agent is, what it knows, which actions it may take, how it speaks, and when it must hand the call to a person.

Examples:

- A clinic number answers location and preparation questions, helps with appointment requests, and routes urgent or uncertain medical questions to staff.
- A dental office number handles office FAQs and appointment changes using its own approved information and a fictional calendar.
- A licensed public figure or fictional character number offers a conversational experience using an approved knowledge base.

The product is the configurable platform. The caller experiences one focused agent at a time.

## My recommendation for the hackathon

Keep the platform vision, but enter with one narrow, complete use case. The strongest first demo is a **dental office receptionist** using a synthetic calendar. It is easy for judges to understand, naturally fits phone calls, and can show a real action instead of a generic Q&A bot.

Show that the same backend can load a second configuration, such as a general clinic information line. Keep both examples in the same healthcare workflow for the first version. A celebrity character belongs to the creative NPC track and would make the initial entry feel like two different products.

Possible project name: **Switchboard**

Possible pitch: “Switchboard turns each Twilio number into a configured voice agent. For this demo, one number acts as a dental receptionist: it answers office questions, checks a fictional schedule, and requests an appointment change. The same call engine loads a different approved knowledge base and policy for another number.”

## Why this could stand out

- It demonstrates Twilio as the real-time voice and routing layer, rather than adding a phone number to an ordinary chatbot.
- A configuration boundary makes it clear how one implementation can support different roles without mixing their instructions or information.
- The demo can show both a natural conversation and a useful action, with an obvious handoff when the request is outside the agent’s authority.
- The central engineering challenge is concrete: route the call to the right configuration, keep its knowledge and permissions isolated, and preserve the right behavior through interruptions and corrections.

The main risk is breadth. “Agents for hospitals, dentists, celebrities, and anyone” sounds like a platform pitch without proof that any one workflow works well. Judges need to see one caller problem solved end to end. Treat reuse across configurations as the technical proof behind that result.

## MVP

### Configuration fields

Each phone number maps to a versioned profile containing:

1. Organization and role name.
2. Short greeting and disclosure text.
3. Approved FAQ or reference documents.
4. Allowed tools, such as checking a fictional calendar or recording an appointment request.
5. Explicitly blocked topics and actions.
6. Escalation rules and handoff destination.
7. Voice and conversation style.
8. Language and supported hours.

The model may interpret what the caller wants and draft a response. Server-side rules decide whether the requested tool is allowed, validate every argument, and perform the action. Never let the model choose another tenant’s configuration or directly write to a real clinic system.

### First live workflow

1. Caller dials the dental demo number.
2. The number selects the dental profile before the agent answers.
3. The agent answers an office-hours question from that profile’s approved information.
4. The caller asks to move an appointment. The agent checks a fictional schedule, offers a permitted slot, reads back the change, and confirms once.
5. The demo board shows one saved request and the correct tenant. An out-of-scope health question gets a clear staff handoff rather than medical advice.
6. A second configuration is shown with different FAQs and limits, demonstrating that profiles are isolated.

## Proposed architecture

`Twilio number → number-to-profile lookup → Conversation Relay → shared conversation service → profile-scoped knowledge and allowed tools → validated action → tenant-scoped demo record`

Keep the first build small: one service, a small SQLite database, synthetic records, and a simple staff view. Store configuration versions with each call. Keep secrets and Twilio credentials server-side. Add tests for cross-profile isolation, interruptions, stale responses, duplicate confirmations, and unavailable tools.

## Scope boundaries

- No real patient records, diagnosis, treatment advice, prescriptions, or emergency triage.
- No connection to a real clinic calendar or practice-management system in the hackathon demo.
- No cross-number sharing of transcripts, knowledge, or action permissions.
- No unsupported claim that the system is HIPAA compliant; compliance depends on the full service, vendors, contracts, and operating process.
- No claim that one prompt alone makes a role safe. Permissions and validation must be enforced in code.

### Celebrity or character version

The “call a celebrity and ask anything” example is memorable, but using a real person’s name, likeness, or a voice that imitates them can mislead callers and create consent, publicity, and rights issues. Build that version only with clear authorization from the person or rights holder. Without permission, use a fictional character or an openly labeled factual guide that speaks in its own voice and never claims to be the person. Use well-sourced public material, distinguish documented facts from uncertainty, and do not invent first-person memories or opinions.

## How to keep the entry focused

The event has separate practical-agent and voice-first NPC tracks. A configurable platform can support both later, but a single submission should tell one story. I recommend the practical-agent track for the first build:

- One user: a person calling a dental office.
- One job: answer a common question or request an appointment change.
- One verifiable outcome: a correctly scoped appointment request appears in the demo system.
- One meaningful failure: a health question or unsupported request is handed to staff.
- One platform proof: a second profile loads different content and permissions without changing the shared call engine.

## Build sequence

1. Confirm which dental-office task is worth calling about; keep the first version synthetic.
2. Build profile lookup and strict profile isolation.
3. Implement one FAQ lookup and one appointment-request tool.
4. Add Twilio voice, interruptions, confirmation, and safe handoff.
5. Demonstrate a second profile and test that neither profile can access the other’s information.
6. Record the live call early in the video; show the saved result and one refusal or handoff.

## Decision gate

Continue with this direction if a receptionist or office worker can identify a repetitive call that the agent can safely complete and the live demo can prove. If no one can name that task, do not build a broad “platform” shell around hypothetical use cases. Pick a specific workflow first, then show how configuration makes it reusable.

## Next decisions

- Which first vertical should we validate: dental office, general clinic administration, or another phone workflow you know well?
- Do you want to enter Track 1 with a practical agent, or Track 2 with a character experience?
- Is there an existing organization or public figure who has explicitly agreed to be represented?

