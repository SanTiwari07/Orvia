# Web

The website. Stage 1 has the landing page and the shared design parts. The app screens arrive in later stages.

```bash
npm install
npm run dev
```

Then open http://localhost:5180. The shared parts are at http://localhost:5180/design, which exists only while developing.

| Command | What it does |
|---|---|
| `npm test` | Rules, name and demo call timing |
| `npm run check:browser` | Uses the page in Chrome: controls, links, widths, motion, accessibility and contrast. Needs Chrome installed and `npm run dev` running |
| `npm run build` | Makes the finished site in `dist/` |

- The product name comes from `../brand/brand.json`. Change it there and it changes everywhere.
- The logos are read from `../brand/` and never edited.
- `src/domain/` holds the booking rules and their tests. They move to the server in stage 2, and no screen uses them now.
