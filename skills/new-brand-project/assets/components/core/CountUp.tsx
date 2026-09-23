import type { ComponentType } from "react"
import { useEffect, useRef } from "react"
import { RenderTarget } from "framer"

/**
 * withCountUp — apply to a text layer whose content is a number with an
 * optional prefix/suffix ("80%", "$2m", "2 hours"). When the layer scrolls
 * into view the number counts up from 0 once. Layers entering the viewport
 * together are staggered in reading order.
 */
const DURATION = 1400
const STAGGER = 180
const EASE = (t: number) => 1 - Math.pow(1 - t, 4)

let observer: IntersectionObserver | null = null
const pending = new Map<Element, () => void>()

function observe(el: Element, start: () => void) {
    pending.set(el, start)
    if (!observer) {
        observer = new IntersectionObserver((entries) => {
            const hits = entries
                .filter((e) => e.isIntersecting && pending.has(e.target))
                .sort((a, b) => a.boundingClientRect.top - b.boundingClientRect.top || a.boundingClientRect.left - b.boundingClientRect.left)
            hits.forEach((e, i) => {
                const fn = pending.get(e.target)!
                pending.delete(e.target)
                observer!.unobserve(e.target)
                window.setTimeout(fn, i * STAGGER)
            })
        }, { threshold: 0.1 })
    }
    observer.observe(el)
}

export function withCountUp(Component): ComponentType {
    return (props) => {
        const ref = useRef<HTMLDivElement>(null)
        useEffect(() => {
            if (RenderTarget.current() === RenderTarget.canvas) return
            const host = ref.current
            if (!host) return
            const target = host.querySelector("p, h1, h2, h3, h4, span") as HTMLElement | null
            if (!target) return
            const original = target.textContent || ""
            const m = original.match(/^([^0-9]*)([0-9][0-9.,]*)(.*)$/s)
            if (!m) return
            const [, prefix, numStr, suffix] = m
            const decimals = (numStr.split(/[.,]/)[1] || "").length
            const sep = numStr.includes(",") && decimals === 0 ? "," : ""
            const end = parseFloat(numStr.replace(/,/g, ""))
            if (!isFinite(end)) return
            const fmt = (v: number) => {
                let s = v.toFixed(decimals)
                if (sep) s = s.replace(/\B(?=(\d{3})+(?!\d))/g, sep)
                return prefix + s + suffix
            }
            if (window.matchMedia?.("(prefers-reduced-motion: reduce)").matches) return
            target.style.fontVariantNumeric = "tabular-nums"
            target.textContent = fmt(0)
            observe(target, () => {
                const t0 = performance.now()
                const tick = (now: number) => {
                    const p = Math.min(1, (now - t0) / DURATION)
                    target.textContent = fmt(end * EASE(p))
                    if (p < 1) requestAnimationFrame(tick)
                    else target.textContent = original
                }
                requestAnimationFrame(tick)
            })
            return () => { pending.delete(target); observer?.unobserve(target) }
        }, [])
        return (
            <div ref={ref} style={{ display: "contents" }}>
                <Component {...props} />
            </div>
        )
    }
}
