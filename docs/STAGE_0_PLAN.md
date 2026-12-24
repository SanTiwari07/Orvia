# Orvia: Stage 0 plan

Approved on 24 December 2026, with the changes below. The product rules live in [the master plan](../brand/PROJECT_MASTER_PLAN.md).

## 1. What was decided

| # | Decision |
|---|---|
| 1 | **Speech:** Google Chirp 3 HD voices and Deepgram. Final only after you listen, and after I measure how fast they start |
| 2 | **AI model:** test Claude Haiku 5.5 against Claude Sonnet 5.6. Free options are in section 6 |
| 3 | **Demo business:** a salon. The second agent is order support that never gives refunds |
| 4 | **Call card:** the Orvia symbol, never a photo of a person |
| 5 | **Theme:** light only |
| 6 | **Public demos:** 3 minutes a call, 5 calls a visitor a day. Judges have separate access and their own minutes |
| 7 | **Public repo:** a new, clean one, when you say so |
| 8 | **No pricing:** no plans, prices, bills, trials or upgrade messages anywhere. Cost appears only in admin |
| 9 | **No spending:** free allowances and credits only. I ask before anything that could be charged |
| 10 | **Hosting:** decided separately. The project stays easy to host anywhere |
| 11 | **Real calls first:** the day credits arrive, the current stage pauses and we make one basic real call |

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
| Voice demo call | `/demo` | 3 |
| Sign in | `/sign-in` | 2 |
| Report an agent | `/report` | 2b |

**Owner app**

| Screen | Address | Stage |
|---|---|---|
| Home | `/app` | 6 |
| Agents | `/app/agents` | 4 |
| Hire an agent: role, job, knowledge, limits, voice, check, number, go live | `/app/hire/...` | 4 |
| Agent: overview, job, knowledge, limits, voice, safety checks, versions | `/app/agents/...` | 4 |
| Call screen ("Talk to Maya") | opens over the agent page | 3 |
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

**Recommendation: Google Chirp 3: HD for voices, Deepgram for speech-to-text.**

| | Google + Deepgram | ElevenLabs for both |
|---|---|---|
| Same voices in Conversation Relay | Yes | Yes, and it is Twilio's default |
| Allowed in a product for other businesses | I found no plan limit in Google's terms. Deepgram's terms cover apps with end users | **Only on Scale, $299 a month, or higher.** Free, Starter, Creator and Pro are excluded |
| Voices, per 1,000 characters | $0.03 | $0.04 to $0.08 |
| Speech-to-text, per minute | $0.0077 | About $0.0037 |
| Free allowance | 1 million characters a month, plus $200 of Deepgram credit | Non-commercial use only |
| Voices made from a real person | Not that I found. They are Google's own prebuilt voices | Often. Many library voices are shared by their owners |

