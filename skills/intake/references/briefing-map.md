# Briefing map — what goes where

Routing table from what is said in a discovery call to the heading it belongs under in `01-discovery/briefing.md`. Headings and bullet labels come from the scaffold template and stay exactly as they are.

## Routing

| Heard in the call | Heading | Bullet | How to write it |
|---|---|---|---|
| what they sell, to whom, since when, how big | Client | **Company & offer:** | one paragraph, their category in their words |
| who else does this, how they differ, who they lose deals to | Client | **Market & competitors:** | name the competitors only when the client named them |
| who is on the call, who decides, who writes the copy | Client | **Team on the client side:** | `decision maker · copy owner · who approves design`, names and roles |
| who they want on the site and what that person needs to believe | Audience | **Primary:** | who lands, what they need to believe, what they do next |
| investors, hiring, partners, press | Audience | **Secondary:** | only when raised |
| site language, formal or informal address, tone | Audience | **Language(s):** | e.g. "German (Sie), English version later" |
| what the site is for, what should happen more often after launch | Goals & measure of success | — | one bullet per goal, in outcome terms |
| numbers, targets, how they would know it worked | Goals & measure of success | — | only when a measure was named |
| pages, sections, "homepage first", a page list | Scope | **Pages / sections asked for:** | list as said; a proposed sitemap belongs in the proposal, not here |
| blog, news, jobs, case studies, anything that grows | Scope | **CMS content types:** | |
| forms, CRM, booking, analytics, newsletter, shop | Scope | **Integrations:** | name the tool when named |
| video, deck, print, social, product UI, anything beyond brand and site | Scope | **Pages / sections asked for:** | as a separate line; also feeds `project.json` → `modules` |
| the website platform they run or want (Next.js, Framer, Webflow, custom), who maintains it | Constraints & givens | — | a decision goes to `project.json` → `stack.website`; a preference stays here and in the open questions |
| "we are not doing X", "not now" | Scope | **Out of scope:** | verbatim where possible |
| launch date, event, fair, funding round, review rhythm | Timeline & budget | — | dates and the reason behind the date |
| budget range, "we have a frame of", procurement | Timeline & budget | — | never round, never estimate; unstated stays `_[…]_` |
| how it should feel, what they hate, what the old site got wrong | The client's own words | — | quote verbatim, in the original language |
| existing brand rules, corporate design, legal, accessibility, hosting, tools that stay | Constraints & givens | — | one bullet per constraint, with who set it |
| anything unresolved, contradictory, or raised in `comments.md` | Open questions from the briefing | — | `_[question — who answers]_` with the real question and name |

## Normalisation rules

- **One fact, one place.** A statement that could sit under two headings goes under the one that a later step reads: audience facts to Audience, everything about the deliverable to Scope.
- **Outcomes over features.** "They want a hero video" is scope; "they want enterprise buyers to take them seriously" is a goal. Keep the goal even when the call only named the feature, and mark it `(read from the call, confirm)`.
- **No compression of numbers.** Figures, dates and names stay exactly as stated. A claim the client made about themselves goes in only when it is theirs to make, and lands on the confirm list in `TODO.md`.
- **Strip the call.** Small talk, scheduling, tool problems and pricing haggling do not belong in the briefing. Pricing signals go under Timeline & budget as signals, not as agreed numbers.
- **Language.** The briefing is written in English, whatever the language of the call. Quotes keep their original language, with a short English gloss in brackets.

## Precedence between sources

1. `01-discovery/call/comments.md` — the studio's own corrections and additions.
2. The later statement in the call over the earlier one, when the client changed their mind.
3. The transcript or notes.
4. Anything pasted into the prompt without a source.

A contradiction is never resolved silently: the winning version goes into the body, the contradiction into the open questions.

## Worked example

Call line: *"Ehrlich gesagt sieht unsere alte Seite aus wie ein Baukasten — wir wollen wirken wie ein Unternehmen, mit dem man einen Sieben-Jahres-Vertrag unterschreibt."*

- The client's own words: the sentence verbatim, plus the gloss *(our old site looks like a website builder — we want to look like a company you sign a seven-year contract with)*.
- Goals & measure of success: `Credibility with buyers committing long-term (read from the call, confirm)`.
- Open questions: `Which deal size counts as long-term — who answers: <contact>`.
