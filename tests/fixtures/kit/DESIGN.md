# Acme — Design System

Last updated: 01.12.2026 · The brand system for agents.

- **Briefing:** `01-discovery/briefing.md`
- Open items: see `TODO.md`. Decisions: `protocol/decisions.md`.

---

## 1. Attitude

Acme is for plant managers who distrust software. It must feel calm and exact, never playful.

1. Calm by default: white space and thin rules, colour is the exception (D-002).
2. Outcome before feature.

---

## 2. Colour

Values in `tokens.json` → `color.*`. Never hard-code a colour.

| Token | tokens.json | Role |
|---|---|---|
| **Paper** | `color.paper` | Page canvas |
| **Accent** | `color.accent` | Action and result only |

### Colour rules

- The accent is never a surface fill (D-001).
- Body copy is `color.muted-ink`, never pure Ink.

---

## 3. Typography

Values in `tokens.json` → `typography.*`.

| Preset | tokens.json | Use |
|---|---|---|
| `Display/H1` | `typography.display-h1` | Page titles |
| `Body/Default` | `typography.body` | Running text |

### Type rules

- Headlines are never all-caps and always left-aligned.
- Fonts: Acme Serif and Acme Sans are licensed for web only; files are served by the foundry, not in this kit. Fallback stacks are in `font.display` and `font.body`.
- Mobile sizes: below `breakpoint.tablet`, `Display/H1` is set in half its size; there is no separate mobile preset.

---

## 4. Layout & grid

- **Container:** `space.container` max width, `space.gutter` side padding.
- **Radius:** `radius.contained` on contained surfaces; bands square.

### Motion

- Default curve `motion.ease-out`; state changes `motion.duration-state`.
- Reveals play once.

---

## 5. Motifs

- The hatch pattern marks results, one per screen. Files in `05-system/assets/motifs/`.

---

## 6. Components

- **Primary Button** — `color.ink` fill, `color.paper` label in `typography.body`, `radius.contained`. Hover: `color.accent` border. Focus: 2 px `color.accent` outline. Disabled: `color.rule` fill. One primary button per screen.
- **Header** — logo left, at most four links right, one `color.rule` line below.

---

## 7. Checklist (grep-able rules)

- [ ] No raw values in the build
- [ ] Accent never a fill
