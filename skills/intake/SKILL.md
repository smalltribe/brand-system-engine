---
name: intake
description: "Turn a discovery call into the project briefing: fetch the Notion page or read the files in 01-discovery/call/, normalise everything into 01-discovery/briefing.md under the template headings, quote the client verbatim, mirror unknowns into TODO.md, log the call in protocol/ and fill project.json. Use when the user says 'intake', 'build the briefing', 'we had the call', pastes a Notion link to call notes, or invokes /intake <notion url>."
---

# Intake

First step of the Discovery phase. One discovery call — a transcript, a set of notes, a Notion page, plus whatever the studio added afterwards — becomes `01-discovery/briefing.md`, the file every later step reads.

Run inside a project folder scaffolded by `st-new-project` (project folder spec v2: `docs/folder-spec.md` in the brand-system-engine repo, `~/dev/brand-system-engine`). The briefing template is already there; this skill fills it, it does not replace it.

**Never ask questions.** This skill runs headlessly from the Brand Engine app as well as interactively. Missing facts stay marked as unknown and are mirrored into `TODO.md` — they are never guessed, and they never become a question to the user mid-run.

## Step 0 — Check the folder version

Read `project.json` first. If it has a v1 `stages` object and no `phases` object, the folder still uses the v1 layout (`intake/` and `brand/` at the project root). Do not write anything and do not migrate: report that the folder has to be migrated to v2 first (the "Migration from v1" table in `docs/folder-spec.md`), then stop. A folder without `project.json` is treated as v2.

## Step 1 — Collect the sources

Three input kinds, in this priority order. Use all that exist; later sources fill gaps in earlier ones.

