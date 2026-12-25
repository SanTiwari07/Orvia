# Animation and look: guide for Sanskar

Written 24 December 2026. Read [where we are](STATUS.md) first. It takes two minutes. Tick things off in [the GitHub issue](https://github.com/SanTiwari07/TwilioHackathon/issues/4).

## The short version

- **Your job:** make Orvia's animations feel finished, and polish the overall look and feel.
- **What Aayush thinks today:** the colours and the look are good. The animations matter a lot and **feel incomplete**.
- **When:** Aayush wants the remaining stages built first, then all the animations improved in one go. Dates are not set. New features stop on 17 January, so please agree a start date with him.
- **What could start sooner:** the landing page does not depend on later stages. The hiring, safety check and go-live animations need screens from stage 4.

## See it

```bash
cd web
npm install
npm run dev
```

Open http://localhost:5180. The shared parts are at http://localhost:5180/design. Changes show at once.

To see the signed-in pages too, follow [Run it](../README.md#run-it) in the main folder.

The logo intro plays once per visit. Open a new tab to see it again.

## The five signature animations

These are Aayush's. Everything else should be quick and quiet.

| # | Animation | Today | What it should be |
|---|---|---|---|
| 1 | **Logo intro** | Done | The ribbon draws into the speech bubble, then the star appears. Under 1.2 seconds, once per visit, never blocking the page |
| 2 | **Hero card** | Done, silent | Turns gently with scroll and plays a labelled demo call. The caller changes their mind and the agent corrects itself. Pause and replay. No sound unless clicked |
| 3 | **Hiring** | Not built. Needs stage 4 | The same card becomes the agent's ID card, fills in from real input, and its waveform moves when a voice sample plays |
| 4 | **Safety checks** | Not built. Needs stage 4 | Results appear one at a time, as each check really finishes |
| 5 | **Go live** | Not built. Needs stage 4 | The card turns once to show the number and "Live", only after the server confirms |

## Gaps on the landing page

This compares the page with `brand/motion.md`. It is a starting list, not the limit. Aayush asked for much more improvement, so bring your own ideas too.

| Part | Today | Still missing |
|---|---|---|
| First load | Badge, headline, text, buttons and card arrive one after another | Nothing on the list |
| Card turning with scroll | Turns with the scroll, and is almost flat while you read it. Browsers without CSS scroll animations show a small fixed tilt | Nothing on the list |
| Card following the pointer | Leans up to 2 degrees on a computer, added to the scroll turn | Nothing on the list |
| Moments in the call | Being cut off, Tuesday to Friday, and "Booked" each have their own movement | Nothing on the list |
| Who is speaking | The bars and rings are blue for the caller and violet for Maya | Nothing on the list |
| End of the call | The waveform settles over about a third of a second | Nothing on the list |
| Background shapes | Replaced by the 3D ribbon, which moves slowly | Nothing on the list |
| Four feature cards | Arrive gently and lift 3 pixels on hover | Nothing on the list |
| How it works | Each example acts out its step once: the brief is sorted into a job, test calls get results one by one, the card turns to show its number, and calls arrive with the urgent one on top | Nothing on the list |
| Safety checks, version 1 to 2 | The failed check clicks into place, then the ribbon goes through | Real results, in stage 4 |
| Questions | Open and close smoothly | Nothing on the list |
| Closing section | Arrives softly | Nothing on the list |

## The 3D ribbon on the landing page

The ribbon and star from the logo are one 3D object that follows the scroll: logo, the caller's voice, a path behind the examples, the safety gate, a question mark, then the logo again.

| File in `web/src/landing/ribbon/` | What it does |
|---|---|
| `shapes.ts` | The shapes, and how one bends into the next. Start here to change a pose |
| `turns.ts` | Which way round the ribbon bends for each change of shape |
| `scene.ts` | Lights, materials, scroll ranges and the pointer |
| `words.ts` | Fades the ribbon where it passes behind words, so they stay easy to read |
| `sharpness.ts` | Lowers the sharpness on a computer that is really struggling |
| `backdrop.ts` | The pale background and the rings that follow the pointer |
| `voice.ts` | How the demo call and the safety example drive the ribbon |
| `RibbonCanvas.tsx` | Loads the 3D after the words, and falls back to `poster.webp` |

Each shape sits where the page has an element marked `data-ribbon`. With less motion turned on, or without WebGL, visitors see the still picture. The only added package is `three`, pinned to one version.

Words that the ribbon can pass behind sit in an element marked `data-words`. If you add a section, mark its words too. The landing test "words stay easy to read" measures them with the 3D on.

## Where the code is

| File | What it does |
|---|---|
| `web/src/landing/landing.css` | Landing page styles and almost all of its motion. Keyframes are at the bottom |
| `web/src/landing/HeroCard.tsx` | The call card, booking chip, shapes and controls |
| `web/src/landing/useDemoCall.ts` | Plays, pauses and replays the demo. Stops when off screen |
| `web/src/landing/demoCall.ts` | The script and timing. No drawing code |
| `web/src/landing/Landing.tsx` | Every section and its wording |
| `web/src/landing/examples.tsx` | The four examples in "How it works", and when each part has its turn |
| `web/src/ui/motion.tsx` | Motion, the animation library: the shared speeds, `Arrive` for content that has just loaded, and the switch for less motion |
| `web/src/landing/useReveal.ts` | Lets a section arrive once, when you first reach it |
| `web/src/ui/Logo.tsx` | The logo intro. It uncovers the supplied artwork and does not redraw it |
| `web/src/ui/Waveform.tsx` | The waveform. It takes any sound level, so real calls can use it later |
| `web/src/index.css` | Colours, speeds, buttons, dialogs and the reduced motion rule |

### Motion or CSS

The one animation library is [Motion](https://motion.dev). Do not add another.

- **Motion** for things that depend on what is happening: content that arrives or leaves, a state that changes, a sequence, or following the pointer. Import `* as m from 'motion/react-m'`, not `motion`. The build stays small that way, and the page throws an error if you forget.
- **CSS** for hover, press, opening menus and dialogs, and anything tied to the scroll.
- Less motion is handled in one place, `MotionRoot`. Everything then jumps to its finished state.
- Motion's engine loads in its own file. If it never arrives, `index.css` shows everything anyway.

### Signed-in screens and the call screen

| Where | What moves |
|---|---|
| Every page | The page rises 10 pixels. The header stays still |
| Lists | Loaded rows arrive. A decided row fades out and the rest close the gap |
| Status labels | The old state fades out before the new one fades in |
| Buttons that wait for the server | The words change and the button keeps its size |
| Call screen | The ring and the waveform show whose turn it is: violet for the agent, blue for the caller. New captions arrive |

The hiring, safety check and go-live screens still wait for stage 4. The examples on the landing page already show those three movements, so start from `examples.tsx`.

## Rules to keep

- **Move and fade only.** Use `transform` and `opacity`. Nothing on the page may jump.
- **Respect reduced motion.** Visitors who ask for less motion get the finished state straight away.
- **Smooth on a mid-range phone.** It holds 60 fps today in Chrome with the processor slowed 4 times.
- **Never fake it.** A check, booking or "Live" animates only after it really happened. The hero stays labelled "Demo call".
- **Keep the words in front.** Shapes must not cover text or buttons.
- **Text contrast of at least 4.5:1.**
- **Do not bring back** circuits, cables, sockets, photos of people, a dark theme, prices or plans.
- **Do not edit the logo files.**
- If `motion.md` disagrees with the master plan, the master plan wins.

## Check your work

**While you work on the landing page,** keep `npm run dev` running and open a second terminal in `web`:

```bash
node tests/browser/landing.mjs
```

**Before you open a pull request,** run everything from the main folder:

```bash
python3 run.py test
```

Both need Chrome installed. Together they cover the controls, links, keyboard use, 17 screen widths, layout jumps, reduced motion, accessibility and contrast. If you change something on purpose and a test complains, update the test in the same pull request and say why.

Also look at it yourself at 390 and 1440 pixels, next to `brand/reference.png`.

## Finished means

- [x] Every row in "Gaps on the landing page" is done, or you and Aayush agreed to skip it
- [ ] All five signature animations work with real data
- [ ] New screens from stages 3 to 7 use the same quick, quiet motion
- [ ] Reduced motion works everywhere
- [ ] Tried on a real phone, and in Safari and Firefox. So far only in Playwright's Firefox and WebKit, on a computer
- [ ] All the checks above pass
- [ ] Aayush has seen it and is happy with it
