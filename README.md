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

The research from before we chose Orvia is not on this branch any more. It is kept under the tag [`research-archive`](https://github.com/SanTiwari07/Orvia/tree/research-archive).
