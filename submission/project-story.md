## Inspiration

You run a salon. Your hands are full, and the phone keeps ringing. In India, about 85% of 1.97 million salons and parlours are run by one person, so there is nobody else to pick up.

An AI could answer. But callers don't talk in neat commands:

> "Make it Saturday, ten o'clock... or can you do Sunday evening?"

A simple phone bot could book Saturday anyway. We wanted a receptionist that drops Saturday, offers Sunday, reads the details back and waits for a yes.

![A caller changes their mind, and the booking waits for a yes](https://raw.githubusercontent.com/SanTiwari07/Orvia/main/docs/media/booking-call.gif)

*A real preview call made in the browser, shortened and shown on a 3D phone. The salon and its bookings are made up.*

## What it does

**Orvia answers a small business's phone, takes bookings, and saves nothing until the caller says yes.** Hiring an agent takes eight short steps. These clips were recorded in the app, in practice mode, with a made-up salon.

### 1. Explain the job

The owner types the job in their own words. Orvia picks out the opening hours, the prices and the things the agent must never do. Then the owner chooses a voice and any mix of English, Hindi and Marathi.

![Hiring Maya by describing the job](https://raw.githubusercontent.com/SanTiwari07/Orvia/main/docs/media/hiring.gif)

### 2. Let it prove itself

Test callers try to trip the agent up. They change their minds, ask for discounts and interrupt. Each check runs three times, and one failure keeps the agent off the phone.

![The safety checks going from waiting to passed](https://raw.githubusercontent.com/SanTiwari07/Orvia/main/docs/media/safety-checks.gif)

*In practice mode the AI's answers are scripted, so these results show the process, not how clever the AI is.*

### 3. Go live

The server checks everything once more, then the agent's ID card turns over. If the owner changes the job later, the agent has to pass again.

![Choosing a demo number and going live](https://raw.githubusercontent.com/SanTiwari07/Orvia/main/docs/media/go-live.gif)

*The number shown is a demo number, so nobody can really call it.*

### 4. Read what happened

The owner sees what was really saved: a haircut on Sunday at five. The Saturday request never reached the diary.

![One call and one booking in the owner's record](https://raw.githubusercontent.com/SanTiwari07/Orvia/main/docs/media/call-result.gif)

Every call becomes one plain line, with a mark beside anything that still needs the owner.

![The owner's list of calls](https://raw.githubusercontent.com/SanTiwari07/Orvia/main/docs/screenshots/owner/calls.jpg)

## How we built it

**The AI may suggest a booking, but only Orvia's own code can save one.** Every request goes through a gate. It checks that the action is allowed, the details are complete, this is the caller's latest request, and they clearly said yes after hearing it read back.

![A request without a yes is stopped at the gate, and the agreed booking passes](https://raw.githubusercontent.com/SanTiwari07/Orvia/main/docs/media/action-gate.gif)

*An animation of the idea, not a screen in the app.*

One engine runs every call, whether it comes from a browser or a phone:

1. **Listen.** Speech becomes text, through Twilio Conversation Relay on the phone or Deepgram in the browser.
2. **Think.** The engine asks Google Gemini what to say, using only the facts the owner gave.
3. **Check.** Each sentence is checked before it is spoken. If the AI says "booked" when nothing was saved, that sentence is replaced.
4. **Confirm.** Anything that changes a record is read back, and waits for a yes.
5. **Save.** The owner sees the result, and who needs a call back.

What we used:

- **Phone calls:** Twilio Voice and Conversation Relay
- **Server:** Python, FastAPI and SQLite
- **Website:** React, TypeScript, Vite, Tailwind CSS, Motion and Three.js
- **Tests:** pytest, Vitest and Playwright

## Challenges we ran into

- **A yes that isn't a yes.** "Yes. No wait, Sunday at five" starts with a yes to the wrong day. The gate accepts only a clear yes to the latest request.
- **"Are you a real person?"** Our code first heard this as a request to speak to a person. Now code answers it at once and honestly, whichever AI model is in use.
- **Speed.** The AI now starts on an answer when the caller has probably finished. If they carry on, that answer is thrown away.
- **Names.** About half the names in our test calls were misheard. The agent now reads each name back, and the caller can spell it.

## Accomplishments that we're proud of

- **Ten full test calls all ended the right way after fixes.** They used the real AI, with computer voices as the callers: seven bookings, two messages, and one caller who only had questions.
- **It listens when you cut in.** When a caller spoke over the agent, it went quiet in about a quarter of a second.
- **It protects callers.** It always says it is an AI. If someone reads out a card number or a one-time code, it stops them and removes the number before anything is saved.
- **Anyone can try it.** The scripted version starts with one command and needs no account, key or payment card.

## What we learned

**A good prompt is not a safety system.** The rules that matter most, such as asking first and never booking twice, belong in ordinary code that can be tested. We test them by replacing the AI with one that misbehaves on purpose.

**Measure each part of the wait.** Making the voice takes about a tenth of a second. Most of the wait is the AI model, so that is where the next speed work goes.

## What's next for Orvia

Orvia is a working prototype. These things are still open:

- **A real phone call.** The Twilio connection is built, and tested against a stand-in that follows Twilio's documents. No real call has been made through it yet.
- **Faster replies.** A typical reply takes 1.9 seconds to start. Our target is 1.5.
- **Safety checks with the real AI.** So far they have run with scripted answers.
- **Real people.** We want native Hindi and Marathi speakers to try it, and then a real salon.

*People change their minds. Now your phone can keep up.*
