---
name: new-brand-project
description: "Scaffold a new brand project in one command: creates the v2 project folder (phases 01-discovery to 07-handover plus protocol/) in the current directory, drops in project.json, DESIGN.md, TODO.md, CLAUDE.md and the phase templates, then onboards the inputs (briefing, current website for content, Figma or brand book for identity, reference URLs or images for style, website stack, optional product module), extracts them into DESIGN.md, tokens.json and the immersion files, and bootstraps the website when the stack is Framer. Use when the user says 'new brand project', 'scaffold the project', 'start a new website project', or invokes /new-brand-project <name>."
---

# New brand project

One command turns an empty project folder into a working setup laid out as project folder spec v2 (`docs/folder-spec.md` in the brand-system-engine repo): one folder per phase, a protocol, `project.json` as the state, `DESIGN.md` and `tokens.json` as the brand system. Then it onboards the inputs, extracts the brand and, when the website stack is Framer, bootstraps the Framer project.

Run the scaffold from the project folder the user created (the current working directory). Project folders are git repositories under `~/dev/clients/<slug>`, never in Google Drive or another synced folder: the script refuses those paths. Heavy media (video, photo originals) stays on the shared drive, git-ignored locally and linked from `02-immersion/sources.md`. Never scaffold into `~` or into an existing project (one with a `project.json` or `DESIGN.md`) without asking.

## Step 1 — Scaffold (always)

```bash
bash scripts/scaffold.sh "<Project name>" --stack <nextjs|framer|webflow|custom|none>
```

Pass the name from the command argument; if none was given, use the current folder name. Pass `--stack` only when the website stack is already known (named in the command or earlier in the conversation); otherwise leave it out and ask in Step 2. The script creates:

```
<project>/
  project.json           state (schema 2): client, modules, stack, links, phases with steps and gates
  CLAUDE.md              how an agent works in this project: phases, the six rules, protocol, website stack
  DESIGN.md              the brand system for agents: intent and rules, naming tokens (template)
  TODO.md                open asks, grouped: Client owes / Studio owes
  01-discovery/
    briefing.md          ◆ client, goals, audience, scope, the client's own words (`intake` skill)
    call/                raw: transcripts, call notes, comments
    questionnaire/       raw: questionnaire HTML, answers JSON, uploads (`brand-questionnaire` skill)
  02-immersion/
    foundation.md        ◆ positioning, brand core, values, voice, open questions (stub)
    sources.md           every input with a link: A content · B brand · C style references, extraction log
    research/            market, competitors, audience
    audit/content/       harvest of the current website, one file per page (Step 3a)
    references/
      references.md      URL table + image notes + anti-references (the user fills or drops)
      images/            reference images dropped by the user
      captures/          screenshots the skill takes of reference sites
      distill.md         ◆ written in Step 3c: one card per reference + synthesis
  03-exploration/
    territories.md       ◆ the 2–3 territories carried forward (stub)
    moodboards/  experiments/
  04-direction/
    directions.md        ◆ the directions and the choice (stub)
  05-system/
    tokens/              ◆ tokens.json (W3C DTCG), written in Step 3b
    logo/  generators/
    assets/              photos/  icons/  motifs/  video/
    exports/             Figma exports, pattern data, hatch-extract.py
  06-expression/
    website/
      build.md           ◆ stack, where the build lives, build decisions, status (+ § Framer when stack = framer)
      launch.md          launch checklist, worked through at the end
      content/           sitemap.md (old → new path, copy status), pages/ (final copy, one file per page)
      framer/            only with --stack framer: components/ (core components, examples README), guides/
  07-handover/
    handover.md          ◆ what was delivered, when, to whom (stub)
  protocol/
    decisions.md         ◆ decision register (table header)
    log/                 one file per touchpoint; README.md describes the entry format
```

