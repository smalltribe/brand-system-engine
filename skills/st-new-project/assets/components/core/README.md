# Core component library (brand-neutral Framer code components)

Behaviour, not identity: these ship into every project unchanged. Brand motifs are built per project (see `examples/`). Upload each file with `framer.createCodeFile(name, source)` (see `guides/framer-bootstrap.md`), then set their controls per brand. Control keys are derived from the control *titles* (camelCased) — read them with `framer.agent.readComponentControls` before setting `$control__*` values.

| File | What it is | Brand-specific parts to change |
|---|---|---|
| `GrainSurface.tsx` | Base colour + film grain (SVG turbulence), multiply on light, screen on dark. | defaults only |
| `StoryVideo.tsx` | Poster + custom play; MP4 native or YouTube without chrome; player zoom for letterboxed sources. | button font/colour |
| `CarouselArrows.tsx` | Borderless prev/next with Lucide-style arrows; step 0 = viewport width. | none |
| `DragScroll.tsx` | Override: mouse/pen drag-to-scroll with momentum; suppresses the click after a drag. | none |
| `CountUp.tsx` | Override: counts a number up once in view; forces tabular numerals. | none |
| `HoverReveal.tsx` | Override pair for CSS hover reveals — prefer native component hover variants; kept for non-component cases. | none |
| `ContainerBleed.tsx` | Override: aligns a full-bleed row to the page container. | container width / gutter constants |
| `AudienceSplit.tsx` | Override: two panels, hovered one grows. | grow ratio |

Rules that apply to all of them: one canvas / one frame loop for anything repeated; pause offscreen; static when `RenderTarget.current() === RenderTarget.canvas`; respect `prefers-reduced-motion`; resolve `var(--token-…)` colours via a probe element before using them **anywhere** — canvas drawing and plain DOM borders/fills alike, because `ControlType.Color` hands the literal `var(--token-…)` string to the component and that property is undefined in its subtree on the canvas.
