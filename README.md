# Brand System Engine

smalltribe's branding process as Claude Code skills over a project folder: from the discovery call to a brand that is ready for agents from day one, with every touchpoint recorded along the way. Local-agent-first: Claude Code working in the client's project folder is the interface, and the folder is the database.

- `docs/vision.md`: the goal, the six phases and the handover.
- `docs/folder-spec.md`: the project folder contract every skill reads and writes.

## Skills

| Skill | Command | What it does |
|---|---|---|
| `skills/capture` | `/capture <link>` · `/capture print` | Turns one touchpoint (Notion call, Figma comment round, mail, Slack, pasted notes) into a `protocol/log/` entry with verbatim quotes, feedback and decisions, updates `decisions.md` and `TODO.md`, sets phase gates on approvals, and prints the full protocol. |
| `skills/brand-questionnaire` | `/brand-questionnaire` | Assembles a customised client questionnaire from the briefing (module-based question bank), delivers it as a self-contained HTML file or a Notion page, and ingests the answers into `01-discovery/questionnaire.md` plus a protocol entry. |
| `skills/intake` | `/intake <notion url>` | Turns a discovery call — a Notion page, the files in `01-discovery/call/`, or pasted notes — into `01-discovery/briefing.md`, mirrors the gaps into `TODO.md`, writes a protocol entry and fills `project.json`. Runs headlessly; never asks. |
| `skills/immersion` | `/immersion` | Fills `02-immersion/foundation.md` (positioning, brand core, values, voice, vocabulary, approved lines) from the briefing, the questionnaire, the protocol log, the content audit and the research. Every line ends with a source marker, nothing is invented, unknowns stay `_[…]_` and go to `TODO.md`; `check-foundation.py` reports per section what is filled, open and untraced. Runs headlessly; never asks. |
| `skills/st-new-project` | `/st-new-project <name>` | Scaffolds the v2 project folder under `~/dev/clients` as a git repo (phase folders, protocol, templates), onboards the inputs including the website stack, extracts them into `DESIGN.md` and `tokens.json`, and bootstraps Framer when that is the stack. |
| `skills/handover` | `/handover` | Builds the client's agentic brand kit from the folder: derives `tokens.css` and `tailwind.css` from `tokens.json`, splits `DESIGN.md` and `foundation.md` into one guidance file per topic with token values and the recorded reasons, adds the routing README, `how-to-prompt.md`, the decision register and a brand skill, lints it, and zips it once the kit test has passed. |
| `skills/kit-test` | `/kit-test [task]` | Hands the kit to a fresh agent with no project context and a task nobody designed, scores the result mechanically, reviews it, traces every gap to the source file that has to change, sets the handover gate and records lessons for the next project. |
| `skills/proposal` | `/proposal` | Turns the briefing plus modules into a short proposal (`01-discovery/proposal.md`, ≤ ~1,000 words, bullets) in the studio's structure, with fixed studio terms copied verbatim. |

### Onboarding inputs

The `st-new-project` skill asks for these once and gives each a job:

| Input | Job | Lands in |
|---|---|---|
| Briefing (chat text, Notion or Docs link, PDF, call notes) | client, audience, goals, scope, the client's own words | `01-discovery/briefing.md` → `DESIGN.md` § 1 |
| Current website URL | content and assets only | `02-immersion/audit/content/` (one file per page) → `06-expression/website/content/sitemap.md` |
| Figma brand file or brand book | colour, type, motifs | `05-system/exports/`, `05-system/tokens/tokens.json`, `DESIGN.md` § 2–5 |
| Reference URLs or images (drop ~10 into `02-immersion/references/images/`) | attitude, rhythm, motion | `02-immersion/references/distill.md` → `DESIGN.md` § 1 and § 4 |
| Website stack (Claude Code + Next.js, Framer, Webflow, custom, none) and whether a product is in scope | build target, optional phases | `project.json` → `stack`, `modules`; `06-expression/website/build.md` |

## Process

Six phases, each ending with a client gate, then the handover. The Protocol (feedback, decisions, iterations) runs across all of them. Every project folder mirrors this structure: `01-discovery/` … `07-handover/` plus `protocol/`.

| # | Phase | What happens | Skills |
|---|---|---|---|
| 1 | Discovery | Call, intake, briefing, proposal, questionnaire | `intake` ✓, `proposal` ✓, `brand-questionnaire` ✓ |
| 2 | Immersion | Research, audit, references → strategic foundation | `st-new-project` (references distill, content harvest) ✓; `immersion` (foundation) ✓; research: planned |
| 3 | Exploration | Moodboards, territories, generator experiments | planned |
| 4 | Direction | Real directions, one gets chosen | planned |
| 5 | System | Logo, colour, type, motifs, tokens, `DESIGN.md`, generators; guide published to Manual | `st-new-project` (extract) ✓; `handover` (derived tokens, draft kit) ✓; Manual bridge: planned |
| 6 | Expression | Website on any stack (Claude Code + Next.js, Framer, Webflow, custom), optional product, touchpoints | Framer adapter in `st-new-project` ✓; other stacks, product: planned |
| → | Handover | Agentic brand kit (tested with a fresh agent, then zipped), guideline | `handover` ✓, `kit-test` ✓; guideline via Manual: planned |
| ∞ | Protocol | One log entry per touchpoint, decision register, printout | `capture` ✓ (`intake` and `brand-questionnaire` write their own entries in the same format) |

