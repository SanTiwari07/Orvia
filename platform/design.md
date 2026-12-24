---
version: alpha
name: CallFlow Design System
description: A polished voice-agent platform design language — a cool, luminous SaaS interface built around crisp white surfaces, soft lavender-blue atmosphere, confident violet actions, deep ink typography, and carefully controlled voice visualisations. The product chrome stays calm and precise while audio elements provide the personality.

colors:
  primary: "#5535E8"
  primary-active: "#3920B8"
  primary-soft: "#EAE6FF"
  secondary: "#20264A"
  accent-blue: "#4D8DFF"
  accent-blue-soft: "#E8F1FF"
  accent-violet: "#7A5AF8"
  accent-cyan: "#70C7F4"
  accent-green: "#18B981"
  accent-green-soft: "#E5F8F0"
  accent-amber: "#E7A23B"
  accent-amber-soft: "#FFF4DF"
  accent-red: "#EF4444"
  accent-red-soft: "#FEECEC"
  canvas: "#F8F9FF"
  canvas-soft: "#F1F3FC"
  surface: "#FFFFFF"
  surface-raised: "#FFFFFF"
  ink: "#101426"
  ink-secondary: "#515A78"
  ink-muted: "#7C849D"
  ink-faint: "#A6ADC0"
  hairline: "#E6E8F2"
  overlay: "rgba(16, 20, 38, 0.48)"

typography:
  display-1:
    fontFamily: Inter
    fontSize: 68px
    fontWeight: 750
    lineHeight: 1.02
    letterSpacing: -2.8px
  display-2:
    fontFamily: Inter
    fontSize: 54px
    fontWeight: 740
    lineHeight: 1.06
    letterSpacing: -2.1px
  heading-1:
    fontFamily: Inter
    fontSize: 40px
    fontWeight: 700
    lineHeight: 1.12
    letterSpacing: -1.25px
  heading-2:
    fontFamily: Inter
    fontSize: 28px
    fontWeight: 680
    lineHeight: 1.22
    letterSpacing: -0.7px
  heading-3:
    fontFamily: Inter
    fontSize: 21px
    fontWeight: 650
    lineHeight: 1.3
    letterSpacing: -0.35px
  title:
    fontFamily: Inter
    fontSize: 17px
    fontWeight: 650
    lineHeight: 1.4
    letterSpacing: -0.15px
  body-lg:
    fontFamily: Inter
    fontSize: 18px
    fontWeight: 400
    lineHeight: 1.55
    letterSpacing: -0.15px
  body-md:
    fontFamily: Inter
    fontSize: 15px
    fontWeight: 400
    lineHeight: 1.55
    letterSpacing: 0
  body-sm:
    fontFamily: Inter
    fontSize: 13px
    fontWeight: 400
    lineHeight: 1.45
    letterSpacing: 0
  button:
    fontFamily: Inter
    fontSize: 14px
    fontWeight: 600
    lineHeight: 1.4
    letterSpacing: -0.05px
  caption:
    fontFamily: Inter
    fontSize: 12px
    fontWeight: 450
    lineHeight: 1.45
    letterSpacing: 0
  eyebrow:
    fontFamily: Inter
    fontSize: 11px
    fontWeight: 650
    lineHeight: 1.35
    letterSpacing: 0.55px

rounded:
  xs: 8px
  sm: 10px
  md: 12px
  lg: 16px
  xl: 22px
  2xl: 28px
  full: 9999px

spacing:
  xxs: 4px
  xs: 8px
  sm: 12px
  md: 16px
  lg: 24px
  xl: 32px
  xxl: 48px
  xxxl: 64px
  section: 96px

