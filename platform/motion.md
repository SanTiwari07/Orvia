---
version: alpha
name: CallFlow Motion System
description: A quiet, fluid motion language for a premium voice-agent platform. Motion should make the interface feel responsive, alive, and carefully crafted without becoming distracting. The signature interaction is the hero showcase card: it gently rotates and shifts as the visitor scrolls, creating a sense of depth while remaining readable and controlled.

principles:
  - Soft, never sluggish
  - Purposeful, never decorative by default
  - Continuous motion should be rare and subtle
  - Scroll motion must remain tied to scroll progress
  - Respect reduced-motion preferences everywhere
  - Never delay access to content or controls

timing:
  instant: 0ms
  micro: 120ms
  quick: 180ms
  standard: 240ms
  smooth: 360ms
  deliberate: 520ms
  showcase: 760ms
  ambient: 1200ms

easing:
  standard: "cubic-bezier(0.2, 0.7, 0.2, 1)"
  enter: "cubic-bezier(0.16, 1, 0.3, 1)"
  exit: "cubic-bezier(0.4, 0, 1, 1)"
  emphasized: "cubic-bezier(0.22, 1, 0.36, 1)"
  spring-soft: "cubic-bezier(0.25, 0.8, 0.25, 1)"
  linear: "linear"

motion:
  page-enter:
    duration: 520ms
    easing: "{easing.enter}"
    properties: "opacity, translateY"
    distance: 14px
  section-reveal:
    duration: 680ms
    easing: "{easing.enter}"
    properties: "opacity, translateY"
    distance: 24px
  card-hover:
    duration: 240ms
    easing: "{easing.standard}"
    properties: "translateY, box-shadow, border-color"
    distance: -3px
  button-press:
    duration: 120ms
    easing: "{easing.standard}"
    properties: "transform, background-color"
    scale: 0.98
  modal-enter:
    duration: 280ms
    easing: "{easing.enter}"
    properties: "opacity, scale, translateY"
  modal-exit:
    duration: 180ms
    easing: "{easing.exit}"
    properties: "opacity, scale, translateY"
  drawer-enter:
    duration: 320ms
    easing: "{easing.enter}"
    properties: "translateX, opacity"
  drawer-exit:
    duration: 220ms
    easing: "{easing.exit}"
    properties: "translateX, opacity"
  hero-card-scroll:
    duration: "scroll-linked"
    easing: "linear"
    properties: "rotateX, rotateY, translateY, scale"
    range: "hero section progress 0–100%"
  waveform:
    duration: 1400ms
    easing: "{easing.linear}"
    properties: "scaleY, opacity"
    loop: true
  ambient-orbit:
    duration: 18000ms
    easing: "{easing.linear}"
    properties: "rotate"
    loop: true

---

## Overview

CallFlow's motion language is **soft, deliberate, and quietly expressive**. The interface should feel as if it has been carefully composed: sections arrive with a little breathing room, cards respond gently to pointer movement, controls acknowledge every interaction, and the voice visualisation gives the product a subtle sense of life.

Motion is not an ornament layer added after the UI is complete. It is part of the interaction design. Every transition should help communicate hierarchy, state, spatial relationships, or feedback.

The overall impression should be calm and premium. Avoid the exaggerated movement often associated with template-based AI websites: no constant bouncing, aggressive parallax, spinning interface panels, elastic overshoot, or large animated gradients.

The signature landing-page interaction is the **hero showcase card that gently revolves as the visitor scrolls down**. It should feel like a physical product panel rotating through a small, controlled angle in three-dimensional space. The card remains readable and stable; it must never perform a full spin or become difficult to inspect.

**Motion goals:**
- Make the experience feel polished and responsive.
- Create a memorable hero interaction without distracting from the headline.
- Use scroll to reveal the product story progressively.
- Make voice-related motion feel intentional and connected to audio.
- Keep application interactions fast and predictable.
- Maintain accessibility and usability when motion is reduced or unavailable.

