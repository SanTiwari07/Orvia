# Twilio Routing and India Feasibility

## Why this note exists

The latest project notes in Downloads describe a shared voice engine with one or more Twilio numbers mapped to prepared agent profiles. This note connects that concept to Twilio’s documented call flow and identifies the India-specific setup questions that should be answered before we plan around multiple numbers.

This is an architecture and feasibility note, not a record that a Twilio account, phone number, backend, or live call has been provisioned.

## The platform idea in technical terms

The engine is shared. Each **deployment profile** supplies a role, approved knowledge, conversation style, allowed tools, limits, and escalation rules. A Twilio number can be mapped to a profile so that the number called selects the agent before the model is involved.

```mermaid
flowchart LR
    A[Caller dials a number] --> B[Twilio Programmable Voice]
    B --> C[HTTPS voice webhook]
    C --> D[Resolve called number to active profile]
    D --> E[Create isolated call session and pin profile version]
    E --> F[Conversation Relay over secure WebSocket]
    F --> G[Shared conversation engine]
    G --> H[Profile-scoped knowledge and allowed tools]
    H --> I[Validate action and confirmation]
    I --> J[Receipt, answer, or human handoff]
```

The model must not choose which agent it becomes. The server resolves the called number, loads the profile, and binds the call session to that profile version. All later knowledge reads and tool calls remain scoped to the same session.

## What Twilio provides

- **Programmable Voice** receives or places calls and invokes configured webhooks with call details.
- **Conversation Relay** connects the live call to an application over a WebSocket and handles speech recognition and text-to-speech. The application still owns the conversation logic, policy, and business actions.
- **Media Streams** is an alternative when the project needs direct audio streams and more control over speech recognition and synthesis. That control adds audio and turn-taking work.
- **Agent Connect** is another accepted event path, but the initial proposal is Programmable Voice plus Conversation Relay because the project’s differentiator is profile preparation and conversation behavior.

