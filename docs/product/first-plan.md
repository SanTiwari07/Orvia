# Orvia: Stage 0 plan

Approved on 24 December 2026, with the changes below. Updated on 25 December for zero spending, and again when stages 4 to 7 and the languages were built. The product rules live in [the master plan](master-plan.md).

## 1. What was decided

| # | Decision |
|---|---|
| 1 | **Speech:** Deepgram, with one temporary voice. The eight final voices wait for Twilio |
| 2 | **AI model:** Google Gemini's free tier, only with made-up demo businesses. The paid tier stays as an unused option |
| 3 | **Demo business:** a salon. The second agent is order support that never gives refunds |
| 4 | **Call card:** the Orvia symbol, never a photo of a person |
| 5 | **Theme:** light only |
| 6 | **Public demos:** 3 minutes a call, 5 calls a visitor a day. Judges have separate access and their own minutes |
| 7 | **Public repo:** a new, clean one, when you say so |
| 8 | **No pricing:** no plans, prices, bills, trials or upgrade messages anywhere. Cost appears only in admin |
| 9 | **No spending at all for now:** no Google Cloud, billing, card or paid model |
| 10 | **Hosting:** decided separately. The project stays easy to host anywhere |
| 11 | **Real calls first:** the day credits arrive, the current stage pauses and we make one basic real call |
| 12 | **Languages:** English, Hindi and Marathi. The agent follows the caller's language and speed |

## 2. What I found by hiring an agent

I hired "Maya" for Glow Hair Salon on the current site, using the salon text from section 8, from landing page to live.

- All nine problems in section 3 still matter. I saw most of them directly in this run.
- I found seven more. They are now problems 10 to 16 in the master plan, and will be fixed and tested with the nine.
- The most serious: "Never offer discounts" became a duty, no limit was saved, and the limits check still passed.

## 3. Screen map

**Public**

| Screen | Address | Stage |
|---|---|---|
| Landing page, with hero call card | `/` | 1 |
| "Talk to it yourself", behind a switch that is off | `/demo` | 3D |
| Sign in | `/sign-in` | 2 |
| Report an agent | `/report` | 2b |

**Owner app**

| Screen | Address | Stage |
|---|---|---|
| Home | `/app` | 6 |
| Agents, to choose one and talk to it | `/app/agents` | 3A, finished in 4 |
| Hire an agent: role, job, knowledge, limits, voice, check, number, go live | `/app/hire/...` | 4 |
| Agent: overview, job, knowledge, limits, voice, safety checks, versions | `/app/agents/...` | 4 |
| Call screen ("Talk to Maya") | opens over the Agents page | 3A |
| Calls, with a "Needs you" filter | `/app/calls` | 6 |
| One call | `/app/calls/...` | 6 |
| Answer a transferred call in the browser | opens over any page | 5 |
| Phone numbers | `/app/numbers` | 4 |
| Usage: calls and minutes only | `/app/usage` | 6 |
| Settings | `/app/settings` | 6 |

**Platform admin**

| Screen | Address | Stage |
|---|---|---|
| Admin sign in | `/admin/sign-in` | 2 |
| System, with "Make a test call" | `/admin` | 5, finished in 7 |
| Businesses, with jobs to check | `/admin/businesses` | 2b |
| Reports | `/admin/reports` | 2b |
| History | `/admin/history` | 2b |
| Calls and one call | `/admin/calls` | 7 |
| Numbers | `/admin/numbers` | 7 |
| Usage and cost | `/admin/usage` | 7 |

A menu item appears only when its screen is finished, so there are no placeholder pages between stages.

## 4. Keep, change, delete

All paths are inside `web/`.

**Keep**

| What | Notes |
|---|---|
| React, TypeScript, Vite, Tailwind, Radix, lucide icons | The tools are fine |
| `src/ui/kit.tsx` | Buttons, dialogs and fields, restyled. Cable parts removed |
| `src/screens/NotFound.tsx`, `src/main.tsx` | Restyled |
| Browser and accessibility test setup | The tests themselves are rewritten |

**Change**

| Now | Becomes |
|---|---|
| `Landing.tsx` | New landing page matching the reference |
| `Overview.tsx` | Home |
| `Agents.tsx` | Plain aligned list |
| `NewAgent.tsx` and `agent/Setup.tsx` | The eight-step hiring flow and the agent tabs |
| `agent/Gate.tsx` | Safety checks |
| `agent/Releases.tsx` | Versions |
| `Handoffs.tsx` | "Needs you", inside Calls and Home |
| `Calls.tsx`, `CallDetail.tsx` | Results first, conversation hidden until asked for |
| `Numbers.tsx` | Simple table with "Get a number" |
| `Shell.tsx`, `index.css`, `index.html` | New menu, colours, logo, tab icon |
| `src/domain/*` rules and `store.ts` | Move to the Python server. The browser only shows what the server says |
| `tests/domain.test.ts` | Useful cases become server tests |

**Delete**