## Motion Principles

### 1. Soft, not slow
A transition can feel gentle without making the interface feel delayed. Most interactions should complete in 180–360ms. Longer motion is reserved for large visual reveals and the hero showcase.

### 2. Purpose before decoration
Animate an element when its state changes, when it enters the viewport, or when motion helps explain its purpose. Do not animate every card independently just because it is possible.

### 3. One focal motion at a time
The hero showcase card may be the dominant motion on the first screen. Nearby decorative elements should move more slowly and with less distance. Do not run several high-attention animations simultaneously.

### 4. Natural acceleration and deceleration
Use smooth easing curves with gentle acceleration and a soft finish. Avoid sharp linear transitions for UI state changes, and avoid spring overshoot unless a very small amount of settling is genuinely useful.

### 5. Stable content
Text, labels, buttons, and form controls should not shift unexpectedly. Motion must not cause layout reflow, content overlap, or accidental changes to hit targets.

### 6. Scroll is a progress signal
Scroll-linked motion should be deterministic: the same scroll position should produce the same visual state. Do not use a timer-driven animation that merely imitates scroll movement.

### 7. Accessibility is part of the design
Respect `prefers-reduced-motion`. Replace large transforms and parallax with simple opacity changes or no motion. Never make information available only through animation.

## Timing & Easing

### Duration Scale

| Token | Duration | Use |
|---|---:|---|
| `instant` | 0ms | Reduced-motion overrides and immediate state changes |
| `micro` | 120ms | Press feedback, tiny icon changes |
| `quick` | 180ms | Tooltips, compact menus, simple state changes |
| `standard` | 240ms | Buttons, card hover, tabs, toggles |
| `smooth` | 360ms | Dropdowns, drawers, navigation transitions |
| `deliberate` | 520ms | Page entrance and larger content reveals |
| `showcase` | 760ms | Hero / marketing visual entrance |
| `ambient` | 1200ms+ | Slow, low-attention decorative loops |

### Easing Curves

- **Standard** — `cubic-bezier(0.2, 0.7, 0.2, 1)`: everyday controls, hover states, and small transitions.
- **Enter** — `cubic-bezier(0.16, 1, 0.3, 1)`: content entering the screen; quick initial movement with a soft landing.
- **Exit** — `cubic-bezier(0.4, 0, 1, 1)`: menus, modals, and elements leaving the screen.
- **Emphasized** — `cubic-bezier(0.22, 1, 0.36, 1)`: hero reveals and major section transitions.
- **Soft spring** — `cubic-bezier(0.25, 0.8, 0.25, 1)`: restrained settling on selected showcase interactions.
- **Linear** — continuous audio waveform and scroll-progress mapping only.

Do not use a spring or bounce curve on every interaction. Most interface motion should have a clean, controlled finish.

## Landing Page Motion

### Hero Entrance

The hero should feel composed rather than theatrical.

**Sequence:**
1. Navigation is visible immediately or fades in with a very short opacity transition.
2. The eyebrow badge fades in and rises slightly.
3. The headline appears with a small upward reveal. Keep the headline readable as a single coherent unit; do not animate every letter.
4. Supporting copy follows with a subtle delay.
5. Primary and secondary CTAs appear together or with a very small stagger.
6. The call-preview card fades in, rises gently, and settles into its initial three-dimensional pose.
7. The soft background wash becomes visible behind the card.

Suggested timing:
- Eyebrow: 360ms, 0ms delay.
- Headline: 520ms, 60ms delay.
- Supporting copy: 420ms, 120ms delay.
- CTAs: 360ms, 180ms delay.
- Showcase card: 760ms, 100ms delay.
- Background wash: 900ms, 0ms delay.

Use opacity and transform only. Avoid animating font size, line height, or layout dimensions during entrance.

### Hero Showcase Card — Scroll-Revolving Interaction

This is the signature interaction of the landing page. The call-preview image/card should appear to gently revolve as the visitor scrolls down through the hero and into the next section.