components:
  nav-bar:
    backgroundColor: "{colors.canvas}"
    textColor: "{colors.ink}"
    typography: "{typography.body-md}"
    padding: 20px 4.2vw
  button-primary:
    backgroundColor: "{colors.primary}"
    textColor: "#ffffff"
    typography: "{typography.button}"
    rounded: "{rounded.full}"
    padding: 14px 24px
  button-primary-hover:
    backgroundColor: "{colors.primary-active}"
    textColor: "#ffffff"
  button-secondary:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    typography: "{typography.button}"
    rounded: "{rounded.full}"
    borderColor: "{colors.primary}"
    padding: 14px 24px
  button-utility:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink-secondary}"
    typography: "{typography.button}"
    rounded: "{rounded.sm}"
    padding: 10px 14px
  button-icon:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink-secondary}"
    rounded: "{rounded.full}"
  badge-pill:
    backgroundColor: "{colors.primary-soft}"
    textColor: "{colors.primary}"
    typography: "{typography.eyebrow}"
    rounded: "{rounded.full}"
    padding: 8px 14px
  feature-card:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    typography: "{typography.body-md}"
    rounded: "{rounded.xl}"
    borderColor: "{colors.hairline}"
    padding: 24px
  feature-card-elevated:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    rounded: "{rounded.xl}"
    padding: 24px
  call-preview:
    backgroundColor: "rgba(255, 255, 255, 0.82)"
    textColor: "{colors.ink}"
    rounded: "{rounded.2xl}"
    borderColor: "rgba(255, 255, 255, 0.9)"
    padding: 28px
  text-input:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    typography: "{typography.body-md}"
    rounded: "{rounded.sm}"
    borderColor: "{colors.hairline}"
    padding: 12px 14px
  app-sidebar:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink-secondary}"
    typography: "{typography.body-md}"
    padding: 20px 14px
  app-nav-row:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink-secondary}"
    rounded: "{rounded.sm}"
    padding: 10px 12px
  app-nav-row-active:
    backgroundColor: "{colors.primary-soft}"
    textColor: "{colors.primary}"
  status-active:
    backgroundColor: "{colors.accent-green-soft}"
    textColor: "{colors.accent-green}"
    rounded: "{rounded.full}"
  status-pending:
    backgroundColor: "{colors.accent-amber-soft}"
    textColor: "#9A6415"
    rounded: "{rounded.full}"
  status-error:
    backgroundColor: "{colors.accent-red-soft}"
    textColor: "{colors.accent-red}"
    rounded: "{rounded.full}"
  hero-wash:
    backgroundColor: "{colors.canvas}"
    textColor: "{colors.ink}"
    padding: 64px 4.2vw
  footer:
    backgroundColor: "{colors.canvas-soft}"
    textColor: "{colors.ink-secondary}"
    typography: "{typography.body-sm}"
    padding: 48px 4.2vw

  # ─── Examples (illustrative) — reusable product surfaces ───
  ex-agent-card:
    description: "Agent summary card showing identity, role, status, and a concise activity summary."
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    borderColor: "{colors.hairline}"
    rounded: "{rounded.xl}"
    padding: "{spacing.lg}"
  ex-metric-card:
    description: "Compact operational metric with a clear label, value, and optional trend."
    backgroundColor: "{colors.surface}"
    rounded: "{rounded.lg}"
    padding: "{spacing.lg}"
  ex-conversation-row:
    description: "Conversation list row with caller/context, assigned agent, outcome, and timestamp."
    backgroundColor: "{colors.surface}"
    rounded: "{rounded.md}"
    padding: "{spacing.md}"
    divider: "{colors.hairline}"
  ex-app-shell-row:
    description: "Sidebar navigation row. Active state uses a soft violet fill and violet text, not a heavy border."
    backgroundColor: "{colors.surface}"
    activeBackground: "{colors.primary-soft}"
    activeText: "{colors.primary}"
    rounded: "{rounded.sm}"
    padding: "{spacing.sm} {spacing.md}"
  ex-data-table-cell:
    description: "Default data-table header and body cell treatment."
    headerBackground: "{colors.canvas-soft}"
    headerTypography: "{typography.eyebrow}"
    bodyTypography: "{typography.body-sm}"
    cellPadding: "{spacing.sm} {spacing.md}"
    rowBorder: "{colors.hairline}"
  ex-agent-setup-card:
    description: "Agent configuration step surface for identity, instructions, knowledge, and handoff."
    backgroundColor: "{colors.surface}"
    rounded: "{rounded.xl}"
    padding: "{spacing.lg}"
  ex-modal-card:
    description: "Modal dialog surface with a stronger but restrained elevation."
    backgroundColor: "{colors.surface}"
    rounded: "{rounded.xl}"
    padding: "{spacing.lg}"
  ex-empty-state:
    description: "Quiet empty-state surface with a simple illustration or icon and one clear next action."
    backgroundColor: "{colors.canvas-soft}"
    rounded: "{rounded.xl}"
    padding: "{spacing.xxl}"
  ex-toast:
    description: "Compact notification surface for confirmed success, failure, or informational feedback."
    backgroundColor: "{colors.surface}"
    rounded: "{rounded.lg}"
    padding: "{spacing.sm} {spacing.md}"