| What | Why |
|---|---|
| `agent/TryIt.tsx` | Typed chat with an agent |
| `src/ui/Cord.tsx` and drag to connect | Cable visuals |
| `public/icon.svg` | Circuit logo |
| `Tools.tsx` | Owners set this under Limits |
| `CommandMenu.tsx` and the `cmdk` package | Not in the plan, and not useful to owners |
| `domain/seed.ts`, "Simulate a call", simulated scores | Invented data shown as real |
| `src/app/theme.ts` | Light theme only |
| `DESIGN.md`, `README.md` in `web/` | Replaced by `brand/` and one project README |

**New:** `server/` for the Python backend, one start command, a health page and `.env.example`.

The research folders (`team`, `strategy`, `evidence`, `source`, `output`) stay untouched. Some mention the old names, but they are not part of the product.

## 5. Speech provider, cost and limits

**Changed on 25 December: nothing is spent for now, so Deepgram does both jobs.**

| | Now, for preview calls | Later, with Twilio |
|---|---|---|
| Hearing the caller | Deepgram Flux | Conversation Relay |
| The voice | One Deepgram voice, labelled **Temporary voice** | The eight voices in section 8 of the master plan, through Conversation Relay |
| Account or card | A free Deepgram account. No card | Twilio credits |

- **Free credit:** $200, with no card and no expiry date.
- **What a minute uses:** about $0.03 of that credit, so it covers roughly 7,000 minutes.
- **Training:** Deepgram may use audio to improve its models unless we opt out. We do, in every request. Deepgram says this no longer changes the listed price. I found nothing that ties it to the free credit, but the pages do not say so directly.
- **Google Cloud is not used.** The final Google voices play through Twilio, so no Google Cloud account is needed for them either.

**Twilio, for comparison:** a phone call costs $0.0785 a minute and a browser call $0.074. Twilio lists 30 free Conversation Relay minutes, 75 voice minutes and a first month of a US number after you upgrade.

## 6. The AI: Google Gemini's free tier

| Work | Use | Cost |
|---|---|---|
| Automated tests | A scripted stand-in that always answers the same way | Free, and repeatable |
| Preview calls | A free Gemini model | Free, within Google's limits |
| Gemini's paid tier | Kept as an unused option, for real businesses later. It cannot answer while the paid limit is $0 | Nothing |

**Models tried in stage 3B.** All are free, stream their replies and support tools.

| Model | Result on 25 December |
|---|---|
| `gemini-3.5-flash-lite` | **Recommended for now.** Typical answer 1.20 seconds |
| `gemini-3.1-flash-lite` | Allowed. Typical answer 1.02 seconds, but its ordinary calls have not been tested |
| `gemini-helium` | Refused. An error after 27 seconds |
| `gemini-3.6-flash` | Refused. About 14 seconds to answer |

