---
name: handover
description: "Build the client's agentic brand kit from the project folder: derive tokens.css and tailwind.css from tokens.json, split DESIGN.md and foundation.md into one guidance file per topic with token values and the recorded reasons, add a routing README, how-to-prompt, the decision register and a brand skill, lint it, and zip it once the kit test passed. Use from the System phase on, when the user says 'build the kit', 'brand kit', 'regenerate the tokens', 'handover', 'prepare the handover', or invokes /handover."
---

# Handover

Owns `07-handover/` and the derived token files in `05-system/tokens/`, following `docs/folder-spec.md` § Handover in `~/dev/brand-system-engine`. Run it inside a v2 project folder.

The kit is the deliverable: the brand as files that the client's people and agents work from without the studio. It is **derived only**. A problem in the kit is fixed in its source and the kit is rebuilt.

| Kit file | Source |
|---|---|
| `brand/visual/*.md` (attitude, color, typography, layout, motion, motifs, components, checklist) | `DESIGN.md`, one file per `##` section; `### Motion` becomes `motion.md` |
| `## Values` table in each file, `tokens/` | `05-system/tokens/tokens.json` |
| `brand/verbal/positioning.md`, `audiences.md`, `voice-and-tone.md` | `02-immersion/foundation.md` (Audiences come from the questionnaire) |
| `brand/use.md` | `05-system/use.md`: which rule wins, what an agent makes alone, one-offs, steward |
| `brief-template.md` | generated |
| `DESIGN.md` | the kit as one file in the open DESIGN.md format (tokens in front matter, fixed `##` sections), for tools that read it; the build names tokens the format cannot hold |
| `brand/decisions.md`, `## Why` at the end of each file | `protocol/decisions.md`, by the `(D-###)` cited in a rule |
| `brand/visual/references.md` | `02-immersion/references/distill.md` |
| `logo/`, `assets/icons/`, `assets/motifs/`, `assets/fonts/` | `05-system/logo/` (incl. `usage.md`), `05-system/assets/` (files up to 5 MB) |
| `README.md`, `how-to-prompt.md`, `skill/<slug>-brand/` | generated |

## Rules

- **Start early.** Build a draft kit as soon as `tokens.json` and `DESIGN.md` exist, and rebuild after every decision that changes them. Never assemble it in the last week.
- **Never edit the kit.** Not `07-handover/<slug>-brand-kit/`, not `tokens.css`, not `tailwind.css`. Change the source, rebuild.
- **Never invent guidance.** A gap stays `_[…]_` in the source and goes to `TODO.md`. The build reports it as open.
- **One writer per file.** This skill does not rewrite `DESIGN.md`, `foundation.md` or `tokens.json`. It lists what they need; apply a listed fix only when the user says so, or when it is mechanical (a misspelt token name, a missing `(D-###)` for a decision that is unambiguously the reason).
- **No final kit without a passed test.** The zip needs the `kit-test` gate.

## Step 1: Read

- `project.json`: `slug`, `modules`, `links.guide`, phase status. v1 `stages` without `phases` → write nothing, say it must be migrated, stop.
- `../kit-test/references/lessons.md`: what earlier kits got wrong. Check this project's sources against each lesson before building.
- `protocol/decisions.md`: the register the reasons come from.

## Step 2: Tokens

```bash
python3 scripts/build-tokens.py <project>
```

Writes `05-system/tokens/tokens.css` (CSS variables, references kept as `var()`) and `tailwind.css` (Tailwind v4 `@theme`). `--check` exits 1 when they are stale. Invalid tokens (unknown or circular reference, missing `$type`, a colour that is not a colour) stop the build: fix `tokens.json`.

## Step 3: Reasons

Each rule in `DESIGN.md` and `foundation.md` should carry the decision behind it as `(D-###)`. For every rule without one:

- a matching row exists in `protocol/decisions.md` → propose the citation;
- the reason is known from a log entry but was never registered → propose a `capture` run for that entry;
- no reason on record → leave it. Do not write a reason after the fact.

The build prints `rules with a recorded reason: n/m`. Report the number; it is a measure, not a gate.

## Step 4: Build

```bash
python3 scripts/build-kit.py <project>            # draft: always builds, reports what is open
python3 scripts/build-kit.py <project> --final    # exit 1 on any error or open placeholder
```

The build wipes and rewrites `07-handover/<slug>-brand-kit/` and records itself in `kit.json` (status, source hashes, lint, file hashes, `tested`).

| Report line | Meaning | Fix in |
|---|---|---|
| `error: … raw colour` | a hex value typed into guidance | name the token in `DESIGN.md` |
| `error: … names token` | guidance names a token that does not exist | `tokens.json` or `DESIGN.md` |
| `error: … cites D-###` | cited decision is not registered | `protocol/decisions.md` via `capture` |
| `error: … logo/ is empty` · `usage.md missing` | a final kit without logo files or logo rules | `05-system/logo/`, `05-system/logo/usage.md` |
| `error: … has no files in the kit` | guidance names `logo/…` or `assets/…` files that are not there | add the files, or reword the source |
| `warning: DESIGN.md has no section for …` | a topic an agent will have to invent | `DESIGN.md` |
| `open: … placeholder` | `_[…]_` still in a section that ships | the owning file, or `TODO.md` |
| `warning: … not in the kit` | guidance points at a project path the client will not have | reword in the source |

Mirror every error and open item into `TODO.md` § Studio owes, one line each with the file and line. Skip lines already there.

## Step 5: Test

Run the `kit-test` skill. Its gate passes when every applicable task has a passing run on the current kit; any source change needs a rebuild and a rerun.

## Step 6: Deliver

Only when `--final` passes and the gate is passed:

```bash
python3 scripts/build-kit.py <project> --final --zip
```

- Writes `07-handover/<slug>-brand-kit.zip` (git-ignored; the folder is committed). `--untested` zips with the gate open and records it in `kit.json`; use it only when the user says so, and say it in the report.
- Fill `07-handover/handover.md`: the kit row (date, recipient, zip), the guideline row from `links.guide`, access transferred, what is out of scope.
- `project.json`: `phases.handover.steps.kit` → `done`, phase `status` → `review`. Keep every other key. The gate itself is set by `capture` on the client's approval.

## After handover

The kit changes when the brand does, and every client question is a test result.

- A client or agent question the kit did not answer → `capture` it, fix the source, add it as a task to `07-handover/kit-tests/tasks.json`, rebuild, rerun `kit-test`, send the new zip.
- A changed decision → new row in `protocol/decisions.md` (`Reverses D-###`), then the same loop.
- Who may approve a change is in `07-handover/handover.md` § Change approval. Nobody else's suggestion changes a source.

Close with: kit status (draft or final), errors / open / warnings, rules with a reason (n/m), the kit-test gate, and the files written.
