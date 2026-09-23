---
name: proposal
description: "Turn the project briefing plus the chosen modules into 01-discovery/proposal.md — a short, precise proposal in the studio's structure (context, scope per module, collaboration, assumptions, exclusions, timeline, investment, legal, next steps), every line traced to the briefing or the studio's fixed terms, gaps listed under 'Open before sending'. Use when the user says 'write the proposal', 'draft the offer', names the modules for a project, or invokes /proposal."
---

# Proposal

Second step of the Discovery phase. It turns `01-discovery/briefing.md` plus the modules in scope into `01-discovery/proposal.md`. It runs inside a v2 project folder (`docs/folder-spec.md` in `~/dev/brand-system-engine`).

**Never ask questions.** The skill may run headlessly. Anything the briefing does not answer stays `_[…]_` and goes into "Open before sending".

## The standard: short, precise, accurate

A proposal is a commercial document, not an essay. The studio's reference is its first signed proposal (10.08.2026): about 900 words, almost all bullets.

- **Length:** at most ~1,000 words before "Open before sending". Aim for fewer.
- **Bullets, not prose.** The only prose is § 1: two sentences, three at most. Every other line is a service, a deliverable, a term or a date.
- **One line = one fact.** No explanations, no reasons, no "so that…" clauses, no benefits, no reassurance, no restating. Don't justify the approach and don't describe the client back to themselves.
- **No quotes, no objectives table, no "what this costs them".** The client knows their situation; the proposal states what they get.
- **Accuracy over completeness.** Every line traces either to the briefing or to `references/module-scopes.md` / `references/studio-terms.md`. A number, name, page, date or price that is not in the briefing stays `_[…]_`. Never invent one, and above all never a price.
- **Fixed text is verbatim.** Copy the blocks from `references/studio-terms.md` (template: `studio-terms.example.md`) exactly, in the proposal's language. Change only their bracketed values.
- **Language:** the client's language (briefing → Audience → Language(s)), defaulting to English. For German, use the DE blocks and the German section names (Kontext & Ziele, Leistungsumfang, Zusammenarbeit & Prozess, Annahmen, Nicht enthalten, Zeitplan (indikativ), Investition & Konditionen, Ähnlichkeitsrecherche, Lizenzen & Vertragsgrundlage, Nächste Schritte).
- The studio name is always "smalltribe".

## Step 1: Read

- `project.json`: client, contacts, `modules`, `stack.website`. If the file has v1 `stages` and no `phases`, write nothing, say it must be migrated to v2, and stop.
- `01-discovery/briefing.md`: the only source of client facts. If it is still the untouched template, say the intake has to run first, and stop.
- `TODO.md`: what is still open.

**Modules:** use the ones named in the prompt, else `project.json` → `modules`, else infer them from the briefing's Scope section and mark that in "Open before sending". Core brand (`brand`) is always included. Valid keys are `brand`, `website`, `video`, `presentation`, `print`, `social`, `product`, `technology`.

## Step 2: Write `01-discovery/proposal.md`

Fill `assets/proposal-template.md` section by section:

1. **Context & goals:** two sentences. The first says who the client is; the second states the goal in their terms.
2. **Scope:** one subsection per module, core brand first. Take the ● lines from `references/module-scopes.md`, and the ○ lines only when the briefing supports them. Add a line only for a briefing requirement no listed line covers. Then **Deliverables**. Add "Optional" only for things the client raised but did not commission.
3. **Collaboration & process:** the Collaboration block, verbatim. Fill the names from the briefing, and the correction rounds from the briefing or leave them as `_[2]_`.
4. **Assumptions** and 5. **Not included:** the standard lines that apply, plus every exclusion the client stated.
6. **Timeline:** a table of Phase | Period | Result. Use the engine's phase names, grouped as they are sold (e.g. "Discovery & Immersion", "Exploration & Direction", "System", "Expression"). Periods come from the briefing, otherwise `_[…]_`. Give the total duration only if the briefing states it.
7. **Investment & terms:** the fixed price and the split per module, only as stated in the briefing, otherwise `_[…]_`. Payment and Rights are verbatim.
8. **Similarity search, licences & contract basis:** verbatim. Include Similarity search and Licences only when `brand` is in scope.
9. **Next steps:** three to five concrete lines.

Website stack: name it from `stack.website` (`nextjs` = Next.js built with Claude Code, `framer`, `webflow`, `custom`). When it is unset, write `_[stack]_`. Never default to Framer.

**Before saving, cut:** reread the draft. Delete every sentence that explains, justifies or repeats, and every line without a source. Check the word count.

## Step 3: Open before sending

End the file with `## Open before sending` (internal; it never reaches the client). List every `_[…]_` left in the document, one line each: what is missing, and who supplies it. Put prices and terms first. Mirror anything the client owes into `TODO.md` under "Client owes".

## Step 4: Client version (only with the flag `client-facing`)

Write `01-discovery/proposal-client.md`: the same document without "Open before sending". If any `_[…]_` remains, don't write it; report the blocking placeholders instead.

## Step 5: Update `project.json`

Keep every existing key.
- Set `phases.discovery.steps.proposal` to `review`. It becomes `done` only when the signature is logged in the protocol.
- When the modules came from the prompt or were inferred, write them back to `modules`, with `brand` first. Never drop a module that is already listed.

Close with the modules covered, the word count, the number of placeholders, and the top three blockers to sending. Next step: the `brand-questionnaire` skill, with the same modules.
