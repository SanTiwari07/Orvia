# Orvia

**Hire an AI receptionist that has to prove it can do the job before it answers your phone.**

A business owner explains the job, chooses a voice and gives the agent a phone number. No agent goes live until it passes its safety checks. Built for the Twilio Voice AI Hackathon.

![The Orvia landing page](docs/screenshots/stages-4-to-7/landing.jpg)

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

**Try it without any keys.** Run `python3 run.py practice`, open http://localhost:8001 and sign in with the login it points you to. Choose **Hire an agent**, explain the job, choose a voice and languages, run the safety checks, go live and make a call. Everything is scripted there, so it shows how Orvia works, not how clever the AI is.

| Command | What it does |
|---|---|
| `python3 run.py demo` | Adds a demo salon with two agents, an owner login and an admin login, and tells you which file they are in. Running it again gives the demo logins new passwords |
| `python3 run.py practice` | Starts a second copy at http://localhost:8001, where you can try a whole call. Both sides follow a script. It is free, and nothing leaves your computer |
| `python3 run.py demo-code` | Shows the six-digit code for the demo admin. Real admins use an authenticator app |
| `python3 run.py judge` | Adds a demo login for a hackathon judge |
| `python3 run.py example-call` | Plays the call where Riya says "Tuesday, no, Friday", and shows what was saved |
| `python3 run.py test-calls` | Makes the [ten test calls](docs/TEN_TEST_CALLS.md) with computer voices, then opens a page to listen and score. Needs both free keys and a Mac. About eight minutes |
| `python3 run.py compare-models` | Plays 15 made-up calls with two free AI models and shows which keeps the rules and how fast it is. Needs the Gemini key |
| `python3 run.py twilio` | Checks your Twilio keys, account, balance and numbers, points a number you choose at Orvia, and says what is missing. It never buys anything, and is safe to run twice |
| `python3 run.py test` | Runs every test. The browser tests need Google Chrome |
| `python3 run.py help` | Lists every command |

Sign in at `/sign-in` as an owner, or `/admin/sign-in` as the platform team. Settings are optional and explained in [.env.example](.env.example).

**Preview calls.** The owner of a demo business can talk to the agent in the browser, on this computer only. That needs two free keys, explained in [.env.example](.env.example). Without them, use practice mode. Please don't share real personal details in a preview call: the free AI may be read by the company behind it.

## What an agent can do

- **Answer in English, Hindi or Marathi.** It follows the caller when they switch, and speaks slower or faster to match them.
- **Take bookings and messages, look up orders, and pass a caller to a person.** Nothing is saved until the details are read back and the caller says yes.
- **Stop when the caller speaks over it,** and drop a request the caller changed their mind about.
- **Refuse** card numbers, one-time codes, discounts and refunds the owner did not allow. Code enforces this, not the AI.
- **Go live only after every required safety check passes,** three times out of three.

## Calls through Twilio

The same engine answers three kinds of call: a preview call in the browser, a browser call through Twilio, and a phone call to a Twilio number through Conversation Relay. Put the Twilio keys in `.env`, run `python3 run.py twilio`, and follow what it says. No code changes are needed.

**No real call has been made through Twilio yet.** That part is tested against a stand-in that sends messages in Twilio's documented format. [Where we are](docs/STATUS.md#what-is-not-finished) lists everything that is still untested.

## What is in the repository

| Folder | What it holds |
|---|---|
| `brand/` | The master plan, reference image, design and motion guides, logos and product name |
| `docs/` | Progress, plans and handover notes |
| `server/` | The server: logins, database, conversation engine and safety rules |
| `web/` | The website |

The research from before we chose Orvia is not on this branch any more. It is kept under the tag [`research-archive`](https://github.com/SanTiwari07/Orvia/tree/research-archive).

## Licence

[MIT](LICENSE).
