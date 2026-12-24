# Orvia: where we are

Updated 24 December 2026. **This page is the tracker.** Update it at the end of every stage.

| Stage | What it builds | Status |
|---|---|---|
| **0** | Plan | Done and approved |
| **1** | Name, logo, colours, shared parts, landing page | Done. Look approved, **animations need more work** ([Sanskar's guide](ANIMATION_HANDOVER.md)) |
| **2** | Server, database, logins, conversation engine, action gate, the 16 fixes | **Next** |
| **3** | Voice calls in the browser, voice choices, natural speech, listening test | Not started |
| **4** | Hiring flow, safety checks, phone numbers, go-live block | Not started |
| **5** | Twilio: browser and phone calls, interruptions, handover | Not started. Needs Twilio credits |
| **6** | Owner's home, calls, "Needs you", usage, second agent | Not started |
| **7** | Admin area, cost, security review, one start command, licence | Not started |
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
| Tests: 42 for rules, 16 in a real browser, plus accessibility and contrast | `web/tests/` |

**Removed:** the old Switchboard screens. To see them again, look at commit `f582df7`.

**Kept for now:** `web/src/domain/`, the old rules and their tests. They move to the server in stage 2, and no screen uses them.

![Landing page, first view](screenshots/stage-1/desktop-first-view.jpg)

More pictures: [whole page](screenshots/stage-1/desktop-whole-page.jpg) · [phone](screenshots/stage-1/phone-whole-page.jpg) · [the caller changes their mind](screenshots/stage-1/caller-changes-mind.jpg)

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
| No Twilio, speech or AI account has been used | Stages 2, 3 and 5 |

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
- Never commit keys. They go in a local `.env` file, which Git ignores.
