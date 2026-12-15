# Brand Engine — server

The studio's client process as a local browser app. Claude Code in the project folder is the primary interface; this app is an optional overview. The project folder is the database and the skills do the work: the server lists the phases and their steps, collects the inputs, runs the matching skill headlessly with `claude -p` and streams the result back to the page.

Projects follow the project folder spec v2 (`docs/folder-spec.md`): phase folders `01-discovery/` … `07-handover/`, `protocol/`, and `project.json` schema 2.

No hosting, no database, no npm dependencies. Node ≥ 20, macOS, `claude` on `PATH`.

`SPEC.md` is the contract. This file is how to run it.

## Start

```bash
node apps/engine/engine.mjs          # from the repo root
npm run engine                       # same thing
brand-engine                         # after npm link / npx
```

Then open http://127.0.0.1:4321. The server binds `127.0.0.1` only — it is never reachable from the network.

If `apps/engine/ui/index.html` is missing, the server serves a small placeholder page and the API still works.

### Flags

| Flag | Env | Default | What it does |
|---|---|---|---|
| `--port <n>` | `BRAND_ENGINE_PORT` | `4321` | Port to listen on. |
| `--root <dir>` | `BRAND_ENGINE_ROOT` | `~/dev/clients` | Folder holding one directory per client project. Created if missing. `~` is expanded. |
| `--stages <file>` | — | `apps/engine/stages.json` | Phase and step definitions. Useful for a scratch copy while writing prompts. |
| `--help` | — | — | Prints the flags. |

Flags win over the environment. The stages file is re-read whenever it changes on disk, so editing a prompt needs no restart.

## Where things live

- `ROOT/<slug>/` — one folder per project, created by `skills/st-new-project/scripts/scaffold.sh "<Name>" [--stack <stack>]` run inside it. It is a git repo; the scaffold refuses synced-cloud paths, so `ROOT` must be a local path such as `~/dev/clients`.
- `ROOT/<slug>/project.json` — schema 2: name, slug, client, modules, stack, links and `phases.<phase>` = `{ status, steps: { <step>: status }, gate }`. Phase status is `todo | active | review | approved | skipped`, step status is `todo | active | review | done | skipped`. Approving a gate writes `gate: { approved: <date>, by: "studio", log: null }`. The server merges into this file and never deletes keys it does not know. If a project folder has no `project.json`, the server writes a schema 2 one.
- A project whose `project.json` still has the v1 `stages` layout is listed as **v1 — migrate** and is read-only: the server never rewrites it, and PATCH and runs answer `409`. Migrate it by hand following `docs/folder-spec.md` › Migration from v1.
- `ROOT/<slug>/.engine/runs.log` — one line per run: `iso  phase/step  action  exit  seconds`.
- `ROOT/<slug>/.engine/last-run.jsonl` — the full event stream of the last run, preceded by one `engine_run` line holding the rendered prompt.

## How a run works

1. `POST /api/projects/:slug/run` with `{ step, phase?, action, inputs }` (step ids are unique across phases, so `phase` is optional; `stage` is accepted as an alias for `step`).
2. Everything in the action's `writeInputs` map is saved into the project first (the intake step writes the transcript to `01-discovery/call/discovery-call.md` and the comments to `01-discovery/call/comments.md`). An action with a `when` map (`{ "stack.website": "framer" }`) is refused unless project.json matches.
3. The action's `prompt` is templated: `{{field}}` is replaced by the form value (a list becomes `a, b, c`), and `{{project.name}}`, `{{project.slug}}`, `{{skillsDir}}`, `{{projectDir}}`, `{{repoRoot}}`, `{{today}}` are always available. An empty or unknown value renders as `(not provided)`.
4. The server spawns `claude -p "<prompt>" --output-format stream-json --verbose --permission-mode acceptEdits` with `cwd` = the project folder and the environment inherited. The prompt is passed as a single argument — no shell is involved.
5. Each stdout line is parsed as one JSON event and forwarded over SSE as `{type:"assistant", text}`, `{type:"tool", name, summary}` or, for anything else, `{type:"raw", line}` so nothing is lost. `{type:"result", ok, seconds, exit, status, output, outputExists, error}` closes the stream, `{type:"error", message}` reports a failure.
6. Events are buffered per run, so a page that subscribes late — or reloads — gets the whole stream replayed. A finished run replays and closes immediately.
7. The step status goes to `active` at the start (and the phase from `todo` to `active`), then to `review` when the process exits 0 and the output file exists, and back to the status it had before the run otherwise.
8. One run per project at a time; a second one gets `409`. The action's `timeoutMin` (default 30) kills the process, as does `POST /api/runs/:runId/stop`.

Failures never take the server down: a bad request is answered with `{ "error": "…" }` and a 4xx status, and every request is logged to stdout as one line.

## API

All under `http://127.0.0.1:<port>`. Every file path in a request is resolved inside the project folder; anything that escapes it is a `400`.

