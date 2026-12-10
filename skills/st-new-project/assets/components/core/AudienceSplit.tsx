import type { ComponentType } from "react"

/**
 * Harvey-style split panels: the hovered panel grows, the other one
 * shrinks and fades. Apply to the horizontal stack that holds the two
 * Audience Panel instances. Children need width 1fr.
 */
const ID = "audience-split"
const EASE = "cubic-bezier(0.22, 1, 0.36, 1)"
const CSS = `
#${ID} > * {
  transition: flex-grow 0.7s ${EASE}, opacity 0.5s ${EASE} !important;
  min-width: 0 !important;
}
@media (hover: hover) and (min-width: 810px) {
  #${ID}:hover > * { opacity: 0.55; }
  #${ID} > *:hover { flex-grow: 1.35 !important; opacity: 1; }
}
`

export function withAudienceSplit(Component): ComponentType {
    return (props) => {
        return (
            <>
                <style dangerouslySetInnerHTML={{ __html: CSS }} />
                <Component {...props} id={ID} />
            </>
        )
    }
}