Client-facing steps run without hosting for now: the questionnaire is one HTML file the client opens locally and returns as one answers file. The guideline is displayed by Manual (github.com/smalltribe/brand-guide-builder), which the engine feeds through its publish API; nothing is edited in Manual.

## App: Brand Engine (local, optional)

A read-only overview in the browser: pick a project, then see its phases, the files that exist and the protocol. All the work happens in Claude Code.

```bash
node apps/engine/engine.mjs          # → http://127.0.0.1:4321
```

Projects are read from `~/dev/clients` (override with `--root` or `BRAND_ENGINE_ROOT`). API and details: `apps/engine/README.md`, `apps/engine/SPEC.md`.

## Tests

```bash
bash tests/smoke.sh
```

A dependency-free smoke test that runs in a few seconds (needs bash, python3, node, curl, git). It covers syntax (shell, Python, the engine, JSON), the scaffold for every stack with a tricky project name, the questionnaire pipeline (build, ingest, `--replace`, v1 refusal), the app API on a temporary root and port (create, read, PATCH, v1 read-only, the `when` guard on runs, the foundation and handover steps), the foundation check (template, traced fixture, untraced line, missing source, broken structure), the brand kit (token derivation and its staleness check, kit build from `tests/fixtures/kit`, every lint error, the kit-test scoring on a clean and a broken run, the gate and the zip that depends on it) and a guard against v1 paths. It never calls Claude: the server gets a fake `claude` on its PATH.

## Install

```bash
npx skills add smalltribe/brand-system-engine
```

This installs every skill in `skills/` into `~/.claude/skills/`. Re-run to update.

For development, symlink the skill instead so edits are live:

```bash
ln -s ~/dev/brand-system-engine/skills/st-new-project ~/.claude/skills/st-new-project
```

## Layout

```
tests/smoke.sh             smoke test (no Claude calls)
docs/                      vision.md (phases, handover, Manual), folder-spec.md (project folder contract v2)
apps/engine/               the local app: engine.mjs (server + Claude runner), stages.json, ui/index.html, SPEC.md
skills/
  brand-questionnaire/
    SKILL.md                 assemble → customise → deliver (HTML / Notion) → ingest
    scripts/                 build-questionnaire.py (init, build, markdown), ingest-answers.py
    references/              summary-format.md
    assets/                  question-bank.json (modules: core, technology, product, website, video, presentation, print, social), questionnaire.html
  handover/
    SKILL.md                 read → tokens → reasons → build → test → deliver
    scripts/                 build-tokens.py (tokens.json → tokens.css, tailwind.css; --check), build-kit.py (--final, --zip, --check)
    assets/                  kit-README.md, how-to-prompt.md, kit-SKILL.md (templates for the generated kit files)
  kit-test/
    SKILL.md                 pick → run (fresh agent) → score → review → save → feed back → learn
    scripts/                 kit-test.py (list, prepare, score, save, gate)
    assets/                  tasks.json (the task bank, by module)
    references/              lessons.md (what earlier kits got wrong; read by handover)
  immersion/
    SKILL.md                 read → fill → check → mirror gaps → log → project.json
    scripts/                 check-foundation.py (per section: filled, open, untraced; --strict, --json)
  intake/
    SKILL.md                 collect (Notion / intake/ / prompt) → normalise → mirror gaps → summary → project.json
    references/              briefing-map.md, notion-sources.md
  st-new-project/
    SKILL.md                 the workflow (scaffold → sources → extract → Framer → verify → hand over)
    scripts/                 scaffold.sh (v2 tree; --stack, --adapter-only), hatch-extract.py
    references/              extract.md, content-harvest.md, style-distill.md,
                             framer-bootstrap.md, taste-layer.md
    assets/templates/        project.json (schema 2), CLAUDE.md, DESIGN.md, TODO.md, gitignore, one stub per
                             canonical file (briefing, foundation, territories, directions, build, launch,
                             handover, decisions), sources.md, references.md, sitemap.md, log-README.md
    assets/components/core/  brand-neutral Framer code components (shipped into projects)
    assets/components/examples/  motif components from past brands — reference, never reused
  proposal/
    SKILL.md                 read briefing → write per module → list the gaps → optional client-facing version
    references/              module-scopes.md (scope lines per module), studio-terms.md (fixed terms, DE/EN)
    assets/                  proposal-template.md (the studio's proposal structure)
```

## Extending

- **New questionnaire question:** add it to `skills/brand-questionnaire/assets/question-bank.json` in its module, with a stable unique id.
- **New skill:** add `skills/<name>/SKILL.md` (frontmatter `name` + `description`), keep reference files under `references/` and reference them with backtick paths.
- **New core component:** drop the `.tsx` into `assets/components/core/`, add a row to its README. Core means brand-neutral behaviour only.
- **New motif example:** `assets/components/examples/<brand>/` with a README line on what it teaches.
- **New kit-test task:** add it to `skills/kit-test/assets/tasks.json` (`id`, `title`, `kind`, `modules`, `deliverable`, `brief`); project-only tasks go into the project's `07-handover/kit-tests/tasks.json`.
- **Lessons from a kit test:** append a row to `skills/kit-test/references/lessons.md` and fix the template or script it names.
- **Lessons from a live project:** update `taste-layer.md`; copy improved core components back here.

Companion skills used in the verify step: `emilkowal-animations` and `craft-design-engineering` (`npx skills add gustavo-fior/craft`).