1. **Notion page URL(s) given in the prompt.** Fetch with the Notion tool (`notion-fetch` in Claude Code; the platform's Notion integration otherwise). Follow links one level, including the project's relations to the accepted offer, the client record and the questionnaire: the actual call notes often live in a child page or in a "Meeting notes" database row linked from the page that was handed over. Transcripts run long — read the whole thing rather than the first screen. Details and traversal rules: `references/notion-sources.md`.
2. **Files in `01-discovery/call/`**, read with the native file-read tool (Read in Claude Code):
   - `01-discovery/call/discovery-call.md` — the transcript or the notes, pasted by the user.
   - `01-discovery/call/comments.md` — the studio's own additions, questions and comments. **These take precedence over anything inferred from the call.** Where a comment contradicts the transcript, the comment wins; where a comment asks a question, that question goes into "Open questions from the briefing", not into the body as a fact.
3. **Anything pasted into the prompt** itself — notes, a mail thread, a quoted message.

If a Notion page supplied the call material, write the raw fetched text to `01-discovery/call/discovery-call.md` before normalising it, for traceability. Keep it verbatim; do not tidy it. If `01-discovery/call/discovery-call.md` already exists with different content, write the fetched text to `01-discovery/call/discovery-call-notion.md` instead rather than overwriting the user's file. Create `01-discovery/call/` when it is missing.

**If there is no input at all** — no URL, no readable file in `01-discovery/call/`, nothing in the prompt — do not invent a briefing. Leave `01-discovery/briefing.md` as the template, add one line under its Sources line saying no intake material was supplied and what to add where, write no protocol entry, and stop. Report that in the final message.

## Step 2 — Normalise into the briefing

Write `01-discovery/briefing.md` using the headings already in the scaffolded template, in the template's order:

`Sources` · `## Client` · `## Audience` · `## Goals & measure of success` · `## Scope` · `## Timeline & budget` · `## The client's own words` · `## Constraints & givens` · `## Open questions from the briefing`

Keep the template's bullet labels (`**Company & offer:**`, `**Primary:**`, …) so later steps can find them. The routing table — which kind of statement in a call belongs under which heading, and how to phrase it — is in `references/briefing-map.md`.

Rules:

- **Never invent.** Every sentence traces to something said, written or commented. No filler positioning, no assumed competitors, no plausible-sounding timeline.
- **Unknowns stay `_[…]_`** in the template's own phrasing. An empty bullet is worse than a marked gap: the app counts placeholders to show how complete a step is.
- **Quote the client verbatim** under "The client's own words". Their wording for how the site should feel, what they liked and disliked, what the last site got wrong. Quote, never paraphrase; keep the original language of the quote even when the surrounding briefing is in English, and add a short English gloss in brackets when the quote is not in English.
- **Attribute** in the `Sources:` line: the Notion page title and URL, the call files used, the date of the call if it is known, and the protocol log entry written in Step 5.
- **Separate fact from reading.** A conclusion drawn from the call rather than stated in it is marked inline, e.g. `(read from the call, confirm)`.
- **The accepted offer is the source of truth** for scope, modules, dates and named contacts. When the Notion project links an offer with status "Angenommen", read it first. Where the call or the questionnaire differs, the offer wins: say so once in a `Precedence:` line under the briefing's Sources line and log it as a single decision; these differences are not open questions.
- Other contradictions are not resolved silently: state the version that wins (offer > comments > client's later statement > earlier statement) and put the contradiction into the open questions.
- **Questionnaire status.** If the questionnaire is still being filled in, mark it in the Sources line ("work in progress at the client, answers may change") and add "update the briefing once the questionnaire is final" to `TODO.md` → Studio owes.

## Step 3 — Mirror the gaps

Every `_[…]_` left in the briefing, and every question raised in `01-discovery/call/comments.md`, is mirrored into `TODO.md`:

- Questions the client has to answer → `## Open questions`, one line each, in the template's `_[question — who answers]_` shape, with the actual question and the name of the person when the call named one.
- Material the client has to send (logo files, CMS exports, metrics, footage, copy owner) → `## To get from the client`, as unchecked boxes. Keep the template's existing boxes; add project-specific ones below them rather than rewriting the list.

Edit `TODO.md` in place with the native file-edit tool; do not regenerate it.

## Step 4 — Write the summary

Write `01-discovery/call/summary.md`: exactly ten bullets, no headings, for the studio to skim before the next call. Cover, in this order and merged where there is little to say: what the client said about themselves, who the site is for, what the site has to achieve, what is in scope, what was explicitly decided in the call, what was ruled out, timeline and budget signals, who decides and who owns the copy, what the studio flagged in `comments.md`, and the biggest open question. Each bullet one sentence. Mark anything uncertain with `(unconfirmed)`.

## Step 5 — Log the call in the protocol

Intake writes the protocol entry for the call itself, in the same format as the `capture` skill. The format is the one in `docs/folder-spec.md` § Protocol; follow it exactly. Create `protocol/log/` when it is missing.

- **File:** `protocol/log/YYYY-MM-DD-<source>-discovery-call.md` — the call date when known, otherwise today. If an entry for the same call already exists (same `link`), update it in place instead of writing a second one.
- **Frontmatter:** `date` (ISO), `phase: discovery`, `source: notion` when the material came from Notion, otherwise `call`, `link` (the Notion URL, or the relative path `01-discovery/call/discovery-call.md` when there is no URL), `people` (everyone on the call, `Name (Company)`, studio side as `Name (smalltribe)`), `kind: call`.
- **Summary:** two or three sentences — who, what the call was about, the one thing that matters most.
- **Verbatim:** the three to five client quotes that carry the most weight, copied exactly as in the briefing, each with speaker and date.
- **Feedback:** what the studio has to act on, as unchecked boxes pointing at the file it lands in; client-owed material stays in `TODO.md` only.
- **Decisions:** only what was explicitly decided in the call (scope ruled in or out, a date, a stack, a sign-off person), never a reading. Each gets an ID and a row in the register (below). Write `- none` when nothing was decided.
- **Changes:** the files this run wrote or edited, with paths.

**Decision register.** Append each decision as a row to `protocol/decisions.md`, in the table format from the spec (`ID | Date | Phase | Decision | Why | Source | By`), with `Source` linking the log entry (`[log](log/<file>.md)`). The ID is the next free `D-###`: the highest existing ID plus one, three digits, starting at `D-001`; IDs are never reused. Create the file with the spec's header row when it is missing. On a rerun, do not add a decision that is already in the register.

## Step 6 — Update `project.json`

Read `project.json`, modify, write back. **Keep every key that is already there**, including keys this skill does not know about, and keep the file's key order. Set only what the intake established:

- `client.name` — the company as named in the call (legal name when stated).
- `client.contacts` — the people on the client side, one object each: `{ "name", "role", "email" }`; the day-to-day contact first. Add people not yet listed; do not remove or reorder existing ones.
- `client.signoff` — who approves the design and the copy, when the call named someone.
- `links.notion` — the Notion page URL that was given (not a child page), when one was fetched.
- `modules` — only when the call made the scope clear: `brand` first (always included), then any of `technology`, `product`, `website`, `video`, `presentation`, `print`, `social`. Merge with what is already there; never drop a module the file already lists.
- `stack.website` — only when the call named it: one of `nextjs | framer | webflow | custom | none`. The website stack is open; never default to Framer. A preference that is not yet a decision stays out of `project.json` and goes into the briefing's open questions.
- `phases.discovery.steps.intake` — `done` once the briefing is written. When `phases.discovery.status` is `todo`, set it to `active`. Never set a gate or `approved`.

Leave a field untouched when the intake did not establish it; never overwrite a non-empty value with an empty one. If `project.json` does not exist (the folder was not scaffolded by `st-new-project`), skip this step silently.

## Output

| File | What it is |
|---|---|
| `01-discovery/briefing.md` | the normalised briefing — the input to every later step |
| `01-discovery/call/discovery-call.md` | the raw transcript, when it came from Notion |
| `01-discovery/call/summary.md` | ten bullets: what was said, decided, asked |
| `protocol/log/YYYY-MM-DD-<source>-discovery-call.md` | the protocol entry for the call |
| `protocol/decisions.md` | new rows for decisions made in the call, if any |
| `TODO.md` | open questions and the get-from-client list, updated in place |
| `project.json` | client, contacts, sign-off, `links.notion`, `modules` and `stack.website` when known, `phases.discovery.steps.intake` |

Close with: which sources were read, how many placeholders the briefing still carries, the decisions logged, and the open questions that block the proposal. The next step is the `proposal` skill.