---

## Overview

CallFlow should feel like a capable, modern voice platform: clear enough to understand immediately, refined enough to trust with business conversations, and flexible enough to support many kinds of teams. Its visual language is built around a cool near-white canvas, crisp white surfaces, deep ink typography, and a confident violet action colour. A restrained blue accent adds depth, while green, amber, and red are reserved for operational status.

The approved landing-page direction uses an airy two-column hero. On the left, a compact eyebrow, large two-line headline, concise supporting copy, and paired calls to action establish the product. On the right, a floating call-preview panel gives the abstract platform a tangible focal point: an agent identity, call state, duration, waveform, and familiar call controls. Soft lavender and blue atmospheric shapes sit behind this panel, but the content remains legible and the interface chrome stays quiet.

The design should not look like a generic AI landing-page template. Its character comes from proportion, typography, precise spacing, and a product-specific voice interface — not from excessive gradients, glass effects, or decorative animation.

**Key Characteristics:**
- Cool near-white canvas `{colors.canvas}` with white surfaces `{colors.surface}` and subtle lavender atmosphere
- Deep ink `{colors.ink}` typography with compact, confident headings
- Violet `{colors.primary}` as the main action colour; blue as a secondary visual accent
- Voice waveform and call-preview components as the signature product visual
- Soft hairlines and restrained shadows instead of heavy card elevation
- Rounded cards with a deliberate scale from utility controls to hero panels
- Human-centred product language, with clear separation between agent knowledge, permissions, and handoff
- Flexible information architecture that does not assume one industry or fixed use case

## Colors