**Desired feeling:** a premium product display slowly turning toward the viewer, then easing into a new angle as the page continues. The movement should be noticeable when experienced, but never so strong that the card looks like it is tumbling.

#### Initial pose
- Slight perspective depth.
- Very small initial rotation, approximately `rotateX(3deg)` and `rotateY(-7deg)`.
- A subtle upward offset.
- The card is fully legible and visually stable.
- Do not skew text or make the card appear distorted.

#### Scroll progression
Map the card transform to the hero's scroll progress, not to an arbitrary global scroll distance.

| Hero progress | Suggested card pose |
|---|---|
| 0% — hero enters | `rotateX(3deg) rotateY(-7deg) translateY(0) scale(1)` |
| 25% | `rotateX(1deg) rotateY(-3deg) translateY(8px) scale(0.99)` |
| 50% | `rotateX(-2deg) rotateY(4deg) translateY(18px) scale(0.975)` |
| 75% | `rotateX(-4deg) rotateY(9deg) translateY(28px) scale(0.96)` |
| 100% — hero exits | `rotateX(-2deg) rotateY(5deg) translateY(34px) scale(0.95)` |

These are design targets, not rigid values. Tune the final angles to the actual card dimensions and perspective. Keep the maximum rotation restrained:
- `rotateY`: normally within approximately −10° to +12°.
- `rotateX`: normally within approximately −5° to +5°.
- Scale: do not shrink below approximately 0.94.
- Translation: keep movement modest and avoid moving the card out of the viewport prematurely.

The rotation should feel like a gentle turn, not a 360-degree spin. Do not rotate the card around its centre continuously.

#### Perspective and depth
- Set perspective on a parent wrapper, not on every child.
- Use a perspective distance around 1100–1400px as a starting point.
- Use `transform-style: preserve-3d` only where necessary.
- Keep the card's text and controls visually flat and legible.
- Do not apply different 3D transforms to internal text blocks.
- A faint shadow shift may reinforce depth, but it must remain subtle.

#### Scroll implementation behaviour
- Use a scroll-progress value associated with the hero section, preferably through a well-supported scroll-linked animation mechanism or an IntersectionObserver / requestAnimationFrame approach.
- Progress must be clamped between 0 and 1.
- Use passive scroll listeners if a JavaScript fallback is required.
- Avoid causing React or application-wide state updates on every raw scroll event. Update a motion value or CSS custom properties instead.
- Do not animate `top`, `left`, `width`, or `height`; prefer transforms.
- Ensure the animation remains smooth on mid-range laptops and mobile devices.
- On touch devices, reduce the rotation range and disable pointer-tilt effects.
- If scroll-linked animation support is unavailable, provide a graceful fallback: a simple reveal and a small static tilt.

#### Composition with the next section
As the hero card reaches the end of its scroll sequence:
- It should settle into its final pose.
- The next section should become the dominant visual focus.
- Do not pin the hero card for an unnecessarily long distance.
- Do not let the card overlap headings or interactive content in the next section.
- Avoid a sudden reset when the hero section leaves the viewport.

### Hero Card Pointer Response

On desktop only, a very subtle pointer response may complement the scroll rotation.

- Maximum pointer-driven tilt: approximately 2° in either direction.
- Use a smooth spring-like response with no elastic bounce.
- Reset to the resting pose over approximately 360ms when the pointer leaves.
- Pointer tilt must be additive to the scroll pose, not overwrite it.
- Disable pointer tilt for coarse pointers and touch devices.
- Do not let pointer movement affect the card's layout or hit targets.

If combining pointer and scroll transforms becomes difficult to maintain, prioritise the scroll interaction and omit pointer tilt.

### Background Atmosphere

The pale lavender / blue hero wash may drift very slowly.

