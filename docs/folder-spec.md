# Project folder spec (v2)

This is the contract every skill reads and writes. A client project is one git repository under `~/dev/clients/<slug>`. Everything the studio knows about the project lives in it, and every output is derived from it. Phases and gates are defined in `docs/vision.md`.

## Tree

```
<slug>/
├── project.json               state: phases, steps, gates, modules, stack, links
├── CLAUDE.md                  how an agent works in this project (points here)
├── DESIGN.md                  the brand system for agents: intent, rules, do/don't (grows from phase 2 on)
├── TODO.md                    open asks, grouped by who owes them (client / studio)
│
├── 01-discovery/
│   ├── briefing.md            ◆ canonical: client, goals, audience, scope, the client's own words
│   ├── proposal.md            ◆ canonical: offer in the studio structure
│   ├── questionnaire.md       ◆ canonical: distilled answers
│   ├── call/                  raw: transcripts, call notes, studio comments
│   └── questionnaire/         raw: <slug>-questionnaire.html, <slug>-answers.json, uploads
│
├── 02-immersion/
│   ├── foundation.md          ◆ canonical: positioning, brand core, values, voice, the gate document
│   ├── sources.md             every input with a link (Figma, current site, Drive folders)
│   ├── research/              market.md, competitors.md, audience.md, …
│   ├── audit/                 existing brand + website audit; content/ (harvested pages, one file each)
│   └── references/            references.md (list), distill.md (◆ attitude and rhythm), images/, captures/
│
├── 03-exploration/
│   ├── territories.md         ◆ canonical: the 2–3 territories carried forward, each with its reasoning
│   ├── moodboards/<nn>-<name>/  board.md + images
│   └── experiments/           sketches, generator trials, anything wide
│
├── 04-direction/
│   ├── directions.md          ◆ canonical: each direction in one page, links to its folder; the choice
│   └── <a|b|c>-<name>/        direction.md, visuals, Figma links
│
├── 05-system/
│   ├── tokens/tokens.json     ◆ canonical values: W3C DTCG (colour, type, space, radius, motion)
│   ├── tokens/                derived: tokens.css, tailwind.css (@theme)
│   ├── logo/                  masters + exports (svg, png), usage.md
│   ├── assets/                photos/, icons/, motifs/, video/ (heavy media: see Media)
│   ├── generators/<name>/     pattern and asset tools, each with a README (inputs = tokens)
│   ├── guide.json             derived: Manual GuideV2 (generated from tokens + DESIGN.md + assets)
│   └── exports/               Figma exports, extraction scripts
│
├── 06-expression/
│   ├── website/
│   │   ├── build.md           ◆ canonical: stack, decisions, status, where the build lives
│   │   ├── content/           sitemap.md, pages/<page>.md (final copy)
│   │   └── <adapter>/         framer/ (components, guides) | site/ (Next.js app) | webflow/ | custom/
│   ├── product/               (optional) product.md ◆, ui-tokens, component rules, product voice
│   └── touchpoints/           (optional) print, social, presentation, video, one folder each
│
├── 07-handover/
│   ├── handover.md            ◆ canonical: what was delivered, when, to whom, links, who approves changes
│   ├── <slug>-brand-kit/      derived: the built kit (see Handover package); the zip next to it is git-ignored
│   ├── kit-test.md            ◆ generated: gate status and every test run (see Kit test)
│   └── kit-tests/             one folder per run (brief, output, trace, score, report), runs.json, tasks.json
│
├── protocol/
│   ├── log/                   one file per touchpoint (see Protocol)
│   ├── raw/                   verbatim source material for log entries (transcripts, comment dumps)
│   └── decisions.md           ◆ decision register
│
└── .engine/                   run logs of the local app (git-ignored)
```

◆ = canonical file. Each phase has at most a few of these. They are what the gate reviews, what the next phase reads, and what the printout contains.

## Rules

