# {{PROJECT}}: brand kit

The brand as files, for people and for agents. Status: {{STATUS}}, built {{DATE}} by smalltribe. Generated from the project folder: do not edit files here, ask for a change and get a new kit.
{{DRAFT_NOTE}}
## Where to start

Read `{{FIRST}}` first, every time. Then read only what the task needs:

| Task | Read |
|---|---|
{{ROUTING}}

## Rules for working from this kit

1. Values come from `tokens/`. Never type a colour, size, font or duration by hand; use the token or its CSS variable. One exception: CSS variables do not work inside `@media`, so type the breakpoint value from `brand/visual/layout.md` there.
2. Follow a rule as written. Each guidance file ends with `## Why` where a decision is on record.
3. When no rule covers the case: decide in the spirit of the nearest rule and its reason, and say which one you followed.
4. When the kit does not answer a question: say so and name the question. Do not invent brand rules.
5. Check the result against `brand/visual/checklist.md` before handing it over.

## What is in the kit

- `brand/verbal/`: positioning, voice and tone.
- `brand/visual/`: one file per topic, each with its rules, its token values and the reasons.
- `brand/decisions.md`: every decision with its reason.
- `tokens/`: `tokens.json` (the source, W3C DTCG), `tokens.css` (CSS variables), `tailwind.css` (Tailwind v4 theme).
- `logo/`, `assets/`: final files.
- `how-to-prompt.md`: how to brief an agent with this kit.
- `skill/`: the kit as a Claude skill.
- `kit.json`: build record.
