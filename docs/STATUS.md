# Orvia: where we are

Updated 25 December 2026. **This page is the tracker.** Update it at the end of every stage.

| Stage | What it builds | Status |
|---|---|---|
| **0** | Plan | Done and approved |
| **1** | Name, logo, colours, shared parts, landing page | Done. Look approved, **animations need more work** ([Sanskar's guide](ANIMATION_HANDOVER.md)) |
| **2** | Server, database, logins, conversation engine, action gate, the 16 fixes | Done and on GitHub |
| **2b** | Security and trust: approval, suspension, job scan, private details, deletion, two-step sign-in, reports, backups | Done and on GitHub |
| **3** | Voice calls in the browser, voice choices, natural speech, listening test | Next. Waiting for the Anthropic, Google and Deepgram keys |
| **4** | Hiring flow, safety checks, phone numbers, go-live block | Not started |
| **5** | Twilio: browser and phone calls, interruptions, handover | Not started. Needs Twilio credits |
| **6** | Owner's home, calls, "Needs you", usage, second agent | Not started |
| **7** | Admin area, cost, security review, licence | Not started |
| **Animation pass** | Every animation, plus overall look and feel | **Sanskar.** Planned after the stages, done in one go. Tracked in [the animation issue](https://github.com/SanTiwari07/TwilioHackathon/issues/4) |

Dates and "done when" rules are in [section 21 of the master plan](../brand/PROJECT_MASTER_PLAN.md#21-build-plan). New features stop on **17 January**, and we submit by **23 January, 8 pm**.

**Real calls come first.** The day Twilio credits arrive, whatever stage we are in pauses at a safe point and we make one real call.

---

## What Aayush has done

### Decisions

- The product is **Orvia**. Switchboard and CallFlow are gone, along with every circuit and cable visual.
- People talk to agents by **voice only**. The typed "Try it" chat is removed.
- Demo businesses: a **salon** first, then **order support that never gives refunds**.
- **No plans, prices, bills, trials or upgrade messages** anywhere. Real call cost shows only in admin.
- **Nothing is spent without asking.** Free allowances and credits only, with daily limits in our own code.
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

#### The 16 problems from section 3

| Problems | Now |
|---|---|
| 1, 2, 4, 5, 6, 7, 10, 11, 12, 13, 14, 15, 16 | **Fixed on the server, with tests.** The owner sees 1, 2, 6, 7, 10, 11, 12 and 15 on screen in stages 4 and 6 |
| 3. No way to add a phone number | **Partly.** The rules work, so two businesses cannot take the same number. The screen comes in stage 4 |
| 8. Crooked Agents list, 9. Circuit visuals | **Old screens removed** in stage 1. The new Agents list comes in stage 6 |

---

## What is not finished

| What | When |
|---|---|
| Animations feel incomplete | Sanskar's animation pass |
| The hero demo call is silent, with captions only | Sound comes in stage 3 |
| No "Talk to it yourself" button, because voice does not work yet | Stage 3 |
| No "Hire" button, because hiring does not work yet | Stage 4 |
| The landing page describes features that later stages build | Stages 2 to 7 |
| Not tested in Safari, Firefox or on a real phone | Before we submit |
| **The real AI has not been used.** The engine is tested with a scripted stand-in | As soon as there is an Anthropic key |
| Choosing between Haiku 5.5 and Sonnet 5.6. The comparison is ready to run and costs about $0.33 | As soon as there is an Anthropic key |
| No speech or Twilio account has been used | Stages 3 and 5 |
| Transfer numbers cannot be verified, so every transfer becomes a message | Stage 5 |
| Two-step sign-in has not been tried with a real phone app, and hosting rules have not been tried on a real host | Before we host |

---

## Which file to trust

If two files disagree, the higher one wins.

1. [`brand/PROJECT_MASTER_PLAN.md`](../brand/PROJECT_MASTER_PLAN.md): the product, every rule and the schedule
2. [`brand/reference.png`](../brand/reference.png): the look we are matching
3. [`brand/design.md`](../brand/design.md): colours, spacing and shared parts
4. [`brand/motion.md`](../brand/motion.md): how things move

`team/`, `strategy/`, `evidence/`, `source/` and `output/` hold earlier research. They are useful background, but some of it describes older ideas and names.

## Working together

- `main` stays clean. Work on a branch and open a pull request.
- Aayush's work is on `orvia`. Start yours from the latest version of it, or from `main` once it is merged.
- Never commit keys. They go in a local `.env` file, which Git ignores. [`.env.example`](../.env.example) explains each one.
- Before opening a pull request, run `python3 run.py test`. It runs everything and takes about a minute and a half.