1. **Raw next to canonical.** Anything that arrives as-is (transcripts, answers, images, exports) goes into a subfolder. The distilled result goes into a canonical file at the phase root. Skills never overwrite raw material.
2. **One writer per file.** Each canonical file has one owning skill (table below). Other skills read it and propose changes through the protocol; they don't edit it silently.
3. **Values live once.** `tokens.json` holds the values, `DESIGN.md` holds the intent and rules and refers to token names. Everything else is derived: `tokens.css`, `tailwind.css`, `guide.json`, the brand kit and the website theme. When a derived file disagrees with its source, regenerate the derived file; never hand-fix it.
4. **Verbatim stays verbatim.** Client quotes are copied exactly and marked as quotes, with the source linked. Summaries never replace them.
5. **Phases are append-only in spirit.** Earlier phases are not rewritten after their gate. A later change is a new protocol entry plus an edit, so the history stays readable.
6. **Nothing only in chat.** Anything decided or learned in a session ends up in a canonical file or the protocol before the session ends.
7. **Foundation lines carry their source.** Every filled bullet and table row in `foundation.md` ends with `<!-- src: path[ § section][; path] -->` (paths relative to the project folder) or a registered `(D-###)`. `immersion` → `scripts/check-foundation.py` reports lines without one; the kit build strips the comments.
8. **Rules carry their reason.** A rule in `DESIGN.md` or `foundation.md` ends with the decision behind it, `(D-###)`. The kit prints that decision's reason under the rule, so people and agents can decide cases the rule does not cover.

## Protocol

### Log entry: `protocol/log/YYYY-MM-DD-<source>-<topic>.md`

```markdown
---
date: 2026-09-21
phase: expression            # discovery | immersion | exploration | direction | system | expression | handover
source: notion               # call | notion | figma | mail | slack | meeting | internal
link: https://…              # the original, always
people: [Alex (Acme), Justin (smalltribe)]
kind: feedback               # feedback | call | review | approval | internal
---

## Summary
Two or three sentences.

## Verbatim
> "Exact client words." (Alex, 21.09.)

## Feedback
- [ ] Hero image should feel lighter → `06-expression/website/build.md` § Hero
- [x] Logo ticker directly under the hero → done 21.09.

## Decisions
- D-014 Workflow section: tabs with autoplay, no scroll-through

## Changes
What was changed as a result, with file paths.
```

Rules: one file per touchpoint. For Figma comments, one file per review round, not per comment. Open feedback items stay unchecked until done, and `TODO.md` mirrors the open ones.

### Decision register: `protocol/decisions.md`

```markdown
| ID | Date | Phase | Decision | Why | Source | By |
|---|---|---|---|---|---|---|
| D-014 | 21.09.2026 | expression | Workflow as tabs with autoplay | Scroll-through too long on the homepage | [log](log/2026-09-21-notion-homepage-feedback.md) | Alex, Justin |
```

IDs are never reused. A reversed decision gets a new row that references the old ID.

### Printout

The printout concatenates, in phase order, each phase's canonical files, then `decisions.md`, then the log entries in date order. It can be rendered to Markdown, HTML or PDF. The printout itself is generated and never stored as a source (`capture` → `scripts/print-protocol.py`).

## project.json (schema 2)

```json
{
  "schema": 2,
  "name": "Acme",
  "slug": "acme",
  "created": "2026-08-27",
  "studio": "smalltribe",
  "client": {
    "name": "Acme GmbH",
    "contacts": [{ "name": "Alex", "role": "Marketing, copy owner", "email": "" }],
    "signoff": "Sam"
  },
  "modules": ["brand", "website"],
  "stack": { "website": "framer", "product": null },
  "links": { "notion": "", "figma": "", "repo": "", "website": "", "guide": "", "drive": "" },
  "phases": {
    "discovery": {
      "status": "approved",
      "steps": { "intake": "done", "proposal": "done", "questionnaire": "done" },
      "gate": { "approved": "2026-08-27", "by": "Sam", "log": "protocol/log/2026-08-27-mail-proposal-signed.md" }
    },
    "immersion":   { "status": "todo", "steps": {}, "gate": null },
    "exploration": { "status": "todo", "steps": {}, "gate": null },
    "direction":   { "status": "todo", "steps": {}, "gate": null },
    "system":      { "status": "todo", "steps": {}, "gate": null },
    "expression":  { "status": "active", "steps": { "website": "active", "product": "skipped" }, "gate": null },
    "handover":    { "status": "todo", "steps": {}, "gate": null }
  }
}
```

