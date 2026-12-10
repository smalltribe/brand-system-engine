# {{PROJECT}} — launch & handover (as of {{DATE}})

Last stage. Nothing here is optional; a box stays unchecked until it was verified on the live site, not on staging. Note the date and who checked next to anything that needed a decision.

## Domain & DNS

- [ ] Domain confirmed (registrar, owner account, renewal date): _[…]_
- [ ] DNS records set — A / CNAME for the apex and `www`, and the mail records left untouched
- [ ] One canonical host: `www` → apex or apex → `www`, decided and enforced
- [ ] HTTPS active, certificate valid, no mixed content
- [ ] Old host still reachable until DNS has propagated everywhere

## Redirects

- [ ] Every old path mapped, from `06-expression/website/content/sitemap.md` — old URL → new URL, no chains
- [ ] Redirect list kept in the project: _[where]_
- [ ] Old URLs from search results, campaigns, mail footers, QR codes and printed material covered
- [ ] Spot-checked live after switching: _[n]_ of the busiest old URLs

## Forms & integrations

- [ ] Every form submitted end to end on the live site, from a real mail address
- [ ] Recipients correct, and someone on the client side confirmed the mail arrived
- [ ] Spam protection active, success and error states seen
- [ ] CRM / newsletter / booking integrations tested with a real record, then the test record deleted
- [ ] Required fields, validation messages and the consent checkbox in the site language

## Analytics & consent

- [ ] Analytics installed and firing on the live site
- [ ] Consent banner blocks what it must block before consent, and remembers the choice
- [ ] Events that matter tracked (form submit, primary CTA, downloads)
- [ ] Old analytics property closed or archived, so reporting is not split

## Legal

- [ ] Imprint and privacy policy supplied by the client's counsel, linked in the footer
- [ ] Cookie / tracking section matches what is actually loaded
- [ ] Image, footage, font and icon licences cleared and recorded in `02-immersion/sources.md`
- [ ] Portraits and on-camera consent on file
- [ ] Claims and figures on the site approved by the client

## Metadata & sharing

- [ ] Title and description per page, unique and written, not generated
- [ ] Favicon in every size, including the dark-mode and touch variants
- [ ] Social image per key page, checked in a real preview (Slack, LinkedIn, WhatsApp)
- [ ] `robots.txt` allows indexing, and the staging site does not
- [ ] Sitemap published and submitted to Search Console
- [ ] Canonical URLs correct, staging URLs nowhere in the markup

## 404 & edge pages

- [ ] 404 page designed, on brand, with a way back
- [ ] Empty states for CMS lists with no entries
- [ ] Search, filter and pagination behave with one item and with none

## Performance

- [ ] Lighthouse or equivalent run on mobile and desktop, results recorded: _[…]_
- [ ] Images sized and compressed, no oversized hero asset
- [ ] Video loops muted, lazy, and not loaded on mobile where they are decorative
- [ ] Fonts subset and preloaded, no layout shift on first paint
- [ ] Continuous motion checked in Activity Monitor — renderer well under 100 %

## Accessibility

- [ ] Contrast checked against the rules in `DESIGN.md`
- [ ] Keyboard path through every page, visible focus states throughout
- [ ] Alt text on every meaningful image, empty alt on decoration
- [ ] Headings in order, one `h1` per page
- [ ] `prefers-reduced-motion` respected by every animation
- [ ] Forms labelled, errors announced

## CMS handover

- [ ] Collections, fields and detail templates final
- [ ] One entry created by the client, start to finish, with the studio watching
- [ ] Written note: how to add a post, a job, a case — where the pitfalls are
- [ ] Image sizes and naming conventions documented

## Access transfer

- [ ] Build ownership transferred to the client (Framer project or seat, repository and hosting, Webflow site — per `build.md`)
- [ ] Domain, DNS, analytics, form and CRM accounts in the client's own accounts
- [ ] Fonts licensed to the client, not to the studio
- [ ] Repository and design files handed over: _[where]_
- [ ] Studio access retained only where agreed, and written down

## Backups & monitoring

- [ ] Published version and design files archived on the shared drive
- [ ] Copy and assets exported (`06-expression/website/content/`, `05-system/assets/`) as a fallback
- [ ] Uptime and form monitoring in place: _[tool]_
- [ ] Owner named for what happens when something breaks after handover

## Post-launch

- [ ] Watch week agreed: _[dates]_ — analytics, forms and 404 log reviewed
- [ ] Punch list from the first week closed or scheduled
- [ ] Final invoice sent
- [ ] Handover recorded in `07-handover/handover.md`: what was delivered, what is out of scope, who to contact
- [ ] `TODO.md` and `project.json` updated, launch logged in `protocol/log/`, and the lessons copied back into the skills

## Launch log

- _[date — what happened — who]_