Twilio’s [Conversation Relay overview](https://www.twilio.com/docs/voice/conversationrelay) and [onboarding guide](https://www.twilio.com/docs/voice/conversationrelay/onboarding) document the WebSocket/TwiML model. The onboarding guide describes a public HTTPS voice endpoint, a `wss://` application endpoint, and validation of Twilio’s request signature. It also instructs account owners to enable the applicable Predictive and Generative AI/ML Features Addendum for Conversation Relay. Check the current console and terms for the actual account before live calls.

## One number per agent: feasible architecture, conditional deployment

The number-to-profile model fits Twilio’s webhook routing. Multiple numbers can point at the same backend; the backend uses the called `To` number to resolve the profile. This does **not** require a separate LLM or a separate codebase for each agent.

Keep the mapping in an application-owned table, for example:

| Called number | Profile ID | Profile version | Status |
| --- | --- | --- | --- |
| `+1…` | `dental-reception` | `v1` | active |
| `+1…` | `clinic-information` | `v1` | test |

At call start, store the Twilio call ID, called number, resolved profile ID, and configuration version in a short-lived session. Do not use the caller’s number as tenant identity. Do not let an LLM select a profile or load another profile’s data.

## India-specific feasibility finding

Twilio’s current [India Voice pricing page](https://www.twilio.com/en-us/voice/pricing/in) says Twilio does not offer voice-enabled numbers in the India locale, while listing international numbers from other locales that may be used to make and receive calls. The page shows international numbers starting at **US$1.15/month**, but that starting price does not confirm that a particular number is available, voice-capable, suitable for the intended inbound route, or the final cost.

Twilio’s [India Voice Guidelines](https://static1.twilio.com/en-us/guidelines/in/voice) state that outbound calls to India can only be made from international (non-Indian) numbers. The notes should therefore distinguish these cases:

- A Twilio number in an international locale may be usable for an inbound demo, subject to its capabilities, account settings, and route.
- Callers in India may incur international calling charges when dialing a non-Indian number; confirm the exact route and disclose likely caller cost.
- A browser or outbound-call option is not automatically a workaround. Outbound destinations and caller-ID rules must be checked against the selected number and account.
- Number availability, local regulations, and routing can change. Verify the specific number in the Twilio Console and test it from an ordinary Indian mobile phone before building around it.

These pages establish the inventory and stated route constraints. They do not prove that a particular number will complete a live Conversation Relay call from the team’s location.

## Trial and account constraints to check

The hackathon [official rules](https://twilio.devpost.com/rules) say trial accounts have limited usage and that Conversation Relay is not available on trial accounts. Twilio’s [trial guide](https://www.twilio.com/docs/usage/tutorials/how-to-use-your-free-trial-account) and [trial restrictions article](https://help.twilio.com/articles/360036052753) describe additional verification, concurrency, and number-provisioning limits. Check the current Console because account-specific controls may differ.

Before coding a multi-number demo, verify:

1. The account is active and can enable Conversation Relay.
2. The applicable AI/ML terms and provider settings are accepted for this use.
3. The candidate number can be provisioned and receive calls from India.
4. The caller cost, inbound and Relay rates, number rental, and any hosting/model costs are understood.
5. A second number can be provisioned if the two-number experiment is still desired.

## Recommended first experiment

The Downloads note suggests testing two numbers early. That is useful only if number availability does not consume the build window or budget. Since India-specific provisioning and routes are a dependency, use this order:

### Gate 0: resolve the number path

- Check current number inventory and capabilities for a candidate international number.
- Confirm the account can use Conversation Relay and request any available hackathon credit if appropriate.
- Estimate caller and project costs for a real inbound call from India.
- If the available route is unclear, contact Twilio support before buying multiple numbers.

### Gate 1: make one real inbound call

- Deploy a minimal HTTPS voice webhook and WSS endpoint.
- Validate Twilio signatures on the webhook and WebSocket handshake.
- Load a single test profile from the called number.
- Confirm the caller’s speech reaches the application and generated text is spoken back.
- Repeat from an ordinary mobile phone that is not the Twilio account owner’s phone.

### Gate 2: prove shared-engine reuse

- Add a second profile with different approved facts and permissions.
- First prove profile switching in a controlled local or test configuration.
- Add a second Twilio number only after the first inbound route works and a second suitable number is confirmed.
- Test two simultaneous calls and verify separate sessions, profile versions, knowledge, tools, and receipts.

The central architectural claim is reusable even if the first demo can only use one number: the called number is the production routing key, and an internal test route can exercise profile isolation while phone inventory is being confirmed. Be clear in the demo about which parts use a second live number and which are configuration tests.

## MVP stack and boundaries

| Concern | First implementation |
| --- | --- |
| Telephony and speech | Twilio Programmable Voice + Conversation Relay |
| Backend | One Python ASGI service with HTTPS and WSS routes |
| Profile registry | Small application-owned table mapping numbers to profile IDs and versions |
| Call state | Isolated per-call state; no cross-profile memory |
| Knowledge | Small approved FAQ or document set for the selected demo profile |
| Tools | One low-risk synthetic action with server-side validation and confirmation |
| Data store | SQLite for an isolated prototype; consider a hosted database only when deployment needs require it |
| Interface | A simple staff/demo view that shows the profile and result without exposing secrets or another tenant’s data |

Do not begin with a multi-agent framework, fine-tuned model per role, or a complex admin portal. The profile needs instructions, retrieval, tools, permissions, and job-specific tests; fine-tuning is only justified if evidence shows those controls are insufficient.

## Risks and mitigation

| Risk | What could fail | Mitigation |
| --- | --- | --- |
| India number route | The number cannot be obtained or called from the team’s mobile network. | Prove one inbound call before multi-number work; retain a browser test path only as a clearly labeled fallback. |
| Trial account | Relay or additional number provisioning is blocked. | Check upgrade/credit access early; track actual charges. |
| Wrong profile | A call loads the wrong knowledge or tools. | Resolve `To` server-side, pin profile version, and test unknown or inactive numbers. |
| Cross-session leakage | Two calls share context or permissions. | Per-call state, explicit tenant keys, and simultaneous-call tests. |
| Stale action after interruption | A prior request executes after the caller corrects it. | Cancel or invalidate the revision; require a fresh readback and confirmation. |
| Model invents a result | Agent says a booking or update succeeded when a tool failed. | Speak success only after a verified tool result and return its receipt. |
| Human handoff unavailable | Transfer is not supported by the chosen route or account. | Validate transfer options; provide a truthful callback or staff-request fallback. |
| Contract or data concern | Use of speech/AI services has terms or notice requirements. | Review current Twilio and provider terms, disclose AI use, and use synthetic data for the contest demo. |

## Project recommendation after reading the notes

Keep the product vision: **one shared engine, many prepared agents, one profile selected by each call’s route**. For the first contest build, choose one practical workflow and one safe synthetic action. A dental receptionist remains a good demo candidate, but number provisioning from India is now a first-stage risk to validate, not an assumed detail.

The implementation priority is:

1. Confirm an eligible account and callable number.
2. Complete one real inbound Conversation Relay call.
3. Bind the call to an isolated profile.
4. Add one useful, confirmed synthetic action.
5. Demonstrate a second profile and, if available, a second live number.
6. Measure latency, interruption behavior, task completion, stale actions, and profile isolation.

## Sources checked

- [Twilio Conversation Relay](https://www.twilio.com/docs/voice/conversationrelay)
- [Conversation Relay onboarding](https://www.twilio.com/docs/voice/conversationrelay/onboarding)
- [Programmable Voice pricing in India](https://www.twilio.com/en-us/voice/pricing/in)
- [India Voice Guidelines](https://static1.twilio.com/en-us/guidelines/in/voice)
- [Twilio trial account guide](https://www.twilio.com/docs/usage/tutorials/how-to-use-your-free-trial-account)
- [Twilio trial restrictions](https://help.twilio.com/articles/360036052753)
- [Twilio Voice AI Hackathon official rules](https://twilio.devpost.com/rules)

Current prices, inventory, terms, and routes need to be rechecked in the account before purchase or demo planning.

