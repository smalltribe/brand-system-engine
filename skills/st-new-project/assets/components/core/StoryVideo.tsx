import { addPropertyControls, ControlType } from "framer"
import { useEffect, useRef, useState } from "react"

/**
 * StoryVideo — key visual for a customer story.
 * Shows the poster with a custom play button. On play: an MP4 URL runs in a
 * native <video> (no browser chrome, click to pause); a YouTube URL runs in a
 * privacy-enhanced embed with controls hidden. Falls back to the poster when
 * there is no video.
 * @framerSupportedLayoutWidth any
 * @framerSupportedLayoutHeight any
 */
function youtubeId(url: string): string | null {
    const m = url.match(/(?:youtu\.be\/|v=|\/embed\/|\/shorts\/)([A-Za-z0-9_-]{11})/)
    return m ? m[1] : null
}

export default function StoryVideo(props) {
    const { videoUrl, poster, accent, label, radius, zoom, style } = props
    // zoom > 1 scales the player to crop letterbox bars burned into the source (1.125 hides 60px bars on 1080p)
    const playerStyle = { position: "absolute", inset: 0, width: "100%", height: "100%", transform: zoom && zoom !== 1 ? `scale(${zoom})` : undefined, transformOrigin: "center" }
    const [playing, setPlaying] = useState(false)
    const [paused, setPaused] = useState(false)
    const videoRef = useRef<HTMLVideoElement>(null)
    const url = (videoUrl || "").trim()
    const isMp4 = /\.(mp4|webm|mov)(\?|$)/i.test(url)
    const yt = !isMp4 ? youtubeId(url) : null
    const posterSrc = typeof poster === "string" ? poster : poster?.src

    useEffect(() => { setPlaying(false); setPaused(false) }, [url])

    const togglePause = () => {
        const v = videoRef.current
        if (!v) return
        if (v.paused) { v.play(); setPaused(false) } else { v.pause(); setPaused(true) }
    }

    const playButton = (
        <button
            aria-label={label}
            onClick={() => setPlaying(true)}
            style={{
                position: "absolute", left: 40, bottom: 40, display: "flex", alignItems: "center", gap: 10,
                padding: "13px 18px 13px 16px", background: accent, color: "#FFFFFF", border: 0, borderRadius: 2,
                font: "600 14px/1 system-ui, sans-serif", letterSpacing: "-0.1px", cursor: "pointer",
                transition: "transform 0.2s cubic-bezier(0.16,1,0.3,1)",
            }}
        >
            <svg width="12" height="12" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M7 4.5v15l12-7.5z" /></svg>
            {label}
        </button>
    )

    return (
        <div style={{ ...style, position: "relative", overflow: "hidden", borderRadius: radius, background: "#1D1D1B" }}>
            {posterSrc && (
                <img src={posterSrc} alt="" style={{ position: "absolute", inset: 0, width: "100%", height: "100%", objectFit: "cover", opacity: playing ? 0 : 1, transition: "opacity 0.6s cubic-bezier(0.25,0.1,0.25,1)" }} />
            )}
            {playing && isMp4 && (
                <video ref={videoRef} src={url} poster={posterSrc} autoPlay playsInline onClick={togglePause}
                    style={{ ...playerStyle, objectFit: "cover", cursor: "pointer" }} />
            )}
            {playing && yt && (
                <iframe
                    src={`https://www.youtube-nocookie.com/embed/${yt}?autoplay=1&controls=0&modestbranding=1&rel=0&playsinline=1&iv_load_policy=3&disablekb=1`}
                    title={label} allow="autoplay; encrypted-media; picture-in-picture" allowFullScreen
                    style={{ ...playerStyle, border: 0 }}
                />
            )}
            {!playing && url && (
                <>
                    <div style={{ position: "absolute", inset: 0, background: "linear-gradient(180deg, rgba(23,21,13,0) 50%, rgba(23,21,13,0.55) 100%)", pointerEvents: "none" }} />
                    {playButton}
                </>
            )}
            {playing && isMp4 && paused && (
                <div onClick={togglePause} style={{ position: "absolute", left: 40, bottom: 40, width: 44, height: 44, display: "flex", alignItems: "center", justifyContent: "center", background: accent, borderRadius: 2, cursor: "pointer" }}>
                    <svg width="14" height="14" viewBox="0 0 24 24" fill="#FFFFFF" aria-hidden="true"><path d="M7 4.5v15l12-7.5z" /></svg>
                </div>
            )}
        </div>
    )
}

StoryVideo.defaultProps = { videoUrl: "", accent: "#FF5A1F", label: "Watch the story", radius: 0, zoom: 1 }

addPropertyControls(StoryVideo, {
    videoUrl: { type: ControlType.String, title: "Video URL", placeholder: "MP4 or YouTube", defaultValue: "" },
    poster: { type: ControlType.Image, title: "Poster" },
    label: { type: ControlType.String, title: "Label", defaultValue: "Watch the story" },
    accent: { type: ControlType.Color, title: "Accent", defaultValue: "#FF5A1F" },
    radius: { type: ControlType.Number, title: "Radius", defaultValue: 0, min: 0, max: 40 },
    zoom: { type: ControlType.Number, title: "Player zoom", defaultValue: 1, min: 1, max: 1.5, step: 0.005, description: "Scale the player to crop letterbox bars in the source (1.125 for 60 px bars on 1080p)." },
})
