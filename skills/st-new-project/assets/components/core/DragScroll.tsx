import type { ComponentType } from "react"
import { useEffect, useRef } from "react"
import { RenderTarget } from "framer"

/**
 * withDragScroll — pointer drag-to-scroll for a horizontally scrolling frame.
 * Finds the actual scrolling element inside the wrapped layer (Framer may nest
 * the scroll container), moves scrollLeft 1:1 with a mouse/pen drag, rolls out
 * with momentum on release, and suppresses the click after a real drag so
 * linked cards don't navigate. Touch keeps native scrolling.
 */
const DRAG_THRESHOLD = 6
const FRICTION = 0.94

function findScroller(root: HTMLElement): HTMLElement | null {
    const candidates: HTMLElement[] = [root, ...Array.from(root.querySelectorAll<HTMLElement>("*"))]
    for (const el of candidates) {
        const cs = getComputedStyle(el)
        const scrolls = cs.overflowX === "auto" || cs.overflowX === "scroll"
        if (scrolls && el.scrollWidth > el.clientWidth + 1) return el
    }
    for (const el of candidates) {
        const cs = getComputedStyle(el)
        if (cs.overflowX === "auto" || cs.overflowX === "scroll") return el
    }
    return null
}

export function withDragScroll(Component): ComponentType {
    return (props) => {
        const ref = useRef<HTMLDivElement>(null)
        useEffect(() => {
            if (RenderTarget.current() === RenderTarget.canvas) return
            const host = ref.current
            if (!host) return
            let cleanup: (() => void) | null = null
            let tries = 0
            const attach = () => {
                const el = findScroller(host)
                if (!el) { if (tries++ < 20) setTimeout(attach, 150); return }
                const reduced = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches
                let down = false, dragged = false, startX = 0, startLeft = 0
                let lastX = 0, lastT = 0, velocity = 0, raf = 0
                el.style.cursor = "grab"
                el.style.touchAction = "pan-y"
                const stopMomentum = () => { if (raf) cancelAnimationFrame(raf); raf = 0 }
                const momentum = () => {
                    if (Math.abs(velocity) < 0.02) return
                    el.scrollLeft -= velocity * 16
                    velocity *= FRICTION
                    raf = requestAnimationFrame(momentum)
                }
                const onDown = (e: PointerEvent) => {
                    if (e.pointerType === "touch" || e.button !== 0) return
                    stopMomentum()
                    down = true; dragged = false
                    startX = e.clientX; startLeft = el.scrollLeft
                    lastX = e.clientX; lastT = performance.now(); velocity = 0
                }
                const onMove = (e: PointerEvent) => {
                    if (!down) return
                    const dx = e.clientX - startX
                    if (!dragged && Math.abs(dx) > DRAG_THRESHOLD) {
                        dragged = true
                        el.style.cursor = "grabbing"
                        el.style.userSelect = "none"
                    }
                    if (!dragged) return
                    el.scrollLeft = startLeft - dx
                    const now = performance.now()
                    const dt = Math.max(1, now - lastT)
                    velocity = (e.clientX - lastX) / dt
                    lastX = e.clientX; lastT = now
                    e.preventDefault()
                }
                const onUp = () => {
                    if (!down) return
                    down = false
                    el.style.cursor = "grab"
                    el.style.userSelect = ""
                    if (dragged && !reduced) raf = requestAnimationFrame(momentum)
                }
                const onClick = (e: MouseEvent) => {
                    if (!dragged) return
                    e.preventDefault(); e.stopPropagation()
                    dragged = false
                }
                const onDragStart = (e: Event) => e.preventDefault()
                el.addEventListener("pointerdown", onDown)
                window.addEventListener("pointermove", onMove, { passive: false })
                window.addEventListener("pointerup", onUp)
                window.addEventListener("pointercancel", onUp)
                el.addEventListener("click", onClick, true)
                el.addEventListener("dragstart", onDragStart)
                cleanup = () => {
                    stopMomentum()
                    el.removeEventListener("pointerdown", onDown)
                    window.removeEventListener("pointermove", onMove)
                    window.removeEventListener("pointerup", onUp)
                    window.removeEventListener("pointercancel", onUp)
                    el.removeEventListener("click", onClick, true)
                    el.removeEventListener("dragstart", onDragStart)
                }
            }
            attach()
            return () => { cleanup?.() }
        }, [])
        return (
            <div ref={ref} style={{ display: "contents" }}>
                <Component {...props} />
            </div>
        )
    }
}
