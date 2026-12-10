# Protocol log

One file per touchpoint: a call, a Notion transcript, a mail, a meeting, or one Figma review round (not one file per comment). Name it `YYYY-MM-DD-<source>-<topic>.md`, for example `2026-09-21-notion-homepage-feedback.md`.

Always link the original, copy the client's words exactly, and keep open feedback items unchecked until they are done. `TODO.md` mirrors the open ones; decisions also get a row in `protocol/decisions.md`.

```markdown
---
date: 2026-09-21
phase: expression            # discovery | immersion | exploration | direction | system | expression | handover
source: notion               # call | notion | figma | mail | slack | meeting | internal
link: https://…              # the original, always
people: [Alex (Acme), Justin (smalltribe)]
kind: feedback               # feedback | call | review | approval | internal
---

## Summary
Two or three sentences.

## Verbatim
> "Exact client words." (Alex, 21.09.)

## Feedback
- [ ] Hero image should feel lighter → `06-expression/website/build.md` § Hero
- [x] Logo ticker directly under the hero → done 21.09.

## Decisions
- D-014 Workflow section: tabs with autoplay, no scroll-through

## Changes
What was changed as a result, with file paths.
```
