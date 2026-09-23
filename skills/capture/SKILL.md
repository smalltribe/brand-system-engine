---
name: capture
description: "Capture a client touchpoint (Notion call or check-in, Figma comment round, mail, Slack thread, pasted notes) into protocol/log/ as one entry with verbatim quotes, open feedback and decisions, append decisions to protocol/decisions.md and mirror open items into TODO.md. Also prints the whole protocol. Use when the user says 'capture', 'log this call', 'add the feedback', pastes a check-in link or Figma file, or invokes /capture <link>."
---

# Capture

Runs across all phases. One touchpoint becomes one file in `protocol/log/`, following `docs/folder-spec.md` § Protocol in `~/dev/brand-system-engine`. Run it inside a v2 project folder.

**Never ask questions.** The skill may run headlessly. Anything unclear stays `_[…]_` and goes into `TODO.md`.

## Rules

- **One file per touchpoint.** A Figma comment round is one file, not one per comment.
- **Verbatim stays verbatim.** Copy quotes exactly in the original language, with speaker and date. Add a short English gloss in brackets when the quote is not in English.
- **Decisions only when explicit.** A decision is something the client or studio actually settled. A reading or a wish is feedback, not a decision.
- **Keep it short.** Summary: two or three sentences. Verbatim: three to six quotes. One line = one fact.
- **Never overwrite a canonical file.** Feedback points at the file it lands in; the owning skill changes it later.

## Step 1: Read

- `project.json`: the phases and which one is `active`, plus contacts (for names and roles). If it has v1 `stages` and no `phases`, write nothing, say it must be migrated to v2, and stop.
- `protocol/decisions.md`: the highest existing ID.
- `protocol/log/`: an entry with the same `link` already exists → update it in place, don't write a second one.

## Step 2: Fetch the source

| Source | How |
|---|---|
| Notion page | Notion fetch tool (`notion-fetch` in Claude Code). Read the whole transcript, not the AI summary. When the summary contradicts the transcript, the transcript wins. |
| Figma file | `python3 scripts/figma-comments.py <file-url-or-key> [--since YYYY-MM-DD]` (needs `FIGMA_TOKEN`). Without a token, use comments pasted into the prompt and note `_[comments not fetched]_`. |
| Slack, Gmail | The platform's Slack or Gmail tool, the thread given in the prompt. |
| Pasted text or a file path | Read as is. |

If the fetch fails, don't retry in a loop. Write the entry from whatever else exists, and put the failed link into `TODO.md`.

For long raw material (call transcripts), save it verbatim to `protocol/raw/<same file name>.md`, with an italic first line giving the link and the fetch date.

## Step 3: Write the entry

File: `protocol/log/YYYY-MM-DD-<source>-<topic>.md`, where the date is the touchpoint's date and `<topic>` is two or three words in kebab case.

Frontmatter: `date`, `phase` (the phase the touchpoint is about, otherwise the active one), `source` (`call | notion | figma | mail | slack | meeting | internal`), `link` (always the original), `people` (`Name (Company)`, studio side `Name (smalltribe)`), `kind` (`feedback | call | review | approval | internal`).

Sections, in this order:
- `## Summary`: who, what, and the one thing that matters most.
- `## Verbatim`: the quotes that carry the most weight.
- `## Feedback`: one checkbox per actionable item, `- [ ] <what> → <file it lands in> § <section>`. Tick it (`- [x] … → done DD.MM.`) only when the prompt or source shows it was done.
- `## Decisions`: `- D-### <decision>`, or `- none`.
- `## Changes`: the files this run wrote or edited.

## Step 4: Register decisions

Append one row per decision to `protocol/decisions.md`: `| D-### | DD.MM.YYYY | <phase> | <decision> | <why> | [log](log/<file>.md) | <by> |`. Use the next free ID; IDs are never reused. A reversed decision gets a new row whose Decision starts with `Reverses D-###:`. On a rerun, don't add a decision that is already listed.

## Step 5: Mirror into TODO.md

- Open feedback items → `## Studio owes`, one line each, linking the log file.
- Material or answers the client owes → `## Client owes` or `## Open questions`.
- Edit in place. Skip lines already there. Tick a TODO line when its feedback item is ticked.

## Step 6: Gates

When the touchpoint is a client approval of a phase (`kind: approval`), set `phases.<phase>.gate` to `{ "approved": "<ISO date>", "by": "<name>", "log": "protocol/log/<file>.md" }` and the phase `status` to `approved`. Keep every other key in `project.json`. Nothing else in this skill touches `project.json`.

## Print

`/capture print` writes nothing. It runs `python3 scripts/print-protocol.py <project folder>`, which prints the phase canonical files, then `decisions.md`, then every log entry in date order, as one Markdown document to stdout. Add `--out <file>` to save the file outside the project folder (e.g. for a PDF export). The printout is never stored as a source.

Close with the file written, the number of feedback items (open / done), the decision IDs added and anything left unfetched.