◆ = canonical file. The script also writes a `.gitignore` (heavy media, captures, `.engine/`), runs `git init` and makes the first commit ("Scaffold <name>"). After it runs, print the tree once and open Finder on the folder (`open .`). Then ask whether to create the private GitHub repository now; on yes:

```bash
gh repo create smalltribe/<slug> --private --source . --push
```

Record the repo URL in `project.json` → `links.repo`.

## Step 2 — Onboarding (one question, seven inputs)

Ask once, with the platform's question tool (`AskUserQuestion` in Claude Code, `request_user_input` in Codex, `ask_user` in Gemini; otherwise numbered options and wait for the reply):

1. **Briefing** — everything that gives context, in any form: text pasted into the chat, a Notion or Google Docs link, a PDF proposal, call notes or a transcript, a deck. Ask for as much as exists; more context is better than less. Save raw material into `01-discovery/call/`, then load the `intake` skill, which owns `01-discovery/briefing.md` and normalises everything into it. Anything the briefing leaves open goes into its "Open questions" and `TODO.md`.
2. **Content source** — URL of the current website (copy and assets come from there), plus any copy documents. Confirm it is content authority only.
3. **Brand source** — Figma brand file (and the "final direction" frame), wireframes, or a brand book.
4. **Style references** — up to ~10 URLs pasted into the chat, or "I'll drop them into `02-immersion/references/`" (URLs into `references.md`, images into `images/`); ask the user to say when the folder is filled. Also: any anti-references.
5. **Website stack** — Claude Code + Next.js (`nextjs`) / Framer (`framer`) / Webflow (`webflow`) / custom (`custom`) / no website (`none`). Skip when `--stack` was passed in Step 1. For Framer, also ask for the existing project URL or "create new".
6. **Product module** — does the project include a product (app, platform) whose UI should follow the brand? Yes / no.
7. **Drive folder** — link to the shared-drive folder for heavy media, if one exists.

Write the answers down:

- Content, brand and style sources into `02-immersion/sources.md` (sections A, B, C) and `02-immersion/references/references.md`; the drive link into `sources.md` and `project.json` → `links.drive`; Figma into `links.figma`.
- The stack into `project.json` → `stack.website` and into `06-expression/website/build.md` § Stack. `modules` holds `"brand"`, plus `"website"` unless the stack is `none`. If the stack was chosen here rather than in Step 1:
  - `framer`: install the adapter with `bash scripts/scaffold.sh --adapter-only --stack framer` (copies components and guides into `06-expression/website/framer/`) and remove the `<!-- framer:start -->` / `<!-- framer:end -->` marker lines from `build.md`, keeping the section between them.
  - any other stack: delete the marked Framer section from `build.md`. The website step for Next.js, Webflow and custom is handled by a stack adapter that is not part of this skill yet; record the choice and where the build will live in `build.md` and stop the website work there.
- Product: on yes, add `"product"` to `modules`, create `06-expression/product/` (with a `.keep`), and leave `stack.product` as `null` until it is decided.
- A protocol entry for the onboarding session in `protocol/log/` (format in `protocol/log/README.md`), and a row in `protocol/decisions.md` for the stack choice.

Anything not provided becomes an open ask in `TODO.md` under Client owes or Studio owes. If nothing at all is provided, stop after the scaffold and say what to add where.

A `capture` skill that turns touchpoints (Figma comments, Notion transcripts, mail) into protocol entries is planned. Until it exists, write log entries and decision rows by hand in the format of `protocol/log/README.md`.

## Step 3 — Extract

Three extractions, three guides. 3a is independent of 3b and 3c; run it as a sub-agent in parallel where the platform supports it, otherwise run it last.