| Method | Path | Body / query | Returns |
|---|---|---|---|
| `GET` | `/` | — | `ui/index.html`, or the placeholder page |
| `GET` | `/ui/*` | — | static files from `apps/engine/ui/` |
| `GET` | `/api/health` | — | `{ ok, root, claude, repo, stages, node }` — `claude` is the CLI version or `null` |
| `GET` | `/api/stages` | — | the contents of the stages file: `{ schema, phases }` |
| `GET` | `/api/projects` | — | `[{ name, slug, path, created, schema, legacy, stack, phases }]`; v1 projects have `legacy: "v1"`, `note: "v1 — migrate"` and their old `stages` instead of `phases` |
| `POST` | `/api/projects` | `{ name, stack? }` | `201` with the project; `--stack <stack>` goes to the scaffold only when given (`nextjs`, `framer`, `webflow`, `custom`, `none`); `409` if the folder exists; `500` with the scaffold output if `scaffold.sh` fails |
| `GET` | `/api/projects/:slug` | — | `{ slug, path, schema, legacy, note, project, files, activeRun }`; `files` has `{ exists, size, placeholders }` for every step output, need, `files` entry, action output and upload target |
| `PATCH` | `/api/projects/:slug` | `{ phases?, links?, client?, stack?, modules? }` | merges into `project.json`, sets `updated`. `phases: { discovery: { steps: { intake: "done" } } }` sets a step; `phases: { discovery: { status: "approved" } }` approves the gate. `400` on an unknown phase or status; `409` on a v1 project |
| `GET` | `/api/projects/:slug/file` | `?path=…` | `{ path, content, size, modified }`; `400` on traversal or a binary file |
| `GET` | `/api/projects/:slug/list` | `?dir=…` | `[{ name, size }]` for one folder, not recursive |
| `PUT` | `/api/projects/:slug/file` | `{ path, content }` | `{ ok, path, size }` — creates parent folders |
| `GET` | `/api/projects/:slug/download` | `?path=…` | the file as a download, with its content type |
| `POST` | `/api/projects/:slug/upload` | `{ path, base64 }` | `{ ok, path, size }`; 50 MB limit |
| `POST` | `/api/projects/:slug/run` | `{ step, phase?, action, inputs }` | `202` with `{ runId, stream }`; `409` while a run is active or on a v1 project; `400` when a `needs` file, a required input or the action's `when` is missing |
| `GET` | `/api/projects/:slug/runs` | — | the runs this server still holds for the project |
| `GET` | `/api/runs/:runId/stream` | — | SSE; replays the buffered events first |
| `POST` | `/api/runs/:runId/stop` | — | `SIGTERM` to the process, `SIGKILL` five seconds later |

Errors are always `{ "error": "message" }` with a 4xx or 5xx status.

## Adding a step

`apps/engine/stages.json` is `{ "schema": 2, "phases": [ … ] }`: the seven phases in order (each `{ id, title, summary, gate, steps }`), then the `protocol` view (`"pseudo": true`, not a phase in project.json). Add a step to the `steps` array of its phase:

```json
{
  "id": "handover-kit",
  "title": "Brand kit",
  "summary": "One sentence the UI shows under the title.",
  "inputs": [
    { "id": "contact", "label": "Contact", "type": "text", "hint": "who signs it off", "required": false }
  ],
  "actions": [
    {
      "id": "build-kit",
      "label": "Build kit",
      "timeoutMin": 30,
      "output": "07-handover/handover.md",
      "writeInputs": { "notes": "07-handover/notes.md" },
      "when": { "stack.website": "nextjs" },
      "prompt": "Load the `…` skill and follow it …"
    }
  ],
  "output": "07-handover/handover.md",
  "files": ["DESIGN.md"],
  "needs": ["DESIGN.md"],
  "doneBy": "approve"
}
```

- Step ids are unique across all phases (the server refuses a stages file that reuses one), so the status lives at `project.json` → `phases.<phase>.steps.<step id>`.
- `inputs[].type` is one of `text`, `url`, `textarea`, `select`, `multiselect`, `file`; `select` and `multiselect` take `options`.
- `needs` are project-relative files that must exist before the actions are enabled.
- `output` is the canonical file of the step; the UI renders it (Markdown as Markdown, anything else as a code block). `files` adds more files as tabs next to it, and `list` names a folder whose files become tabs (the protocol view lists `protocol/log/`). An action may declare its own `output` when it writes a different file than the step's (the questionnaire's `build` action writes the HTML, the step's output is `01-discovery/questionnaire.md`). An action's `output` is templated like the prompt; a step's `output` is templated for runs only, so a step whose file name carries the slug (the brand kit's `kit.json`) declares it on an action too.
- `writeInputs` maps an input id to a project-relative file written before the run.
- `when` maps project.json key paths to the value they must have for the action to run; the UI hides the action otherwise and says why.
- `doneBy` is `approve` (the user clicks Approve).
- A step without actions just shows its file with Approve / Skip; that is how the steps without a headless skill (territories, directions, kit test, handover) work for now.

Write the prompt for a headless Claude Code with no one to ask: name the skill to load, restate the inputs, say which files to write (v2 paths), say "do not ask questions; where information is missing, write an open point in `TODO.md`", and say "work only inside this project folder". Use `{{skillsDir}}` for an absolute path to a script, e.g. `{{skillsDir}}/brand-questionnaire/scripts/build-questionnaire.py`.
