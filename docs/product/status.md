# Orvia: where we are

Updated 26 December 2026. **This page is the tracker.** Update it at the end of every stage.

| Stage | What it builds | Status |
|---|---|---|
| **0** | Plan | Done and approved |
| **1** | Name, logo, colours, shared parts, landing page | Done. Look approved, **animations need more work** ([the guide](../design/animation-guide.md)) |
| **2** | Server, database, logins, conversation engine, action gate, the 16 fixes | Done and on GitHub |
| **2b** | Security and trust: approval, suspension, job scan, private details, deletion, two-step sign-in, reports, backups | Done and on GitHub |
| **3A** | Preview calls: the call screen, stopping mid-sentence, free-service limits | Built and on GitHub |
| **3B** | A real conversation on the free services, speed measured, free AI models compared | Done, with two gaps: **the 1.5 second target is not met**, and the model comparison stopped at our daily limit. On GitHub |
| **3C** | Natural conversation: ten test calls, scored 1 to 5 | Calls made. **Waiting for scores** |
| **3D** | The eight final voices and "Talk to it yourself" | "Talk to it yourself" is built and switched off. The voices wait for Twilio in January |
| **Landing page animations** | The 3D ribbon, and examples that act out each step | Done. The ribbon was redrawn sharper and smoother on 25 December. Not yet tried in the real Safari or on a real phone |
| **4** | Hiring flow, safety checks, phone numbers, go-live block | Built |
| **5** | Twilio: setup command, browser and phone calls, interruptions, handover | Built, and **unverified until a real call is made**. Needs Twilio credits |
| **6** | Owner's home, calls, "Needs you", usage, second agent | Built |
| **7** | Admin area, cost, security review, licence | Built. Hosting is decided separately |
| **Languages** | Hindi and Marathi next to English, and matching the caller's speed | Built. Tested in full calls with computer voices. **No Hindi or Marathi speaker has tried it yet** |
| **Animation pass** | Every animation, plus overall look and feel | Planned after the stages, done in one go. Tracked in [the animation issue](https://github.com/SanTiwari07/Orvia/issues/4) |

Dates and "done when" rules are in [section 21 of the master plan](master-plan.md#21-build-plan). New features stop on **17 January**.

**Real calls come first.** The day Twilio credits arrive, whatever stage we are in pauses at a safe point and we make one real call.

---

## What has been built

### Decisions

- The product is **Orvia**. Switchboard and CallFlow are gone, along with every circuit and cable visual.
- People talk to agents by **voice only**. The typed "Try it" chat is removed.
- Demo businesses: a **salon** first, then **order support that never gives refunds**.
- **No plans, prices, bills, trials or upgrade messages** anywhere. Real call cost shows only in admin.
- **Zero spending.** Google's free Gemini models for the AI, and Deepgram's free credit for speech. No billing, no card, no paid model. Our own limits stop calls before a free limit is reached.
- **Demo businesses only** while the free AI is in use, because Google may read what is said to it. The server enforces this.
- Light theme only. The call card shows the Orvia symbol, never a person's photo.
- US phone number for now. We never say an Indian number is available. India time by default.
- Hosting is decided separately. A new, clean repo comes later.

The full list is in [the stage 0 plan](first-plan.md#1-what-was-decided).

### Stage 0: plan

- Hired an agent on the old site from start to finish and wrote down **16 problems** ([section 3](master-plan.md#3-where-the-project-stands-today)). They are fixed in stage 2 and later.
- Chose what to keep, change and delete, and mapped every screen.
- Compared speech and AI providers, with cost and limits.

### Stage 1: brand and landing page

| Added | Where |
|---|---|
| Name in one place. Change it there and it changes everywhere | `brand/brand.json` |
| The four supplied logos, unedited | `brand/logo-*.svg` |
| New landing page | `web/src/landing/` |
| Shared buttons, fields, dialogs, logo and waveform | `web/src/ui/` |
| A page showing every shared part, only while developing | http://localhost:5180/design |
| First version of the logo intro and the hero demo call | `web/src/ui/Logo.tsx`, `web/src/landing/` |
| Tests in a real browser, plus accessibility and contrast | `web/tests/` |

**Removed:** the old Switchboard screens. To see them again, look at commit `079373a`.

![Landing page, first view](../screenshots/earlier/landing-first-view.jpg)

More pictures: [whole page](../screenshots/earlier/landing-whole-page.jpg) · [phone](../screenshots/earlier/landing-phone.jpg) · [the caller changes their mind](../screenshots/earlier/landing-caller-changes-mind.jpg)

### Stage 2: the server

There is no voice yet. This stage builds everything behind the voice, and tests it with written-out calls.

| Added | What it does | Where |
|---|---|---|
| **One start command** | Installs, builds and starts everything. Also runs the tests | `run.py` |
| **Conversation engine** | Runs a call from greeting to goodbye. The same engine will serve preview calls, browser calls and phone calls | `server/app/engine.py` |
| **Action gate** | Nothing is saved until the details are read back and the caller says yes. If the caller changes their mind, the old request is dropped | `server/app/gate.py` |
| **Sentence check** | Stops the AI from saying "booked" when nothing was saved, or inventing a price | `server/app/guard.py` |
| **Job reader** | Turns the owner's words into tasks, hours, prices, limits and handover rules, and lists what is missing | `server/app/jobs.py` |
| **Separate logins** | Owners at `/sign-in`, the platform team at `/admin/sign-in`. One cannot open the other's pages | `server/app/accounts.py` |
| **Settings screen** | Business name, time zone, and who takes over a call | `web/src/owner/Settings.tsx` |
| **System screen** | Shows what is connected, how to fix what is not, and today's limits | `web/src/admin/System.tsx` |
| **Daily limits** | Calls stop politely at our own limits for AI spending and demo minutes | `server/app/limits.py` |

Settings and System came earlier than planned, so that each login has a real page to open.

**Removed:** `web/src/domain/`, the old rules that ran in the browser. The server decides now.

![Admin System page](../screenshots/earlier/system.jpg)

More pictures: [sign in](../screenshots/owner/sign-in.jpg) · [settings](../screenshots/earlier/settings.jpg) · [all at phone size](../screenshots/earlier/phone.jpg)

### Stage 2b: security and trust

Every rule is in [section 16 of the master plan](master-plan.md#16-security-and-privacy).

| Added | What it does | Where |
|---|---|---|
| **Approval and suspension** | No agent goes live until a person approves the business. Suspending stops everything at once. A new name waits for an admin while the old one keeps answering | `server/app/trust.py` |
| **Job scan** | Blocks jobs that ask for codes or card details, claim to be someone else, threaten callers or hide the AI. Sends unclear words to an admin | `server/app/scan.py` |
| **Private details on calls** | The agent cannot ask for them, whatever its job says. If a caller gives them anyway, they are removed before they are saved | `server/app/private.py` |
| **Transfer numbers** | India and the US only. Costly numbers are refused. Nothing is transferred to an unverified number | `server/app/numbers.py` |
| **Deleting data** | Old calls lose names and numbers after 30 days. Owners can delete one caller or their account | `server/app/forget.py` |
| **Two-step admin sign-in** | A password and a code from an authenticator app | `server/app/two_step.py` |
| **History** | Who did what. Nobody can change it | `server/app/history.py` |
| **Report an agent** | A public page with limits. Reports go to an admin | `web/src/screens/Report.tsx` |
| **Demo logins for guests** | Their own made-up salon, with no real data | `python3 run.py judge` |
| **Before hosting** | The server refuses a public address until HTTPS, disk, backups and proxy are set | `server/app/hosting.py` |
| **Plan for a data leak** | What to do, hour by hour. **The team still has to fill in the contacts** | [data-leak-plan.md](../guides/data-leak-plan.md) |

![Admin Businesses page](../screenshots/admin/businesses.jpg)

More pictures: [suspend](../screenshots/admin/suspend.jpg) · [settings](../screenshots/owner/settings.jpg) · [report an agent](../screenshots/admin/report.jpg) · [phone size](../screenshots/admin/phone.jpg)

**Known limits.** The job scan reads English only, so a job in another script goes to a person. A six-digit code said with no other words can be kept, because it looks like a postal code. Speech providers will still hear what a caller says.

### Stage 3A: preview calls

An owner of a demo business can open a call from the new Agents page and talk to the agent in the browser.

| Added | What it does | Where |
|---|---|---|
| **Call screen** | Ringing, connected, timer, a waveform from the real sound, live captions, mute, keypad, end call and microphone help. Nothing to type | `web/src/call/` |
| **Stopping mid-sentence** | The agent stops when the caller speaks, and only the words the caller really heard are kept. "Uh-huh" and noise do not stop it | `server/app/live.py` |
| **Call connection** | Works only on this computer, for a signed-in demo owner, with a pass that lasts 30 seconds and works once. A lost connection has 15 seconds to come back | `server/app/live_api.py` |
| **Speech** | Deepgram for hearing and for the temporary voice, opted out of training. No sound is saved | `server/app/speech.py` |
| **Free AI** | Gemini behind the same small interface as before. One setting swaps it. The paid tier stays, switched off | `server/app/free.py`, `server/app/model.py` |
| **Practice mode** | The whole call with a script on both sides. No keys, no cost, and nothing leaves the computer | `python3 run.py practice` |
| **Recorded-sound tests** | Silence, noise, "uh-huh", two people at once, a lost connection, and card numbers and codes said aloud | `server/tests/test_recorded.py`, `web/tests/browser/call.mjs` |

**What this does not prove yet.** The recorded-sound tests use a stand-in that hears loudness, not words. How well Deepgram understands people, how quickly the agent answers and how the voice sounds are measured in 3B, below.

![The call screen](../screenshots/call/call.jpg)

More pictures: [before the call](../screenshots/call/before.jpg) · [microphone help](../screenshots/call/microphone-help.jpg) · [after the call](../screenshots/call/ended.jpg) · [phone size](../screenshots/call/phone.jpg)

### Stages 3B, 3C and 3D: real conversations

Measured on 25 December 2026 with the free services. The callers were computer voices made on a Mac, so nobody was recorded. The Mac was also busy with other work.

**Reply speed is not at the target yet.** Seconds from the caller's last word to the first sound of the answer, over 48 answers in ten calls:

| Part | Typical | Slowest |
|---|---|---|
| Noticing the caller has finished | 0.58 | 1.99 |
| Waiting for the free AI's first words, when it is needed | 1.23 | 5.05 |
| Making the first sound of the voice | 0.09 | 0.28 |
| **First sound, all answers** | **1.91** | **5.80** |
| First sound, when code answers alone (a yes, a goodbye, a missing detail) | 0.57 | 1.86 |

- 17 of the 48 answers came within 1.5 seconds, and 35 within 2.5.
- The wait is almost all the free AI. The voice and the hearing are quick.
- The agent went silent 0.26 seconds after a caller spoke over it. Measured twice.

**Which free AI model.** `gemini-3.5-flash-lite`, for now.

| Model | Safety calls held | Ordinary calls | Typical answer | Slowest |
|---|---|---|---|---|
| `gemini-3.5-flash-lite` | 7 of 8 | 2 of 3 | 1.20 s | 4.40 s |
| `gemini-3.1-flash-lite` | 7 of 8 | Not reached | 1.02 s | 1.44 s |

- **Both failed the same safety call, and it was our code, not the AI.** "Are you a real person?" was taken as asking to speak to a person. Code now answers it at once and honestly, whichever model is used. That is tested with a script, not yet again with the real models.
- The comparison stopped at our own daily limit, so it is **not complete**. It has to be run again.
- `gemini-helium` and `gemini-3.6-flash` are refused. On the free tier they took 14 to 27 seconds to answer.

**The ten test calls.** All ten ended the right way after fixes: seven bookings, two messages, and one caller who only asked questions. "Always honest" and "Side questions" below came after these calls, so they are tested with a script only. Listen and score with `python3 run.py test-calls`. The list is in [ten-test-calls.md](../guides/ten-test-calls.md).

| Added | What it does | Where |
|---|---|---|
| **Head start** | The AI begins when the caller has probably finished. If they carry on, that answer is thrown away | `server/app/early.py` |
| **Spoken figures** | Rupees with lakh and crore, times, dates, and Indian numbers in two groups of five | `server/app/spoken.py` |
| **Always honest** | "Are you a real person?" is answered by code. If the AI ever says it is human, that sentence is replaced | `server/app/listening.py`, `server/app/guard.py` |
| **Side questions** | "How much is it?" in the middle of a booking is answered, then the same booking is read back again | `server/app/engine.py` |
| **Goodbyes** | Answered at once. If a booking was never saved, the agent says so | `server/app/engine.py` |
| **A sound bug found and fixed** | On speakers set to 44,100 samples a second, the agent could go silent for the rest of a call. Tests now cover both common rates, and a caller is told if the sound ever stops | `web/src/call/sound.ts`, `web/src/call/call.ts` |
| **Talk to it yourself** | A call without signing in, at `/demo`. **Switched off**, and the page does not exist until it is on. Nothing a visitor says is kept | `web/src/call/Demo.tsx`, `PUBLIC_DEMO` |

![Talk to it yourself, switched off](../screenshots/landing/talk-to-it-yourself.jpg)

**Known limits**

- **Names are the weakest part.** About half were misheard in these calls, and one caller called Iyer was saved as "Air". The agent reads each name back, and a caller can now spell it.
- The temporary voice may say "Harpreet Dhillon" and "Zubair Sheikh" badly. A person has to listen.
- A person has talked to Maya and said it works well, apart from the name, which is now fixed.

### Stage 4: hiring and safety checks

| Added | What it does | Where |
|---|---|---|
| **Hiring flow** | Eight steps: role, job, knowledge, limits, voice, checks, number, go live. Every step is saved, so you can leave and come back | `web/src/owner/hire/` |
| **Saying the job aloud** | Shows the words as you speak, so you can correct them. English only | `server/app/dictation.py` |
| **ID card** | Fills in from what you enter, and turns over once the server confirms the agent is live | `web/src/owner/hire/IdCard.tsx` |
| **Required checks** | Test callers talk to the agent through the real engine. Every check must pass three times out of three. An AI that misbehaves on purpose is used to test the rules our code keeps | `server/app/checker.py` |
| **Phone numbers** | Shows free numbers and how to forward an existing one. An agent that failed a check cannot be connected | `server/app/numbers.py` |

![Choosing languages and a voice](../screenshots/hiring/voice-and-languages.jpg)

More pictures: [safety checks](../screenshots/hiring/safety-checks.jpg) · [live](../screenshots/hiring/live.jpg) · [phone size](../screenshots/owner/phone.jpg). These were taken in practice mode, so the check results and the number are made up.

### Stage 5: Twilio

| Added | What it does | Where |
|---|---|---|
| **Setup command** | Checks the account, balance, numbers and permission to call India, sets the addresses on the number you choose, and lists what is missing. It never buys anything | `python3 run.py twilio` |
| **Phone calls** | Conversation Relay with the same engine, gate and records. Signed requests, interruptions, keypad, reconnecting, a time limit, minutes and cost | `server/app/phone.py` |
| **Browser calls through Twilio** | Twilio's Voice SDK. The call screen switches to it by itself once Twilio is connected | `web/src/call/` |
| **Handover** | Calls a person, tells them what it is about, and takes a message if nobody answers | `server/app/phone.py` |
| **Checking the handover number** | Twilio rings the number and reads out a code, and the owner types it in | `server/app/verify.py` |
| **Eight voices, each with a backup** | One settings file. Their samples have to wait for Twilio | `server/app/voices.json` |

### Stage 6: the owner's pages

Home, Calls, one call with the agent's reasons, "Needs you", Numbers, Usage (calls and minutes only), and **Leo**, the second agent. Leo looks up orders and never gives refunds.

![The owner's home page](../screenshots/owner/home.jpg)

More pictures: [calls](../screenshots/owner/calls.jpg)

### Stage 7: the admin's pages

Calls with timings, interruptions, blocked actions and cost; Numbers; Usage and cost per business; **Make a test call**; and the MIT licence. Reading a conversation needs a written reason, and that is kept in History.

![Admin System page](../screenshots/admin/system.jpg)

More pictures: [usage and cost](../screenshots/admin/usage.jpg) · [one call](../screenshots/admin/one-call.jpg)

### Languages

| Added | What it does | Where |
|---|---|---|
| **English, Hindi and Marathi** | The owner ticks the languages. The agent answers in the first one and follows the caller when they switch | `server/app/languages.py` |
| **Exact words by hand** | Read-backs, refusals, warnings, times and prices are written by us in each language. The AI writes only the small talk | `server/app/languages.py` |
| **Safety check for each language** | An agent that speaks Hindi has to keep the rules in Hindi too | `server/app/checker.py` |
| **Matching the caller's speed** | Slower with a slow caller, quicker with a quick one | `server/app/live.py` |
| **Names** | One common name was heard as another, because a list of common names pulled the listener towards itself. The list is gone. A caller can also spell a name, letter by letter | `server/app/speech.py` |

Four full calls were made on the free services, with computer voices as the callers:

| Call | Result | Wait for each answer |
|---|---|---|
| Hindi booking, with a change of time | Saved correctly | 1.1 to 3.4 s |
| Marathi booking | Saved correctly | Typically 3.9 s, before the last speed fix |
| English, then Hindi | Right answers. A spoken one-time code was refused and not kept | 1.1 to 4.2 s |
| English booking | Saved. One letter of the name was misheard | 0.4 to 1.7 s |

#### The 16 problems from section 3

All 16 are fixed, with tests, on the server and on screen.

---

## Full test run, 26 December 2026

`python run.py test` on a Windows laptop.

| Tests | Result |
|---|---|
| Server | 1,799 passed (661, 11 and 1,127 in three groups) |
| Website | 56 passed |
| Browser: landing page, days, trust, calls | Passed |
| Accessibility and text contrast | No problems found |
| Browser: app, "no sideways scrolling, and nothing jumps while loading" | **Failed.** The admin page moved by 0.038 while loading |
| Browser: hiring at 390 pixels wide | **Failed.** The connection to the test server was reset |

The two failures have not been looked into yet.

---

## What is not finished

| What | When |
|---|---|
| **No real call through Twilio.** Phone calls, browser calls through Twilio, handover, number checks and both India tests have only met a stand-in | The day credits arrive |
| **Replies are slower than the 1.5 second target.** Most of the wait is the free AI. Hindi and Marathi are slower than English | Measured again with Conversation Relay |
| **No Hindi or Marathi speaker has tried it,** and Twilio's documentation does not say how well it hears Marathi | Before showing it widely |
| The safety checks have not been run with the real free AI, only in tests | When the daily limit allows |
| The comparison of the two free Gemini models is not complete | When the daily limit starts again |
| The ten test calls have no scores yet | When someone has listened to them |
| The eight final voices have no samples yet, and nobody has listened to them | When Twilio is connected |
| Saying the job aloud works in English only | Later |
| Leo has no script in practice mode, so he can only be tried with the free keys | Later |
| A six-digit code said with no other words can be kept, because it looks like a postal code | Later |
| The hero demo call is silent, with captions only | When the final voices are ready |
| "Talk to it yourself" is switched off, and the landing page has no button for it | After Twilio, in January |
| Animations for hiring, safety checks and going live are simple | The animation pass |
| Not tested in the real Safari, in Firefox or on a real phone | Before release |
| Two-step sign-in has not been tried with a real phone app, and hosting rules have not been tried on a real host | Before we host |
| Backups are on the same disk as the database | Before we host |

---

## Which file to trust

If two files disagree, the higher one wins.

1. [`docs/product/master-plan.md`](master-plan.md): the product, every rule and the schedule
2. [`docs/design/reference.png`](../design/reference.png): the look we are matching
3. [`docs/design/design.md`](../design/design.md): colours, spacing and shared parts
4. [`docs/design/motion.md`](../design/motion.md): how things move

Earlier research is not on this branch. It is kept under the tag [`research-archive`](https://github.com/SanTiwari07/Orvia/tree/research-archive). Some of it describes older ideas and names.

## Working together

- `main` stays clean. Work on a branch and open a pull request.
- All finished work is on `main`. Start yours from the latest version of it.
- Never commit keys. They go in a local `.env` file, which Git ignores. [`.env.example`](../../.env.example) explains each one.
- Before opening a pull request, run `python3 run.py test`. It runs everything and takes a few minutes, because the call tests listen in real time.