- **Cost of a preview call:** about 2 cents a minute for speech, and well under 1 cent for Haiku. This assumes the agent talks for half the call.
- **Free allowance covers:** roughly 2,200 minutes of Google voice a month, and about 26,000 minutes of Deepgram in total.
- **Storing samples:** I found no rule against it in Google's service terms, and Google does not claim ownership of what is generated. This is my reading, not legal advice.
- **Sign-up:** Google asks for a payment card, even for free use. Deepgram does not. Read section 7 before adding a card.
- **Main doubt:** ElevenLabs may sound more natural. I cannot judge that by ear, so please play a few on [Twilio's voice page](https://www.twilio.com/docs/voice/conversationrelay/voice-configuration) and [Google's voice page](https://cloud.google.com/text-to-speech/docs/chirp3-hd). Voices sit in one config file, so changing later is small.

The eight proposed voices, with their backups, are in section 8 of the master plan. Every ID is in Twilio's current docs. The style words need your ear before they are final.

**Twilio, for comparison:** a phone call costs $0.0785 a minute and a browser call $0.074. Twilio lists 30 free Conversation Relay minutes, 75 voice minutes and a first month of a US number after you upgrade.

## 6. Is a free AI option good enough for development?

**Partly.** My suggestion:

| Work | Use | Cost |
|---|---|---|
| Automated tests | A scripted stand-in that always answers the same way | Free, and repeatable |
| Building conversations | Claude Haiku 5.5 | About $1 for 500 minutes of calls, by my estimate |
| Choosing the model | Haiku 5.5 against Sonnet 5.6, on the same test calls | About $0.33. It shows the cost and asks first, and stops at the daily limit |

- **You may already have free credit.** Claude Max, Ultra and Team plans include monthly API credit ($100 on Max). You claim it on claude.ai under Settings, then Billing. Free and Pro plans do not include it.
- **Google Gemini's free tier** works for rough testing with made-up data. I would not rely on it: Google uses free-tier conversations to improve its products and people may read them, and passing tests on a different model proves little about ours.
- **Groq's free tier** allows about 100 requests a day on the models I checked, which is only a handful of calls.

## 7. Before you add a card to Google

**The safest route is the free trial.** A new Google Cloud account gets $300 of credit for 90 days. Google says there are no automatic charges, and the account closes if the credit or time runs out. **Do not press "Upgrade" to a paid account.** The trial is only for people who have never been a paying Google Cloud customer. If you have been, stop and tell me.

**Then set a budget alert:**

1. In the Google Cloud console, open **Billing**, then **Budgets & alerts**.
2. Choose **Create budget**, select **Alerts only**, and name it "Orvia".
3. Under scope, pick the Orvia project.
4. Set the amount to $1.
5. Keep the email alerts at 50%, 90% and 100%, then choose **Finish**.

**An alert does not stop charges.** It only sends an email, and cost data can arrive a day late. Google also has spend caps that pause a service, but they do not cover text-to-speech yet. That is why our own daily limits are the real stop.

**Daily limits in our code**

| Limit | Starting value |
|---|---|
| Google voices | 30,000 characters, which keeps a full month under the free 1 million |
| Deepgram | 120 minutes |
| AI model | $0.50 |
| Public demo calls | 60 minutes |
| Judges' calls | 60 minutes, kept separately |

When one is reached, calls in progress finish and new ones get a polite message saying when to try again.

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
| Now | Request the hackathon promo code. Codes are not sent out until after 4 January |
| During stage 2 | Create an Anthropic API key, after claiming any free credit you have |
| Before stage 3 | Follow section 7, then create Google Cloud and Deepgram keys. Listen to the voices |
| When credits arrive | Create and upgrade the Twilio account |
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
| **3** | Preview calls, call screen, microphone help, captions, voices and samples, natural speech, public limits, listening test | Talking to an agent and scoring ten calls |
| **4** | Eight-step hiring with spoken job description, ID card, required checks, numbers, go-live block | Hiring an agent, making it fail, then fixing it |
| **5** | Twilio setup command, browser and phone calls, interruptions, keypad, reconnects, handover to an Indian mobile, "Make a test call" | Calling the number |
| **6** | Home, calls, "Needs you", usage, second agent | Checking that your calls appear correctly |
| **7** | Admin area, cost, security review, one start command, README, MIT licence | Starting it from a clean copy using only the README |

**Every stage ends the same way:** all tests run, every changed screen opened at 390 and 1440 pixels and compared with the reference, contrast and keyboard use checked, and a list of anything untested. Then I stop for your approval. Nothing is committed or pushed until you say so.

- **Animations:** first versions of the logo intro and hero card came in stage 1. Stage 4 builds the hiring card, safety check results and go-live screen with simple motion. Sanskar then improves all of them in one go, after the stages.
- **Moved earlier:** the owner's Settings page and the admin System page came in stage 2, so each login has a real page to open. The one start command came in stage 2 too.
- The hero demo in stage 1 is silent with captions. Its sound is added in stage 3, once a voice provider is approved.
- "Talk to it yourself" appears on the landing page in stage 3, when it works.
- Twilio message handling is written with tests in stage 5. It stays marked **unverified** until you make a real call.
- Pricing, payments and anything marked [Later] are not built.
- **When Twilio credits arrive,** whatever stage we are in pauses at a safe point for one basic real call.

## 12. Main risks

| Risk | What I will do |
|---|---|
| Credits arrive late | Stages 1 to 4 do not need Twilio. We decide together on 8 January |
| Stopping the agent mid-sentence in preview calls | Twilio does this for us, but in channel 1 we build it. First thing built in stage 3 |
| Google voices start slowly | Measure in stage 3 against the 1.5 second target before building on them |
| A preview call sounds better than a phone | Phone audio is narrower. The listening test is repeated on a real phone in stage 5 |
| Judges need a working app until 16 February | Hosting is your separate decision. It has to be settled before we submit |
| The schedule is tight | New features stop on 17 January. The master plan has the cut list |

## 13. Not checked yet

- No voice has been listened to.
- No speech, AI or Twilio account has been used.
- No call to or from India has been made.
- Reply speed is a target, not a measurement.
- Whether the name Orvia is free to use.
