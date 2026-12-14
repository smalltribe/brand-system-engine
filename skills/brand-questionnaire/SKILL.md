---
name: brand-questionnaire
description: "Build a customised brand and website questionnaire for a client from the project briefing, deliver it as a self-contained HTML file (no hosting, no database) or as a Notion page, and ingest the returned answers into 01-discovery/questionnaire.md plus a protocol entry. Use when the user says 'questionnaire', 'send the client the questionnaire', 'build the briefing questions', or invokes /brand-questionnaire."
---

# Brand questionnaire

Last step of the Discovery phase, after intake and proposal. The question bank in `assets/question-bank.json` holds every question the studio asks, grouped into modules. The skill assembles the modules the proposal covers, customises wording and pre-fills what the calls already answered, delivers the questionnaire, and later turns the answers into `01-discovery/questionnaire.md` plus references, briefing, TODO and protocol updates.

Run inside a project folder scaffolded by `st-new-project` (project folder spec v2: `docs/folder-spec.md` in the brand-system-engine repo, `~/dev/brand-system-engine`). It needs `01-discovery/briefing.md`. Raw material lives in `01-discovery/questionnaire/`; the distilled answers in `01-discovery/questionnaire.md`.

## Step 1 — Read the context

Read `project.json` first. If it has a v1 `stages` object and no `phases` object, the folder is still v1: write nothing, tell the user to migrate it to v2 first (the "Migration from v1" table in the folder spec), and stop. `scripts/ingest-answers.py` refuses v1 folders the same way.

Then read `01-discovery/briefing.md`, `01-discovery/proposal.md` if it exists, and `02-immersion/sources.md` if it exists. Note the deliverables in scope, the people on the client side, the language, and every fact the calls already established (positioning, CTA, sitemap, stakeholders). Those become pre-fills, never questions asked cold.

## Step 2 — One question to the user

With the platform's question tool (`AskUserQuestion` in Claude Code, `request_user_input` in Codex, `ask_user` in Gemini; otherwise numbered options and wait):

