# Switchboard web

The frontend for the voice agent platform: prepare an agent, test it at the release gate, connect the approved release to a number, and follow its calls. "Switchboard" is a working name.

```bash
npm install
npm run dev      # http://localhost:5180
npm test         # domain rules
npm run build
```

With the dev server running and Chrome installed (set `BASE` to test another address, such as `npx vite preview`):

```bash
node tests/browser/flows.mjs    # main workflows, end to end
node tests/browser/a11y.mjs     # axe audit; add "dark" or "light mobile"
node tests/browser/stress.mjs   # long content at 320, 768 and 1024px
node tests/browser/shots.mjs    # screenshots into .review/
```

## What is real and what is simulated

| Real logic, running in the browser | Simulated |
| --- | --- |
| Tool gateway: permission, arguments, verification, confirmation, stale-turn and duplicate checks | Calls, callers and timings |
| 11 hard release-gate checks, run against the exact draft | Quality scores (soft checks) |
| Immutable, versioned releases, number mapping, rollback and undo | Conversation in **Try it** follows fixed rules, not a model |
| Drafting from a job description: finds facts, tools and gaps by rule, invents nothing | Tool results |

No Twilio account, phone line or model is connected. Data lives in the browser's local storage. **Settings > Restore demo data** resets it.

## Layout

- `src/domain`: types and rules, with no React. Names follow `team/Voice_Agent_Platform_Architecture.md`.
- `src/app/store.ts`: every read and write. **To connect the FastAPI backend, replace the bodies of these actions with requests.**
- `src/screens`: one file per screen.
- `src/ui`: shared controls and the patch cord.
- `src/index.css`: design tokens for both themes.

The server must repeat every gateway and gate check. The browser copies exist so the interface behaves truthfully, not as a security boundary.
