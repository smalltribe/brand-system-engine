import { addPropertyControls, ControlType } from "framer"
import { useEffect, useId, useRef, useState } from "react"

/**
 * GrainSurface — a brand surface treatment:
 * a flat brand colour with fine film grain and soft "focus rings" — thin,
 * heavily blurred highlight rings on a light axis. Pure SVG filters, no WebGL;
 * place it behind a section's content as a background layer.
 * @framerSupportedLayoutWidth any
 * @framerSupportedLayoutHeight any
 */
export default function GrainSurface(props) {
    const { baseColor, grain, grainSize, grainBlend, rings, ringColor, ringOpacity, ringSize, ringWidth, ringSoftness, angle, ringSpread, animate, style } = props
    const id = useId().replace(/:/g, "")
    const ref = useRef<HTMLDivElement>(null)
    const [size, setSize] = useState({ w: 800, h: 480 })
    useEffect(() => {
        const el = ref.current
        if (!el) return
        const update = () => setSize({ w: el.clientWidth || 800, h: el.clientHeight || 480 })
        update()
        const ro = new ResizeObserver(update)
        ro.observe(el)
        return () => ro.disconnect()
    }, [])
    const { w, h } = size
    const base = Math.min(w, h)
    const freq = 1 / Math.max(0.3, grainSize)
    const count = Math.max(0, Math.min(4, rings))
    const ringList = Array.from({ length: count }, (_, i) => i)
    const cx = w / 2, cy = h / 2
    return (
        <div ref={ref} style={{ ...style, position: "relative", overflow: "hidden", background: baseColor }}>
            <svg width={w} height={h} viewBox={`0 0 ${w} ${h}`} style={{ position: "absolute", inset: 0, display: "block" }} aria-hidden="true">
                <defs>
                    <filter id={`grain-${id}`} x="0" y="0" width="100%" height="100%">
                        <feTurbulence type="fractalNoise" baseFrequency={freq} numOctaves="2" stitchTiles="stitch" seed="7" />
                        <feColorMatrix type="saturate" values="0" />
                        <feComponentTransfer><feFuncA type="linear" slope={grain} intercept="0" /></feComponentTransfer>
                    </filter>
                    <filter id={`soft-${id}`} x="-50%" y="-50%" width="200%" height="200%">
                        <feGaussianBlur stdDeviation={ringSoftness} />
                    </filter>
                </defs>
                <g transform={`rotate(${angle} ${cx} ${cy})`}>
                    {ringList.map((i) => {
                        const r = base * (ringSize / 100) * (1 + i * 0.45)
                        const off = cx + ringSpread * base * (i - (count - 1) / 2)
                        return (
                            <ellipse key={i} cx={off} cy={cy} rx={r} ry={r * 0.62} fill="none" stroke={ringColor} strokeWidth={ringWidth} strokeOpacity={ringOpacity} filter={`url(#soft-${id})`}
                                style={animate ? { animation: `mc-ring-drift ${18 + i * 4}s ease-in-out ${-i * 3}s infinite alternate` } : undefined} />
                        )
                    })}
                </g>
                <rect width={w} height={h} filter={`url(#grain-${id})`} style={{ mixBlendMode: grainBlend }} />
            </svg>
            {animate && <style>{`@keyframes mc-ring-drift { from { transform: translate(-1.5%, -1%) } to { transform: translate(1.5%, 1%) } } @media (prefers-reduced-motion: reduce) { ellipse { animation: none !important } }`}</style>}
        </div>
    )
}

GrainSurface.defaultProps = { baseColor: "#F5F5F2", grain: 0.16, grainSize: 1, grainBlend: "multiply", rings: 0, ringColor: "#FFFFFF", ringOpacity: 0.35, ringSize: 34, ringWidth: 90, ringSoftness: 70, angle: -32, ringSpread: 0.35, animate: false }

addPropertyControls(GrainSurface, {
    baseColor: { type: ControlType.Color, title: "Base", defaultValue: "#F5F5F2" },
    grain: { type: ControlType.Number, title: "Grain", defaultValue: 0.16, min: 0, max: 1, step: 0.01 },
    grainSize: { type: ControlType.Number, title: "Grain size", defaultValue: 1, min: 0.5, max: 4, step: 0.1 },
    grainBlend: { type: ControlType.Enum, title: "Grain blend", options: ["multiply", "overlay", "soft-light", "screen", "normal"], optionTitles: ["Multiply", "Overlay", "Soft light", "Screen", "Normal"], defaultValue: "multiply" },
    rings: { type: ControlType.Number, title: "Light rings (legacy)", defaultValue: 0, min: 0, max: 4, step: 1, displayStepper: true, description: "Soft light rings — off by default; the brand's focus motif is the FocusFrame component." },
    ringColor: { type: ControlType.Color, title: "Ring color", defaultValue: "#FFFFFF", hidden: (p) => p.rings === 0 },
    ringOpacity: { type: ControlType.Number, title: "Ring opacity", defaultValue: 0.35, min: 0, max: 1, step: 0.05, hidden: (p) => p.rings === 0 },
    ringSize: { type: ControlType.Number, title: "Ring size", defaultValue: 34, min: 5, max: 100, step: 1, unit: "%", description: "Radius as % of the shorter side.", hidden: (p) => p.rings === 0 },
    ringWidth: { type: ControlType.Number, title: "Ring width", defaultValue: 90, min: 1, max: 400, step: 1, unit: "px", hidden: (p) => p.rings === 0 },
    ringSoftness: { type: ControlType.Number, title: "Ring softness", defaultValue: 70, min: 0, max: 200, step: 1, unit: "px", hidden: (p) => p.rings === 0 },
    angle: { type: ControlType.Number, title: "Light angle", defaultValue: -32, min: -180, max: 180, step: 1, unit: "°", hidden: (p) => p.rings === 0 },
    ringSpread: { type: ControlType.Number, title: "Ring spread", defaultValue: 0.35, min: 0, max: 1, step: 0.01, hidden: (p) => p.rings < 2 },
    animate: { type: ControlType.Boolean, title: "Drift", defaultValue: false, enabledTitle: "On", disabledTitle: "Off" },
})
