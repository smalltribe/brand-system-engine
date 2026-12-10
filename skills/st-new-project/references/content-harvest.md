# Harvesting content from the current website

Goal: every page of the current site as a markdown file the new copy can start from, plus a list of the assets worth keeping. The old site is the content authority, not the design authority. The harvest is raw material of the audit and lands in `02-immersion/audit/content/`; it is never edited afterwards.

## 1. Map the site

1. Fetch `/sitemap.xml` (and `/robots.txt` for its sitemap pointer) with the web-fetch tool. If there is none, fetch the homepage and collect navigation and footer links; follow internal links one level down.
2. Write the page list into `06-expression/website/content/sitemap.md`: old path, page title, planned new path (or "drop"), copy owner. Group legal pages, CMS-like items and landing pages separately. CMS-like content (customer stories, jobs, posts) is harvested as one representative item plus a count.
3. Ask before harvesting more than ~30 pages. Large blogs are exported later from the CMS, not crawled.

## 2. Harvest each page

For each page in the list, fetch it and write `02-immersion/audit/content/<slug>.md`:

- Front matter: source URL, harvest date, page title, meta description.
- Body in the copy format defined in `06-expression/website/content/sitemap.md`: `EYEBROW`, `###` section headline, **bold** title, **Button:** label → target, 🖼 with the image alt or a short description, tables for pricing and specs.
- Keep headings, lists and CTAs in reading order. Drop navigation, cookie banners and footers; harvest the footer once into `02-immersion/audit/content/_footer.md`.
- Do not rewrite. The original language stays; add a one-line English note on top when the page is not in English.
- Numbers, claims, customer names and quotes go additionally into `02-immersion/audit/content/_claims.md` with their page. Every one of them needs confirmation before it reappears on the new site: add them to `TODO.md` § Client owes under "Final metrics and claims".

When a page only renders with JavaScript, use the browser tools: open the page, read the page text, and take one full-page screenshot into `02-immersion/audit/content/screens/<slug>.png` (git-ignored) for layout memory.

## 3. Assets worth keeping

List into `02-immersion/audit/content/_assets.md`: logo files with their URL, customer logos, photos that look like real customer scenes, videos, PDFs. Mark each `keep / replace / ask`. Download nothing without asking; present the list and let the user confirm what to pull into `05-system/assets/` (logos into `05-system/logo/`).

## 4. Hand over

- `06-expression/website/content/sitemap.md` filled with the old → new mapping and copy status "harvested".
- `06-expression/website/content/pages/` gets a file per new page only when copy work starts; each begins as a copy from `02-immersion/audit/content/`.
- Log in `02-immersion/sources.md` § Extraction log what was harvested, how many pages, what was skipped.
