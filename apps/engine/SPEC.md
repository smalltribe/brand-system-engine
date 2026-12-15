# Brand Engine app — specification (v0, proof of concept)

The studio's client process as a local browser app. Claude Code in the project folder is the primary interface (see `docs/vision.md`); this app is an optional overview. It shows the phases and their steps, collects inputs, runs the matching skill headlessly and renders the result. The project folder is the database. No hosting, no database, no npm dependencies.

Start: `node apps/engine/engine.mjs` (also exposed as the `brand-engine` bin in the repo's package.json). Opens http://127.0.0.1:4321. Bind to 127.0.0.1 only.

Environment: Node ≥ 20, macOS, `claude` CLI on PATH (Claude Code ≥ 2.1). The studio name is written "smalltribe" (one word, lowercase) everywhere.

## Folders

- `ROOT` = directory holding one folder per client project. Default `~/dev/clients`, override with env `BRAND_ENGINE_ROOT` or `--root <dir>`. Created if missing.
- A project folder is created by `skills/st-new-project/scripts/scaffold.sh "<Name>" [--stack <stack>]` run inside `ROOT/<slug>` (the script runs `git init` and refuses synced-cloud paths). The skill dir resolves relative to the repo: `<repo>/skills/...`.
- Inside a project: the tree from `docs/folder-spec.md` (project folder spec v2): `project.json`, `CLAUDE.md`, `DESIGN.md`, `TODO.md`, `01-discovery/` … `07-handover/`, `protocol/` and `.engine/` (the app's run logs, git-ignored).

## project.json (schema 2)

The schema is defined in `docs/folder-spec.md`. The parts the app reads and writes:

```json
{
  "schema": 2,
  "stack": { "website": "framer", "product": null },
  "phases": {
    "discovery": {
      "status": "active",
      "steps": { "intake": "done", "proposal": "review" },
      "gate": null
    }
  }
}
```

- Phase `status` ∈ `todo | active | review | approved | skipped`. Step status ∈ `todo | active | review | done | skipped`. A missing step key counts as `todo`.
- Approving a phase gate sets `status: "approved"` and writes `gate: { "approved": "<YYYY-MM-DD>", "by": "studio", "log": null }`. Moving the phase to any other status clears `gate` to `null` unless the request sends its own `gate`.
- When a step becomes `active` or `review` (or `done` through a PATCH) and its phase is still `todo`, the phase becomes `active`.
- On read, the app fills in what schema 2 needs (`schema`, the seven `phases` each with `status`, `steps`, `gate`, and the `client`, `stack`, `links`, `modules` keys) and writes the file only when it changed. It also writes a top-level `updated` timestamp on every change. It never deletes keys it does not know.
- **v1 projects** (a `stages` key, no `schema: 2` and no `phases`) are read-only. They are listed with `schema: 1, legacy: "v1", note: "v1 — migrate"`; the UI shows them but does not open them. PATCH and run return `409`. The app never rewrites a v1 file.

## Phases and steps (`apps/engine/stages.json`)

`{ "schema": 2, "phases": [ … ] }`. Each phase: `id`, `title`, `summary`, `gate` (the gate criterion from the vision, display only), `steps`, and optionally `pseudo: true` for a view that is not a phase in project.json. Step ids are unique across all phases, so a step can be addressed by its id alone.

Each step: `id`, `title`, `summary` (one sentence), `inputs` (form fields), `actions` (buttons that run Claude), `output` (canonical file, rendered in the UI when it exists), `files` (optional further files shown as tabs next to the output), `list` (optional folder whose files are shown as tabs), `needs` (files that must exist before actions are enabled), `doneBy` (`approve` = user clicks Approve after review; `none` for the protocol view).

Form field: `{ "id", "label", "type": "text|url|textarea|select|multiselect|file", "hint", "options": [], "required": bool }`. A `file` field carries `path` (where the upload is stored, templated).
Action: `{ "id", "label", "prompt", "timeoutMin", "output"?, "writeInputs"?, "when"? }`. `prompt` is a template; `{{field}}` is replaced by the form value, `{{project.name}}`, `{{project.slug}}`, `{{skillsDir}}`, `{{projectDir}}`, `{{repoRoot}}`, `{{today}}` are available. Prompts address Claude Code and load skills by name ("Load the `intake` skill and follow it"). `when` is a map of project.json key paths to required values (`{ "stack.website": "framer" }`); the action is hidden in the UI and refused by the server otherwise.

The phases, in order:

1. `discovery` — Discovery (gate: proposal signed, questionnaire returned).
   - `intake` — Discovery call. Inputs `notion_url`, `transcript`, `comments`. Action `build-briefing`: saves `transcript` to `01-discovery/call/discovery-call.md` and `comments` to `01-discovery/call/comments.md` when given, then loads the `intake` skill. Output `01-discovery/briefing.md`, editable.
   - `proposal` — Inputs `modules` (multiselect: technology, product, website, video, presentation, print, social), `notes`. Action `write-proposal`: loads the `proposal` skill. Output `01-discovery/proposal.md`. Needs the briefing.
   - `questionnaire` — Inputs `modules` (default = proposal modules), `salutation`, `return_by`, `contact`, `answers` (file, .json, saved to `01-discovery/questionnaire/<slug>-answers.json`). Action `build`: `brand-questionnaire` Steps 1–4, writes `01-discovery/questionnaire/<slug>-questionnaire.html` (offered as download). Action `ingest`: Step 5 for the answers file. Output `01-discovery/questionnaire.md`. Needs the briefing.
2. `immersion` — Immersion (gate: foundation agreed).
   - `references` — Sources & references. Inputs `figma_url`, `website_url`, `reference_urls`, `framer_url`. Action `extract`: `st-new-project` Steps 2–3 with the answers given; writes `02-immersion/sources.md`, `02-immersion/audit/content/`, `06-expression/website/content/sitemap.md`, `05-system/exports/`, `02-immersion/references/distill.md` + `references.md`, and the first draft of `DESIGN.md` and `05-system/tokens/tokens.json`. Output `02-immersion/references/distill.md`; tabs for `sources.md` and `references.md`.
   - `foundation` — Action `fill-foundation`: loads the `immersion` skill, which fills `02-immersion/foundation.md` from the folder (every line with a source marker) and runs `check-foundation.py --strict`. Output `02-immersion/foundation.md`. Needs the briefing.
3. `exploration` — Exploration. Step `territories` shows `03-exploration/territories.md`. No action yet.
4. `direction` — Direction. Step `directions` shows `04-direction/directions.md`. No action yet.
5. `system` — System. Step `design` shows `DESIGN.md` with a tab for `05-system/tokens/tokens.json` (non-Markdown files render as a code block). No action; needs `DESIGN.md`.
6. `expression` — Expression. Step `website` shows `06-expression/website/build.md` (tab: `launch.md`). Action `bootstrap` (Framer bootstrap, `st-new-project` Step 4, adapter in `06-expression/website/framer/`) runs only when `stack.website` is `framer`; for any other stack the step just shows `build.md`. Needs `DESIGN.md`.
7. `handover` — Handover (gate: delivered). Step ids match the keys the skills set in `project.json`.
   - `kit` — Brand kit. Action `build-kit`: loads the `handover` skill and builds a draft kit (no `--final`, no zip). Output `07-handover/<slug>-brand-kit/kit.json`, the build record. Needs `DESIGN.md` and `05-system/tokens/tokens.json`.
   - `kit-test` — shows `07-handover/kit-test.md` (gate status and every run). No action: the test hands the kit to a fresh agent and runs in Claude Code (`/kit-test`).
   - `handover` — shows `07-handover/handover.md`. No action.
8. `protocol` (pseudo) — Protocol. Step `decisions` shows `protocol/decisions.md` and lists `protocol/log/*.md` as tabs. No status, no Approve / Skip.

The UI shows every phase and step. Actions are disabled until `needs` exist. Skipping a step or a whole phase is allowed.

## Running Claude

`claude -p "<prompt>" --output-format stream-json --verbose --permission-mode acceptEdits` with `cwd` = project dir, env inherited. One run per project at a time (409 otherwise). The step status → `active` on start, `review` on exit code 0 when the output file exists, and back to the status it had before the run otherwise (with the error shown). Timeout per action (default 30 min) kills the process. Every run appends a line to `<project>/.engine/runs.log` (`iso  phase/step  action  exit  seconds`) and keeps the last run's full stream at `<project>/.engine/last-run.jsonl`.

The stream-json output is parsed line by line (each line is a JSON event). Forward events to the UI over SSE: `{type: "assistant", text}` for assistant text blocks, `{type: "tool", name, summary}` for tool_use blocks (summary = first 120 chars of the input), `{type: "result", ok, seconds}` at the end, `{type: "error", message}`. Unknown event shapes are forwarded as `{type: "raw", line}` so nothing is lost.

## HTTP API (JSON, all under 127.0.0.1:4321)

- `GET /` → `ui/index.html`. `GET /ui/*` static.
- `GET /api/health` → `{ ok, root, claude: "<version or null>" }`
- `GET /api/stages` → contents of stages.json (`{ schema, phases }`)
- `GET /api/projects` → `[{ name, slug, path, created, schema, legacy, stack, phases: { id: { status, steps, gate } } }]`; v1 entries carry `legacy: "v1"`, `note: "v1 — migrate"` and `stages: { id: status }` instead of `phases`.
- `POST /api/projects` `{ name, stack? }` → creates `ROOT/<slug>`, runs the scaffold (with `--stack <stack>` only when given; `stack` ∈ `nextjs | framer | webflow | custom | none`), returns the project. 409 if it exists.
- `GET /api/projects/:slug` → `{ slug, path, schema, legacy, note, project: <project.json>, files: { "<path>": { exists, size, placeholders } }, activeRun }` for every step output, need, `files` entry, action output and file-input target.
- `GET /api/projects/:slug/file?path=…` → `{ path, content }` (text only, must resolve inside the project dir; 400 on traversal or binary).
- `PUT /api/projects/:slug/file` `{ path, content }` → saves; 400 on traversal.
- `GET /api/projects/:slug/list?dir=…` → `[{ name, size }]`, one folder, not recursive.
- `GET /api/projects/:slug/download?path=…` → file download with correct content type.
- `POST /api/projects/:slug/upload` `{ path, base64 }` → writes bytes (limit 50 MB).
- `POST /api/projects/:slug/run` `{ step, phase?, action, inputs }` (`stage` is accepted for `step`) → `{ runId }`; 409 if a run is active or the project is v1; 400 if needs, a required input or the action's `when` is not met.
- `GET /api/runs/:runId/stream` → SSE. Replays buffered events for a run already in progress.
- `POST /api/runs/:runId/stop` → kills the process.
- `PATCH /api/projects/:slug` `{ phases?: { <phase>: { status?, steps?: { <step>: status }, gate? } }, links?, client?, stack?, modules? }` → merges into project.json, sets `updated`. Unknown phases, invalid statuses and a v1 `stages` body are 400; a v1 project is 409.

Errors: `{ error: "message" }` with a 4xx/5xx status.

## UI (`apps/engine/ui/index.html`, one file, no dependencies)

The UI is read-only: an overview of one project folder. All the work happens in Claude Code inside the folder.

- Header: "Brand Engine" and a project picker (v1 projects are not listed).
- Left: the seven phases with a status dot, each with the canonical files that exist (Handover: the kit's `kit.json`, `kit-test.md`, `handover.md`); then the Protocol: decisions and log entries, newest first.
- Right: the selected file, rendered as Markdown (anything else as code).
- It reloads when the window gets focus. The last project and file are remembered per viewer.
- The run, edit and approve endpoints stay in the API; the UI no longer uses them.

## Skills the app relies on (in `skills/`)

- `intake`: Notion link(s) and/or `01-discovery/call/*.md` → `01-discovery/briefing.md`.
- `proposal`: briefing + chosen modules → `01-discovery/proposal.md`.
- `brand-questionnaire`: questionnaire HTML and answers ingest → `01-discovery/questionnaire.md`.
- `st-new-project`: scaffold (Step 1), extract (Steps 2–3) and Framer bootstrap (Step 4), callable with answers pre-supplied.
- `immersion`: the folder's sources → `02-immersion/foundation.md`.
- `handover`: draft kit → `07-handover/<slug>-brand-kit/`.

Immersion research, exploration, direction and system have no skill yet; their steps show the canonical file and are approved by hand. `kit-test` runs in Claude Code only.

## Out of scope for v0

Authentication, remote access, client-facing hosting, multi-user, editing stages.json from the UI, migrating v1 projects, Windows.
