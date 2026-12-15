# {{PROJECT}} — project instructions

Brand project for {{PROJECT}} by smalltribe, laid out as project folder spec v2. This folder is the database: every input, decision and output lives here, and every output is derived from it. `project.json` holds the state (phases, steps, gates, modules, stack, links).

## Where things live

| Phase | Folder | Canonical file(s) |
|---|---|---|
| 1 Discovery | `01-discovery/` | `briefing.md`, `proposal.md`, `questionnaire.md` (raw: `call/`, `questionnaire/`) |
| 2 Immersion | `02-immersion/` | `foundation.md`, `references/distill.md` (inputs: `sources.md`; raw: `research/`, `audit/`, `references/`) |
| 3 Exploration | `03-exploration/` | `territories.md` (raw: `moodboards/`, `experiments/`) |
| 4 Direction | `04-direction/` | `directions.md` (one folder per direction) |
| 5 System | `05-system/` | `tokens/tokens.json` + `DESIGN.md` at the root (logo, assets, generators, exports) |
| 6 Expression | `06-expression/` | `website/build.md` (copy in `website/content/`, launch in `website/launch.md`), `product/product.md` if the product module is on |
| → Handover | `07-handover/` | `handover.md`, `kit-test.md` (derived: `<slug>-brand-kit/`, `kit-tests/`) |
| Protocol | `protocol/` | `decisions.md`, one file per touchpoint in `log/` |

Read `01-discovery/briefing.md` before proposing anything. `02-immersion/sources.md` says where content, brand and style inputs come from: the current website is content authority only, the brand file decides colour, type and motifs, and `02-immersion/references/distill.md` decides attitude and rhythm. Open asks live in `TODO.md`, grouped by who owes them.

## Rules

1. **Raw next to canonical.** Material that arrives as-is goes into a subfolder; the distilled result goes into the canonical file at the phase root. Never overwrite raw material.
2. **One writer per file.** Each canonical file has one owning skill. Other work reads it and proposes changes through the protocol instead of editing it silently.
3. **Values live once.** `05-system/tokens/tokens.json` (W3C DTCG) holds the values; `DESIGN.md` holds intent and rules and names tokens. Everything else (`tokens.css`, `guide.json`, the website theme, the handover kit) is derived: regenerate it, never hand-fix it.
4. **Verbatim stays verbatim.** Client quotes are copied exactly, marked as quotes, with the source linked.
5. **Phases are append-only.** After a gate, earlier phases are not rewritten; a later change is a protocol entry plus an edit.
6. **Nothing only in chat.** Anything decided or learned in a session lands in a canonical file or the protocol before the session ends.

## Brand kit

The client deliverable is the brand kit in `07-handover/{{SLUG}}-brand-kit/`: the brand as files their people and agents work from. It is built from this folder by the `handover` skill from the System phase on and rebuilt after every decision that changes `DESIGN.md`, `tokens.json` or `foundation.md`. End a rule with the decision behind it, `(D-###)`, so the kit carries the reason. The `kit-test` skill hands the kit to a fresh agent; what that agent invents is a gap to fix in the source. No zip leaves before its gate has passed.

## Protocol

Every touchpoint (call, Notion transcript, Figma review round, mail, meeting) gets one file in `protocol/log/` in the format of `protocol/log/README.md`, with the source link and the client's exact words. Decisions go into `protocol/decisions.md` with a new, never reused ID. Open feedback items stay unchecked until done and are mirrored in `TODO.md`.

## Website

The stack is open: Claude Code + Next.js, Framer, Webflow or custom, recorded in `project.json` → `stack.website` and in `06-expression/website/build.md`. The stack-specific build lives in the adapter folder next to it (`framer/`, `site/`, `webflow/`, `custom/`). Read `build.md` before touching the build. For Framer, follow `06-expression/website/framer/guides/` and keep every id in `build.md` § Framer.

## Working rules

- All replies and documents in English, even when the input is German. The studio name is always "smalltribe".
- Tokens only: no raw colours, fonts or sizes in the build. A missing value becomes a token in `tokens.json` first.
- Buttons and CTAs are always instances of the project's button component; new looks are variants.
- Motion: native effects of the stack, ease-out `0.16, 1, 0.3, 1`, 200–240 ms for state changes, 400–500 ms for reveals, no bouncy springs. Reveal text with fade and a small rise, never by clipping it.
- Repeated or continuously animated decoration renders on one canvas with one frame loop, pauses offscreen, stays static in the editor. Check Activity Monitor after adding motion.
- No visible placeholders in client previews; placeholder CMS content is flagged and set to draft.
- Justin reviews changes himself: no verification screenshots in replies unless asked.
- Before ending a session, update `TODO.md` and `project.json` (step and phase status).
