#!/usr/bin/env python3
"""Build the brand kit in 07-handover/<slug>-brand-kit/ from the project folder.

    build-kit.py <project folder> [--final] [--zip] [--check]

The kit is derived only: it is wiped and rebuilt on every run, never edited by hand.
Sources: DESIGN.md, 05-system/tokens/tokens.json, 02-immersion/foundation.md,
protocol/decisions.md, 02-immersion/references/distill.md, 05-system/logo/, 05-system/assets/.

Default is a draft build: it always writes the kit and reports what is still open.
--final  exit 1 (and mark the kit draft) unless there are no errors and no open placeholders
--zip    also write 07-handover/<slug>-brand-kit.zip (final kits that passed the kit-test gate)
--untested  with --zip: zip although the kit-test gate is open (recorded in kit.json)
--check  write nothing; exit 1 when the kit is missing or older than its sources
"""
import argparse
import datetime
import hashlib
import importlib.util
import json
import pathlib
import re
import shutil
import subprocess
import sys
import zipfile

HERE = pathlib.Path(__file__).resolve().parent
ASSETS = HERE.parent / "assets"
KIT_TEST = HERE.parent.parent / "kit-test" / "scripts" / "kit-test.py"
MAX_ASSET_BYTES = 5 * 1024 * 1024
SOURCES = ["DESIGN.md", "05-system/tokens/tokens.json", "02-immersion/foundation.md",
           "protocol/decisions.md", "02-immersion/references/distill.md", "05-system/use.md"]

_spec = importlib.util.spec_from_file_location("build_tokens", HERE / "build-tokens.py")
bt = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(bt)

PLACEHOLDER = re.compile(r"_\[[^\]]*\]_")
HEXCOLOUR = re.compile(r"(?<![\w&])#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b")
DECISION_ID = re.compile(r"\bD-\d+\b")
BACKTICK = re.compile(r"`([^`\n]+)`")
TOKEN_REF = re.compile(r"^([a-zA-Z][\w-]*)\.([\w*.-]+)$")
FILE_EXT = re.compile(r"\.(md|json|css|svg|png|jpe?g|tsx?|jsx?|html|py|sh|zip|pdf|mp4)$", re.I)
INTERNAL = re.compile(r"`((?:0[1-7]-[a-z]+|protocol|\.engine)/[^`\n]*|TODO\.md|project\.json|DESIGN\.md)`")
BULLET = re.compile(r"^\s*(?:[-*]|\d+\.)\s+(?!\[[ x]\])")

# (topic id, title, file, keywords in the DESIGN.md heading, token groups shown in the file)
TOPICS = [
    ("attitude", "Attitude", "brand/visual/attitude.md", ("attitude", "principle"), ()),
    ("color", "Colour", "brand/visual/color.md", ("colour", "color"), ("color", "colour")),
    ("typography", "Typography", "brand/visual/typography.md", ("typograph",), ("typography", "font", "fontFamily", "fontWeight")),
    ("layout", "Layout", "brand/visual/layout.md", ("layout", "grid", "spacing"), ("space", "spacing", "size", "radius", "radii", "breakpoint", "breakpoints")),
    ("motion", "Motion", "brand/visual/motion.md", ("motion", "animation"), ("motion", "duration", "ease", "easing")),
    ("motifs", "Motifs and imagery", "brand/visual/motifs.md", ("motif", "imagery", "graphic"), ()),
    ("components", "Components", "brand/visual/components.md", ("component",), ()),
    ("checklist", "Checklist", "brand/visual/checklist.md", ("checklist",), ()),
]
VOICE_WORDS = ("voice", "tone", "vocabulary", "approved", "messaging", "wording")
AUDIENCE_WORDS = ("audience",)
DROP_FOUNDATION = ("open question",)

