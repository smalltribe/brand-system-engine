# Framer bootstrap (ordered)

Only for projects whose `project.json` → `stack.website` is `framer`.

Precondition: `npx @framer/agent@latest setup` done, `framer` skill loaded, session created with `session new "<project url>"`, session id reused for everything. Read `framer-gotchas.md` first. Record every canonical id in `06-expression/website/build.md` § Framer as you go (`renamedIds` in each `applyChanges` result).

Values come from `05-system/tokens/tokens.json`, names and rules from `DESIGN.md`. Every Color Style and Text Style carries the token's name; never type a value that is not in `tokens.json`.

Run each step as one `exec` with a quoted heredoc. Use unique temp ids with a timestamp suffix.

## 0. Breakpoints and pages

Do this first — steps 1–4 all depend on it.

- Set the Desktop (primary) breakpoint to the width the direction was drawn at (1440 if the source is a 1440 mockup, not Framer's 1200 default), then `CREATE_VARIANT` Tablet 810 and Phone 390, positioning each to the right of the last with no overlap.
- `SET <primary> layout="stack" stackDirection="vertical" height="auto"` before inserting anything.
- Create **every page in the sitemap now**, with final paths. `link.href` is validated against existing pages, so navigation cannot be wired before the pages exist. The DSL cannot delete pages — repath spares rather than creating extras.

## 1. Colour tokens

```
+ColorStyleTokenNode paper_<ts> name="Paper"; SET paper_<ts> light="#FFFFFF";
+ColorStyleTokenNode ink_<ts> name="Ink"; SET ink_<ts> light="#111111";
… one per `color.*` token in tokens.json, named as in DESIGN.md § 2 (Surface, Accent, Secondary accent, Rule, Rule Soft, Muted Ink, Muted Light, Scrim, Rule On Ink).
```

## 2. Text presets

```
+TextStylePresetNode h1_<ts> name="Display/H1" tag="h1";
SET h1_<ts> fontName="<display font>" fontWeight="400" textColor="var(--token-<ink>)" breakpoint.default.fontSize="64px" breakpoint.default.lineHeight="1.04em" breakpoint.default.letterSpacing="-0.6px" breakpoint.large.minWidth="1200px" breakpoint.large.fontSize="52px" …;
```
One per row of DESIGN.md § 3, with the values of its `typography.*` token. Set `openTypeFontFeatures.tnum="on"` on metric presets — unless the metric preset uses a monospaced face, which is already tabular and may not expose `tnum` at all.

Breakpoint tiers are `default`, `medium`, `small`, `extraSmall` — **there is no `large`** — and only the tiers backed by real page breakpoints accept values. The narrowest tier rejects a positive `minWidth`. Make the breakpoint tiers in `tokens.json` match the tiers that exist, rather than inventing a fourth.

Fonts must exist in Framer: look them up with `{"type":"font-search","name":"<Family>"}` — `name`, not `query`, for a known family; a `query` search for an exact family name returns nothing.

If a token and a preset need the same conceptual name (e.g. an Off White that is both a fill and a type colour), give them two tokens. Temp ids are session-global aliases, so the same temp id cannot serve both.

## 3. Layout template

`+LayoutTemplateNode` "Site Shell" with a Desktop breakpoint frame (1200 px, vertical stack, Paper fill): sticky header instance (zIndex 5), the page placeholder, footer frame. Footer: 144 px top / 56 px bottom, one divider under the statement, all rows on the same column grid (brand column + gutter + 3-column grid). Make it the default template for pages.

## 4. Primary Button component

`+ComponentNode` "Primary" → primary variant frame (horizontal stack, accent fill, 2 px radius, padding 11/18, `UI/Button` label bound to a `Label` string variable, root `link.href` bound to a `Link` link variable). `CREATE_VARIANT … gesture="hover"` and `gesture="pressed"`. Hover motion lives inside the component (e.g. a motif layer at opacity 0 → 0.99). Buttons everywhere are instances of this.

## 5. Core components, then the brand's motifs

For each core file in `06-expression/website/framer/components/`:
```js
const f = await framer.createCodeFile("GrainSurface.tsx", source)   // component id = "codeFile/" + f.id + ":default"
```
Then `readComponentControls` for the keys and record them.

Motifs are per brand: for each motif in DESIGN.md § 5 write a new parametric component, following the checklist in the skill's `assets/components/examples/README.md` (canvas rendering, theme/size/animation controls, exact geometry via `05-system/exports/hatch-extract.py` when the motif is a specific pattern). Never copy another brand's motif component.

## 6. Pattern Lab

⚠ Design-page screenshots render code components as blank. The Pattern Lab is where the designer tunes controls by hand — it is **not** where motifs get verified. Verify those in step 8 on a real page.


`+DesignPageNode name="Pattern Lab"` with one frame per component instance in the brand colours (light and dark variants). This is where Justin tunes controls; keep it.

## 7. Site metadata

`SET <RootNode> metadata.title … metadata.description … metadata.favicon … metadata.socialImage …`. Favicon light/dark and a 1200×630 social image built from the wordmark and one motif.

## 8. First page

Homepage sections as `htmlTag="section"` frames: full-bleed section, inner content frame `width="100%" maxWidth="<container>" padding="<rhythm> <gutter>"`. Every section gets an eyebrow (marker 8 px + `UI/Label`, centred) and a left-aligned title.

## Verify

Screenshot the breakpoint (`readProject([{type:"screenshot", id, pagePath}])` → `results[0].image_url`), crop with ffmpeg, check against DESIGN.md § 7. Then Activity Monitor.

Screenshot the **first real section as soon as it exists** — before building the rest. It is the first moment code components, colour tokens and text presets are all exercised together, and it is the only way to catch a motif that resolves to nothing. Expect to dial decorative motifs down after seeing them at full size: a gradient tuned on a 520 px lab tile will flood an 820 px hero.
