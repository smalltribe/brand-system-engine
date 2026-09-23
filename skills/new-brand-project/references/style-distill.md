# Distilling style references

Goal: turn a set of URLs and images into a short, sourced brief, `02-immersion/references/distill.md`, that `DESIGN.md` § 1 (attitude and rules) and § 4 (layout, motion) can cite. References inform rhythm and attitude; nothing gets copied.

## Inputs

- `02-immersion/references/references.md` — URL table, image notes, anti-references
- `02-immersion/references/images/` — screenshots, photos, PDF pages dropped by the user
- Anything said in the onboarding question ("like X, not like Y")

If the folder is empty and no URLs were given, skip this step and note it in `TODO.md` under Open questions.

## 1. Capture

For each URL:

1. Fetch the page with the web-fetch tool for structure: section order, headline pattern, CTA wording, nav and footer contents.
2. Open it in the browser tools at 1440 px wide. Take a full-page screenshot of the homepage and one inner page into `02-immersion/references/captures/<site>-home.png` and `<site>-inner.png`. Scroll once and note the motion: reveal style, hover behaviour, anything continuous.
3. Read exposed CSS custom properties when the main stylesheet is fetchable (look for `--` tokens): fonts, base colours, radius, container width.

For each image: read it with the image-reading tool; note what it shows and which dimensions below it speaks to.

Capture all references before judging any. Ten sites take roughly 40 minutes; say so before starting.

## 2. Score every reference on the same dimensions

One card per reference in `distill.md`:

| Dimension | What to record |
|---|---|
| Canvas & surfaces | page background; whether surfaces are set off by colour, borders or nothing |
| Type | display face and body face, contrast between them, H1-to-body ratio, case, tracking |
| Density | container width, section rhythm (tight / airy), text per screen |
| Grid & alignment | columns, left-aligned vs centred titles, how images relate to text |
| Colour use | how much colour, where the accent appears, whether accents are ever fills |
| Motifs | patterns, textures, illustrations, icons; how many distinct ones |
| Motion | reveals, hovers, continuous elements, speed; anything that feels heavy |
| Imagery | photography style, product UI, illustration, 3D; real vs stock |
| Nav & footer | structure, height, what they do differently |
| Take | one line: what this reference is here for |
| Leave | one line: what not to bring over |

## 3. Synthesise

The head of `distill.md`, written after all cards exist:

1. **Common ground** — three to five traits most references share. Candidate rules for `DESIGN.md` § 1.
2. **Tensions** — where references disagree (airy vs dense, serif vs none, motion-heavy vs still). Each tension is a decision for the user; ask them together with the decisions in `references/extract.md`, in one question-tool call.
3. **Palette of moves** — six to ten concrete moves worth using, each with the reference that shows it (e.g. "metric with label above and description right, see `linear-inner.png`"). Describe the principle, not the pixels.
4. **Not this** — what the set rules out, including the anti-references.
5. **Attitude in three sentences** — a first draft for `DESIGN.md` § 1, from the references and the client's own words.

## 4. Feed forward

- `DESIGN.md` § 1 rules cite `distill.md` items by number.
- Layout and motion values in § 4 cite the reference they came from when they are not from the brand file.
- Precedence: brand file beats references on colour, type and motifs; references beat the old website on everything visual.
- Log in `02-immersion/sources.md` § Extraction log: how many URLs and images, date, where the distillate lives.