# Project paths that have a home in the kit.
REWRITE = [
    ("05-system/tokens/", "tokens/"),
    ("05-system/logo/", "logo/"),
    ("05-system/assets/", "assets/"),
    ("protocol/decisions.md", "brand/decisions.md"),
    ("02-immersion/foundation.md", "brand/verbal/positioning.md"),
    ("05-system/use.md", "brand/use.md"),
    ("01-discovery/questionnaire.md", "the client questionnaire"),
    ("02-immersion/references/distill.md", "brand/visual/references.md"),
]


class KitError(Exception):
    pass


def sha(path):
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


def source_hashes(project):
    return {s: sha(project / s) for s in SOURCES if (project / s).is_file()}


def slugify(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "section"


def split_sections(text, level=2):
    """[(title, body, first line number)] for headings of the given level; the preamble has title None."""
    mark = "#" * level + " "
    sections, title, buf, start, fence = [], None, [], 1, False
    for i, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith("```"):
            fence = not fence
        if not fence and line.startswith(mark):
            sections.append((title, "\n".join(buf).strip("\n"), start))
            title, buf, start = line[len(mark):].strip(), [], i
        else:
            buf.append(line)
    sections.append((title, "\n".join(buf).strip("\n"), start))
    return sections


def clean_title(title):
    return re.sub(r"^\d+\.\s*", "", title).strip()


def topic_for(title):
    low = clean_title(title).lower()
    for tid, _, _, words, _ in TOPICS:
        if any(w in low for w in words):
            return tid
    return None


def trim(body):
    """Drop horizontal rules and surrounding blank lines."""
    lines = [l for l in body.splitlines() if l.strip() != "---"]
    return "\n".join(lines).strip("\n")


def rewrite_paths(text, kit_has):
    for old, new in REWRITE:
        if new.endswith(".md") and new not in kit_has:
            continue
        text = text.replace(old, new)
    return text


def parse_decisions(path):
    rows = []
    if not path.is_file():
        return rows
    for line in path.read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 5 and re.fullmatch(r"D-\d+", cells[0]):
            rows.append({"id": cells[0], "date": cells[1], "decision": cells[3], "why": cells[4]})
    return rows


def token_table(tokens, groups):
    rows = []
    for name, tok in tokens.items():
        if tok["path"][0] not in groups:
            continue
        value, ttype = bt.resolve(tokens, name)
        flat = list(bt.flatten(tok["path"], value, ttype, tokens, alias=False))
        if len(flat) == 1:
            shown = flat[0][1]
        else:
            shown = "; ".join(f"{bt.kebab(p[-1])} {v}" for p, v in flat)
        rows.append(f"| `{name}` | `{bt.var_name(tok['path'])}{'-*' if len(flat) > 1 else ''}` | {shown} | {tok['description']} |")
    if not rows:
        return ""
    return "\n".join(["| Token | CSS variable | Value | Note |", "|---|---|---|---|"] + rows)


# The open DESIGN.md format (github.com/google-labs-code/design.md, version alpha):
# tokens in YAML front matter, prose in fixed `##` sections. (kit file, heading) in the format's order,
# then the kit's other guidance under headings the format keeps as they are.
DESIGN_MD_SECTIONS = [
    ("brand/visual/attitude.md", "Overview"), ("brand/visual/color.md", "Colors"),
    ("brand/visual/typography.md", "Typography"), ("brand/visual/layout.md", "Layout"),
    ("brand/visual/motion.md", "Motion & Micro-interaction"),
    ("brand/verbal/voice-and-tone.md", "Voice & Content Strategy"),
    ("brand/visual/components.md", "Components"), ("brand/visual/checklist.md", "Do's and Don'ts"),
]
DESIGN_MD_MORE = [("brand/visual/motifs.md", "Motifs and imagery"), ("brand/verbal/positioning.md", "Positioning"),
                  ("brand/verbal/audiences.md", "Audiences"), ("brand/use.md", "How the brand is used")]
DESIGN_MD_UNITS = ("px", "em", "rem")


def design_md(name, tokens, files, logo_usage=None):
    """The kit as one DESIGN.md file. Returns (text, [token names the format cannot hold])."""
    left_out = []

    def deref(v):
        m = re.fullmatch(r"\{([^}]+)\}", v) if isinstance(v, str) else None
        return deref(bt.resolve(tokens, m.group(1))[0]) if m else v

    def dim(v, units=DESIGN_MD_UNITS):
        v = deref(v)
        if bt.is_dimension(v) and v["unit"] in units:
            return f"{bt.fmt_num(v['value'])}{v['unit']}"
        return None

    def key(tok):
        return bt.kebab("-".join(tok["path"][1:]) or tok["path"][0])

    def q(s):
        return json.dumps(str(s), ensure_ascii=False)

    groups = {"colors": [], "typography": [], "rounded": [], "spacing": [], "motion": []}
    for tname, tok in tokens.items():
        value, ttype = bt.resolve(tokens, tname)
        head = tok["path"][0]
        if ttype == "color":
            colour = value.get("hex") if isinstance(value, dict) else value
            if isinstance(colour, str):
                groups["colors"].append(f"  {key(tok)}: {q(colour)}")
            else:
                left_out.append(tname)
        elif ttype == "typography" and isinstance(value, dict):
            props = []
            family = deref(value.get("fontFamily"))
            if family:
                props.append(f"    fontFamily: {q(', '.join(family) if isinstance(family, list) else family)}")
            if dim(value.get("fontSize")):
                props.append(f"    fontSize: {dim(value['fontSize'])}")
            weight = deref(value.get("fontWeight"))
            if isinstance(weight, (int, float)) and not isinstance(weight, bool):
                props.append(f"    fontWeight: {bt.fmt_num(weight)}")
            lh = deref(value.get("lineHeight"))
            if isinstance(lh, (int, float)) and not isinstance(lh, bool):
                props.append(f"    lineHeight: {bt.fmt_num(lh)}")
            elif dim(lh):
                props.append(f"    lineHeight: {dim(lh)}")
            if dim(value.get("letterSpacing")):
                props.append(f"    letterSpacing: {dim(value['letterSpacing'])}")
            if props:
                groups["typography"].append(f"  {key(tok)}:\n" + "\n".join(props))
            else:
                left_out.append(tname)
        elif ttype == "dimension" and head in ("radius", "radii", "rounded"):
            groups["rounded"].append(f"  {key(tok)}: {dim(value)}") if dim(value) else left_out.append(tname)
        elif ttype == "dimension" and head in ("space", "spacing"):
            groups["spacing"].append(f"  {key(tok)}: {dim(value)}") if dim(value) else left_out.append(tname)
        elif ttype == "duration":
            d = dim(value, ("ms",))
            groups["motion"].append(f"  {key(tok)}:\n    duration: {d}") if d else left_out.append(tname)
        elif ttype == "cubicBezier" and isinstance(value, list):
            curve = "cubic-bezier(" + ", ".join(bt.fmt_num(n) for n in value) + ")"
            groups["motion"].append(f"  {key(tok)}:\n    timingFunction: {q(curve)}")
        elif ttype != "fontFamily":  # font families live inside the typography entries
            left_out.append(tname)

    front = ["---", "version: alpha", f"name: {q(name)}"]
    for group, lines in groups.items():
        if lines:
            front += [f"{group}:"] + lines
    front.append("---")

    def section(path, heading):
        if path not in files:
            return None
        body = files[path].split("\n", 1)[1] if files[path].startswith("# ") else files[path]
        body = re.sub(r"(?m)^(#{2,5}) ", lambda m: m.group(1) + "# ", body)  # one `##` per section in this format
        return f"## {heading}\n\n{trim(body)}"

    parts = [s for s in (section(p, h) for p, h in DESIGN_MD_SECTIONS) if s]
    known = {p for p, _ in DESIGN_MD_SECTIONS + DESIGN_MD_MORE}
    more = DESIGN_MD_MORE + [(p, files[p].split("\n", 1)[0].split(": ", 1)[-1].lstrip("# "))
                             for p in sorted(files) if p.startswith("brand/visual/") and p not in known
                             and p != "brand/visual/references.md"]
    parts += [s for s in (section(p, h) for p, h in more) if s]
    if logo_usage:
        body = re.sub(r"(?m)^(#{2,5}) ", lambda m: m.group(1) + "# ", logo_usage.split("\n", 1)[1] if logo_usage.startswith("# ") else logo_usage)
        parts.append(f"## Logo\n\n{trim(body)}")
    intro = (f"# {name}\n\nThe {name} brand kit as one file in the open DESIGN.md format, for tools that read it. "
             "Generated from the kit; the kit folder is the full source, with `brand/decisions.md`, `logo/` and `assets/`. "
             "The prose names tokens as `tokens/tokens.json` does (`color.accent`); the front matter lists the same "
             "tokens under this format's keys (`colors.accent`).")
    return "\n".join(front) + "\n\n" + intro + "\n\n" + "\n\n".join(parts) + "\n", left_out


def lint_source(path, rel, included, tokens, decisions, report):
    """Scan the lines of a source file that end up in the kit."""
    groups = {t["path"][0] for t in tokens.values()}
    names = set(tokens)
    known_ids = {d["id"] for d in decisions}
    title, fence = None, False
    for i, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if line.lstrip().startswith("```"):
            fence = not fence
        if not fence and line.startswith("## "):
            title = line[3:].strip()
            continue
        if title is None or not included(title):
            continue
        where = f"{rel}:{i}"
        for m in PLACEHOLDER.finditer(line):
            report["open"].append(f"{where} placeholder {m.group(0)}")
        for m in HEXCOLOUR.finditer(line):
            report["errors"].append(f"{where} raw colour {m.group(0)}: values live in tokens.json, name the token instead")
        for m in DECISION_ID.finditer(line):
            if m.group(0) not in known_ids:
                report["errors"].append(f"{where} cites {m.group(0)}, which is not in protocol/decisions.md")
        for m in BACKTICK.finditer(line):
            ref = m.group(1).strip()
            r = TOKEN_REF.match(ref)
            if not r or r.group(1) not in groups or FILE_EXT.search(ref):
                continue
            stem = ref.rstrip("*").rstrip(".")
            if stem in names or any(n.startswith(stem + ".") for n in names):
                continue
            report["errors"].append(f"{where} names token `{ref}`, which is not in tokens.json")
        if BULLET.match(line) and not clean_title(title).lower().startswith("checklist"):
            report["rules"] += 1
            if DECISION_ID.search(line):
                report["reasoned"] += 1


def render(template, **values):
    text = (ASSETS / template).read_text(encoding="utf-8")
    for key, value in values.items():
        text = text.replace("{{" + key + "}}", value)
    return text


def build(project, final=False):
    pj_path = project / "project.json"
    if not pj_path.is_file():
        raise KitError(f"{pj_path}: not found (run inside a v2 project folder)")
    pj = json.loads(pj_path.read_text(encoding="utf-8"))
    if pj.get("schema") != 2 or "phases" not in pj:
        raise KitError("project.json is not schema 2: migrate the project to v2 first")
    slug, name = pj["slug"], pj["name"]
    design, tokens_path = project / "DESIGN.md", project / "05-system/tokens/tokens.json"
    for need in (design, tokens_path):
        if not need.is_file():
            raise KitError(f"{need.relative_to(project)}: missing, the kit has nothing to build from")
    try:
        token_files, tokens = bt.build(tokens_path)
    except bt.TokenError as e:
        raise KitError(f"tokens.json invalid:\n{e}")

    report = {"errors": [], "warnings": [], "open": [], "rules": 0, "reasoned": 0}
    decisions = parse_decisions(project / "protocol/decisions.md")
    by_id = {d["id"]: d for d in decisions}
    files = {}  # kit-relative path → text

    # --- visual: DESIGN.md split by topic
    bodies, extra = {}, []
    for title, body, _ in split_sections(design.read_text(encoding="utf-8")):
        if title is None:
            continue
        tid = topic_for(title)
        subs = split_sections(body, level=3)
        kept = [subs[0][1]] if subs[0][1] else []
        for sub_title, sub_body, _ in subs[1:]:
            if tid != "motion" and topic_for(sub_title) == "motion":
                bodies.setdefault("motion", []).append(trim(sub_body))
            else:
                kept.append(f"### {sub_title}\n\n{sub_body}")
        text = trim("\n\n".join(kept))
        if tid:
            bodies.setdefault(tid, []).append(text)
        else:
            extra.append((clean_title(title), text))
    topic_files = {}
    for tid, label, path, _, groups in TOPICS:
        if tid in bodies:
            topic_files[tid] = (label, path, "\n\n".join(b for b in bodies[tid] if b), groups)
    for title, text in extra:
        topic_files[slugify(title)] = (title, f"brand/visual/{slugify(title)}.md", text, ())

    # --- verbal: foundation.md split into positioning and voice
    foundation = project / "02-immersion/foundation.md"
    verbal = {"brand/verbal/positioning.md": [], "brand/verbal/voice-and-tone.md": [], "brand/verbal/audiences.md": []}
    if foundation.is_file():
        for title, body, _ in split_sections(foundation.read_text(encoding="utf-8")):
            if title is None or any(w in title.lower() for w in DROP_FOUNDATION) or not trim(body):
                continue
            low = title.lower()
            target = ("brand/verbal/audiences.md" if any(w in low for w in AUDIENCE_WORDS)
                      else "brand/verbal/voice-and-tone.md" if any(w in low for w in VOICE_WORDS)
                      else "brand/verbal/positioning.md")
            verbal[target].append(f"## {title}\n\n{trim(body)}")
    else:
        report["warnings"].append("02-immersion/foundation.md missing: the kit has no verbal guidance")

    distill = project / "02-immersion/references/distill.md"
    kit_has = {p for _, p, _, _ in topic_files.values()} | {p for p, parts in verbal.items() if parts}
    if decisions:
        kit_has.add("brand/decisions.md")
    if distill.is_file():
        kit_has.add("brand/visual/references.md")
    use = project / "05-system/use.md"
    if use.is_file():
        kit_has.add("brand/use.md")

    def why_block(text):
        cited = sorted(set(DECISION_ID.findall(text)), key=lambda d: int(d[2:]))
        lines = [f"- **{d}** {by_id[d]['decision']}. Why: {by_id[d]['why']}" for d in cited if d in by_id]
        return "\n\n## Why\n\nThe decisions cited above, from `brand/decisions.md`.\n\n" + "\n".join(lines) if lines else ""

    for tid, (label, path, text, groups) in topic_files.items():
        text = rewrite_paths(text, kit_has)
        out = f"# {name}: {label}\n\n{text}"
        table = token_table(tokens, groups) if groups else ""
        if table:
            out += "\n\n## Values\n\nGenerated from `tokens/tokens.json`. Use the CSS variable, never the raw value.\n\n" + table
        elif groups and tid in ("color", "typography"):
            report["warnings"].append(f"tokens.json has no {' / '.join(groups[:2])} tokens for {path}")
        files[path] = out + why_block(text) + "\n"
    titles = {"brand/verbal/positioning.md": "Positioning", "brand/verbal/voice-and-tone.md": "Voice and tone",
              "brand/verbal/audiences.md": "Audiences"}
    for path, parts in verbal.items():
        if parts:
            text = rewrite_paths("\n\n".join(parts), kit_has)
            files[path] = f"# {name}: {titles[path]}\n\n{text}{why_block(text)}\n"
    if distill.is_file():
        files["brand/visual/references.md"] = rewrite_paths(distill.read_text(encoding="utf-8"), kit_has)
    if use.is_file():
        body = "\n".join(l for l in use.read_text(encoding="utf-8").splitlines()
                         if not l.startswith("# ") and not l.startswith("Ships in the brand kit"))
        files["brand/use.md"] = f"# {name}: how the brand is used\n\n{rewrite_paths(trim(body), kit_has)}\n"
        lint_source(use, "05-system/use.md", lambda t: True, tokens, decisions, report)
    else:
        report["errors" if final else "warnings"].append(
            "05-system/use.md missing: which rule wins, what an agent makes alone, who the steward is")
    if foundation.is_file() and not verbal["brand/verbal/audiences.md"]:
        report["warnings"].append("02-immersion/foundation.md has no Audiences section: an agent cannot tell who the work is for")
    if decisions:
        rows = [f"| {d['id']} | {d['date']} | {d['decision']} | {d['why']} |" for d in decisions]
        files["brand/decisions.md"] = (
            f"# {name}: decisions\n\nWhy the system is the way it is. When a rule does not cover a case, "
            "decide in the spirit of the nearest decision here and say which one you followed.\n\n"
            "| ID | Date | Decision | Why |\n|---|---|---|---|\n" + "\n".join(rows) + "\n")
    else:
        report["warnings"].append("protocol/decisions.md has no decisions: the kit records no reasons")

    # --- lint the sources line by line
    lint_source(design, "DESIGN.md", lambda t: True, tokens, decisions, report)
    if foundation.is_file():
        lint_source(foundation, "02-immersion/foundation.md",
                    lambda t: not any(w in t.lower() for w in DROP_FOUNDATION), tokens, decisions, report)
    for path, text in files.items():
        for m in INTERNAL.finditer(text):
            report["warnings"].append(f"{path} points at `{m.group(1)}`, which is not in the kit")

    # --- tokens, logo, assets
    files["tokens/tokens.json"] = tokens_path.read_text(encoding="utf-8")
    for fname, content in token_files.items():
        files["tokens/" + fname] = content
    binaries, skipped = [], []
    for src_dir, dest in (("05-system/logo", "logo"), ("05-system/assets/icons", "assets/icons"),
                          ("05-system/assets/motifs", "assets/motifs"), ("05-system/assets/fonts", "assets/fonts")):
        root = project / src_dir
        for f in sorted(root.rglob("*")) if root.is_dir() else []:
            if not f.is_file() or f.name in (".keep", ".DS_Store"):
                continue
            rel = f"{dest}/{f.relative_to(root).as_posix()}"
            if f.stat().st_size > MAX_ASSET_BYTES:
                skipped.append(rel)
            else:
                binaries.append((f, rel))
    if skipped:
        report["warnings"].append(f"{len(skipped)} file(s) over 5 MB left out (hand over via Drive): " + ", ".join(skipped))
    has_logo = any(rel.startswith("logo/") and rel != "logo/usage.md" for _, rel in binaries)
    if final and not has_logo:
        report["errors"].append("05-system/logo/ is empty: a final kit needs the logo files")
    usage = project / "05-system/logo/usage.md"
    if usage.is_file():
        for i, line in enumerate(usage.read_text(encoding="utf-8").splitlines(), 1):
            for m in PLACEHOLDER.finditer(line):
                report["open"].append(f"05-system/logo/usage.md:{i} placeholder {m.group(0)}")
    else:
        report["errors" if final else "warnings"].append(
            "05-system/logo/usage.md missing: sizes, clear space, allowed grounds, what never to do")
    shipped = set(files) | {rel for _, rel in binaries}
    for path, text in files.items():
        for m in re.finditer(r"`((?:logo|assets)/[^`\s]*)`", text):
            ref = m.group(1).rstrip("/")
            if not any(p == ref or p.startswith(ref + "/") for p in shipped):
                report["errors"].append(f"{path} points at `{m.group(1)}`, which has no files in the kit")
    for tid, label, _, _, _ in TOPICS:
        if tid not in topic_files:
            report["warnings"].append(f"DESIGN.md has no section for {label.lower()}: an agent will invent it")

    guide = (pj.get("links") or {}).get("guide") or ""
    if guide:
        files["guideline.md"] = f"# {name}: guideline\n\nThe digital brand guideline: {guide}\n"

    # --- README (routing), how-to-prompt, skill
    def row(task, *paths):
        have = [p for p in paths if p in files or any(rel.startswith(p) for _, rel in binaries)]
        return f"| {task} | {', '.join('`' + p + '`' for p in have)} |" if have else None

    logo_usage = "logo/usage.md" if any(rel == "logo/usage.md" for _, rel in binaries) else "logo/"
    routing = [r for r in (
        row("Any copy: headline, mail, post, UI text", "brand/verbal/voice-and-tone.md", "brand/verbal/positioning.md"),
        row("What the brand stands for", "brand/verbal/positioning.md"),
        row("Who the work is for and in which moment", "brand/verbal/audiences.md"),
        row("Two rules disagree; may I make this alone; who approves", "brand/use.md"),
        row("Anything with colour", "brand/visual/color.md"),
        row("Headlines, text styles, fonts", "brand/visual/typography.md"),
        row("A page, a section, spacing, radius", "brand/visual/layout.md"),
        row("Anything that moves", "brand/visual/motion.md"),
        row("Patterns, graphic elements, imagery", "brand/visual/motifs.md"),
        row("Buttons, header, footer, cards", "brand/visual/components.md"),
        row("Anything with the logo", logo_usage, "brand/visual/brandmark.md"),
        row("Values in code", "tokens/tokens.css", "tokens/tailwind.css", "tokens/tokens.json"),
        row("Before you hand anything over", "brand/visual/checklist.md"),
        row("Why a rule exists, or a case no rule covers", "brand/decisions.md"),
        row("The attitude behind the references", "brand/visual/references.md"),
    ) if r]
    for key, (label, path, _, _) in topic_files.items():
        if key not in {t[0] for t in TOPICS}:
            routing.append(f"| {label} | `{path}` |")
    first = "brand/visual/attitude.md" if "brand/visual/attitude.md" in files else sorted(files)[0]
    status = "final" if final and not report["errors"] and not report["open"] else "draft"
    today = datetime.date.today().isoformat()
    readme = render("kit-README.md", PROJECT=name, FIRST=first, ROUTING="\n".join(routing),
                    STATUS=status, DATE=today,
                    DRAFT_NOTE="" if status == "final" else "\n> Draft kit: some guidance is still open (marked `_[…]_`). Treat an open point as unanswered, not as freedom.\n")
    files["README.md"] = readme
    files["how-to-prompt.md"] = render("how-to-prompt.md", PROJECT=name, SLUG=slug)
    files["brief-template.md"] = render("brief-template.md", PROJECT=name)
    files["DESIGN.md"], left_out = design_md(name, tokens, files, usage.read_text(encoding="utf-8") if usage.is_file() else None)
    report["design_md_left_out"] = left_out
    skill_root = f"skill/{slug}-brand"
    for path in [p for p in files if p == "README.md" or p.startswith(("brand/", "tokens/"))]:
        files[f"{skill_root}/{path}"] = files[path]
    files[f"{skill_root}/SKILL.md"] = render("kit-SKILL.md", PROJECT=name, SLUG=slug, FIRST=first)

    for path in files:
        if not path.startswith("skill/"):
            for m in re.finditer(r"`((?:brand|tokens)/[\w./-]+\.(?:md|css|json))`", files[path]):
                if m.group(1) not in files:
                    report["errors"].append(f"{path} routes to `{m.group(1)}`, which the kit does not contain")

    report["status"] = "final" if final and not report["errors"] and not report["open"] else "draft"
    return {"slug": slug, "name": name, "files": files, "binaries": binaries, "report": report, "date": today}


def write(project, kit):
    out = project / "07-handover" / f"{kit['slug']}-brand-kit"
    if out.exists():
        if any(out.iterdir()) and not (out / "kit.json").is_file():
            raise KitError(f"{out} exists without a kit.json: not a built kit, refusing to replace it")
        shutil.rmtree(out)
    for rel, text in kit["files"].items():
        target = out / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text if text.endswith("\n") else text + "\n", encoding="utf-8")
    for src, rel in kit["binaries"]:
        target = out / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, target)
    r = kit["report"]
    commit = subprocess.run(["git", "-C", str(project), "rev-parse", "--short", "HEAD"],
                            capture_output=True, text=True).stdout.strip()
    manifest = {
        "schema": 1, "name": kit["name"], "slug": kit["slug"], "status": r["status"], "built": kit["date"],
        "source_commit": commit or None, "sources": source_hashes(project),
        "lint": {"errors": r["errors"], "open": r["open"], "warnings": r["warnings"],
                 "rules": r["rules"], "rules_with_reason": r["reasoned"]},
        "files": {p.relative_to(out).as_posix(): sha(p) for p in sorted(out.rglob("*")) if p.is_file()},
    }
    (out / "kit.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return out


def check(project):
    pj = json.loads((project / "project.json").read_text(encoding="utf-8"))
    manifest = project / "07-handover" / f"{pj['slug']}-brand-kit" / "kit.json"
    if not manifest.is_file():
        return None, "no kit built yet"
    data = json.loads(manifest.read_text(encoding="utf-8"))
    now = source_hashes(project)
    changed = sorted(s for s in set(now) | set(data.get("sources", {})) if now.get(s) != data.get("sources", {}).get(s))
    return data, ("sources changed since the kit was built: " + ", ".join(changed)) if changed else ""


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("project")
    ap.add_argument("--final", action="store_true")
    ap.add_argument("--zip", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--untested", action="store_true")
    args = ap.parse_args()
    project = pathlib.Path(args.project).resolve()
    try:
        if args.check:
            data, problem = check(project)
            if problem:
                print(f"✗ kit stale: {problem} (run build-kit.py)", file=sys.stderr)
                return 1
            print(f"✓ kit matches its sources ({data['status']}, built {data['built']})")
            return 0
        kit = build(project, final=args.final)
        out = write(project, kit)
    except (KitError, OSError, ValueError) as e:
        print(f"✗ {e}", file=sys.stderr)
        return 1
    r = kit["report"]
    print(f"✓ {r['status']} kit → {out.relative_to(project)} ({len(kit['files']) + len(kit['binaries'])} files)")
    print(f"  rules with a recorded reason: {r['reasoned']}/{r['rules']}")
    if r.get("design_md_left_out"):
        print(f"  DESIGN.md front matter leaves out {len(r['design_md_left_out'])} token(s) the format has no place for "
              f"(they stay in tokens/): {', '.join(r['design_md_left_out'])}")
    for label, key in (("error", "errors"), ("open", "open"), ("warning", "warnings")):
        for item in r[key]:
            print(f"  {label}: {item}")
    if args.final and r["status"] != "final":
        print(f"✗ not final: {len(r['errors'])} error(s), {len(r['open'])} open placeholder(s)", file=sys.stderr)
        return 1
    tested = KIT_TEST.is_file() and subprocess.run(
        [sys.executable, str(KIT_TEST), "gate", str(project)], capture_output=True).returncode == 0
    manifest = json.loads((out / "kit.json").read_text(encoding="utf-8"))
    manifest["tested"] = tested
    (out / "kit.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"  kit-test gate: {'passed' if tested else 'open'}")
    if args.zip:
        if r["status"] != "final":
            print("✗ --zip needs a final kit (add --final)", file=sys.stderr)
            return 1
        if not tested and not args.untested:
            print("✗ --zip needs the kit-test gate passed for this kit (kit-test.py gate), or --untested", file=sys.stderr)
            return 1
        zpath = out.parent / f"{out.name}.zip"
        with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
            for f in sorted(out.rglob("*")):
                if f.is_file():
                    z.write(f, f"{out.name}/{f.relative_to(out).as_posix()}")
        print(f"✓ {zpath.relative_to(project)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
