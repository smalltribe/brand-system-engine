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
3. When two rules disagree: `brand/use.md` says which one wins. If it does not, stop and ask; do not pick one.
4. When the brief does not say who the work is for or what it should do: ask before you make anything.
5. When the kit does not answer a question the work depends on: ask first. If nobody can be asked, decide in the spirit of the nearest rule and its reason, and list the question and the rule you followed with the result. Do not invent brand rules.
6. Production you make alone; exploration a person leads. `brand/use.md` draws the line.
7. Check the result against `brand/visual/checklist.md` before handing it over.

## What is in the kit

- `brand/verbal/`: positioning, audiences, voice and tone.
- `brand/use.md`: which rule wins, what an agent makes alone, who approves.
- `brand/visual/`: one file per topic, each with its rules, its token values and the reasons.
- `brand/decisions.md`: every decision with its reason.
- `tokens/`: `tokens.json` (the source, W3C DTCG), `tokens.css` (CSS variables), `tailwind.css` (Tailwind v4 theme).
- `logo/`, `assets/`: final files.
- `DESIGN.md`: the kit as one file in the open DESIGN.md format, for tools that read that format. In this folder, follow the routing above instead.
- `how-to-prompt.md`, `brief-template.md`: how to brief an agent with this kit.
- `skill/`: the kit as a Claude skill.
- `kit.json`: build record.
