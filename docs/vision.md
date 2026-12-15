# Vision

The engine automates, systematises and improves smalltribe's branding process. Every brand it produces is ready for agents and LLMs from day one.

## Principles

- **One folder, all context.** Intake, immersion, briefing, every iteration and every piece of client feedback end up in the project folder. The folder is the database.
- **Protocol by default.** Every touchpoint (Figma comments, Notion call transcripts, mail, calls) is captured with a link to its source and the client's exact words, then distilled. Decisions are recorded with their reasons. At any point the full process can be printed without searching for anything.
- **Brand as data.** `DESIGN.md` plus machine-readable tokens are the single source. Coherence checks, pattern generators, the website and the product all read from it.
- **Outputs are derived.** The guideline, the asset overview, the website build and the client handover are renderings of the folder. Generating the guideline is the last step and takes one command.
- **Local-agent-first.** Claude Code in the project folder is the interface, and every stage is a skill. A browser UI is optional: an overview for the studio and a way to share with clients.

## Phases

Six phases, each ending with a client gate, then the handover. The Protocol runs as a layer across all of them.

| # | Phase | What happens | Gate |
|---|---|---|---|
| 1 | **Discovery** | Discovery call, intake, briefing, proposal, questionnaire | Proposal signed, questionnaire returned |
| 2 | **Immersion** | Research: market, competitors, audience, audit of the existing brand and site, references. Distilled into a strategic foundation (positioning, brand core, voice) | Foundation agreed |
| 3 | **Exploration** | Moodboards, territories, sketches, pattern-generator experiments. Deliberately wide | Narrowed to 2–3 territories |
| 4 | **Direction** | Real brand directions, worked out and presented | One direction chosen |
| 5 | **System** | The chosen direction built into a complete system: logo, colour, type, motifs, tokens, `DESIGN.md`, generators, assets | System approved |
| 6 | **Expression** | The system applied: website (stack chosen in onboarding: Claude Code + Next.js, Framer, Webflow or custom), product cohesion (optional), other touchpoints | Launch |
| → | **Handover** | Digital guideline via Manual, client zip, agent-ready `design.md` | Delivered |

**Protocol (continuous):** feedback from every touchpoint (Figma comments, Notion transcripts, mail, calls) is captured with a link to its source and the client's exact words, then distilled into `log/` and `decisions.md`.

## Handover package

The brand kit is the deliverable, not a by-product: it is set up when the system starts, grows with every decision, and carries the reason next to each rule. Before it leaves, a fresh agent with nothing but the kit has to build something nobody designed; what it invents is a gap that gets fixed in the source. The test for the handover is that the client can work without the studio.

A zip the client can build on: documentation, the design system (tokens as W3C DTCG JSON, CSS and Tailwind), the digital brand guideline, assets, and an agent-ready `design.md`. Optionally it also includes a brand skill, so the client's own agents produce on-brand work.

## Guideline: Manual as renderer

The guideline output reuses Manual (github.com/smalltribe/brand-guide-builder). Manual stays a separate, unchanged project and only displays what the engine feeds it; editing happens in the folder via an agent, never in Manual's UI. Manual stores a guide as one JSON file per brand (`GuideV1Schema`) and already exports a deterministic `design.md` (CSS vars, Tailwind v4 `@theme`, DTCG JSON, voice). The bridge works in three steps:

1. The engine writes `brand/guide.json` in the GuideV1 format.
2. Manual renders and publishes it.
3. The handover reuses Manual's `design.md` export.
