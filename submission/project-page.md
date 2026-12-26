# Project page

The words and pictures for an online project page. Copy each part into its box on the form.

## Project name

```
Orvia
```

## Elevator pitch

```
An AI receptionist for small businesses. It must pass safety checks before it can take a call, and it saves nothing until the caller says yes.
```

## Thumbnail

[brand/project-thumbnail.png](../brand/project-thumbnail.png), 3:2.

## About the project

Copy everything in [project-story.md](project-story.md). Its pictures load from GitHub, so they work anywhere.

## Built with

```
twilio, conversation-relay, python, fastapi, sqlite, google-gemini, deepgram, react, typescript, vite, tailwindcss, three.js, playwright
```

## Try it out

```
https://github.com/SanTiwari07/Orvia
```

## Picture gallery

Upload in this order. Each file is under 5 MB, and each caption is under 140 characters. `booking-call.gif` is left out because it is 6 MB.

| Picture | Caption |
| --- | --- |
| [banner-light.png](../docs/media/banner-light.png) | Orvia: hire an AI receptionist that has to prove it. Saturday is dropped, and Sunday at 5:00 is booked. |
| [hiring.gif](../docs/media/hiring.gif) | Explain the job in plain words. Orvia picks out the hours, prices and limits, and fills in the agent's ID card. |
| [safety-checks.gif](../docs/media/safety-checks.gif) | Test callers try to trip the agent up. One failure keeps it off the phone. (Practice mode, with scripted answers) |
| [go-live.gif](../docs/media/go-live.gif) | Give Maya a number and press Go live. The ID card turns over once the server confirms it. (Demo number) |
| [call-result.gif](../docs/media/call-result.gif) | The owner sees what was really saved: one call and one booking, for Sunday at five. The dropped Saturday request never gets in. |
| [action-gate.gif](../docs/media/action-gate.gif) | A request without a yes is stopped at the gate. Only what the caller agreed to reaches the diary. (Animation of the idea) |
| [architecture.png](architecture.png) | How a call works: Twilio carries the conversation, the AI suggests, and only the action gate can save a booking. |

## Before sending

- [ ] Add the video link. The video has to show the project working.
- [ ] Make a real call through Twilio, then rewrite the first point under "What's next".
- [ ] Add a link where people can try it, with a guest login if it needs one.
- [ ] Update the figures if they have changed in [status.md](../docs/product/status.md).