- The phase `status` is one of `todo | active | review | approved | skipped`. A step status is one of `todo | active | review | done | skipped`.
- `modules` decides which optional parts exist: `product` enables `06-expression/product/`, and `print`, `social`, `presentation` and `video` enable folders under `touchpoints/`.
- `stack.website` is one of `nextjs | framer | webflow | custom | none` and selects the website adapter folder. It is asked for in Discovery and can change until the Expression phase starts.
- Tools never delete keys they don't know.

## Owners: which skill writes which canonical file

| File | Owner (skill) | Status |
|---|---|---|
| `01-discovery/briefing.md` | `intake` | exists (writes to `brand/briefing.md`, move needed) |
| `01-discovery/proposal.md` | `proposal` | exists (writes to `proposal/proposal.md`, move needed) |
| `01-discovery/questionnaire.md` | `brand-questionnaire` | exists (writes to `brand/questionnaire.md`, move needed) |
| `02-immersion/foundation.md` | `immersion` (`scripts/check-foundation.py`) | exists |
| `02-immersion/research/`, `audit/` | `immersion` (`audit/content/` from `st-new-project` content harvest) | new: written by hand for now |
| `02-immersion/references/distill.md` | `immersion` (from `st-new-project` style-distill) | split out |
| `03-exploration/territories.md` | `exploration` | new |
| `04-direction/directions.md` | `direction` | new |
| `DESIGN.md`, `05-system/tokens/tokens.json` | `system` (from `st-new-project` extract) | split out |
| `05-system/guide.json` | `system` (publish to Manual: see Guideline) | new |
| `06-expression/website/build.md` + adapter | `website` (per stack; Framer from `st-new-project`) | split out |
| `06-expression/product/product.md` | `product` | new |
| `05-system/tokens/tokens.css`, `tailwind.css` (derived) | `handover` (`scripts/build-tokens.py`) | exists |
| `07-handover/handover.md`, `<slug>-brand-kit/` | `handover` | exists |
| `07-handover/kit-test.md`, `kit-tests/` | `kit-test` | exists |
| `protocol/log/`, `raw/`, `decisions.md` | `capture` | exists |
| `project.json`, scaffold | `st-new-project` (renamed to the engine entry skill) | exists, rework |

## Handover package: `07-handover/<slug>-brand-kit/`

The client deliverable: the brand as files that the client's people and agents work from without the studio. It is built from the System phase on, not at the end, and rebuilt after every decision that changes a source.

```
README.md             routing: what to read first, then task → file; the rules for working from the kit
how-to-prompt.md      how the client's team briefs an agent with the kit
brand/
  verbal/             positioning.md, voice-and-tone.md            ← 02-immersion/foundation.md
  visual/             attitude.md, color.md, typography.md, layout.md, motion.md, motifs.md,
                      components.md, checklist.md, references.md   ← DESIGN.md (one file per ## section), distill.md
  decisions.md        every decision with its reason               ← protocol/decisions.md
tokens/               tokens.json, tokens.css, tailwind.css        ← 05-system/tokens/
logo/  assets/        final files up to 5 MB, logo/usage.md        ← 05-system/logo/, assets/icons/, motifs/, fonts/
guideline.md          link to the published Manual guide (when `links.guide` is set)
skill/<slug>-brand/   SKILL.md plus a copy of README.md, brand/ and tokens/: the kit as a Claude skill
kit.json              build record: status (draft | final), source hashes, lint, file hashes, tested
```

Each `brand/visual/` file holds the rules of its topic, a `## Values` table generated from the tokens, and `## Why` with the reason of every decision a rule cites.

The `handover` skill builds the kit (`scripts/build-kit.py`). It is derived only: wiped and rebuilt on every run, never edited by hand. A draft build always succeeds and reports what is open; `--final` fails on a raw colour in guidance, a token name that does not exist, a cited decision that is not registered, a missing logo or `logo/usage.md`, guidance that names asset files the kit does not contain, or an open `_[…]_`. The zip is written only for a final kit whose kit-test gate has passed.