- Use a low-opacity gradient or blurred shape behind the content.
- If animated, use a very slow 18–24 second loop.
- Movement should be limited to a few pixels or a small scale change.
- Keep the background static when reduced motion is enabled.
- Never animate a high-contrast glow behind text.
- The background must not create a performance-heavy full-screen blur on mobile.

### Feature Cards on Scroll

Feature cards should reveal as their section enters the viewport.

- Use opacity 0 → 1 and translateY 18–24px → 0.
- Duration: approximately 520–680ms.
- Stagger adjacent cards by 70–100ms.
- Trigger once per page visit; do not replay on every tiny scroll reversal.
- On mobile, use a smaller offset and a shorter stagger.
- Keep the full feature grid usable if animation does not run.

### How-it-Works Sequence

The steps may reveal progressively as the section enters the viewport.

- Step number / icon fades in first.
- Title and supporting copy follow with a small stagger.
- A connector line may draw from left to right or top to bottom as the sequence becomes visible.
- Connector animation should be subtle and should not imply progress that has not occurred.
- On mobile, use a vertical sequence and draw the connector down the column.
- Avoid animated counters unless they represent real data.

### Capability Grid and Use-Case Examples

- Cards fade and rise gently into view.
- A small icon may move from 2px below to its resting position.
- Hover elevation is limited to a 2–3px lift.
- Do not apply independent floating loops to every icon.
- If a card contains an illustration, allow only a subtle internal parallax on desktop.

### Final CTA

- The section should enter with a soft fade and upward reveal.
- The CTA button may receive a single restrained emphasis on first appearance, such as a slight opacity / shadow transition.
- Do not pulse continuously or repeatedly draw attention to the button.
- The footer should not animate in a way that delays reading or navigation.

## Application Motion

The authenticated application is task-oriented. Motion should be quicker and quieter than the marketing site.

### Page Transitions

- Main page content fades in and rises by approximately 8–12px.
- Duration: 180–260ms.
- Avoid full-screen transitions between standard dashboard sections.
- Preserve sidebar position and avoid reanimating the entire application shell on every route change.
- If the framework supports view transitions, use them selectively and ensure they do not delay navigation.

### Sidebar Navigation

- Active item background and text colour transition over approximately 180ms.
- Icon colour changes with the label.
- Do not slide the active background across the sidebar unless the effect remains extremely subtle.
- Collapsed sidebar tooltips fade in after a short hover delay.
- Mobile drawer uses a 320ms enter and 220ms exit transition.

### Dashboard Metrics

- Metric cards may fade in with a short stagger on initial load.
- Values should appear immediately once data is available.
- Optional count-up animation may run once, over 500–700ms, only for genuine numeric metrics.
- Do not animate values every time a user changes tabs or filters.
- If data is loading, use a stable skeleton rather than displaying invented values.

### Agent Cards

- Hover: translateY −2px or −3px, slightly stronger shadow, subtle border tint.
- Duration: 220–240ms.
- Press: scale 0.99.
- Status changes should crossfade or switch cleanly; do not make status badges pulse continuously.
- Overflow menus should appear with a small fade and 4–6px upward movement.

### Agent Creation Wizard

The agent setup flow should feel guided and dependable.

**Step transition:**
- Current step content fades out with a small upward movement.
- Next step fades in with a small upward movement from below.
- Duration: 220–300ms.
- Keep the stepper indicator stable.
- Animate the active step indicator with a short colour / width transition.
- Do not slide the entire page horizontally if it makes the form feel like a carousel.

**Validation:**
- Invalid fields receive a clear border and inline message.
- Error message fades in with a small 4px vertical reveal.
- Do not shake the entire form or field aggressively.
- On submission, show a loading state inside the button without shifting its dimensions.

**Save feedback:**
- Confirmed save: small success icon transition and concise toast.
- Failed save: inline error or toast with a retry path.
- Never show a success animation before the backend confirms the save.

### Tabs and Filters

- Active tab underline / background transitions over 180–220ms.
- Filter chips transition colour and border, not size.
- Results may crossfade or use a short opacity transition.
- Avoid animating every row individually after each filter update.
- Keep keyboard focus visible throughout.

