# Extracting the brand

Goal: the brand as data. Two canonical files come out of this step, plus the evidence:

- `05-system/tokens/tokens.json` — every value (colour, type, space, radius, motion) in W3C DTCG format. Values live here and nowhere else.
- `DESIGN.md` at the project root — intent, rules, do and don't, naming the tokens from `tokens.json` instead of repeating their values.
- `05-system/exports/` — screenshots, pattern data and anything else the values were read from.

Read, don't invent. Every value in `tokens.json` and every rule in `DESIGN.md` traces to a source or to a decision the user made.

## From Figma (preferred)

Use the Figma MCP tools. Work from the file key and node ids in `02-immersion/sources.md`.

1. **Overview:** `get_metadata` without a node id lists the pages; then `get_metadata` on the brand page to find the "final direction" / "identity" frames.
2. **Screenshot the direction frame** (`get_screenshot`, maxDimension 1600) and save it to `05-system/exports/`. This is the taste reference; keep it open while writing the attitude section.
3. **Tokens and type:** `get_variable_defs` on the direction frame for colours and type variables; `get_design_context` on a type-specimen frame for sizes, weights, tracking, line heights. Record fonts and whether they are trial cuts.
4. **Motifs:** for each pattern frame, `get_screenshot` plus `get_metadata`. If the pattern is built from many vectors (dashes, dots), keep the metadata dump and run `05-system/exports/hatch-extract.py` to embed the exact geometry in the component. Never approximate a brand pattern procedurally when the data is available.
5. **Layout references:** wireframe pages give container width, gutters, section rhythm, and which sections exist. Record the section list in `06-expression/website/content/sitemap.md`.
6. Note explicit rules written in the file (e.g. "orange only as accent", "serif sparingly") verbatim into the rules lists of `DESIGN.md`.

## From a website

Use WebFetch for structure and copy, and screenshots (Chrome tools or the Framer screenshot query) for looks. Extract: colours actually used on large surfaces vs. accents, type scale, spacing rhythm, motif vocabulary, imagery style. Treat the old site as content, not as design authority, unless the user says otherwise.

## From a brand book (PDF)

Read the PDF pages. Pull colour values, type specimens, logo rules, imagery rules, and any tone-of-voice section into the attitude paragraph.

## Writing tokens.json

W3C Design Tokens (DTCG) format: groups nest, each token has `$value` and `$type`, references use `{group.token}`. Name tokens as `DESIGN.md` names them (`color.paper`, `typography.display-h1`, `space.section`, `radius.contained`, `motion.duration-state`). Put the source of a value in `$description` when it is not obvious.

```json
{
  "color": {
    "$type": "color",
    "paper":  { "$value": "#FFFFFF", "$description": "Figma Brand Identity 285:12" },
    "accent": { "$value": "#FF5A1F" }
  },
  "space": {
    "$type": "dimension",
    "section": { "$value": { "value": 144, "unit": "px" } }
  },
  "motion": {
    "ease-out":       { "$type": "cubicBezier", "$value": [0.16, 1, 0.3, 1] },
    "duration-state": { "$type": "duration", "$value": { "value": 240, "unit": "ms" } }
  }
}
```

Leave a value out rather than guessing it; list the missing token in `TODO.md`. `tokens.css` and `tailwind.css` in `05-system/tokens/` are derived from this file and are regenerated, never hand-edited: run `python3 ~/dev/brand-system-engine/skills/handover/scripts/build-tokens.py <project>` after every change to `tokens.json`. It also validates the file (unknown or circular references, missing `$type`).

## Decisions the source cannot make (ask before finalising)

1. Page canvas colour vs. surface colour (e.g. white canvas, cream only for cards).
2. Where the display/serif face is allowed (once per screen? headlines only?).
3. Radius policy (2 px everywhere contained, or 0).
4. Which motif gets which job, and the cap on motifs per site.
5. Metric typeface (tabular, which cut) and whether weights exist in the project.
6. Photo policy: real customer imagery, stock allowed, never the same photo twice.

Ask these in one question tool call, with recommendations marked.

## Output

- `05-system/tokens/tokens.json` filled; `DESIGN.md` filled and naming those tokens; unknowns left as `_[…]_` and listed in `TODO.md`.
- `05-system/exports/`: screenshots and pattern data; the extraction log in `02-immersion/sources.md` § Extraction log.
- The answers to the decisions above as rows in `protocol/decisions.md`, with a log entry in `protocol/log/` for the session they were made in.
- Memory: one project memory note with file keys, node ids and the client contact who owns copy.
