# Framer External Agents CLI — gotchas

Learned on the first two client builds (Sept 2026). Check before the first `applyChanges`.

## Editing

- `SET <RichTextNode> text="…"` on an existing text node resets its formatting to Inter 16 and drops the preset. Use `framer.agent.replaceText` for copy edits, or re-`SET textStylePreset` in the same batch. The linter surfaces this as a contrast error (black Inter on a dark fill) rather than as a style warning — read it as "the preset was dropped".
- Temp ids persist globally as aliases **for the whole session, across every `applyChanges` call and across node types**: a temp id used for a colour token cannot later name a text preset — the create fails with "The requested id already exists" and the command is silently skipped. `MOVE` can drag nodes across pages. Always suffix temp ids with a fresh marker per batch.
- A `SET` on a node created **earlier in the same batch** can fail with "The target does not exist" — node creation is flushed late. Put every `SET` after all the `+` commands in that batch, or split creation and styling into two calls. A `+ComponentNode` + `+FrameNode` primary variant always needs the styling in a second call.
- Replica / gesture-variant overrides that equal the attribute default (e.g. `opacity="1"`) are dropped and the replica inherits the primary. Use `opacity="0.99"`.
- Nodes deleted in the primary variant vanish from all variants; never `DEL` a compound (replica) id.
- `padding` renders only on stack/grid frames. `top`/`left` offsets are ignored on stack children — slide a child with an animated spacer frame instead.
- Absolute children need one horizontal and one vertical pin; `left="100%"` is invalid (px only).
- `overflowX/Y` require `overflow="auto"` first. Collapsing a wrapper: `height="0px"` + `overflow="hidden"` + `minHeight="0px"`; `overflow="clip"` keeps CSS `min-height: auto` alive and the wrapper never reaches zero.
- `aspectRatio` needs fixed width and height and cannot be nulled.
- `openTypeFontFeatures` must be set on the TextStylePresetNode, not on a node using a preset.
- Property-control keys derive from the control **title** (camelCased), not the prop name; renaming a title renames the key. Read `readComponentControls` before `SET $control__…`. It needs a real string id.
- `readProject` supports only `font-search`, `implementation-guide-from-index`, `screenshot`; read pages with `getNode` / `serialize`. Screenshots of small nodes show the page top under the sticky header — screenshot the section and crop.
- The DSL cannot delete pages (`DEL <WebPageNode>` unsupported).

## Breakpoints, presets and pages

- Create the page breakpoints **before** the text presets. Preset tiers are `default`, `medium`, `small`, `extraSmall` — there is no `large`, and only the labels backed by real breakpoints accept values. Setting an unavailable one errors out the whole preset command.
- The narrowest preset tier rejects a positive `minWidth` ("Cannot set a positive `minWidth` on the last/narrowest breakpoint slot"). Leave it unset; it is 0 by definition.
- Page breakpoint defaults are Desktop 1200 / Tablet 810 / Phone 390. If the brand direction was drawn at 1440, set the Desktop breakpoint to 1440 so the container and rhythm land where the design put them — and record it in `06-expression/website/build.md` § Build decisions, because the type-scale tiers in `tokens.json` have to match the tiers that actually exist.
- Layout template breakpoints require a **fixed pixel height**; `height="auto"` is rejected there, unlike page breakpoints. They also only support `stackDirection="vertical"`.
- `link.href` is validated against existing pages. Create every page first, then wire the header, footer and in-page links — otherwise each link command fails individually and the nav ends up half-wired.
- The DSL cannot delete pages, so repath and rename spare pages instead of creating new ones when the IA changes.

## Transitions

- `transition="tween 0.16,1,0.3,1 0.24s 0s"`, `appearEffect.enter.transition="tween 0.16,1,0.3,1 0.5s 0.08s"`, `hoverEffect.transition="tween 0.44,0,0.56,1 0.2s 0s"`; bare `tween` / `spring-duration` are rejected. `spring-duration <dur> <bounce> <delay>` — bounce above ~0.15 feels playful.
- `loopEffect` defaults include `rotate: 360`; set `loopEffect.rotate="0"` explicitly.
- Animating `height="auto"` in gesture variants can pop; animate to a fixed px height and clamp text with `textTruncation`.
- Filter shuffles: `flowEffect.transition` on the list + `appearEffect.trigger="onMount"` with `enter.stagger` on the repeated item.

## CMS

- A list `equals` filter against a string page variable does not match an OptionVariable; use a plain string field with values spelled like the tabs. Optional page variable (no initial value) = no filtering. Page variables: `+Variable … scope="<pageId>"`.
- Boolean CMS fields bind straight to `visible`; nested wrapper frames give AND conditions.
- `required` cannot be set on option/boolean fields via DSL.
- Bind CMS images to component image controls with `$control__<key>="var(--variable-<id>)"` (control type Image, not ResponsiveImage).

## Uploads and code

- `framer.uploadImage({ image: "data:image/jpeg;base64,…", name })` is the only form that works from the exec VM; bare data-URL strings and `{bytes}` fail. Public URLs dedupe to existing assets.
- Code files: `framer.getCodeFiles()` → `cf.content`, `cf.setFileContent(src)`; `framer.createCodeFile(name, src)`; component id `codeFile/<id>:default`.
- Overrides get `className`; Framer's inline stack styles win over class CSS unless `!important`.
- **`ControlType.Color` passes its value through verbatim.** A colour picked from a Color Style arrives as the literal string `var(--token-…)`, and that custom property is not defined inside a code component's subtree on the canvas — borders, fills and strokes using it render as nothing at all, with no error. Resolve every colour prop against a hidden probe element inside the component's own DOM before use (the `useResolvedColors` pattern in the skill's `assets/components/examples/README.md`, copied into projects as `06-expression/website/framer/components/examples/README.md`; used in the local `ViewfinderFrame.tsx` example). This applies to plain DOM components, not just `<canvas>` ones.
- **`ControlType.Array` of `Color` yields objects**, not strings: `{ type: "color", value: "#RRGGBB", id }`. Read `.value` before parsing.
- Property-control keys come from the control **title**, camelCased: a prop `lineColor` titled "Lines" becomes `$control__lines`. Always `readComponentControls` before setting.

## Verification

- Canvas screenshots do not run overrides or hover states; force a state on the primary, screenshot, restore.
- **`DesignPageNode` screenshots render code components as blank** — the frame's own fill shows and the component does not. A Pattern Lab is therefore a tuning surface, not a verification surface. Verify every motif component by placing an instance on a real `WebPageNode` and screenshotting that. Assume a blank Pattern Lab frame is this, not a broken component.
- Chrome tools only measure animation timing when the tab is in a foreground window (rAF pauses otherwise).
- Check Activity Monitor (Framer Helper Renderer) after adding continuous motion.
