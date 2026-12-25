# Orvia

**Hire an AI receptionist that has to prove it can do the job before it answers your phone.**

A business owner explains the job, chooses a voice and gives the agent a phone number. No agent goes live until it passes its safety checks. Built for the Twilio Voice AI Hackathon.

![The Orvia landing page](docs/screenshots/stage-1/desktop-first-view.jpg)

## Start here

| You want to | Read |
|---|---|
| Know what is done and what is next | **[Where we are](docs/STATUS.md)** |
| Work on animations and look (Sanskar) | **[Animation guide](docs/ANIMATION_HANDOVER.md)** |
| Understand the whole product | [Master plan](brand/PROJECT_MASTER_PLAN.md) |
| See every decision and stage | [Stage 0 plan](docs/STAGE_0_PLAN.md) |
| Match the look | [Reference image](brand/reference.png), [design](brand/design.md), [motion](brand/motion.md) |

## Run it

You need Python 3.12 or newer and Node.js 22.12 or newer. You need no accounts or keys to look around or to make a practice call.

```bash
python3 run.py
```

Then open http://localhost:8000. The first start installs everything, so it takes longer.

| Command | What it does |
|---|---|
| `python3 run.py demo` | Adds a demo salon with an owner login and an admin login, and tells you which file they are in |
| `python3 run.py practice` | Starts a second copy at http://localhost:8001, where you can try a whole call. Both sides follow a script. It is free, and nothing leaves your computer |
| `python3 run.py demo-code` | Shows the six-digit code for the demo admin. Real admins use an authenticator app |
| `python3 run.py judge` | Adds a demo login for a hackathon judge |
| `python3 run.py example-call` | Plays the call where Riya says "Tuesday, no, Friday", and shows what was saved |
| `python3 run.py test-calls` | Makes the [ten test calls](docs/TEN_TEST_CALLS.md) with computer voices, then opens a page to listen and score. Needs both free keys and a Mac. About eight minutes |
| `python3 run.py compare-models` | Plays 15 made-up calls with two free AI models and shows which keeps the rules and how fast it is. Needs the Gemini key |
| `python3 run.py test` | Runs every test. The browser tests need Google Chrome |
| `python3 run.py help` | Lists every command |

Sign in at `/sign-in` as an owner, or `/admin/sign-in` as the platform team. Settings are optional and explained in [.env.example](.env.example).

**Preview calls.** The owner of a demo business can talk to the agent in the browser, on this computer only. That needs two free keys, explained in [.env.example](.env.example). Without them, use practice mode. Please don't share real personal details in a preview call: the free AI may be read by the company behind it.

## What is in the repository

| Folder | What it holds |
|---|---|
| `brand/` | The master plan, reference image, design and motion guides, logos and product name |
| `docs/` | Progress, plans and handover notes |
| `server/` | The server: logins, database, conversation engine and safety rules |
| `web/` | The website |
| `team/`, `strategy/`, `evidence/`, `source/`, `output/` | Earlier research |

---

## Earlier research

From 21 December, before we chose Orvia. Useful background, but **not what we are building now**.

**21 December 2026** · [Open the 45-page PDF](output/pdf/Twilio_Voice_AI_Research.pdf) · [Download the complete pack](https://github.com/SanTiwari07/TwilioHackathon/raw/refs/heads/main/output/Twilio_Voice_AI_Research_Pack.zip) · [Official event](https://twilio.devpost.com/)

Extract the ZIP and open [START_HERE.html](START_HERE.html) in a browser. The local research tools need no account, server or installation. GitHub may display the HTML source instead of the interactive page. External sources may require internet access or sign-in.

### What the research suggested building

**Second Pickup, Track 1.** A volunteer corrects twelve boxes to ten while the agent is speaking. The agent verifies six marked Oak and four marked Cedar, then files one shortage. Dispatch can inspect the original plan and see that Cedar’s four were protected. [Try the offline storyboard](team/Call_Rehearsal.html).

First confirm that a coordinator has encountered this ambiguity repeatedly, that volunteers can distinguish the two reservations, and that the existing app plus staff support leaves a real gap. If any fails, switch to **Keep My Return**. The backup changes one fictional outbound ride and proves the return and next day remain intact.

The planning case assumes two students with 32 hours each. No registration, funding, phone provisioning, live calls, interviews, deployment or submission has been performed. Public posts inform practice questions. They cannot establish anyone’s private preferences. The rehearsal illustrates behavior without audio or Twilio.

### Working files

| Need | File | Report |
|---|---|---|
| Event rules, credits, eligibility and strategy | [Official rules](https://twilio.devpost.com/rules) · [Resources](https://twilio.devpost.com/resources) | 4–7 |
| Confirmed judges and prior public work | [Judge brief](strategy/Judge_Brief.html) · [22 public posts and replies](evidence/public_conversations.csv) · [Alignment matrix](evidence/judge_alignment.csv) | 8–11 |
| Previous winners, pain and competition | [Research register](evidence/Source_Register.html) · [49 comparisons](evidence/competitor_matrix.csv) | 12–20 |
| Rank eight projects or adjust the cost model | [Decision lab](strategy/Decision_Lab.html) · [Full concept guide](strategy/Field_Guide.html) · [Scores](evidence/scores.csv) | 21–25 |
| Three finalist specifications and demos | [Build playbook](team/Build_Playbook.md) · [Submission kit](team/Submission_Kit.md) | 26–34 |
| Run a test or plan the work | [Work plan](team/Work_Plan.csv) · [Discovery](team/Discovery_Template.csv) · [20 call cases](team/Live_Test_Plan.csv) · [Measurements](team/Measurement.md) | 35–40 |
| Check sources or reproduce calculations | [Methods](evidence/Methods.md) · [184-source ledger](evidence/Source_Register.csv) · [Analyses](evidence/Analysis_Register.csv) · [Quality checks](evidence/QA.md) | 41–45 |

The PDF includes 16 CSV attachments. Their standalone copies work with viewers that hide attachments. Nine Twitter or X items rely on public copies or an embedded post. Original links are supplied. Six LinkedIn posts and seven Devpost exchanges have separate entries. No private chat was accessed. The [supplied research brief](source/Research%20master%20prompt.md) is preserved.

### Reproduce the work

Use Python 3.12 from the root. The measurement command reports **INCOMPLETE** until real first-run results are supplied. Local reference checks and arithmetic need no API key.

```powershell
python -B source/analyze_calls.py
python -B source/analyze_rescue.py
python -B source/measure.py
```

For a full rebuild, work in a copy. The generators replace their output files and restore blank templates. The two-writer trials can change the order of successful writers. The PDF generator uses Segoe UI, Georgia and Consolas from Windows Fonts or a compatible directory supplied as `HACKATHON_FONTS`. Fonts are embedded in the finished PDF. The Playwright check needs a local browser engine.

```powershell
python -m pip install -r source/requirements.txt
python -m playwright install chromium
python -B source/bench.py
python -B source/race_check.py
python -B source/operations.py
python -B source/lab.py
python -B source/make_report.py
python -B source/verify_pdf.py
python -B source/verify_tools.py
python -B source/package.py
```

The two analysis scripts accept `--refresh` to compare the saved figures with public data. Their ordinary mode is offline. Source URLs, conditions and prices can change. Review the formal terms and clear permission for use before collecting live data. The ZIP contains the research files and excludes the ZIP itself, Git metadata, local build products, credentials and filled-in measurement copies.

