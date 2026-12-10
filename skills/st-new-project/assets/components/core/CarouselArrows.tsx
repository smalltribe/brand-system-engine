import { addPropertyControls, ControlType } from "framer"

/**
 * Prev/next buttons that scroll a horizontally scrolling element by one step.
 * @framerSupportedLayoutWidth auto
 * @framerSupportedLayoutHeight auto
 */

// Lucide-style outline arrows (1.5px stroke, round caps) — same set as the rest of the site's icons.
const ArrowIcon = ({ dir, size }: { dir: number; size: number }) => (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.5} strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" style={{ display: "block", transform: dir < 0 ? "scaleX(-1)" : undefined }}>
        <path d="M5 12h14" />
        <path d="M13 6l6 6-6 6" />
    </svg>
)

export default function CarouselArrows(props) {
    const { targetId, step, color, hoverColor, size } = props
    const scroll = (dir: number) => {
        const el = document.getElementById(targetId)
        if (!el) return
        const amount = step > 0 ? step : el.clientWidth
        el.scrollBy({ left: dir * amount, behavior: "smooth" })
    }
    const btn = (dir: number, label: string) => (
        <button
            aria-label={label}
            onClick={() => scroll(dir)}
            style={{
                width: size,
                height: size,
                border: 0,
                borderRadius: 2,
                background: "transparent",
                color,
                cursor: "pointer",
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
                lineHeight: 1,
                padding: 0,
                transition: "opacity 0.2s cubic-bezier(0.16,1,0.3,1)",
            }}
            onMouseEnter={(e) => { e.currentTarget.style.opacity = "0.6" }}
            onMouseLeave={(e) => { e.currentTarget.style.opacity = "1" }}
        >
            <ArrowIcon dir={dir} size={Math.round(size * 0.45)} />
        </button>
    )
    return (
        <div style={{ display: "flex", gap: 4 }}>
            {btn(-1, "Previous")}
            {btn(1, "Next")}
        </div>
    )
}

CarouselArrows.defaultProps = { targetId: "stories-carousel", step: 420, color: "#111111", hoverColor: "#FFFFFF", size: 44 }

addPropertyControls(CarouselArrows, {
    targetId: { type: ControlType.String, title: "Target ID", defaultValue: "stories-carousel" },
    step: { type: ControlType.Number, title: "Step", defaultValue: 420, min: 0, max: 1600, description: "0 = one viewport width" },
    color: { type: ControlType.Color, title: "Color", defaultValue: "#111111" },
    hoverColor: { type: ControlType.Color, title: "Hover text", defaultValue: "#FFFFFF" },
    size: { type: ControlType.Number, title: "Size", defaultValue: 44, min: 32, max: 64 },
})
