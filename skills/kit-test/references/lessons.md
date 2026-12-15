# Kit lessons

What kit tests and client questions taught us across projects. One row per lesson. `handover` reads this before building a kit; `kit-test` appends to it.

A lesson belongs here only when it would recur in another project: a section the `DESIGN.md` or `foundation.md` template lacks, a routing row the kit README lacks, a check `build-kit.py` or `kit-test.py` should make. Project-only gaps stay in the project.

Class: `missing-rule` · `unclear-routing` · `contradiction` · `wrong-value` · `test-gap`.

| Date | Project | Lesson | Class | Fixed in |
|---|---|---|---|---|
| 15.12.2026 | fixture (Acme) | A copy task that lets the agent pick the product news tests its imagination, not the kit: it invented a feature and claims. Briefs state the facts and forbid new ones. | test-gap | `assets/tasks.json` (`launch-email`) |
| 15.12.2026 | fixture (Acme) | Guidance said "files in `assets/motifs/`" and the kit shipped none; the agent could not use the motif. The build now fails when guidance names logo or asset files the kit lacks. | contradiction | `build-kit.py` lint |
| 15.12.2026 | fixture (Acme) | No logo rules (size, clear space, ground): the agent placed the logo by guess. A final kit now needs `logo/usage.md`. | missing-rule | `logo-usage.md` template, `build-kit.py` lint |
| 15.12.2026 | fixture (Acme) | No font files, licence or fallback stack; the agent typed a fallback by hand. | missing-rule | `DESIGN.md` template § Type rules (Fonts), kit ships `assets/fonts/` |
| 15.12.2026 | fixture (Acme) | CSS variables do not work in `@media`; the agent dropped responsive rules rather than type the breakpoint. | unclear-routing | kit README rule 1 |
| 15.12.2026 | fixture (Acme) | `DESIGN.md` had no Components section; button fill, border and states were invented. The build now warns for every standard topic without a section, and the template asks for all button states. | missing-rule | `build-kit.py` lint, `DESIGN.md` template § Components |
| 15.12.2026 | fixture (Acme) | Voice had no rule for how readers are addressed, greeting, sign-off, call-to-action wording or which claims need approval; the agent invented all five. | missing-rule | `foundation.md` template § Voice (Address, Calls to action, Claims) |
