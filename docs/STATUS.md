# Orvia: where we are

Updated 25 December 2026. **This page is the tracker.** Update it at the end of every stage.

| Stage | What it builds | Status |
|---|---|---|
| **0** | Plan | Done and approved |
| **1** | Name, logo, colours, shared parts, landing page | Done. Look approved, **animations need more work** ([Sanskar's guide](ANIMATION_HANDOVER.md)) |
| **2** | Server, database, logins, conversation engine, action gate, the 16 fixes | Done and on GitHub |
| **2b** | Security and trust: approval, suspension, job scan, private details, deletion, two-step sign-in, reports, backups | Done and on GitHub |
| **3A** | Preview calls: the call screen, stopping mid-sentence, free-service limits | Built and on GitHub |
| **3B** | A real conversation on the free services, speed measured, free AI models compared | Done, with two gaps: **the 1.5 second target is not met**, and the model comparison stopped at our daily limit. On GitHub |
| **3C** | Natural conversation: ten test calls, scored 1 to 5 | Calls made. **Waiting for Aayush's scores** |
| **3D** | The eight final voices and "Talk to it yourself" | "Talk to it yourself" is built and switched off. The voices wait for Twilio in January |
| **Landing page animations** | The 3D ribbon, and examples that act out each step | Done, and joined with the voice calls. Not yet tried in the real Safari or on a real phone. **Waiting for Aayush to look at it** |
| **4** | Hiring flow, safety checks, phone numbers, go-live block | Not started |
| **5** | Twilio: browser and phone calls, interruptions, handover | Not started. Needs Twilio credits |
| **6** | Owner's home, calls, "Needs you", usage, second agent | Not started |
| **7** | Admin area, cost, security review, licence | Not started |
| **Animation pass** | Every animation, plus overall look and feel | **Sanskar.** Planned after the stages, done in one go. Tracked in [the animation issue](https://github.com/SanTiwari07/Orvia/issues/4) |

Dates and "done when" rules are in [section 21 of the master plan](../brand/PROJECT_MASTER_PLAN.md#21-build-plan). New features stop on **17 January**, and we submit by **23 January, 8 pm**.

**Real calls come first.** The day Twilio credits arrive, whatever stage we are in pauses at a safe point and we make one real call.

---

## What Aayush has done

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

The full list is in [the stage 0 plan](STAGE_0_PLAN.md#1-what-was-decided).

### Stage 0: plan

- Hired an agent on the old site from start to finish and wrote down **16 problems** ([section 3](../brand/PROJECT_MASTER_PLAN.md#3-where-the-project-stands-today)). They are fixed in stage 2 and later.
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

**Removed:** the old Switchboard screens. To see them again, look at commit `f582df7`.

![Landing page, first view](screenshots/stage-1/desktop-first-view.jpg)

More pictures: [whole page](screenshots/stage-1/desktop-whole-page.jpg) · [phone](screenshots/stage-1/phone-whole-page.jpg) · [the caller changes their mind](screenshots/stage-1/caller-changes-mind.jpg)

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

![Admin System page](screenshots/stage-2/admin-system.jpg)

More pictures: [sign in](screenshots/stage-2/sign-in.jpg) · [settings](screenshots/stage-2/settings.jpg) · [all at phone size](screenshots/stage-2/phone.jpg)

### Stage 2b: security and trust

Every rule is in [section 16 of the master plan](../brand/PROJECT_MASTER_PLAN.md#16-security-and-privacy).

| Added | What it does | Where |
|---|---|---|
| **Approval and suspension** | No agent goes live until a person approves the business. Suspending stops everything at once. A new name waits for an admin while the old one keeps answering | `server/app/trust.py` |
| **Job scan** | Blocks jobs that ask for codes or card details, claim to be someone else, threaten callers or hide the AI. Sends unclear words to an admin | `server/app/scan.py` |
| **Private details on calls** | The agent cannot ask for them, whatever its job says. If a caller gives them anyway, they are removed before they are saved | `server/app/private.py` |
| **Transfer numbers** | India and the US only. Costly numbers are refused. Nothing is transferred to an unverified number, and none can be verified before stage 5 | `server/app/numbers.py` |
| **Deleting data** | Old calls lose names and numbers after 30 days. Owners can delete one caller or their account | `server/app/forget.py` |
| **Two-step admin sign-in** | A password and a code from an authenticator app | `server/app/two_step.py` |
| **History** | Who did what. Nobody can change it | `server/app/history.py` |
| **Report an agent** | A public page with limits. Reports go to an admin | `web/src/screens/Report.tsx` |
| **Demo logins for judges** | Their own made-up salon, with no real data | `python3 run.py judge` |
| **Before hosting** | The server refuses a public address until HTTPS, disk, backups and proxy are set | `server/app/hosting.py` |
| **Plan for a data leak** | What to do, hour by hour. **The team still has to fill in the contacts** | [DATA_LEAK_PLAN.md](DATA_LEAK_PLAN.md) |

![Admin Businesses page](screenshots/stage-2b/businesses.jpg)

More pictures: [suspend](screenshots/stage-2b/suspend.jpg) · [settings](screenshots/stage-2b/settings.jpg) · [report an agent](screenshots/stage-2b/report.jpg) · [phone size](screenshots/stage-2b/phone.jpg)

**Known limits.** The rules read English only, so other scripts go to a person. A six-digit code said with no other words can be kept, because it looks like a postal code. Speech providers will still hear what a caller says.

### Stage 3A: preview calls

An owner of a demo business can open a call from the new Agents page and talk to the agent in the browser.

| Added | What it does | Where |
|---|---|---|
| **Call screen** | Ringing, connected, timer, a waveform from the real sound, live captions, mute, keypad, end call and microphone help. Nothing to type | `web/src/call/` |
| **Stopping mid-sentence** | The agent stops when the caller speaks, and only the words the caller really heard are kept. "Uh-huh" and noise do not stop it | `server/app/live.py` |
| **Call connection** | Works only on this computer, for a signed-in demo owner, with a pass that lasts 30 seconds and works once. A lost connection has 15 seconds to come back | `server/app/live_api.py` |
| **Speech** | Deepgram for hearing and for the temporary voice, opted out of training. No sound is saved | `server/app/speech.py` |
| **Free AI** | Gemini behind the same small interface as before. One setting swaps it. The Anthropic code stays, unused | `server/app/free.py`, `server/app/model.py` |
| **Practice mode** | The whole call with a script on both sides. No keys, no cost, and nothing leaves the computer | `python3 run.py practice` |
| **Recorded-sound tests** | Silence, noise, "uh-huh", two people at once, a lost connection, and card numbers and codes said aloud | `server/tests/test_recorded.py`, `web/tests/browser/call.mjs` |

**What this does not prove yet.** The recorded-sound tests use a stand-in that hears loudness, not words. How well Deepgram understands people, how quickly the agent answers and how the voice sounds are measured in 3B, below.

![The call screen](screenshots/stage-3a/call.jpg)

More pictures: [before the call](screenshots/stage-3a/before.jpg) · [microphone help](screenshots/stage-3a/microphone-help.jpg) · [after the call](screenshots/stage-3a/ended.jpg) · [phone size](screenshots/stage-3a/phone.jpg)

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

**The ten test calls.** All ten ended the right way after fixes: seven bookings, two messages, and one caller who only asked questions. "Always honest" and "Side questions" below came after these calls, so they are tested with a script only. "Indian names" was tested on single sentences, not in whole calls. Listen and score with `python3 run.py test-calls`. The list is in [TEN_TEST_CALLS.md](TEN_TEST_CALLS.md).

| Added | What it does | Where |
|---|---|---|
| **Head start** | The AI begins when the caller has probably finished. If they carry on, that answer is thrown away | `server/app/early.py` |
| **Spoken figures** | Rupees with lakh and crore, times, dates, and Indian numbers in two groups of five | `server/app/spoken.py` |
| **Always honest** | "Are you a real person?" is answered by code. If the AI ever says it is human, that sentence is replaced | `server/app/listening.py`, `server/app/guard.py` |
| **Side questions** | "How much is it?" in the middle of a booking is answered, then the same booking is read back again | `server/app/engine.py` |
| **Goodbyes** | Answered at once. If a booking was never saved, the agent says so | `server/app/engine.py` |
| **Indian names** | The listener is told 40 common names. Names on the list were right 11 times in 21 instead of 5 | `server/app/speech.py` |
| **A sound bug found and fixed** | On speakers set to 44,100 samples a second, the agent could go silent for the rest of a call. Tests now cover both common rates, and a caller is told if the sound ever stops | `web/src/call/sound.ts`, `web/src/call/call.ts` |
| **Talk to it yourself** | A call without signing in, at `/demo`. **Switched off**, and the page does not exist until it is on. Nothing a visitor says is kept | `web/src/call/Demo.tsx`, `PUBLIC_DEMO` |

![Talk to it yourself, switched off](screenshots/stage-3/talk-to-it-yourself-1440.jpg)

**Known limits**

- **Names are the weakest part.** Even with the list, about half were misheard, and one caller called Iyer was saved as "Air". The agent reads each name back, but the caller has to notice.
- The temporary voice may say "Harpreet Dhillon" and "Zubair Sheikh" badly. A person has to listen.
- No real person has talked to it yet with a microphone and speakers.

#### The 16 problems from section 3

| Problems | Now |
|---|---|
| 1, 2, 4, 5, 6, 7, 10, 11, 12, 13, 14, 15, 16 | **Fixed on the server, with tests.** The owner sees 1, 2, 6, 7, 10, 11, 12 and 15 on screen in stages 4 and 6 |
| 3. No way to add a phone number | **Partly.** The rules work, so two businesses cannot take the same number. The screen comes in stage 4 |
| 8. Crooked Agents list, 9. Circuit visuals | **Old screens removed** in stage 1. A simple Agents page came with stage 3A, and the full one comes in stage 6 |

---

## What is not finished

| What | When |
|---|---|
| Animations for hiring, safety checks and going live | With their screens, in stage 4 |
| The hero demo call is silent, with captions only | When the final voices are ready |
| "Talk to it yourself" is switched off, and the landing page has no button for it | After Twilio, in January |
| No "Hire" button, because hiring does not work yet | Stage 4 |
| The landing page describes features that later stages build | Stages 2 to 7 |
| Not tested in the real Safari or on a real phone. Playwright's Firefox and WebKit work | Before we submit |
| **Replies are slower than the 1.5 second target.** Typical is 1.91 seconds | Measured again with Conversation Relay in stage 5 |
| The comparison of the two free Gemini models is not complete | When the daily limit starts again |
| **No real person has been on a call yet.** The callers so far were computer voices | Aayush's scoring |
| No Twilio account has been used | Stage 5 |
| Transfer numbers cannot be verified, so every transfer becomes a message | Stage 5 |
| Two-step sign-in has not been tried with a real phone app, and hosting rules have not been tried on a real host | Before we host |

---

## Which file to trust

If two files disagree, the higher one wins.

1. [`brand/PROJECT_MASTER_PLAN.md`](../brand/PROJECT_MASTER_PLAN.md): the product, every rule and the schedule
2. [`brand/reference.png`](../brand/reference.png): the look we are matching
3. [`brand/design.md`](../brand/design.md): colours, spacing and shared parts
4. [`brand/motion.md`](../brand/motion.md): how things move

Earlier research is not on this branch. It is kept under the tag [`research-archive`](https://github.com/SanTiwari07/Orvia/tree/research-archive). Some of it describes older ideas and names.

## Working together

- `main` stays clean. Work on a branch and open a pull request.
- Aayush's work is on `orvia`. Start yours from the latest version of it, or from `main` once it is merged.
- Never commit keys. They go in a local `.env` file, which Git ignores. [`.env.example`](../.env.example) explains each one.
- Before opening a pull request, run `python3 run.py test`. It runs everything and takes a few minutes, because the call tests listen in real time.
