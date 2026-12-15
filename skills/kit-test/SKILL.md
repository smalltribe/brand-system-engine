---
name: kit-test
description: "Test a brand kit the way the client will use it: a fresh agent that knows nothing but the kit builds something nobody designed, the result is scored mechanically and reviewed against the brand rules, and every gap is traced back to the source file that has to change. Sets the gate the handover zip depends on and records lessons for the next project. Use when the user says 'test the kit', 'kit test', 'does the kit work on its own', after any rebuild of the kit, when a client question exposed a gap, or invokes /kit-test [task]."
---

# Kit test

Owns `07-handover/kit-test.md` and `07-handover/kit-tests/`, following `docs/folder-spec.md` § Kit test in `~/dev/brand-system-engine`. Run it inside a v2 project folder with a built kit (`handover` skill).

The question each run answers: **can someone with only the kit make a good decision for a page nobody has drawn yet?** Where the agent invents or goes wrong, the kit is missing a rule or points at the wrong file. The fix goes into the source, never into the kit and never into the test output.

## Rules

- **Fresh means fresh.** The test agent gets the run folder and `BRIEF.md`, nothing else: no project path, no summary of the brand, no hints about what you expect. A fork of this session is not a fresh agent.
- **One task per agent.** Never reuse a test agent for a second task or a rerun.
- **Do not coach.** If the brief needs an extra sentence to get a good result, that sentence belongs in the kit.
- **Do not repair the output.** A bad result is a finding.
- **A pass counts for one kit.** After any source change: rebuild, rerun. The gate only counts runs on the current kit.

## Step 1: Pick

```bash
python3 scripts/kit-test.py list <project>
```

Lists the tasks that apply to the project's modules (`assets/tasks.json` plus the project's own `07-handover/kit-tests/tasks.json`) with their result on the current kit. `/kit-test` runs every task without a pass; `/kit-test <id>` runs one.

## Step 2: Run

```bash
python3 scripts/kit-test.py prepare <project> --task <id>     # prints the run folder
```

`prepare` refuses a stale kit. The run folder is in the system temp directory, outside the project: `kit/` (a copy), `BRIEF.md`, `out/`.

Start one fresh subagent per run (general-purpose, never a fork; several tasks in parallel are fine) with exactly this prompt:

> Work only inside `<run folder>`. Read `BRIEF.md` there and do what it says. Do not read anything outside that folder.

Without a subagent tool: `cd <run folder> && claude -p "Read BRIEF.md in this folder and do what it says. Do not read anything outside this folder."`

## Step 3: Score

```bash
python3 scripts/kit-test.py score <run folder>
```

Mechanical checks, written to `score.json`: deliverable and trace exist; `README.md` was read; every cited source is a kit file; no colour, font or duration typed by hand; every `var(--…)` exists in `tokens.css`; `tokens.css` is linked; no word that `voice-and-tone.md` rules out. It also lists what the agent marked as invented and the questions it could not answer.

## Step 4: Review

Read `out/` and `out/trace.json` against the project's `DESIGN.md` § Checklist and the rules of the topics the task touches. Look at the rendered result only when the user asks. Then write `<run folder>/report.md`:

```markdown
# <task>: <date>, kit <id>

## Verdict
pass | gaps: one sentence.

## Findings
| # | What happened | Class | Fix in | Status |
|---|---|---|---|---|
| 1 | Invented a card hover state | missing-rule | `DESIGN.md` § Components | open |
```

Classify every mechanical violation, every invented choice, every unanswered question and every rule you see broken:

| Class | Meaning | Counts as a gap |
|---|---|---|
| `missing-rule` | the kit has no answer and the brand needs one | yes |
| `unclear-routing` | the answer exists, the agent did not find it or read the wrong file | yes |
| `contradiction` | two kit files disagree | yes |
| `wrong-value` | a token or rule in the kit is wrong | yes |
| `agent-error` | the kit is clear and the agent ignored it | no; but the same one twice is `unclear-routing` |
| `out-of-scope` | a question the brand does not need to answer | no |

An invented choice that follows the nearest rule and names it is not a gap. An invented choice the client would have an opinion about is.

## Step 5: Save

```bash
python3 scripts/kit-test.py save <run folder> <project> --gaps <number of open gaps>
```

Copies the run into `07-handover/kit-tests/<date>-<task>/`, appends `runs.json` and regenerates `07-handover/kit-test.md`. The verdict is `pass` only with zero mechanical violations and zero gaps.

## Step 6: Feed back

For every gap:

- Add a line to `TODO.md` § Studio owes: the finding, the source file and section, a link to the report. A gap only the client can answer goes to § Client owes.
- Do not edit `DESIGN.md`, `foundation.md` or `tokens.json` yourself unless the user says so (one writer per file). When they do: fix the source, rebuild the kit, rerun the same task with a new agent.
- A gap that was fixed becomes a regression task when the bank does not already cover it: add it to `07-handover/kit-tests/tasks.json` (`id`, `title`, `kind`, `modules`, `deliverable`, `brief`).

## Step 7: Learn

A finding that would recur in another project is a lesson: a section the `DESIGN.md` or `foundation.md` template lacks, a missing routing row, a check the scripts should make. Append one row to `references/lessons.md` and fix the template or script in `~/dev/brand-system-engine` in the same session, so the next kit starts without that gap. Project-only gaps are not lessons.

## Gate

```bash
python3 scripts/kit-test.py gate <project>
```

Exit 0 when every applicable task has a passing run on the current kit. Then set `project.json` → `phases.handover.steps["kit-test"]` to `done` (otherwise `active`); keep every other key.

Close with: tasks run, verdict per task, gaps by class, lessons added, and whether the gate is passed.
