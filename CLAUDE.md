# Brand System Engine

smalltribe's client branding process (discovery call → briefing → proposal → questionnaire → references → design → website → launch) as Claude Code skills over a project folder.

The north star is in `docs/vision.md`. The folder contract every skill reads and writes is in `docs/folder-spec.md`; read both before adding or changing a skill.

## Principles

- **Local-agent-first.** The main interface is Claude Code running locally in a client project folder. Each stage is a skill that you can run yourself (`/intake`, `/proposal`, `/brand-questionnaire`, `/st-new-project`, `/immersion`, `/handover`, `/kit-test`). The browser app in `apps/engine` is an optional view over the folder and does not drive the process. New capability goes into skills first.
- **The folder is the database.** Each step reads files and writes one canonical file (`01-discovery/briefing.md`, `02-immersion/foundation.md`, `DESIGN.md`, …) plus its status in `project.json`. The folder holds all state; there are no hidden stores.
- **No hosting, no database** at the proof-of-concept stage. Anything client-facing is a self-contained file, such as the questionnaire HTML with its answers JSON.
- **Stack-open.** The website stage is not limited to Framer. Onboarding asks for the stack: agent-driven (Claude Code + Next.js), Framer, Webflow or custom. Product cohesion is an optional stage for projects that include a product.
- Client projects live as git repos under `~/dev/clients/<slug>`, never in Google Drive.

## Working here

- **Keep it simple.** Skills and everything they generate should be short and precise: one line = one fact, no explanations or justifications, and a length budget for every document. Accuracy beats completeness.

- `skills/*` is symlinked into `~/.claude/skills/`. Editing a skill here changes the installed skill, so commit and push these edits.
- Keep README.md tables (skills, process stages, layout) accurate when adding or changing a skill.
- Run `bash tests/smoke.sh` before committing. It takes a few seconds and never calls Claude.
- Write in English. The studio name is always `smalltribe` (one word, lowercase).
- Don't run browser or screenshot checks unless asked. Justin reviews the results himself.