### Modals and Popovers

**Modal enter:**
- Backdrop opacity 0 → target opacity over 220–280ms.
- Dialog opacity 0 → 1, scale 0.97 → 1, translateY 8px → 0.
- Use the `enter` easing curve.

**Modal exit:**
- Backdrop fades out.
- Dialog scales very slightly down and fades.
- Duration: approximately 160–200ms.
- Do not delay dismissal with an elaborate exit.

**Popover / dropdown:**
- Fade in with 4–6px vertical movement.
- Duration: 160–200ms.
- Exit is shorter than entrance.
- Position changes should not animate across large distances.

### Drawers

- Mobile navigation and side panels slide from their relevant edge.
- Use a restrained ease-out.
- Backdrop fades in independently.
- Prevent background scrolling while a modal drawer is open.
- Ensure focus moves into the drawer and returns to the trigger when it closes.

### Toasts and Notifications

- Enter from a consistent edge with opacity and a small 8–12px translation.
- Duration: 220–280ms.
- Exit: 160–200ms.
- Stack notifications with consistent spacing.
- Avoid bouncing, wobbling, or auto-dismiss timing that is too short to read.
- Important errors should remain visible until the user dismisses them or resolves the issue.

## Voice & Audio Motion

Voice is the product's defining medium. Audio motion should feel precise and responsive, not like a music visualiser.

### Waveform

The waveform in the hero call-preview is the signature audio detail.

- Use a controlled number of bars with varied but balanced heights.
- Primary waveform colour: violet; secondary accents: blue / cyan.
- Animate scaleY and opacity rather than width or position.
- Use a smooth, continuous rhythm with no abrupt random jumps.
- Keep the amplitude moderate.
- Use a 1.2–1.8 second repeating rhythm as a visual demo baseline.
- The demo waveform must not imply real microphone input or an active call.

For a real call:
- Waveform amplitude should be derived from actual audio-level data where available.
- Distinguish speaking, listening, muted, and idle states.
- When audio is unavailable, show a calm idle waveform or static indicator.

### Agent Speaking State

When the agent is speaking:
- Waveform activity becomes slightly more pronounced.
- A small status indicator may show “Speaking”.
- The agent avatar may receive a very subtle ring / halo transition.
- Do not pulse the entire card.

### Caller Speaking State

When the caller is speaking:
- Use the same waveform language but a distinguishable state treatment.
- Show a clear “Listening” or equivalent label.
- Do not animate the agent avatar as though the agent is speaking.

### Listening / Idle State

- Reduce waveform amplitude and motion.
- Use a calm static or low-amplitude visual.
- Make the state understandable through text and iconography as well as motion.

### Muted State

- Stop or greatly reduce audio-reactive movement.
- Show a persistent muted icon and label.
- Do not rely on colour alone.

### Call Ended State

- Waveform settles to a static line over approximately 240–360ms.
- Call status changes to ended.
- End-call control becomes inactive.
- Show the final outcome only when the call system confirms it.

## Micro-interactions

### Buttons
- Hover: subtle colour and shadow transition, 180–220ms.
- Press: scale 0.98, 100–120ms.
- Release: return to 1 with standard easing.
- Loading: spinner or progress indicator replaces / accompanies the icon without changing button width.
- Disabled: no hover lift; use clear disabled styling.

### Links
- Text colour transitions over 160–180ms.
- Underline may fade or grow subtly from left to right.
- Avoid large movement or animated gradients on text.

### Toggles
- Thumb moves smoothly across the track in 180–220ms.
- Track colour transitions with the thumb.
- The final state must be immediate and understandable.
- Do not use a spring that causes the thumb to bounce.

### Checkboxes
- Check mark draws or fades in over 120–160ms.
- Border and fill transition together.
- Keep the checked state clear when animation is disabled.

