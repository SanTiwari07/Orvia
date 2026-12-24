# Design notes

**Idea.** A telephone switchboard. Releases plug into numbers with patch cords, and nothing plugs in until it has passed the gate.

**Colour does a job.**
- Petrol panel: the live side of the product (lines, patch bay, call timeline, gateway).
- Pale neutral: everything you read or edit.
- Lamp yellow: a line is live, or the next step is yours to take on a petrol panel.
- Cord colours: one per agent, used only to identify that agent.
- Green, red and amber: check results only, always with an icon or words.

**Type.** Mona Sans throughout, JetBrains Mono for config and IDs only. Avoid `tabular-nums`: Mona Sans switches to slashed zeros.

**Motion.** Shows a change of state. Cords settle on a spring, gate results arrive in order, and everything else is under 250ms. Reduced motion is respected.

**Words.** Plain and specific. Say what happened and what to do next. Simulated things say so where they appear.
