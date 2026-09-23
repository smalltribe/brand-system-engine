import type { ComponentType } from "react"

// Aligns a full-bleed row with the 1440px page container (40px gutter):
// left padding = container margin + 40px gutter; right side bleeds to the viewport edge.
export function withContainerBleed(Component): ComponentType {
    return (props) => {
        const style = {
            ...props.style,
            paddingLeft: "max(40px, calc((100vw - 1440px) / 2 + 40px))",
            paddingRight: "40px",
        }
        return <Component {...props} style={style} />
    }
}
