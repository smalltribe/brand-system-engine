import type { ComponentType } from "react"

/**
 * Hover reveal: apply withHoverCard to the card and withHoverReveal to the
 * wrapper that should unfold on hover. The wrapper is clipped to zero height
 * by default and unfolds (max-height + fade + slight rise), so the metric
 * above it rises smoothly. On touch devices the content is always shown.
 */
const EASE = "cubic-bezier(0.16, 1, 0.3, 1)"
const CSS = `
.mc-hover-reveal, .mc-hover-reveal * { min-height: 0 !important; }
.mc-hover-reveal { max-height: 0 !important; height: auto !important; overflow: hidden !important; opacity: 0; transform: translateY(8px);
  transition: max-height 0.5s ${EASE}, opacity 0.35s ${EASE}, transform 0.5s ${EASE}; }
@media (hover: hover) { .mc-hover-card:hover .mc-hover-reveal, .mc-hover-card:focus-within .mc-hover-reveal { max-height: 320px !important; opacity: 1; transform: none; } }
@media (hover: none) { .mc-hover-reveal { max-height: none !important; opacity: 1; transform: none; } }
@media (prefers-reduced-motion: reduce) { .mc-hover-reveal { transition: opacity 0.2s linear; transform: none; } }
`

export function withHoverCard(Component): ComponentType {
    return (props) => (
        <>
            <style dangerouslySetInnerHTML={{ __html: CSS }} />
            <Component {...props} className={[props.className, "mc-hover-card"].filter(Boolean).join(" ")} />
        </>
    )
}

export function withHoverReveal(Component): ComponentType {
    return (props) => <Component {...props} className={[props.className, "mc-hover-reveal"].filter(Boolean).join(" ")} />
}