### Inputs
- Focus border and focus ring appear over 120–160ms.
- Labels should not jump unexpectedly.
- Validation messages appear below the field without obscuring adjacent controls.
- Avoid animated floating labels unless the implementation is consistent and accessible.

### Tooltips
- Appear after a short hover / focus delay.
- Fade in with a 3–4px movement.
- Disappear quickly when focus or hover leaves.
- Must also be accessible on keyboard focus.

### Copy and Confirmation
- Copy icon changes to a check mark after the clipboard operation succeeds.
- Return to the default icon after a short, readable interval.
- Do not show a copied confirmation if the clipboard action fails.

### File Upload
- Progress bar animates only from actual upload progress.
- File row appears with a short fade / rise.
- Success state appears only after upload and processing are confirmed.
- Failure state should remain clear and provide a retry / remove action.

### Search
- Search results update with a short crossfade or stable content replacement.
- Do not animate each result from a different direction.
- Empty results should transition calmly into the empty state.

## Loading, Empty & Error States

### Skeleton Loading
- Use a soft neutral shimmer or static skeleton.
- If shimmer is used, keep contrast very low and use a slow 1.4–1.8 second sweep.
- Respect reduced motion by replacing shimmer with a static surface.
- Keep skeleton dimensions close to the final content to avoid layout shift.

### Empty States
- Fade in with a small upward movement.
- Use one simple icon or illustration.
- Present one clear next action.
- Do not use a looping animated mascot or floating illustration.

### Error States
- Use a short opacity transition.
- Avoid shake animations.
- Clearly state what failed and what the user can do next.
- A retry button may show a compact loading state.
- Do not animate an error repeatedly.

### Success States
- Use a small checkmark draw / scale transition.
- Keep celebration restrained; no confetti for ordinary saves or configuration changes.
- Success must reflect confirmed completion.

## Scroll & Section Behaviour

### Reveal Trigger
- Trigger a section reveal when approximately 15–25% of the section is visible.
- Use IntersectionObserver or an equivalent visibility-based mechanism.
- Reveal each major section once by default.
- Do not hide all content until the animation trigger fires; content must remain available if JavaScript or motion support is unavailable.

### Stagger
- Use 60–100ms between sibling cards or list items.
- Limit a stagger group to a small number of elements.
- For long lists, animate the container once rather than every row.

### Parallax
- Restrict parallax to decorative background layers and the hero showcase card.
- Keep decorative movement to a small fraction of scroll distance.
- Do not apply parallax to body text, forms, tables, or essential controls.
- Disable or reduce parallax on mobile and reduced-motion settings.

### Sticky Elements
- Sticky navigation may change background opacity or shadow after the page scrolls.
- Use a short 180–240ms transition.
- Do not animate its height in a way that shifts page content.
- Avoid pinning large elements for long scroll distances.

## Reduced Motion & Accessibility

The site must respect the user's operating-system preference through `prefers-reduced-motion: reduce`.

When reduced motion is enabled:
- Remove the hero card's scroll rotation and pointer tilt.
- Replace large section reveals with a simple short fade or show content immediately.
- Disable ambient gradient drift and looping decorative movement.
- Stop non-essential waveform animation; preserve a static state indicator.
- Remove parallax and large-scale transforms.
- Keep essential state changes visible through text, icons, and colour.
- Do not remove functional feedback such as loading, success, or error states; present them without unnecessary movement.

Motion must never:
- Cause flashing or rapid high-contrast changes.
- Be the only way to communicate a state.
- Prevent a user from reading or interacting with content.
- Trigger horizontal overflow.
- Interfere with keyboard focus.
- Make controls move away from the pointer during interaction.

## Performance & Implementation

### Preferred Properties
Animate properties that can be composited efficiently:
- `transform`
- `opacity`
- Carefully controlled `filter`, only for small areas and where performance is acceptable

Avoid animating:
- `width` and `height`
- `top`, `left`, `right`, and `bottom`
- Large-area `backdrop-filter`
- Expensive box-shadow changes on many elements
- Layout-affecting properties that trigger repeated reflow

