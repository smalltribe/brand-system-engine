---
name: st-new-project
description: "Start a new smalltribe client project (brand, product, website or any mix) in one command: reads the accepted offer and the project from Notion, creates the v2 project folder (phases 01-discovery to 07-handover plus protocol/) in the current directory, drops in project.json, DESIGN.md, TODO.md, CLAUDE.md and the phase templates, then onboards the inputs (briefing, current website for content, Figma or brand book for identity, reference URLs or images for style, website stack, optional product module), extracts them into DESIGN.md, tokens.json and the immersion files, and bootstraps the website when the stack is Framer. Also sets up the repo, the Drive folder and the branding FigJam, and writes a short handover note for the designer. Use when the user says 'new project', 'new brand project', 'set up the project', 'offer accepted, set it up', or invokes /st-new-project <name or Notion link>."
---

# New project

Projects come in different shapes (brand, product, website, or a mix); the accepted offer says which. One command turns an empty project folder into a working setup laid out as project folder spec v2 (`docs/folder-spec.md` in the brand-system-engine repo): one folder per phase, a protocol, `project.json` as the state, `DESIGN.md` and `tokens.json` as the brand system. Then it onboards the inputs, extracts the brand and, when the website stack is Framer, bootstraps the Framer project.

Create the folder `~/dev/clients/<slug>` yourself when it does not exist and work from there (change into it with the directory tool when the platform has one); do not scaffold into whatever folder the session started in. Project folders are git repositories under `~/dev/clients/<slug>`, never in Google Drive or another synced folder: the script refuses those paths. Heavy media (video, photo originals) stays on the shared drive, git-ignored locally and linked from `02-immersion/sources.md`. Never scaffold into `~` or into an existing project (one with a `project.json` or `DESIGN.md`) without asking.

## Step 0 — Read the project from Notion (before asking anything)

Notion is the source of truth for the commercial side (st-ops: Call → Deal → Angebot → Projekt). Start from the Notion project page (Projects database) or search Notion for the client name, then follow its relations one level:

- **Accepted offer** (Angebote, status Angenommen): modules and scope, website yes or no, product and its stack, dates, price, the named contacts. **The accepted offer is the source of truth.** Where the call or the questionnaire says something else, the offer wins: record that once as a decision ("offer is source of truth") and do not raise the difference as an open question.
- **Client** (Kunden / CRM): legal name, contacts with e-mail, the Drive-Link and Kürzel fields.
- **Calls** (meeting notes) and the **questionnaire**: briefing material for `intake`. Check whether the questionnaire is final or still work in progress; if it is WIP, say so in the briefing's Sources line and add "re-run intake when the questionnaire is final" to `TODO.md`.

Everything the offer answers is not asked again in Step 2: modules, website stack (`none` when the offer excludes the website), product module and its stack. Pass `--stack` to the scaffold when the offer settles it.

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

◆ = canonical file. With `--stack none` the website part shrinks to `build.md` (the record that there is no website): no `content/`, no `launch.md`, no website asks in `TODO.md`. The script also writes a `.gitignore` (heavy media, captures, `.engine/`), runs `git init` and makes the first commit ("Scaffold <name>") on `main`. After it runs, print the tree once and open Finder on the folder (`open .`).

Create the private GitHub repository right away, while `main` is still the only branch (`--push` pushes the current branch only, so a repo created later from a feature branch has no `main` on GitHub):

```bash
gh repo create smalltribe/<slug> --private --source . --push
```

Record the repo URL in `project.json` → `links.repo`. All later work goes on a branch and lands through a pull request; merge it before anyone else clones the repo.

## Step 2 — Onboarding (one question, only what Notion did not answer)

Ask once, and only for the inputs Step 0 left open, with the platform's question tool (`AskUserQuestion` in Claude Code, `request_user_input` in Codex, `ask_user` in Gemini; otherwise numbered options and wait for the reply):

1. **Briefing** — everything that gives context, in any form: text pasted into the chat, a Notion or Google Docs link, a PDF proposal, call notes or a transcript, a deck. Ask for as much as exists; more context is better than less. Save raw material into `01-discovery/call/`, then load the `intake` skill, which owns `01-discovery/briefing.md` and normalises everything into it. Anything the briefing leaves open goes into its "Open questions" and `TODO.md`.
2. **Content source** — URL of the current website (copy and assets come from there), plus any copy documents. Confirm it is content authority only.
3. **Brand source** — Figma brand file (and the "final direction" frame), wireframes, or a brand book.
4. **Style references** — up to ~10 URLs pasted into the chat, or "I'll drop them into `02-immersion/references/`" (URLs into `references.md`, images into `images/`); ask the user to say when the folder is filled. Also: any anti-references.
5. **Website stack** — Claude Code + Next.js (`nextjs`) / Framer (`framer`) / Webflow (`webflow`) / custom (`custom`) / no website (`none`). Skip when `--stack` was passed in Step 1. For Framer, also ask for the existing project URL or "create new".
6. **Product module** — does the project include a product (app, platform) whose UI should follow the brand? Yes / no.
7. **Team** — who works on the project besides the user (the brand designer, a developer), so Step 2b can share the workspace with them.

