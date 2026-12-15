# Module scopes

These are the scope lines per module, in the studio's wording (taken from the studio's signed proposal).
- **●** marks a standard line: include it whenever the module is in scope.
- **○** marks a candidate line: include it only when the briefing mentions it. Fill in numbers and names from the briefing, and never invent them.
- A briefing requirement that no line covers gets its own line, as short as the ones below.

Module keys match `project.json` → `modules` (`brand` = core brand; the question bank calls it `core`).

## brand: Brand Identity

- ● Branding questionnaire and rebrief call
- ● Audience, competitor and inspiration research
- ● Moodboards / visual exploration
- ● [n] brand direction(s) with concrete application examples, which we then build on
- ● Logo system incl. variants
- ● Colour and typography concept
- ● Imagery and graphic elements
- ● Design principles for layout, hierarchy and composition
- ● Compact digital brand guide
- ● Asset package for reuse (logos, images, patterns in the relevant formats) plus an agent-ready `design.md`
- ○ Agentic brand kit: positioning, voice, visual rules, design tokens (JSON, CSS, Tailwind) and the reasons behind them as files your team and its AI agents work from, tested with an agent before handover, incl. a walkthrough for your team
- ○ Photography direction (style, mood, imagery)

**Deliverables:** Brand direction presentation · Final brand system (logo, colours, type, elements) · Brand guide + asset package (SVG, PNG, Figma)

## website: Website Design & Build

- ● Start once the brand is about 80–90 % in place
- ● Revision of the website structure and storyline
- ● Responsive UI design based on the new brand identity
- ● Build in [stack] (from `project.json` → `stack.website`; `_[stack]_` if unset)
- ● Component/style structure for internal reuse and independent editing
- ● Launch preparation: meta tags, basic SEO, favicon, OG image
- ● Responsive QA
- ● Handover of assets and design rules
- ○ Confirmed sitemap ([n] pages): list the pages the briefing names
- ○ Mock UIs for product/feature pages (rebranded depictions based on screenshots or structural input, not a 1:1 copy of the software)
- ○ CMS for [content types the briefing names]
- ○ [Languages] versions

**Deliverables:** Responsive UI design · Implemented website · Technical handover

## video: Hero video

- ● Short sequence for the header of the website
- ○ Mostly stock footage, combined with a simple motion design concept
- ● Logo integration and motion language based on the finished brand identity
- ● Art direction, story and length are finalised together after reviewing the references
- ○ References: [links from the briefing]

**Deliverables:** Final hero video (as an export file for [stack])

## presentation: Presentation templates

- ● Design based on the new brand identity
- ● About [n] fully designed slides with all relevant layout types and styles
- ● Handover as a [Figma file (link) / Keynote / PowerPoint] so the team can keep working with the elements independently

## print: Print

- ○ Design and print preparation for [n] [roll-up banner / item], based on the new brand identity

## social: LinkedIn / social assets

- ● Profile picture and cover/company header for the company page
- ○ Header for employee profiles
- ○ Direction for profile photography (style, mood, imagery)

## product: Product UI (brand into the product)

- ○ Translation of the brand system into the product UI: UI tokens, component rules, states
- ○ [n] key screens redesigned as reference

## technology

- ○ Only what the briefing names; one line each

## Optional (not commissioned)

- ○ Website maintenance and support after launch
- ○ Brand kit maintenance after launch: new guidance for questions the kit does not answer yet, token and rule changes, a re-test and a new kit version each time

## Not included: standard lines

Include the ones that apply, and add every exclusion the client stated in their own words.

- Ongoing maintenance / content entry after launch
- External photo/video production (actors, location, camera crew)
- Tracking and analytics setup
- ○ Software or product design for internal product pages / app views (when `product` is not in scope)
- ○ Naming and trademark registration

## Assumptions: standard lines

- Content (copy, logos, imagery where relevant) is supplied by [client].
- Access (repository, hosting, domain/DNS) is provided at the start of the website phase.
- Further iterations beyond [2] rounds per phase are charged by effort.
