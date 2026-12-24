# Web

The website: landing page, sign-in, owner Settings, admin System and the shared design parts. More app screens arrive in later stages.

```bash
npm install
npm run dev
```

Then open http://localhost:5180. The shared parts are at http://localhost:5180/design, which exists only while developing.

This is for working on the website, because changes show at once. The landing page works by itself. Signing in also needs the server, so run `python3 run.py` from the main folder in a second terminal.

| Command | What it does |
|---|---|
| `npm test` | Name, wording and demo call timing |
| `npm run check:browser` | Uses every page in Chrome: controls, links, widths, motion, logins, accessibility and contrast. It tests the built site, so run `npm run build` first. Needs Chrome, and `python3 run.py` run once before |
| `node tests/browser/landing.mjs` | Only the landing page, against `npm run dev` |
| `npm run build` | Makes the finished site in `dist/` |

- The product name comes from `../brand/brand.json`. Change it there and it changes everywhere.
- The logos are read from `../brand/` and never edited.
- The website only shows what the server says. Booking rules, prices and permissions live in `../server/`.
