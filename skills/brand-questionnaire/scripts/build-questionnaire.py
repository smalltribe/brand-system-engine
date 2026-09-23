#!/usr/bin/env python3
"""Assemble, build and export a client questionnaire (project folder spec v2).

  init     --project NAME --modules core,website[,…] [--salutation …] [--return-by …] [--contact …]
           [--out 01-discovery/questionnaire/spec.json]     (stdout without --out)
  build    01-discovery/questionnaire/spec.json [--out …]    (default: <slug>-questionnaire.html next to the spec)
  markdown 01-discovery/questionnaire/spec.json > 01-discovery/questionnaire/<slug>-questionnaire.md
                                                             (for a Notion page or a document)
  modules                                                    (list available modules)

Module names are the question bank's; `brand` (as in project.json `modules`) is
accepted as an alias for `core`. No dependencies. The spec is plain JSON and is
meant to be edited (prefill, re-word, add or drop questions) before `build`.
"""
import argparse, json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BANK = HERE.parent / "assets" / "question-bank.json"
TEMPLATE = HERE.parent / "assets" / "questionnaire.html"

def slugify(s):
    # Same transliteration as new-brand-project's scaffold.sh ("Müller" → mueller, not m-ller).
    for a, b in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("Ä", "ae"), ("Ö", "oe"), ("Ü", "ue"), ("ß", "ss")):
        s = s.replace(a, b)
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")

def project_slug(name):
    """The slug in ./project.json (the project folder's own), else one derived from the name.
    File names such as <slug>-questionnaire.html must match project.json, which the app relies on."""
    try:
        slug = json.loads(Path("project.json").read_text()).get("slug")
    except (OSError, ValueError, AttributeError):
        slug = None
    return slug if isinstance(slug, str) and slug else slugify(name)

def load_bank():
    return json.loads(BANK.read_text())["modules"]

def cmd_modules(_):
    for k, m in load_bank().items():
        n = sum(len(s["questions"]) for s in m["sections"])
        print(f"{k:14} {n:3} questions  {m['title']}{'  (always)' if m.get('always') else ''}{'  — ' + m['hint'] if m.get('hint') else ''}")

def cmd_init(a):
    bank = load_bank()
    wanted = []
    for m in a.modules.split(","):
        m = {"brand": "core"}.get(m.strip(), m.strip())
        if m and m not in wanted:
            wanted.append(m)
    if "core" not in wanted:
        wanted.insert(0, "core")
    unknown = [m for m in wanted if m not in bank]
    if unknown:
        sys.exit(f"unknown module(s): {', '.join(unknown)}; run `modules`")
    sections = []
    for m in wanted:
        sections.extend(json.loads(json.dumps(bank[m]["sections"])))
    # keep "Anything else" last
    tail = [s for s in sections if s["id"] == "else"]
    sections = [s for s in sections if s["id"] != "else"] + tail
    text = json.dumps({
        "project": a.project,
        "slug": project_slug(a.project),
        "studio": a.studio,
        "title": f"{a.project} — Brand & Website Questionnaire",
        "salutation": a.salutation or "",
        "intro": a.intro or ("this questionnaire goes deeper than our calls so we can turn the briefing into a sharp brand direction and a clear plan. "
                             "Please send back one consolidated version from your side. Plan ~1–1.5 h of focused time; feel free to split across people and merge before sending. "
                             "Build on your existing internal material wherever it fits."),
        "return_by": a.return_by or "",
        "contact": a.contact or "",
        "modules": wanted,
        "sections": sections,
    }, indent=2, ensure_ascii=False)
    # The text is serialised JSON already: insert the name JSON-escaped (names can carry quotes).
    text = text.replace("{{PROJECT}}", json.dumps(a.project, ensure_ascii=False)[1:-1])
    if a.out:
        out = Path(a.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text + "\n")
        print(f"wrote {out} ({len(wanted)} modules: {', '.join(wanted)})")
    else:
        print(text)

def cmd_build(a):
    spec = json.loads(Path(a.spec).read_text())
    left = re.findall(r"{{[A-Z_]+}}", json.dumps(spec))
    if left:
        print(f"warning: unfilled placeholders in spec: {sorted(set(left))}", file=sys.stderr)
    payload = json.dumps(spec, ensure_ascii=False).replace("</", "<\\/")
    html = TEMPLATE.read_text().replace("__SPEC__", payload).replace("__TITLE__", f"{spec.get('project','')} — Questionnaire")
    out = Path(a.out) if a.out else Path(a.spec).parent / f"{spec.get('slug','questionnaire')}-questionnaire.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html)
    n = sum(len(s["questions"]) for s in spec["sections"])
    print(f"wrote {out} ({n} questions, {len(spec['sections'])} sections, {out.stat().st_size//1024} KB)")

def cmd_markdown(a):
    spec = json.loads(Path(a.spec).read_text())
    o = [f"# {spec.get('title', spec.get('project','') + ' — Questionnaire')}", ""]
    if spec.get("salutation") or spec.get("intro"):
        o.append(f"> **{spec.get('salutation','')}** — {spec.get('intro','')}".rstrip())
        meta = [f"**Returning it:** {spec['return_by']}" if spec.get("return_by") else "", f"**Questions:** {spec['contact']}" if spec.get("contact") else ""]
        if any(meta):
            o.append("> " + " · ".join(m for m in meta if m))
        o.append("")
    o += ["🟡 marks the answers that most directly shape the direction.", ""]
    for s in spec["sections"]:
        o += [f"## {s['title']}", ""]
        if s.get("intro"):
            o += [s["intro"], ""]
        for q in s["questions"]:
            head = f"**{q['q']}**" + (" 🟡" if q.get("key") else "")
            o.append(head)
            if q.get("hint"):
                o.append(f"_({q['hint']})_")
            t = q["type"]
            if t in ("choice", "multi"):
                o.append("Options: " + " · ".join(q["options"]) + ("  (several possible)" if t == "multi" else ""))
            elif t == "slider":
                o.append(f"Scale 1–7: {q.get('left','')} ← → {q.get('right','')}")
            elif t == "links":
                o.append("- link — what you like or dislike about it")
            elif t == "images":
                o.append("Drop images below this line.")
            if q.get("prefill"):
                o.append(f"Pre-filled from our conversations, please confirm or correct: {q['prefill']}")
            o.append("")
    print("\n".join(o))

p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
sub = p.add_subparsers(dest="cmd", required=True)
sub.add_parser("modules").set_defaults(f=cmd_modules)
i = sub.add_parser("init"); i.set_defaults(f=cmd_init)
i.add_argument("--project", required=True)
i.add_argument("--modules", default="core", help="comma-separated; core is always added, brand = core")
i.add_argument("--studio", default="smalltribe"); i.add_argument("--salutation"); i.add_argument("--intro")
i.add_argument("--return-by"); i.add_argument("--contact")
i.add_argument("--out", help="write the spec here, e.g. 01-discovery/questionnaire/spec.json (default: stdout)")
b = sub.add_parser("build"); b.set_defaults(f=cmd_build); b.add_argument("spec", help="01-discovery/questionnaire/spec.json")
b.add_argument("--out", help="default: <slug>-questionnaire.html next to the spec")
m = sub.add_parser("markdown"); m.set_defaults(f=cmd_markdown); m.add_argument("spec", help="01-discovery/questionnaire/spec.json")
a = p.parse_args(); a.f(a)