- **3a Content harvest** (needs the current website) — follow `references/content-harvest.md`. Output: `06-expression/website/content/sitemap.md` with the old → new mapping, `02-immersion/audit/content/<slug>.md` per page, `_claims.md` and `_assets.md` there for confirmation.
- **3b Brand extraction** (needs Figma or brand book) — follow `references/extract.md`. Output: `05-system/tokens/tokens.json` (W3C DTCG) with every value, and the evidence in `05-system/exports/` (screenshots, exact pattern data).
- **3c Style distillation** (needs references) — follow `references/style-distill.md`. Output: `02-immersion/references/distill.md` with one card per reference and a synthesis (common ground, tensions, moves, not-this, attitude draft).

Then ask the judgement calls from `references/extract.md` § Decisions and the tensions from `distill.md` in one question-tool call, record the answers in `protocol/decisions.md`, and write `DESIGN.md` at the root: intent, rules, do and don't, naming tokens from `tokens.json` without repeating their values. Its attitude section starts from `01-discovery/briefing.md` (audience, goals, the client's own words) and the attitude draft in `distill.md`. Precedence when sources disagree: brand file for colour, type and motifs; references for attitude, rhythm and motion; the old website for content only. Do not invent brand rules; mark unknowns.

Update `project.json` → `phases` as steps finish (step status `todo | active | review | done | skipped`); never delete keys that other tools added.

## Step 4 — Website

**Stack = framer.** Only with a Framer project URL or permission to create one. Run `npx @framer/agent@latest setup`, load the `framer` skill, then follow `references/framer-bootstrap.md` **in order**: breakpoints + every page → colour tokens → text presets → layout template (header/footer) → Primary Button → upload the core components from `06-expression/website/framer/components/` → build the brand's own motif components (new files, modelled on `assets/components/examples/`) → Pattern Lab design page with one instance of each → site metadata → first real section. Record every id in `06-expression/website/build.md` § Framer as it comes back, and the project URL in § Stack.

The order is load-bearing: text presets can only carry tiers that real breakpoints back, and `link.href` is rejected for pages that do not exist yet.

`npx @framer/agent@latest project new` creates the project **via browser approval** — it prints nothing and appears to hang until the user approves it in the browser tab it opened. Say so rather than waiting in silence, and run it with `--debug` if nothing comes back.

Read `references/framer-gotchas.md` before the first `applyChanges`.

**Any other stack.** Skip this step. The build for Next.js, Webflow and custom comes from a stack adapter to be added later; `build.md` records the choice and its status stays open.

## Step 5 — Verify and hand over

- Framer only: screenshot the first real section as soon as it exists, on a real page — **not** in the Pattern Lab, whose screenshots render code components as blank. This is the first moment tokens, presets and code components are exercised together and the only way to catch a motif that resolves to nothing.
- Screenshot pass against DESIGN.md's checklist section (grep-able rules). Expect to dial decorative motifs down once seen at full size.
- Load `emilkowal-animations` and `craft-design-engineering` (installed globally) and review motion and typography against them; `references/taste-layer.md` maps their rules to Framer.
- After adding any continuous motion, check Activity Monitor: the renderer (Framer Helper, or the browser tab) must stay well under 100 %.
- Nothing only in chat: update `TODO.md` (Client owes / Studio owes), `build.md` § Status, `project.json` → `phases`, and the protocol (log entry for the session, decision rows). Write the project memory: project facts, feedback rules, and where the build ids live.

## Principles baked into the templates

- Inputs have jobs: the briefing supplies audience, goals and scope; the old site supplies content, the brand file supplies identity, references supply attitude and rhythm. Nothing is copied from a reference.
- Values live once: `tokens.json` holds them, `DESIGN.md` names them, the build and every other output derive from them.
- Native effects of the stack for motion; code only where it cannot express the effect (patterns, video, drag-scroll).
- Repeated or continuously animated decoration renders on one canvas with one frame loop, pauses offscreen, is static in the editor.
- Buttons and CTAs are always component instances; new styles are variants.
- Only tokens in the build (in Framer: text styles and colour styles), never inline fonts or raw colours.
- The accent colour is never a surface fill.
- Novelty budget: two or three motifs per site, each with a job; a fourth is noise.