The comparison stopped at our own daily limit, so it has to be finished. The numbers are in the [tracker](status.md#stages-3b-3c-and-3d-real-conversations).

- **Google may use and read free-tier content.** So the server allows only demo businesses with made-up data while it is in use.
- **Google does not publish the free limits.** They are shown only in [AI Studio](https://aistudio.google.com/rate-limit). Please put yours in `.env`, using the two lines explained in `.env.example`.
- **Swapping models** means changing `AI_CALL_MODEL`. Paid Gemini models are refused.

## 7. Staying free

**Billing is not needed for either service.** One thing to check by hand: open [AI Studio](https://aistudio.google.com/api-keys) and make sure the key says **Free**. A key from a project with billing turned on would be charged, and I cannot see that from the key.

**Daily limits in our code**

| Limit | Starting value |
|---|---|
| Gemini | 10 requests a minute, 200 a day |
| Deepgram listening | 60 minutes |
| Deepgram voice | 30,000 characters |
| Deepgram credit | Stops at 90% of $200 |
| Paid AI | $0 |
| Public demo calls | Switched off |
| Demo and judges' accounts | 60 minutes |

We slow down before a limit and stop politely at it, with a message saying when to try again. Nothing retries in a loop.

## 8. Calls to and from India

| Topic | Plan |
|---|---|
| Our number | A US Twilio number. The product never says an Indian one is available |
| Entering numbers | Any country, stored in full international format. `+919876543210` is shown as `+91 98765 43210` |
| Price of a transfer to an Indian mobile | $0.0496 a minute, plus $0.0085 for the incoming call. About **$0.058 a minute**, or 29 cents for the 5-minute limit |
| Permission | The setup command reads whether the account may call India, and says how to turn it on |
| Caller ID | Always our US number. Twilio normally shows the original caller's number, and its India rules only allow non-Indian numbers |
| A transfer fails | The agent comes back and takes a message |
| Forwarding from an Indian number | We warn that it may be blocked or charged at international rates. Verified only after a real test call arrives |
| Other providers | Twilio sits behind the channel interface, so an Indian provider can be added without touching the engine |
| Time zone | India time by default, changeable for each business |

**Unverified until we test with real calls:** an Indian mobile calling the US number, and a transfer to an Indian mobile.

## 9. Skills

| Asked for | Status |
|---|---|
| frontend-design | Installed. Used for all visual work |
| superpowers, all six named | Installed as `beads-superpowers`. Its separate task tracker (`bd`) is not, and is not needed |
| webapp-testing | **Missing.** I will test every screen in a real browser |
| twilio-developer-kit | **Missing.** I will use Twilio's current official docs |

Three other installed design skills overlap with frontend-design, so I will not use them.

## 10. What you do by hand

| When | What |
|---|---|
| Now | Request the Twilio promo code. Codes are not sent out until after 4 January |
| Done | Gemini and Deepgram keys in `.env` |
| Now | Check in AI Studio that the Gemini key says **Free**, and copy its limits into `.env` |
| Now | Score the ten test calls |
| When credits arrive | Create and upgrade the Twilio account, then listen to the eight voices |
| Same day | In the Twilio Console, open Voice settings, then Privacy & Security, and accept the **Predictive and Generative AI/ML Features Addendum**. This is the Conversation Relay onboarding step |
| Same day | Create a Standard API key (needed for browser calls) and choose a number |
| Same day | Check that calls to India are on, under Voice, Settings, Geo permissions |

You put the keys into a local `.env` file yourself. Please do not paste them into chat.

**The setup command** then checks the credentials, reports account status and balance, lists your numbers, sets the webhook addresses on the one you pick, and creates the app entry (a TwiML App) that browser calls need. I have not found a way for it to confirm the addendum, so it will remind you and the first test call will prove it.

**Testing from this computer** needs a temporary secure tunnel so Twilio can reach it. I will tell you before opening it and close it afterwards.

## 11. Stages, and where each part of the brief lands

| Stage | Builds | You test it by |
|---|---|---|
| **1** | Name from one config value, logo, colours, components, landing page, logo intro, hero card with a labelled demo call | Opening the site at phone and desktop width |
| **2** | Server, database, separate owner and admin logins, engine, action gate, usage records, all 16 fixes | Running one test command, and signing in as each role |
| **2b** | Security and trust, added on 24 December: everything in section 16 of the master plan | Approving, suspending and reporting a demo business |
| **3A** | Call screen and connection, stopping mid-sentence, microphone help, captions, free-service limits. Tested with recorded sound | Making a practice call |
| **3B** | One real conversation, 20 timed replies, comparing the free Gemini models | Talking to Maya |
| **3C** | Natural speech: Indian names, times, rupees and phone numbers. Ten test calls | Scoring ten calls |
| **3D** | "Talk to it yourself", behind a switch that is off | Switching it on for yourself |
| **4** | Eight-step hiring with spoken job description, ID card, required checks, numbers, go-live block | Hiring an agent, making it fail, then fixing it |
| **5** | The eight final voices and samples, Twilio setup command, browser and phone calls, interruptions, keypad, reconnects, handover to an Indian mobile, "Make a test call" | Calling the number |
| **6** | Home, calls, "Needs you", usage, second agent | Checking that your calls appear correctly |
| **7** | Admin area, cost, security review, one start command, README, MIT licence | Starting it from a clean copy using only the README |

**Every stage ends the same way:** all tests run, every changed screen opened at 390 and 1440 pixels and compared with the reference, contrast and keyboard use checked, and a list of anything untested. Then I stop for your approval. Nothing is committed or pushed until you say so.

- **Animations:** first versions of the logo intro and hero card came in stage 1. Stage 4 builds the hiring card, safety check results and go-live screen with simple motion. All of them are then improved in one go, after the stages.
- **Moved earlier:** the owner's Settings page and the admin System page came in stage 2, so each login has a real page to open. The one start command came in stage 2 too.
- The hero demo in stage 1 is silent with captions. Its sound waits for the final voices, in stage 5.
- "Talk to it yourself" is built in stage 3D, but stays hidden until you switch it on.
- Twilio message handling is written with tests in stage 5. It stays marked **unverified** until you make a real call.
- Pricing, payments and anything marked [Later] are not built.
- **When Twilio credits arrive,** whatever stage we are in pauses at a safe point for one basic real call.

## 12. Main risks

| Risk | What I will do |
|---|---|
| Credits arrive late | Stages 1 to 4 do not need Twilio. We decide together on 8 January |
| Stopping the agent mid-sentence in preview calls | Twilio does this for us, but in channel 1 we build it. First thing built in stage 3 |
| A free limit runs out during a demo | We count every request, slow down early and say when calls return |
| The free AI is weaker at tools than a paid one | The gate and sentence checks do not trust any model. Our own safety calls test each model, and any that has not passed them is refused |
| A preview call sounds better than a phone | Phone audio is narrower. The listening test is repeated on a real phone in stage 5 |
| Judges need a working app until 16 February | Hosting is your separate decision. It has to be settled before we submit |
| The schedule is tight | New features stop on 17 January. The master plan has the cut list |

## 13. Not checked yet

- Nobody has scored the ten test calls.
- No Hindi or Marathi speaker has talked to the agent. Those callers were computer voices.
- The comparison of the two free Gemini models is not complete.
- No Twilio account has been used.
- No call to or from India has been made.
- Reply speed with Conversation Relay. In preview calls it is 1.91 seconds, slower than the 1.5 second target.
- Whether the name Orvia is free to use.