1. **Modules** (multi-select, `core` is always in): technology, product, website, video, presentation, print, social. Recommend `project.json` → `modules` when set (its `brand` is the bank's `core`), otherwise the proposal scope. List them with `python3 scripts/build-questionnaire.py modules`.
2. **Delivery:** HTML file (client fills it in the browser, returns one answers file), Notion page (created under the client's project page, filled by the client in the portal, Step 4b; the default), or both.
3. **Salutation, return-by date, contact channel** (e.g. "Hi Alex, Sam & Robin", "within ~2 days", "our shared Slack").

## Step 3 — Assemble and customise

```bash
python3 scripts/build-questionnaire.py init --project "<Name>" --modules core,website,video --salutation "…" --return-by "…" --contact "…" --out 01-discovery/questionnaire/spec.json
```

Then edit `01-discovery/questionnaire/spec.json` by hand. This is the step that makes the questionnaire feel written for this client:

- **Pre-fill** every question the briefing already answers: set `prefill` to a short statement in the client's words. The HTML marks these "pre-filled, confirm or correct"; the Notion version prints the same line.
- **Fill placeholders:** `{{SITEMAP}}` in the website module gets the proposed sitemap from the proposal. `build` warns about anything left.
- **Re-word** hints with project specifics (their segments, their competitors, their product surfaces) and the language of the client.
- **Add** project-specific questions where the calls left something open, with `"key": true` if it shapes the direction. Keep the same JSON shape (`id`, `type`, `q`, `hint`).
- **Drop** questions already settled beyond doubt, and whole sections the scope does not need.
- **Budget:** the client should finish in 1 to 1.5 hours. Core plus website is about 70 questions; more than 80 needs a reason. Cap key markers at twelve.
- Slider questions stay as they are; they map onto the tensions the style distillation will find.

## Step 4 — Deliver

HTML:

```bash
python3 scripts/build-questionnaire.py build 01-discovery/questionnaire/spec.json
```

This writes `01-discovery/questionnaire/<slug>-questionnaire.html` next to the spec. Open the file once in the browser and click through it before sending. The user sends the file (Slack, mail, shared drive). The page saves answers in the client's browser as they type, can be reopened, and "Save answers" downloads `<slug>-answers.json` with links and images inside. No server is involved; this is the proof-of-concept delivery and is replaced by a hosted page later without changing the spec.

Notion:

```bash
python3 scripts/build-questionnaire.py markdown 01-discovery/questionnaire/spec.json > 01-discovery/questionnaire/<slug>-questionnaire.md
```

Create the page with the Notion tools under the client's project page, titled "Branding & Website Questionnaire — <Name>", from that markdown. Images and links are then dropped by the client directly into the page.

### Step 4b — Portal (always for the Notion route)

The client fills the questionnaire in the smalltribe portal, never in Notion directly. Contract: `~/dev/st-ops/portal/PORTAL.md` § Fragebogen. Do not change any Notion schema.

1. **Page format.** The portal parses the Notion page: the callout on top is the intro (bold salutation, bold "Kick-off:" and "Rücklauf:"), H2 = section, a paragraph starting bold = question, 🟡 = key, grey text = hint, blue "Vorausgefüllt …:" = pre-fill, to-dos under a question = options ("mehrere" in the hint = multi), bullets "A (1) ↔ B (7)" = slider, "reinziehen" in the hint = images, "Link"/"verlinken" = links. The page title contains "Fragebogen", "Questionnaire" or "Brand Discovery", and its parent is a page, not a database.
2. **Portal task.** Create one row in the Portal-Einträge database: `Typ` To-do, `Titel` "Brand-Discovery-Fragebogen ausfüllen", `Kunde` and `Projekt` set, `Link` = the questionnaire page, `Datum` = return-by date, `Status` Vorschlag, `Gemeldet am` empty. Only the user sets it to Sichtbar, or Claude on the user's explicit word; never before the questionnaire is unlocked in Production, because the task otherwise links to a page the client cannot use.
3. **Unlock (the user's step).** In Production st-ops serves a questionnaire only when `OPS_FRAGEBOGEN_FREI` (Vercel project st-ops, Production) names the portal task or the client (Notion IDs). The value is a secret and cannot be read back: the user adds the ID (keeping the existing IDs) and redeploys st-ops Production; list it in the final report. Check that the variable's update time is older than the latest Production deployment (`vercel api /v9/projects/st-ops/env`, `/v6/deployments`). First unlock ever: migration 002 (`kopie.fragebogen`) must have run.
4. **Mail draft.** The mail names `https://clients.smalltribe.studio/fragebogen/<Portal-Eintrag-ID>` (no dashes), never the Notion page, plus the return-by date and that several people can fill it in together. Draft only, the user sends it once the task is visible.

Answers arrive on submit as a dated block at the end of the Notion page ("Antworten aus dem Portal") and the task turns Erledigt; ingest them with the Notion route of Step 5.

Record in `TODO.md` under Decisions made: date sent, format, return-by date. In `project.json`, set `phases.discovery.steps.questionnaire` to `active` (read, modify, write back; keep every existing key and the key order).

## Step 5 — Ingest the answers

One ingest per returned answers file. Pass the file where it was downloaded (Slack, mail); the script stores a copy in `01-discovery/questionnaire/` with the images stripped out (they are saved as files), so the heavy original stays out of git. A file already inside `01-discovery/questionnaire/` is never rewritten.

HTML route:

```bash
python3 scripts/ingest-answers.py ~/Downloads/<slug>-answers.json --spec 01-discovery/questionnaire/spec.json --source slack --link "<message or mail URL>" --people "Alex (Client), Justin (smalltribe)"
```

`--source` is the channel the file arrived through (`mail`, `slack`, …), or `internal` when it was handed over without a link. The script writes `01-discovery/questionnaire.md`, saves dropped images to `02-immersion/references/images/`, appends links to `02-immersion/references/references.md`, and writes the skeleton of the protocol entry `protocol/log/YYYY-MM-DD-<source>-questionnaire-answers.md` (frontmatter and Changes filled, `kind: review`). It refuses to overwrite an existing `01-discovery/questionnaire.md` unless `--replace` is passed.

Notion route: fetch the page with the Notion tools and write `01-discovery/questionnaire.md` in the same layout the script produces (section headings, bold question, answer, `**(key)**` markers); save dropped images into `02-immersion/references/images/` and add links to `02-immersion/references/references.md`. Write the protocol entry by hand in the format of `docs/folder-spec.md` § Protocol, with `source: notion`, the page URL as `link`, `kind: review`. Create `protocol/log/` when it is missing.

Then, in both routes:

1. Write the summary block above the answers, following `references/summary-format.md`.
2. Update `01-discovery/briefing.md` with what changed or was confirmed; quote the client verbatim in "The client's own words".
3. Add references and anti-references to `02-immersion/references/references.md` with the client's reasons.
4. Move unanswered key questions and the "questions for the alignment call" into `TODO.md`.
5. Complete the protocol entry: Summary (two or three sentences), Verbatim (three to five key answers, quoted exactly), Feedback (what the studio acts on, as unchecked boxes with the target file), Decisions. A decision is only what the client settled in an answer (e.g. primary CTA, languages, website stack); append each to `protocol/decisions.md` with the next free `D-###` ID (highest existing plus one, three digits, starting at `D-001`; create the file with the spec's header row when missing) and list the IDs under Decisions. Leave `- none` when nothing was settled.
6. Update `project.json`: `phases.discovery.steps.questionnaire` → `done`; `stack.website` when the answers settle it (`nextjs | framer | webflow | custom | none`) and it is still empty. Keep every existing key.

The next phase, Immersion (research, audit, references and the strategic foundation), starts from these files.

## Extending the bank

Add questions to `assets/question-bank.json` in the module they belong to; keep ids unique and stable, since answers are keyed by id. New modules need a `title` and optionally a `hint`. Types: `text`, `long`, `choice` (+ `options`, optional `note`), `multi`, `slider` (+ `left`, `right`), `links`, `images`.
