# {{PROJECT}} — Design System

Last updated: {{DATE}} · The brand system for agents: intent, rules, do and don't for colour, type, layout, motifs and motion.

**Values live once.** Every value (hex, size, spacing, radius, duration) lives in `05-system/tokens/tokens.json` (W3C DTCG). This file names tokens and says how to use them; it never repeats a value. When the two disagree, `tokens.json` wins and this file is corrected.

- **Briefing:** `01-discovery/briefing.md` — audience, goals, scope, the client's own words.
- **Foundation:** `02-immersion/foundation.md` — positioning, brand core, voice.
- **Brand source:** _[Figma file + "final direction" frame / brand book]_
- **Wireframes:** _[Figma file + page]_
- **Style references:** `02-immersion/references/distill.md` — cite its items by number below.
- **Content source:** _[current website]_ — harvested into `02-immersion/audit/content/`; content authority only.
- **Build:** `06-expression/website/build.md` — every token below exists in the build under the same name (Color Style / Text Style in Framer, CSS variable in code).
- Open items: see `TODO.md`. Decisions: `protocol/decisions.md`.

**Rules carry their reason.** End a rule with the decision behind it, e.g. `(D-014)`. The brand kit prints that decision's reason under the rule, so an agent can decide cases the rule does not cover. This file is the source of the kit's `brand/visual/` files, one per `##` section: write every section so it reads without the rest of the project.

---

## 1. Attitude

_Three sentences: who the audience is, what the brand must feel like, what it must never feel like. Audience and goals from `01-discovery/briefing.md`; feel from the brand file and `distill.md`._

Rules everything else follows from (each traces to the brand file or a `distill.md` item):

1. _[e.g. Calm by default. White space, thin rules; colour is the exception.]_
2. _[e.g. Outcome before feature.]_
3. _[e.g. Deliberate, not sparse. Nothing may look like a default.]_

---

## 2. Colour

Values in `tokens.json` → `color.*`. Every token exists in the build under the same name. Never hard-code a colour.

| Token | tokens.json | Role |
|---|---|---|
| **Paper** | `color.paper` | Page canvas |
| **Surface** | `color.surface` | Cards, panels, set-off sections |
| **Ink** | `color.ink` | Text, inverted sections |
| **Accent** | `color.accent` | The brand colour: action and result only |
| **Secondary accent** | `color.accent-secondary` | Markers only |
| **Rule** | `color.rule` | Dividers, borders |
| **Muted Ink** | `color.muted-ink` | Body copy on light ground |
| **Muted Light** | `color.muted-light` | Body copy on Ink |

### Colour rules

- The accent is never a surface fill: buttons, markers, figures, hover states only.
- _[Which colour is the page canvas, and which is reserved for surfaces.]_
- _[Where the secondary accent may appear.]_
- Body copy is Muted Ink / Muted Light, never pure Ink.
- Photos sit under an Ink gradient so text carries on them.
- Customer logos run monochrome in Ink at 60 %.

---

## 3. Typography

Values (family, weight, size and line height per breakpoint, tracking) in `tokens.json` → `typography.*`; the breakpoints themselves in `breakpoint.*`. This table says what each preset is for.

| Preset | tokens.json | Use | Colour |
|---|---|---|---|
| `Display/H1` | `typography.display-h1` | | Ink |
| `Display/H2` | `typography.display-h2` | | Ink |
| `Display/H3` | `typography.display-h3` | | Ink |
| `Display/Metric XL` | `typography.metric-xl` | | Ink |
| `Body/Lead` | `typography.body-lead` | | Muted Ink |
| `Body/Default` | `typography.body` | | Muted Ink |
| `Body/On Ink` | `typography.body-on-ink` | | Muted Light |
| `UI/Label` | `typography.ui-label` | | Accent |
| `UI/Nav` | `typography.ui-nav` | | Ink |
| `UI/Button` | `typography.ui-button` | | Paper |
| `UI/Small` | `typography.ui-small` | | Muted Ink |

### Type rules

- Fonts: _[each family: foundry and licence (web / desktop / app), where the files are (`05-system/assets/fonts/` when the licence allows passing them on, otherwise the link), fallback stack]_.
- Mobile sizes: _[which presets shrink below `breakpoint.*`, and to which preset]_.
- Figures that animate use tabular numerals (`tnum` on the preset).
- Tighter tracking on display sizes, looser on small labels.
- A label never stands alone: marker + 12 px gap in front of it, marker vertically centred on the caps.
- Headlines are never all-caps and always left-aligned; one serif element per screen.

---

## 4. Layout & grid

- **Container:** `space.container` max width, `space.gutter` side padding.
- **Section rhythm:** `space.section` standard, `space.section-quiet` quiet sections, `space.hero-bottom` hero bottom edge.
- **Inner spacing:** `space.head-to-content` head → content, `space.grid-gap` card grids.
- **Radius:** `radius.contained` on contained surfaces (buttons, cards, photos, panels); bands and rules square. Never rounder.
- Borders 1 px Rule. No shadows.
- Sections carry `htmlTag="section"`.

### Motion

- Native effects of the stack (in Framer: transition, appear, hover, ticker, variants). Code only where the stack cannot express it.
- Curves and durations in `tokens.json` → `motion.*`: default ease-out (`motion.ease-out`); springs only for drag physics.
- State changes and hovers `motion.duration-state`; variant/tab changes `motion.duration-variant` on `motion.ease-in-out`; scroll reveals `motion.duration-reveal` with a small rise and a short stagger. Reveals play once.
- Animate opacity and transform; open/close with a fixed-height wrapper, unclipped, text fading and rising — never clip type mid-animation.
- Anything repeated in the hundreds or animated continuously renders on one canvas with one frame loop, pauses offscreen, static in the editor and under reduced motion.

---

## 5. Motifs

Two or three motifs carry the design; agree any new one before building. Each has a job.

| Motif | Component | Where it is used |
|---|---|---|
| _[motif 1, from the brand file]_ | `<NewComponent>` (built per brand) | _[one or two places]_ |
| _[motif 2]_ | `<NewComponent>` | |
| Grain surface (core) | `GrainSurface` | _[set-off bands]_ |

Imagery: _[real scenes, no stock twice, no generic handshakes]_.

---

## 6. Components

- **Primary Button** — _[fill, text preset, radius; hover, focus, pressed and disabled states]_. Buttons are always this component; new styles are variants.
- **Header** — _[structure]_.
- **Footer** — _[structure, one divider, column grid shared by all rows]_.
- _[Cards, metric block, logo band, carousels …]_

---

## 7. Checklist (grep-able rules)

- [ ] No raw values in the build: fonts, colours and sizes come from tokens
- [ ] Buttons only as component instances
- [ ] Accent never a fill
- [ ] `radius.contained` on contained surfaces, 0 on bands
- [ ] Section titles left-aligned
- [ ] One serif per screen
- [ ] Tabular numerals on animated figures
- [ ] Eyebrow marker centred on label caps
- [ ] Reveals: fade + rise, fixed-height, unclipped, once
- [ ] Continuous motion on canvas, paused offscreen, static in editor
- [ ] Placeholder content flagged and drafted
