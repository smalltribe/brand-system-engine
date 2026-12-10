# Taste layer: craft rules mapped to Framer

Two brand-agnostic skills sit on top of the brand system. Load them in the verify step:

- `emilkowal-animations` — easing, timing, property choice, interaction patterns.
- `craft-design-engineering` (Gustavo Fior's Craft, installed globally) — typography, colour, layout, motion details. Only its published essays are authoritative.

## What they mean in Framer

| Rule | Framer translation |
|---|---|
| Ease-out by default, 200–300 ms UI | `transition="tween 0.16,1,0.3,1 0.24s 0s"`; variants 450–600 ms on `0.25,0.1,0.25,1` |
| Animate transform and opacity only | never animate `height: auto`; use fixed px + opacity; move with spacers |
| Stagger children | `appearEffect.enter.stagger` on the repeated item; ≤ 80 ms |
| Reveal once, at a sensible threshold | `appearEffect.replay="false"`, threshold 0.1–0.3 |
| No bounce for sober brands | no `spring-duration` with bounce > 0.15 |
| Tabular numbers | `openTypeFontFeatures.tnum="on"` on the metric preset; CountUp forces `font-variant-numeric` |
| Tighten big text, loosen small | negative tracking on Display presets, +6 % on mono labels |
| Optical alignment of icons/markers | marker frames centred on the label with `stackAlignment="center"`; nudge 1 px if the font's caps sit low |
| Hit areas ≥ 44 px | arrows and tab targets 44 px; borderless where the brand is quiet |
| Noise textures | `GrainSurface` component, multiply on light / screen on dark |
| Squircles | `squircle="…%"` attribute exists; the brand may forbid rounding |
| Border radius consistency | one value (e.g. 2 px) on contained surfaces; bands square |
| Novelty budget | two or three motifs per site, each with a job |
| Sound | not applicable |
| OKLCH | not available in Framer tokens; keep hex, check contrast manually |

## Review pass

1. Load both skills.
2. Walk the page top to bottom against DESIGN.md § 7 and the table above.
3. Fix in Framer, then re-screenshot only the sections touched.
