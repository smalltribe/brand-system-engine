---
name: {{SLUG}}-brand
description: "Work on-brand for {{PROJECT}}: positioning, voice, colour, type, layout, motion, motifs, components and design tokens, each rule with its reason. Use when writing copy for {{PROJECT}}, designing or building anything that carries the {{PROJECT}} brand, or reviewing work against the brand."
---

# {{PROJECT}} brand

Read `README.md` in this folder first and follow its routing table: `{{FIRST}}` every time, then only the files the task needs. Paths in the README are relative to this folder.

- Values come from `tokens/` (`tokens.css` for CSS variables, `tailwind.css` for Tailwind v4, `tokens.json` as the source). Never type a colour, size, font or duration by hand.
- When two rules disagree, `brand/use.md` says which one wins; if it does not, stop and ask.
- When the brief does not say who the work is for (`brand/verbal/audiences.md`) or the kit does not answer a question the work depends on, ask first. If nobody can be asked, follow the nearest rule and its reason in `brand/decisions.md` and list the question. Do not invent brand rules.
- Production you make alone; exploration a person leads (`brand/use.md`).
- `logo/` and `assets/` are in the brand kit folder next to `skill/`, not in this skill.
- Close with the kit files and rules you used, and what the kit did not answer.