### Brand & Accent
- **Primary Violet** (`{colors.primary}` — #5535E8): the structural action colour. Used for primary CTAs, active navigation, key links, selected controls, and focus signals.
- **Pressed Violet** (`{colors.primary-active}` — #3920B8): the pressed / high-emphasis state of primary actions.
- **Soft Violet** (`{colors.primary-soft}` — #EAE6FF): selected navigation, soft badges, subtle highlights, and low-emphasis active surfaces.
- **Secondary Ink-Blue** (`{colors.secondary}` — #20264A): deep contrast for selected dark surfaces, dark text treatments, and occasional high-emphasis panels.
- **Accent Blue** (`{colors.accent-blue}` — #4D8DFF): secondary illustration and waveform accent. It must not compete with violet for primary actions.
- **Accent Cyan** (`{colors.accent-cyan}` — #70C7F4): decorative audio / signal accent used sparingly.

### Semantic
- **Success Green** (`{colors.accent-green}` — #18B981) with `{colors.accent-green-soft}`: active, connected, completed, and confirmed states.
- **Warning Amber** (`{colors.accent-amber}` — #E7A23B) with `{colors.accent-amber-soft}`: pending, attention, and needs-review states.
- **Error Red** (`{colors.accent-red}` — #EF4444) with `{colors.accent-red-soft}`: failed, disconnected, destructive, and call-ending states.

Semantic colours communicate state only. Do not use them as decorative brand accents or to colour unrelated cards.

### Surface
- **Canvas** (`{colors.canvas}` — #F8F9FF): primary page background.
- **Soft Canvas** (`{colors.canvas-soft}` — #F1F3FC): secondary sections, subtle panels, and footer.
- **White Surface** (`{colors.surface}` — #FFFFFF): cards, menus, navigation surfaces, forms, and application panels.
- **Hairline** (`{colors.hairline}` — #E6E8F2): subtle borders and dividers.
- **Overlay** (`{colors.overlay}`): modal and drawer backdrop.

### Text
- **Ink** (`{colors.ink}` — #101426): headings, primary labels, and important content.
- **Secondary Ink** (`{colors.ink-secondary}` — #515A78): body copy and secondary labels.
- **Muted Ink** (`{colors.ink-muted}` — #7C849D): helper text, metadata, and captions.
- **Faint Ink** (`{colors.ink-faint}` — #A6ADC0): placeholders and low-priority metadata. Do not use for essential information.

## Typography

### Font Family
Use **Inter** throughout the product, with a system fallback stack of `Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif`. One family should carry the marketing site and application. Use weight, size, line height, and tracking to establish hierarchy rather than introducing decorative typefaces.

### Hierarchy

| Token | Size | Weight | Line Height | Letter Spacing | Use |
|---|---:|---:|---:|---:|---|
| `{typography.display-1}` | 68px | 750 | 1.02 | −2.8px | Landing hero headline |
| `{typography.display-2}` | 54px | 740 | 1.06 | −2.1px | Large section headlines |
| `{typography.heading-1}` | 40px | 700 | 1.12 | −1.25px | Page / section titles |
| `{typography.heading-2}` | 28px | 680 | 1.22 | −0.7px | Section subheads |
| `{typography.heading-3}` | 21px | 650 | 1.3 | −0.35px | Card and panel titles |
| `{typography.title}` | 17px | 650 | 1.4 | −0.15px | Feature titles and compact headings |
| `{typography.body-lg}` | 18px | 400 | 1.55 | −0.15px | Hero and lead copy |
| `{typography.body-md}` | 15px | 400 | 1.55 | 0 | Default body and form text |
| `{typography.body-sm}` | 13px | 400 | 1.45 | 0 | Dense content, tables, metadata |
| `{typography.button}` | 14px | 600 | 1.4 | −0.05px | Button labels |
| `{typography.caption}` | 12px | 450 | 1.45 | 0 | Captions and supporting metadata |
| `{typography.eyebrow}` | 11px | 650 | 1.35 | +0.55px | Badges and uppercase labels |

### Principles
CallFlow's type voice is **confident, compact, and highly legible**. Display headings use strong weight and negative tracking, but should remain readable and should not wrap into awkward single-word lines. Body copy uses a relaxed line-height. Dense application screens should favour clarity over oversized typography.

### Responsive Type
On smaller screens, scale display and heading tokens down rather than allowing the desktop hero scale to overflow. Maintain readable body text; do not reduce core interface copy below 13px.

## Layout

### Spacing System
- **Base unit**: 4px, with most layout decisions landing on 8px increments.
- **Tokens (front matter)**: `{spacing.xxs}` 4px · `{spacing.xs}` 8px · `{spacing.sm}` 12px · `{spacing.md}` 16px · `{spacing.lg}` 24px · `{spacing.xl}` 32px · `{spacing.xxl}` 48px · `{spacing.xxxl}` 64px · `{spacing.section}` 96px.
- Card padding is generally 24px; large hero / preview surfaces use 28px or more. Form controls use compact but comfortable padding.

### Grid & Container
The marketing site uses a centred wide container, approximately 1240–1360px at large desktop widths, with fluid outer gutters. The hero uses a two-column layout: copy on the left and the call-preview visual on the right. Feature cards use a four-column row on wide screens, two columns on tablet, and a single column on mobile.

Application pages use a persistent left sidebar and a flexible main content region. Tables and operational lists should use the available width without forcing unnecessary horizontal scrolling.

### Whitespace Philosophy
Whitespace is a primary grouping device. Sections should have clear vertical separation, while cards should contain enough internal spacing to avoid a dashboard-like wall of boxes. Do not add borders between every section. Use surface changes, alignment, and spacing to establish hierarchy.

### Responsive Strategy

#### Breakpoints
| Name | Width | Key Changes |
|---|---|---|
| Wide | 1440px+ | Full hero proportions, four-column feature row, spacious application shell |
| Desktop | 1080–1439px | Standard container, reduced hero scale, full sidebar |
| Tablet | 768–1079px | Hero narrows, feature grids become two columns, sidebar may collapse |
| Mobile | ≤767px | Stacked hero, one-column cards, drawer navigation, full-width primary actions |

#### Touch Targets
Interactive controls should target at least 44×44px on touch devices. Icon-only controls require an accessible label and a sufficiently large hit area.

#### Collapsing Strategy
The landing navigation condenses into a mobile menu. The hero stacks copy before the call preview. Feature cards collapse to one column. In the application, the sidebar becomes a drawer or compact navigation rail. Wide data tables should transform into readable stacked rows or use a deliberate horizontal-scroll container.

#### Image Behavior
The call-preview card should remain a focal point but must not crowd the hero copy. Avatars, waveform visuals, and product screenshots should scale within their containers without distortion. Decorative background shapes may crop at viewport edges; meaningful content may not.

## Elevation & Depth

| Level | Treatment | Use |
|---|---|---|
| 0 — Flat | Hairline border `{colors.hairline}`, no shadow | Standard cards, tables, form groups |
| 1 — Soft | `0 8px 24px rgba(32, 38, 74, 0.06)` | Hovered cards, floating call preview, dropdowns |
| 2 — Elevated | `0 18px 48px rgba(32, 38, 74, 0.12)` | Modals, popovers, important overlays |

CallFlow's elevation is **soft and controlled**. A card should not look like it is floating unless its interaction or hierarchy justifies it. The hero call-preview panel may use a layered shadow and translucent white surface, but ordinary application cards should rely on a hairline border.

### Decorative Depth
The landing hero may use a pale blue-violet gradient wash and a small number of blurred atmospheric shapes behind the call preview. The waveform is the primary decorative motif because it directly relates to voice. Avoid unrelated floating orbs, excessive glow, and animated particles.

## Shapes

### Border Radius Scale

| Token | Value | Use |
|---|---:|---|
| `{rounded.xs}` | 8px | Small controls and compact tags |
| `{rounded.sm}` | 10px | Inputs and utility controls |
| `{rounded.md}` | 12px | Buttons, menus, compact panels |
| `{rounded.lg}` | 16px | Standard cards |
| `{rounded.xl}` | 22px | Feature cards and large panels |
| `{rounded.2xl}` | 28px | Hero call-preview and showcase surfaces |
| `{rounded.full}` | 9999px | Primary marketing CTAs, badges, circular controls |

### Shape Principles
Use larger radii for larger surfaces, not for every element. Inputs and compact utility controls should remain more restrained than hero cards. Marketing CTAs may be pill-shaped; application actions should use the standard button radius unless there is a clear reason otherwise.

## Components

### Navigation

**`nav-bar`** — Marketing top navigation
- Cool canvas `{colors.canvas}` with `{colors.ink}` links at `{typography.body-md}`. Brand mark and wordmark sit left; navigation links sit centrally; theme control and primary CTA sit right. Use a subtle active underline or text-colour change. Condense to a mobile menu on narrow screens.
- The working name “CallFlow” must be stored centrally so it can be replaced after naming is finalised.

**`app-sidebar`** — Product navigation
- White surface `{colors.surface}`, muted text `{colors.ink-secondary}`, compact vertical spacing. Includes workspace / brand area, primary navigation, and a lower settings / profile region.
- Sidebar should feel quiet and functional. Avoid decorative gradients or oversized icons.

**`app-nav-row`** — Sidebar navigation item
- White background, secondary ink, 10px radius, padding 10px 12px.
- Active state uses `{colors.primary-soft}` with `{colors.primary}` text. Do not use a large saturated block for the active row.

### Buttons

**`button-primary`** — Main action
- Violet `{colors.primary}` fill, white text, `{typography.button}`, pill-shaped for marketing CTAs. Used for actions such as “Create Your Agent” and “Get Started”.
- Hover / pressed state uses `{colors.primary-active}`. Keep the label short and action-specific.

**`button-secondary`** — Secondary action
- White surface, ink text, violet border, pill shape on the marketing hero. Used beside the primary CTA for “Explore Features”.
- In application contexts, use a restrained outlined or neutral variant rather than oversized marketing styling.

**`button-utility`** — Compact utility action
- White surface, secondary ink, 10px radius, subtle hairline. Used for filters, secondary actions, and compact controls.

**`button-icon`** — Icon-only utility control
- Circular white or lightly tinted surface. Used for theme, overflow, microphone, and other compact actions.
- Must have an accessible name and visible focus state.

### Badges & Status

**`badge-pill`** — Eyebrow / feature label
- Soft violet `{colors.primary-soft}`, violet text, `{typography.eyebrow}`, full pill radius, 8px 14px padding.
- Use for labels such as “The Next-Gen AI Voice Agent Platform”. Do not use badges as decorative headings.

**`status-active`**
- Soft green surface and green text. Used for active, connected, or confirmed states.

**`status-pending`**
- Soft amber surface and dark amber text. Used for pending, processing, or needs-review states.

**`status-error`**
- Soft red surface and red text. Used for failed or disconnected states.

Status must always include text or an icon; colour alone is insufficient.

### Cards & Containers

**`feature-card`** — Landing feature card
- White surface, ink text, 16px radius, 1px hairline, 24px padding. Contains one meaningful icon, short title, and concise description. Keep all cards aligned and similar in height.

**`feature-card-elevated`** — Raised showcase card
- Same base as `feature-card` with Level-1 shadow. Use sparingly for product previews or selected content.

**`call-preview`** — Signature voice interface panel
- Translucent white surface, large 28px radius, light border, and soft Level-1 / Level-2 shadow. Contains call state, elapsed time, agent avatar, name and role, waveform, and call controls.
- The sample agent “Riya Sharma” is demonstration content only.
- If the preview is interactive, microphone, pause, and end-call controls must produce visible, coherent state changes. If it is only a visual demonstration, do not imply a real call is active.

**`ex-agent-card`** — Agent summary
- White surface, hairline border, 22px radius, 24px padding. Shows agent name, role, status, and concise activity. Actions should be discoverable without cluttering the card.

**`ex-metric-card`** — Operational metric
- White surface, 16px radius, 24px padding. Use a clear label, prominent value, and optional trend with a defined time period. Never invent production metrics.

**`ex-conversation-row`** — Conversation list item
- White surface with subtle row divider. Shows caller or contact context, assigned agent, outcome, duration / timestamp, and handoff indicator where applicable.

### Inputs & Forms

**`text-input`** — Text and standard form field
- White surface, ink text, 13–15px body type, 10px radius, 1px hairline, padding 12px 14px.
- Focus uses a clear violet border or ring. Error state uses red border and explanatory text.
- Labels remain visible; placeholders are examples, not substitutes for labels.

**`ex-agent-setup-card`** — Agent configuration step
- White surface, 22px radius, 24px padding. Used for identity, responsibilities, knowledge, conversation behaviour, limits, handoff, and tools.
- Show progress and allow draft saving. Do not force optional details before a draft can be saved.

### Voice & Audio

**Waveform** — Voice activity visual
- Use a controlled set of vertical bars or a continuous waveform with violet and blue tones. It should indicate audio activity, not act as random decoration.
- Animate only when audio is genuinely active in the demo or product. Respect reduced-motion preferences.

**Call controls**
- Microphone, pause / resume, and end-call controls should be visually distinct. End-call uses `{colors.accent-red}` and must require a deliberate interaction if the action is destructive.
- Disabled and unavailable states must be visibly different from active controls.

### Feedback & System Surfaces

**`ex-modal-card`** — Modal dialog
- White surface, 22px radius, 24px padding, Level-2 shadow. Use for confirmations and focused tasks. Include a clear title, explanatory text, and explicit actions.

**`ex-empty-state`** — Empty state
- Soft canvas surface, 22px radius, 48px padding. Use a simple relevant icon or illustration, a short explanation, and one clear next action.

**`ex-toast`** — Toast notification
- White surface, 16px radius, compact padding, Level-1 shadow. Use only for confirmed success, failure, or informational feedback. Do not announce an action as successful before the system confirms it.

### Footer

**`footer`**
- Soft canvas `{colors.canvas-soft}`, secondary ink, caption/body-small type, 48px padding. Include real product navigation and available legal / resource links only. Do not fabricate social profiles or compliance statements.

## Product Structure

The visual system supports both the public marketing site and the authenticated application. The marketing experience introduces the platform; the application enables users to configure and operate agents.

### Landing Page
- Navigation: brand, Home, Features, Agents, Analytics, About, Get Started.
- Hero: eyebrow, two-line headline, supporting copy, primary and secondary CTAs, call-preview visual.
- Feature strip: Smart & Reliable, Action-Oriented, Secure & Controlled, Flexible & Extensible.
- How it works: define an agent, provide context, connect capabilities, review and improve.
- Capability grid: voice conversations, knowledge, handoff, message taking, tools, boundaries, summaries, analytics.
- Use-case examples: clearly labelled as illustrative, not fixed product scope.
- Trust and control section: permissions, escalation, uncertainty, oversight.
- Final CTA and footer.

### Application Shell
- Overview
- Agents
- Calls / Conversations
- Knowledge
- Integrations
- Analytics
- Settings

The navigation may evolve with product scope. Keep it modular and do not force every workspace to use every section.

### Agent Configuration
The configuration flow should distinguish:
1. Identity
2. Responsibilities
3. Knowledge
4. Conversation behaviour
5. Limits and escalation
6. Tools and integrations
7. Review and test

Knowledge describes what the agent can reference. Permissions describe what the agent can do. These must remain separate concepts in both the interface and the underlying data model.

### Human Handoff
Handoff is a core product capability. The configuration should cover when to hand off, who receives the call, what summary/context is passed, what happens if nobody answers, and what to say when a handoff tool fails. The interface must distinguish requested, attempted, and confirmed transfers.

## Content & Voice

CallFlow's interface copy should be concise, direct, and specific.

### Voice and Tone
- Professional, not stiff.
- Human-centred, not overly casual.
- Confident, not exaggerated.
- Clear, not jargon-heavy.
- Honest about what is configured, available, or confirmed.

### Preferred Language
- “Create an agent”
- “Add knowledge”
- “Set handoff rules”
- “Connect a tool”
- “Test agent”
- “Review conversations”
- “Activate agent”

Avoid vague or inflated copy such as “Unleash the power of AI”, “magic automation”, “100% human-like”, or “zero errors”.

### Product Terminology
| Term | Meaning |
|---|---|
| Agent | A configured voice-based conversational system |
| Knowledge | Information an agent can refer to |
| Instructions | Rules governing the agent's behaviour |
| Limits | Topics or requests the agent should not handle independently |
| Handoff | Transfer or escalation from an agent to a person |
| Conversation | An interaction between a caller and an agent |
| Tool | An external capability an agent may invoke |
| Workspace | The organisation's product environment |

## Do's and Don'ts

### Do
- Reserve `{colors.primary}` for primary actions, active navigation, links, and focus signals.
- Keep the page on the cool near-white `{colors.canvas}` with white `{colors.surface}` cards.
- Use blue as a supporting accent, not a competing primary action colour.
- Let the call-preview and waveform establish the product's visual identity.
- Use large, confident headlines with explicit negative tracking.
- Keep body copy calm, readable, and comfortably spaced.
- Use hairlines and restrained shadows instead of heavy elevation.
- Use semantic green, amber, and red only for meaningful states.
- Keep agent identity, knowledge, permissions, limits, and handoff visually distinct.
- Make sample agents and sample organisations replaceable.
- Design all core layouts for desktop, tablet, and mobile.
- Make every visible control functional or clearly marked as a demonstration / unavailable feature.

### Don't
- Don't turn the product into a customer-support-only platform; that is an example use case, not a product constraint.
- Don't hard-code “Riya Sharma”, “Nexora Solutions”, or “Front office” into the product architecture.
- Don't use gradients, glow, glassmorphism, or floating blobs as substitutes for layout and hierarchy.
- Don't use blue and violet equally for primary actions; violet is the structural action colour.
- Don't use semantic colours as decoration.
- Don't apply oversized pill radii to every card, input, or application control.
- Don't use heavy shadows on standard cards.
- Don't invent customer logos, testimonials, metrics, integrations, security certifications, or successful actions.
- Don't imply a real call is in progress in a static preview.
- Don't let an uploaded knowledge file override platform-level safety rules or grant tool permissions.
- Don't claim a handoff, message, or tool action succeeded until the relevant system confirms it.
- Don't commit or push implementation changes until the project owner has explicitly approved the completed work.