Write the answers down:

- Content, brand and style sources into `02-immersion/sources.md` (sections A, B, C) and `02-immersion/references/references.md`; the drive link into `sources.md` and `project.json` → `links.drive`; Figma into `links.figma`.
- The stack into `project.json` → `stack.website` and into `06-expression/website/build.md` § Stack. `modules` holds `"brand"`, plus `"website"` unless the stack is `none`. If the stack was chosen here rather than in Step 1:
  - `framer`: install the adapter with `bash scripts/scaffold.sh --adapter-only --stack framer` (copies components and guides into `06-expression/website/framer/`) and remove the `<!-- framer:start -->` / `<!-- framer:end -->` marker lines from `build.md`, keeping the section between them.
  - any other stack: delete the marked Framer section from `build.md`. The website step for Next.js, Webflow and custom is handled by a stack adapter that is not part of this skill yet; record the choice and where the build will live in `build.md` and stop the website work there.
- Product: on yes, add `"product"` to `modules`, create `06-expression/product/` (with a `.keep`), and set `stack.product` when the offer names it (e.g. `angular`), otherwise leave it `null`.
- A protocol entry for the onboarding session in `protocol/log/` (format in `protocol/log/README.md`), and a row in `protocol/decisions.md` for the stack choice.

Anything not provided becomes an open ask in `TODO.md` under Client owes or Studio owes. If nothing at all is provided, stop after the scaffold and say what to add where.

Later touchpoints (Figma comments, Notion transcripts, mail, Slack) go into the protocol with the `capture` skill.

## Step 2b — Workspace (Drive, FigJam, team)

Set up where the team works, and link every place back into the project.

- **Drive.** In the shared drive "01 Projekte" create `<kürzel> – <name>` (three lowercase letters, like the existing client folders; reuse the Kürzel from Notion when it is set). Subfolders: `01 Material vom Kunden`, `02 Research & Referenzen`, `03 Exploration`, `04 Direction`, `05 Brand System` (`Logo`, `Fonts`, `Bildwelt`, plus one per named sub-brand or agent), `06 Anwendungen` (one per channel in the offer, e.g. `ITB`, `Social`, `Product`), `07 Übergabe`. Record the link in `project.json` → `links.drive` and `02-immersion/sources.md`.
- **Branding FigJam.** The Figma connector can neither create projects nor duplicate templates. Ask the user to duplicate the smalltribe branding FigJam template into the client's Figma project and send the board link. Then check its pages (01 Research & Discovery with its sections, 02 Moodboards, 03 Selections, 04 First Directions), fill the "Briefing & Questionnaire" section from the briefing and the questionnaire (stickies in rows: core, audience, personality and voice, not this, scope and dates, still open in another colour; a status line when the questionnaire is WIP), and record the link in `links.figma` and `sources.md`. Renaming the file ("<Client> – Branding") and deleting the empty "Page 1" are left to the user.
- **Notion back-links.** Write the Kürzel and the Drive link into the Notion project and client records (fields `Kürzel`, `Drive-Link`), and the repo link where the project page has a field for it.
- **Sharing.** Share the Drive folder with each team member (writer) through the Drive connector. Figma sharing and Slack (channel `#<kürzel>-<slug>`, invites) have no connector route: list them for the user as one line each. GitHub: invite collaborators by username (`gh api -X PUT repos/smalltribe/<slug>/collaborators/<user> -f permission=push`); with only an e-mail address the user invites them in the web UI.
- **Note for the team.** Write a short message the user can forward, in the user's language: the FigJam and Drive links, the repo, and "tell Claude to fetch the repo into `~/dev/clients/<slug>`" — no git commands and no working rules, since the recipient works with Claude, which reads `CLAUDE.md`. End with the most important date from the offer.

## Step 2c — Questionnaire (fixed part of every project)

- **Ask** "Is there a questionnaire?" only when the user has not said so already; mentioning it in the request counts as yes. Default for brand projects: yes. Put it into the Step 2 question when that question is asked anyway.
- **On yes, build it** with the `brand-questionnaire` skill as a sub-page of the Notion project page (as before). Set the return-by date: default 2 working days before the kickoff. Record it in `TODO.md` under Client owes.
- **Portal and mail draft.** The questionnaire always runs through the client portal: `brand-questionnaire` Step 4b creates the portal task, unlocks it and writes the mail draft with the portal link (never the Notion link). Never send the mail; list the draft in the final report.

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
