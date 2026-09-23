#!/usr/bin/env python3
"""Print a project's full protocol as one Markdown document.

Usage: print-protocol.py [project-folder] [--out FILE]
Order: canonical files per phase, then protocol/decisions.md, then protocol/log/ by date.
"""
import json, pathlib, sys

args = sys.argv[1:]
out = None
if "--out" in args:
    i = args.index("--out")
    out = pathlib.Path(args[i + 1])
    del args[i:i + 2]
root = pathlib.Path(args[0] if args else ".").resolve()

CANONICAL = [
    ("Discovery", ["01-discovery/briefing.md", "01-discovery/proposal.md", "01-discovery/questionnaire.md"]),
    ("Immersion", ["02-immersion/foundation.md", "02-immersion/references/distill.md"]),
    ("Exploration", ["03-exploration/territories.md"]),
    ("Direction", ["04-direction/directions.md"]),
    ("System", ["DESIGN.md"]),
    ("Expression", ["06-expression/website/build.md", "06-expression/product/product.md"]),
    ("Handover", ["07-handover/handover.md"]),
]

name = root.name
pj = root / "project.json"
if pj.exists():
    name = json.loads(pj.read_text()).get("name", name)

parts = [f"# {name}: project protocol\n"]
for phase, files in CANONICAL:
    found = [root / f for f in files if (root / f).exists()]
    if not found:
        continue
    parts.append(f"\n# {phase}\n")
    for f in found:
        parts.append(f"\n<!-- {f.relative_to(root)} -->\n\n{f.read_text().strip()}\n")

dec = root / "protocol/decisions.md"
if dec.exists():
    parts.append(f"\n# Decisions\n\n{dec.read_text().strip()}\n")

logs = sorted(p for p in (root / "protocol/log").glob("*.md") if p.name != "README.md")
if logs:
    parts.append("\n# Log\n")
    for p in logs:
        parts.append(f"\n<!-- protocol/log/{p.name} -->\n\n## {p.stem}\n\n{p.read_text().strip()}\n")

text = "".join(parts)
if out:
    out.write_text(text)
    print(f"wrote {out} ({len(text.split())} words, {len(logs)} log entries)")
else:
    sys.stdout.write(text)
