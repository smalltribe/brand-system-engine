# Motif examples (reference only — not copied into projects)

The example components are client work and stay local (git-ignored). The patterns and the checklist below are what matter.

Worked examples of turning a brand's own visual motif into a parametric Framer code component. Study the pattern, then build the new brand's motifs the same way; do not reuse these shapes for another brand.

## Example brand A

| File | Motif | What to learn from it |
|---|---|---|
| `DiamondGrid.tsx` | a diamond dot-matrix | one canvas + one frame loop for hundreds of cells; theme presets; accent shuffle; cursor spotlight; static in the editor |
| `HatchField.tsx` | a line-weight hatch | exact Figma geometry embedded via `scripts/hatch-extract.py` instead of a procedural approximation; built-in clip mask; breathe/drift/shimmer |
| `FocusFrame.tsx` | a viewfinder "focus" motif | draw-in choreography (brackets → ticks → chips → centre) once in view; chips as props |

## Example brand B

| File | Motif | What to learn from it |
|------|-------|-----------------------|
| `ViewfinderFrame.tsx` | camera-viewfinder framing | `useResolvedColors` — the token-probe pattern every motif needs; corner brackets as CSS borders rather than SVG paths, so they stay square at any aspect ratio |
| `RasterRamp.tsx` | a satellite-pixel mosaic | one canvas, one rAF loop that runs only for a staggered reveal and then **stops**; seeded scatter; handling `ControlType.Array` of `Color` arriving as objects |
| `AtmosphericBloom.tsx` | an orbital sunset horizon | a motif that is deliberately **static** — layered CSS gradients, no frame loop at all, because animating atmosphere is the most expensive thing a page can do for the least return |

Checklist for a new motif component:

1. Get the source geometry from Figma (`get_metadata`) and embed it when the motif is a specific pattern.
2. Expose the things a designer will want to tune as property controls: theme (on light / on dark / custom), size, spacing, direction, clip, animation + duration + intensity, opacity.
3. Render repeated elements on a single `<canvas>`; one rAF loop; pause offscreen (IntersectionObserver); render a static frame when `RenderTarget.current() === RenderTarget.canvas`; respect `prefers-reduced-motion`.
4. **Resolve `var(--token-…)` colours through a probe element — for DOM styles, not only for canvas.** `ControlType.Color` passes its value through verbatim, so a colour picked from a Color Style arrives as the literal string `var(--token-…)`, and that custom property is undefined inside a code component's subtree on the canvas. Borders and fills using it render as nothing, with no error. Also note that `ControlType.Array` of `Color` yields `{ type, value, id }` objects, not strings.

```tsx
function useResolvedColors(colors: string[], hostRef) {
    const [resolved, setResolved] = useState<string[]>(colors)
    const key = colors.join("|")
    useEffect(() => {
        const host = hostRef.current
        if (!host) return
        const probe = document.createElement("span")
        probe.setAttribute("aria-hidden", "true")
        probe.style.cssText = "position:absolute;width:0;height:0;visibility:hidden"
        host.appendChild(probe)
        const out = colors.map((c) => {
            if (!c || !String(c).includes("var(")) return c
            probe.style.color = "rgba(0, 0, 0, 0)"
            probe.style.color = String(c)
            const v = getComputedStyle(probe).color
            return v && v !== "rgba(0, 0, 0, 0)" ? v : c
        })
        probe.remove()
        setResolved(out)
    }, [key])
    return resolved
}
```
5. Keep motion subtle: the motif is texture, not a feature. A motif whose only job is atmosphere (a gradient, a bloom) should be **static** — no frame loop at all. State that in DESIGN.md so nobody animates it later.
6. **Verify on a real page, never in the Pattern Lab.** Design-page screenshots render code components as blank, so a blank lab tile tells you nothing. Put one instance in the first real section and screenshot that.
7. Expect to re-tune after the first full-size screenshot: a gradient that reads well on a 520 px lab tile will flood an 820 px hero.
