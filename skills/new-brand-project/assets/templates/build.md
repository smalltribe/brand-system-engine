# {{PROJECT}} — website build

Canonical for the website: which stack, where the build lives, what was decided while building, and how far it is. Values come from `05-system/tokens/tokens.json` and rules from `DESIGN.md`; this file records how they land in the build. Copy lives in `06-expression/website/content/`, the launch checklist in `06-expression/website/launch.md`.

## Stack

- **Stack:** {{STACK}} (mirrors `project.json` → `stack.website`; can change until the Expression phase starts)
- **Where the build lives:** {{BUILD_HOME}}
- **Build URL (project / repo):** _[…]_
- **Staging / live URL:** _[…]_
- **Hosting & domain:** _[…]_
- **Access:** _[who holds which account; client-owned where possible]_

## Build decisions

Decisions that only concern the build (breakpoints, CMS model, component split). Anything the client decided, or anything that changes the brand, goes into `protocol/decisions.md` and is referenced here by its ID.

- _[date — decision — why — D-ID if any]_

## Status

- [ ] Tokens from `tokens.json` in the build (colour, type, space, radius, motion)
- [ ] Layout shell: header, footer
- [ ] Primary Button component
- [ ] Brand motif components
- [ ] Homepage sections
- [ ] Sub pages (see `06-expression/website/content/sitemap.md`)
- [ ] CMS collections + detail templates
- [ ] Responsive breakpoints
- [ ] Site metadata, favicon, social image
- [ ] Publish (nothing published yet)
- [ ] Launch checklist worked through (`06-expression/website/launch.md`)

<!-- framer:start -->
## Framer (only when the stack is Framer)

Components are in `06-expression/website/framer/components/`, guides in `06-expression/website/framer/guides/`. Keep every id here; the CLI needs exact ids and screenshots of small nodes are unreliable.

### Project

- Project URL:
- Session: `npx @framer/agent@latest session new "<url>"` → id
- Layout template (site shell): id
- Pages: `/` id · …

### Tokens (Color Styles)

| Token | id |
|---|---|

### Text presets

| Preset | id |
|---|---|

### Components

| Component | id | Notes |
|---|---|---|
| Primary Button | | props Label, Link |
| GrainSurface | codeFile/…:default | core |
| <Brand motif 1> | codeFile/…:default | built per brand |
| <Brand motif 2> | codeFile/…:default | built per brand |
| StoryVideo | codeFile/…:default | |
| CarouselArrows | codeFile/…:default | |
| DragScroll (override) | codeFile/…:withDragScroll | |

### CMS

| Collection | id | Fields (name → id) |
|---|---|---|

### Section node ids (per page)

- `/`: hero … · logo band … · …
<!-- framer:end -->