### Scroll Performance
- Prefer CSS scroll-driven animations where browser support and project requirements allow.
- Otherwise use a small motion-value layer or requestAnimationFrame scheduler.
- Avoid setting application state on every scroll tick.
- Use passive listeners for scroll fallbacks.
- Clamp progress values and clean up observers / listeners.
- Test the hero interaction on integrated graphics and mid-range mobile hardware.

### Rendering
- Use `will-change: transform` only on elements that genuinely need it, and remove it when the animation is no longer active where practical.
- Do not promote every card to its own compositor layer.
- Avoid large blurred elements covering the viewport.
- Keep waveform bar count and DOM complexity reasonable.
- Use SVG or CSS for lightweight decorative waveforms where appropriate.

### Framework Guidance
The motion implementation should follow the existing project stack. If the project uses a motion library, use it consistently rather than mixing several animation systems. If no library is present, use CSS transitions and a small, focused scroll-progress implementation. Do not add a heavy dependency solely for a few hover transitions.

## Do's and Don'ts

### Do
- Keep most interface transitions between 120ms and 360ms.
- Use the hero card's scroll-linked rotation as the signature landing-page motion.
- Make the card rotation subtle, reversible, and tied directly to scroll progress.
- Use a gentle perspective wrapper and preserve readable content.
- Reveal sections with opacity and small vertical movement.
- Stagger related cards lightly.
- Use waveform motion to communicate voice state.
- Make application interactions quicker and less expressive than marketing interactions.
- Animate only properties that are efficient to composite.
- Respect reduced-motion preferences and touch-device constraints.
- Keep all content usable if animations fail or are disabled.
- Ensure every state change is communicated through more than motion alone.

### Don't
- Don't make the hero card spin 360 degrees or tumble out of view.
- Don't pin the hero showcase for an excessively long scroll distance.
- Don't let scroll motion distort text or move controls under the pointer.
- Don't run multiple competing ambient animations.
- Don't make every card float, pulse, or bounce.
- Don't use constant glow, shimmer, or gradient movement as decoration.
- Don't animate layout dimensions when a transform will work.
- Don't add confetti for routine product actions.
- Don't shake fields or entire forms for validation errors.
- Don't fake real call activity with a waveform that looks like live audio.
- Don't delay navigation or access to content for the sake of an entrance animation.
- Don't ignore reduced-motion settings.

## Quality Checklist

- [ ] Hero content enters in a clear, restrained sequence.
- [ ] Hero showcase card gently revolves in response to scroll progress.
- [ ] Card rotation stays within the defined small-angle range.
- [ ] Card remains readable and does not overlap the next section.
- [ ] Scroll animation is reversible and does not jump when leaving the hero.
- [ ] Pointer tilt, if used, is subtle and disabled on touch devices.
- [ ] Section reveals use a consistent offset, duration, and easing.
- [ ] Feature cards have restrained hover feedback.
- [ ] Application navigation and page transitions are quick.
- [ ] Agent setup steps transition without losing form state.
- [ ] Modals, drawers, popovers, and toasts have consistent enter / exit behaviour.
- [ ] Waveform states distinguish speaking, listening, idle, muted, and ended.
- [ ] Loading, success, and error motion reflects real system state.
- [ ] Reduced-motion mode removes large transforms and ambient loops.
- [ ] No animation causes layout shift, focus loss, or horizontal overflow.
- [ ] Performance has been checked on desktop and mobile hardware.

## Final Direction

The desired result is a platform that feels **quietly alive**. The landing page should have one memorable motion signature — the hero showcase card slowly turning as the visitor scrolls — supported by gentle section reveals and a restrained audio waveform. Everything else should serve the task: quick control feedback, clean transitions, stable forms, and clear system states.

When in doubt, reduce the movement. The best motion should feel natural enough that the user notices the quality of the experience, not the animation itself.
