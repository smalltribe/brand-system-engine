---
name: immersion
description: "Fill the strategic foundation from what the project folder already holds: read the briefing, the questionnaire, the protocol log with its client quotes, the content audit and the research, and write 02-immersion/foundation.md in the template's sections (positioning, brand core, values, voice, vocabulary, approved lines). Every line carries its source, nothing is invented, unknowns stay open and go to TODO.md. Use when the user says 'immersion', 'write the foundation', 'fill the foundation', 'positioning and voice', or invokes /immersion."
---

# Immersion

Owns `02-immersion/foundation.md`, the document the Immersion gate reviews and the source of the kit's `brand/verbal/` files. Follows `docs/folder-spec.md` in `~/dev/brand-system-engine`. Run it inside a v2 project folder.

**Never ask questions.** The skill may run headlessly. Anything the sources do not say stays `_[…]_` and goes into `TODO.md`.

## Rules

- **Never invent.** Every line traces to a source file or a verbatim client quote. No filler positioning, no assumed competitors, no plausible values.
- **Every line carries its source** (marker below). A line that cannot get one goes back to its `_[…]_`.
- **Unknowns stay `_[…]_`** in the template's own wording. An open line is a result; a guessed line is a defect.
- **Quote, don't paraphrase,** where the client's wording is the point (sounds like, never sounds like, vocabulary, approved lines). Original language, speaker and date, English gloss in brackets when the quote is not English.
- **Mark a reading.** A line condensed from a source rather than stated in it ends with `(read, confirm)`; a line taken from the current site with `(current site, confirm)`. Both become an open question for the gate.
- **Rules carry their reason.** A voice rule or vocabulary row that a registered decision settles cites it, `(D-###)`. Never cite an ID that is not in `protocol/decisions.md`, and never register a decision here: that is `capture`'s job.
- **Keep the template.** Same sections, same order, same bullet labels. One line = one fact. At most 5 values, 12 vocabulary rows, 60 content lines.
- **After the gate, append only.** When `phases.immersion.gate` is approved, change a line only when a decision registered after the approval says so.

## Source marker

Each filled bullet and table row ends with an HTML comment naming where it comes from, paths relative to the project folder:

```markdown
- **For:** plant managers in mid-sized factories <!-- src: 01-discovery/briefing.md § Audience -->
- **Never sounds like:** "a startup pitch" (Sam, 09.11.) <!-- src: protocol/log/2026-11-09-call-voice.md -->
| downtime | outage | Customers use the word in interviews (D-003) <!-- src: protocol/log/2026-11-09-call-voice.md --> |
```

- `<!-- src: path -->`, optionally `path § Section`, several sources separated by `;`.
- A registered `(D-###)` counts as a marker on its own; add the `src` when the wording comes from a file.
- In the vocabulary table the marker sits in the Why column, never in Use or Not.
- A quoted string has to be in the file the line cites, character for character.
- Open questions and `_[…]_` lines carry no marker.
- The comment is invisible when rendered, and the `handover` build removes it from the kit.

## Step 1: Read

- `project.json`: v1 `stages` without `phases` → write nothing, say it must be migrated to v2, stop. Note the Immersion gate.
- `02-immersion/foundation.md` as it stands. Keep filled lines whose source still holds; never drop a line that cites a decision.
- The sources, strongest first. Where two disagree, the stronger wins and the conflict becomes an open question.

| # | Source | Gives |
|---|---|---|
| 1 | `protocol/decisions.md` | what is settled, with the ID to cite |
| 2 | `protocol/log/*.md` § Verbatim, § Decisions | the client's words on tone, wording, claims; the latest entry wins over an earlier one |
| 3 | `01-discovery/questionnaire.md` | audience, competitors, values, tone, words they like and avoid |
| 4 | `01-discovery/briefing.md` | client, audience, goals, § The client's own words |
| 5 | `02-immersion/research/*.md` | market, competitors, audience: evidence for Unlike and Because |
| 6 | `02-immersion/audit/` and `audit/content/*.md` | how the brand writes today: address, button wording, claims in use. Evidence of current use, never proof of what it should be |

No readable source at all → leave the template untouched, write no log entry, say what is missing where, and stop.

## Step 2: Fill

Write `02-immersion/foundation.md` in place, section by section.

| Section | Take from | Leave open when |
|---|---|---|
| Positioning | audience and offer from briefing and questionnaire; Unlike and Because from research or the client's own comparison | competitors are not named, or the benefit is only the studio's reading |
| Brand core | purpose and promise as the client states them; personality from their own adjectives | the client never said why the company exists |
| Values | values the client named, each with what it means in practice and what it rules out | only a list of words exists: keep the words, leave practice and rule-out open |
| Voice | Sounds like / Never from verbatim quotes; Address, Calls to action and Claims from decisions, else from the audit as `(current site, confirm)` | no quote and no current copy |
| Vocabulary | words the client uses or rejects, in the brand's language; Why with the reason and `(D-###)` | the reason is unknown: no row without a Why |
| Approved lines | claims and taglines a named person approved, with name and date | approval is not on record: it is an open question, not a line |
| Open questions | every conflict, every `(read, confirm)`, every gap that blocks the gate, as `question — who answers` | — |

Write in English; quotes and vocabulary stay in their language.

## Step 3: Check

```bash
python3 scripts/check-foundation.py <project>            # report per section, exit 1 only on malformed structure
python3 scripts/check-foundation.py <project> --strict   # also exit 1 on untraced lines, unresolved markers, unverified quotes
```

Per section: status (`filled | partial | open`), content lines, open placeholders, lines without a marker, markers that do not resolve, quotes not in the cited file. Fix until `--strict` exits 0: add the missing marker, correct the path or the quote, or put the line back to `_[…]_`. `--json` prints the same report for other tools.

## Step 4: Mirror the gaps

Edit `TODO.md` in place; skip lines already there.

- Every `_[…]_` and every open question the client has to answer → `## Open questions`, as `question — who answers`.
- Material the client owes (interview notes, competitor names, approved claims) → `## Client owes`.
- A missing source the studio has to produce (research, audit) → `## Studio owes`.

## Step 5: Log the run

One entry in the format of `docs/folder-spec.md` § Protocol: `protocol/log/YYYY-MM-DD-internal-foundation.md` (today; same day → update in place).

- Frontmatter: `date`, `phase: immersion`, `source: internal`, `link: 02-immersion/foundation.md`, `people: [<who ran it> (smalltribe)]`, `kind: internal`.
- `## Summary`: sources read, sections filled, what blocks the gate.
- `## Verbatim`: the client quotes the foundation now carries, each with speaker and date.
- `## Feedback`: one unchecked box per open section → `02-immersion/foundation.md § <section>`.
- `## Decisions`: `- none`.
- `## Changes`: the files this run wrote.

## Step 6: Update `project.json`

Keep every key and the key order. Set `phases.immersion.steps.foundation` to `review`. When `phases.immersion.status` is `todo`, set it to `active`. Never set a gate: `capture` does that on the client's approval.

## Output

| File | What it is |
|---|---|
| `02-immersion/foundation.md` | the foundation, every line with its source |
| `TODO.md` | open questions and owed material, updated in place |
| `protocol/log/YYYY-MM-DD-internal-foundation.md` | the protocol entry for the run |
| `project.json` | `phases.immersion.steps.foundation` |

Close with: the sources read, the check report (sections filled / partial / open, placeholders, untraced lines), and the open questions that block the gate. Next: the client reviews the foundation; `capture` logs the approval, and `handover` rebuilds the kit from it.