## Kit test: `07-handover/kit-tests/`

The `kit-test` skill hands a copy of the kit to a fresh agent with no project context and one task nobody designed (task bank in the skill, plus the project's own `kit-tests/tasks.json`). The agent writes its result and a trace of every choice with the kit rule behind it, or `invented`.

- `kit-test.py score` checks mechanically: nothing typed by hand that is a token, every cited source exists, no word the voice rules out.
- The review classifies every finding (`missing-rule`, `unclear-routing`, `contradiction`, `wrong-value`, `agent-error`, `out-of-scope`) and names the source file that has to change.
- Gaps go to `TODO.md`; the fix goes into the source, the kit is rebuilt and the task rerun. A fixed gap becomes a regression task.
- **Gate:** every applicable task has a passing run on the current kit (identified by the hash of its sources). Any source change reopens the gate.
- Findings that would recur in another project are appended to `skills/kit-test/references/lessons.md` and fixed in the templates or scripts.

After handover the same loop runs on client questions: a question the kit did not answer is a failed test.

## Media

Git holds everything an agent needs to read: text, tokens, SVG, and compressed images up to a few MB. Heavy media (raw photo shoots, video, large Figma exports) stays on Google Drive, and `02-immersion/sources.md` or the folder's `README.md` links to it. The scaffold's cloud-folder guard stays in place.

## Migration from v1

| v1 | v2 |
|---|---|
| `intake/` | `01-discovery/call/` |
| `brand/briefing.md` | `01-discovery/briefing.md` |
| `proposal/proposal.md` | `01-discovery/proposal.md` |
| `brand/questionnaire/`, `brand/questionnaire.md` | `01-discovery/questionnaire/`, `01-discovery/questionnaire.md` |
| `brand/sources.md` | `02-immersion/sources.md` |
| `brand/references/` | `02-immersion/references/` |
| `content/source/` | `02-immersion/audit/content/` |
| `content/sitemap.md`, `content/pages/` | `06-expression/website/content/` |
| `brand/exports/` | `05-system/exports/` |
| `assets/` | `05-system/assets/` (logos → `05-system/logo/`) |
| `framer/` | `06-expression/website/framer/` |
| `launch.md` | `06-expression/website/launch.md` |
| `project.json` `stages` | `project.json` `phases` (schema 2) |

The local app (`apps/engine`) reads `stages.json` and v1 paths, so it follows after the skills are migrated.

## Guideline: Manual as a display-only renderer

Manual (github.com/smalltribe/brand-guide-builder) stays a separate project and is **not changed**. The engine feeds it and Manual displays what it receives. Nobody edits in Manual's UI: all changes happen in the folder through an agent, and the guide is republished. The flow uses only Manual's existing API:

1. **Generate.** The `system` skill writes `05-system/guide.json` in Manual's current schema (GuideV2; Manual migrates v1 on publish). The file is derived from `tokens.json`, `DESIGN.md` and the assets. Local asset paths are allowed in this file.
2. **Validate.** Run Manual's own zod schema (`lib/guide-schema.ts`) against the file with a read-only script executed in the Manual repo, which imports and parses. Nothing is written to that repo.
3. **Publish.** Four steps:
   1. Upload local assets through Manual's blob upload route (`/api/blob/upload-token`) and swap their paths for the resulting URLs.
   2. `POST /api/publish { state }` as the signed-in studio account. This returns `slug` and `editToken`.
   3. Republish with `{ slug, editToken, state }`.
   4. Record the public URL `/g/<slug>` in `project.json` → `links.guide`. The `editToken` goes into `.engine/manual.json`, which is git-ignored and never committed.
4. **Export.** Fetch `/g/<slug>/design.md` into the handover kit, so Manual's deterministic export is reused instead of duplicated.

This works against the hosted Manual or a local `pnpm dev` of it. The session cookie comes from signing in once; it is stored locally and never committed.

## Open

- Whether the Next.js site stays inside `06-expression/website/site/` or moves to its own repository at handover.
