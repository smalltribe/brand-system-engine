# Notion markers for image pairs, moodboard and term chips

The client portal reads the Notion page and turns questions into inputs. Plain questions (bold paragraph, hint, choices, scale) need nothing special. Three kinds need a marker line so they show up as image pairs, a moodboard or term chips. Without the marker (or without the blocks below it) the question stays free text.

Structure: a question is a paragraph that starts bold. Right after it comes the **marker** as its own gray paragraph. The rest of the line is the hint for the client. The number in brackets is optional.

| Marker | Becomes | Blocks below it |
|---|---|---|
| `Bildpaare: <hint>` | this-or-that pairs | per pair a heading 3 (theme), then a bullet `A ↔ B` |
| `Moodboard (bis 3): <hint>` | moodboard, pick up to 3 | heading 3 per group, then image blocks with a caption |
| `Begriffe (bis 5): <hint>` | term chips, up to 5 | one bullet per suggested term (optional) |

English works too: `Image pairs:`, `Moodboard (up to 3):`, `Terms (up to 5):`.

## Example (invented brand)

```text
**This or that?** 🟡
Bildpaare: One pick per pair, go with your gut.                   <- gray
### Presence
- Calm and assured ↔ Loud and bold
### Attitude
- Established ↔ Fresh and playful (verspielt)

**Which directions speak to you?** 🟡
Moodboard (bis 3): Pick up to three, it is about feeling.          <- gray
### Calm and reduced
[external image]  caption: Lots of air, fine serif · Example Brand (link to the source page)
[external image]  ...
### Loud and confident
[external image]  ...

**Which three to five adjectives describe the brand you want?**
Begriffe (bis 5): Add a limit, for example "bold, but not loud".   <- gray
- Bold
- Calm
```

## Rules

- **Pairs without images.** One bullet per pair, separated by `↔` (also `|` or `vs`). When a side matches a built-in drawing, the portal shows it. Keys: `ruhig`, `laut`, `serioes`, `verspielt`, `weich`, `kantig`, `editorial`, `technisch`, `daten`, `menschen`. A side matches by its whole label, else its first word, else a `(key)` at the end, for example `Established ↔ Fresh and playful (verspielt)`. No match shows the label only. With image blocks instead of bullets, two images in a row make a pair (left, right).
- **Theme.** The heading 3 right before a pair is its theme; in a moodboard it is the group of the images below it.
- **Moodboard images.** External images (URL as is) or Notion files. Notion files expire after about an hour, but st-ops re-reads the page on every load, so the URL is fresh. The caption holds the title; a link inside it is the source (link text = name), for example `Lots of air, fine serif · Example Brand`.
- **Terms.** Without bullets the client gets an empty chip field; with bullets, suggested terms to tap.
- **Marker line.** Gray or italic, otherwise it is not recognised. Without a full pair, an image or the marker the question stays free text.
- **Placement.** Put the questions in their chapter (heading 2), before "Antworten aus dem Portal". After creating the page, check in the portal that the question shows as pairs, moodboard or chips.
- **Source of the rules.** `cloud/app/fragebogen_modell.py` and `portal/PORTAL.md` § Fragebogen in the st-ops repo.
