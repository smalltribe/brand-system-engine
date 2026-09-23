#!/usr/bin/env python3
"""Turn a returned answers file into project files (project folder spec v2).

  ingest-answers.py ANSWERS.json --spec 01-discovery/questionnaire/spec.json [--project-dir .]
                    [--source internal] [--link URL] [--people "Alex (Acme), Justin (smalltribe)"] [--replace]

Writes  01-discovery/questionnaire.md                  (all questions and answers, key ones marked)
        01-discovery/questionnaire/<answers file>.json (copy of the raw file, images stripped)
        02-immersion/references/images/q-*.jpg         (dropped images)
        02-immersion/references/references.md          (links appended to the URL table, when the file exists)
        protocol/log/YYYY-MM-DD-<source>-questionnaire-answers.md
                                                       (log entry skeleton; the skill fills Summary,
                                                        Verbatim, Feedback and Decisions)
and prints the unanswered questions.

Refuses to run in a v1 project folder (project.json with `stages`, no `phases`),
and refuses to replace an existing 01-discovery/questionnaire.md without --replace.
"""
import argparse, base64, json, re, sys
from datetime import date
from pathlib import Path

SOURCES = ["call", "notion", "figma", "mail", "slack", "meeting", "internal"]

a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
a.add_argument("answers", help="the returned <slug>-answers.json")
a.add_argument("--spec", required=True, help="the spec the questionnaire was built from (01-discovery/questionnaire/spec.json)")
a.add_argument("--project-dir", default=".", help="project root (default: current directory)")
a.add_argument("--source", default="internal", choices=SOURCES, help="protocol source: the channel the answers arrived through (default: internal)")
a.add_argument("--link", help="protocol link to the original (default: the stored answers file)")
a.add_argument("--people", default="", help="comma-separated, e.g. \"Alex (Acme), Justin (smalltribe)\"")
a.add_argument("--replace", action="store_true", help="replace an existing 01-discovery/questionnaire.md")
args = a.parse_args()

root = Path(args.project_dir)
pj = root / "project.json"
if pj.exists():
    meta = json.loads(pj.read_text())
    if "stages" in meta and "phases" not in meta:
        sys.exit("project.json is schema 1 (`stages`): this is a v1 project folder. Migrate it to v2 first "
                 "(docs/folder-spec.md, 'Migration from v1'); nothing was written.")

canonical = root / "01-discovery" / "questionnaire.md"
if canonical.exists() and not args.replace:
    sys.exit(f"{canonical} exists; rerun with --replace to overwrite it (the summary block has to be rewritten). Nothing was written.")

spec = json.loads(Path(args.spec).read_text())
src = Path(args.answers)
data = json.loads(src.read_text())
ans = data.get("answers", {})

IMG_REL = "02-immersion/references/images"
img_dir = root / IMG_REL
q_dir = root / "01-discovery" / "questionnaire"
refs = root / "02-immersion" / "references" / "references.md"
log_dir = root / "protocol" / "log"
for d in (img_dir, q_dir, log_dir):
    d.mkdir(parents=True, exist_ok=True)

raw_copy = q_dir / src.name
raw_rel = raw_copy.relative_to(root).as_posix()
returned = (data.get("exportedAt") or "")[:10]

out = [f"# {spec.get('project','')} — questionnaire answers", "",
       f"Returned {returned or '?'} · ingested {date.today().isoformat()} · source `{raw_rel}`. Key answers marked **(key)**. Summary block to be written above this line by the skill.", ""]
missing, links_out, n_img = [], [], 0

def slider_text(v, q):
    v = int(v)
    if v == 50: return f"50 — balanced between {q.get('left','')} and {q.get('right','')}"
    side = q.get("right") if v > 50 else q.get("left")
    return f"{v}/100 — leaning {side}"

for s in spec["sections"]:
    out += [f"## {s['title']}", ""]
    for q in s["questions"]:
        v = ans.get(q["id"])
        head = f"**{q['q']}**" + (" **(key)**" if q.get("key") else "")
        out.append(head)
        if v in (None, "", []):
            out += ["_[no answer]_", ""]; missing.append(q["q"]); continue
        t = q["type"]
        if t in ("text", "long"):
            note = " _(pre-filled, left unchanged)_" if q.get("prefill") and v == q["prefill"] else ""
            out += [str(v).strip() + note]
        elif t == "choice":
            out += [v + (f" — {ans[q['id']+'__note']}" if ans.get(q["id"] + "__note") else "")]
        elif t == "multi":
            out += ["- " + x for x in v] + ([f"Note: {ans[q['id']+'__note']}"] if ans.get(q["id"] + "__note") else [])
        elif t == "slider":
            out += [slider_text(v, q)]
        elif t == "links":
            for r in v:
                out.append(f"- {r.get('url','')} — {r.get('note','')}".rstrip(" —"))
                if r.get("url"): links_out.append((r["url"], q["q"], r.get("note", "")))
        elif t == "images":
            for i, im in enumerate(v, 1):
                m = re.match(r"data:(image/\w+);base64,(.*)", im.get("dataUrl", ""), re.S)
                if not m: continue
                ext = {"image/png": "png", "image/jpeg": "jpg", "image/webp": "webp"}.get(m.group(1), "jpg")
                name = f"q-{q['id']}-{i}.{ext}"
                (img_dir / name).write_bytes(base64.b64decode(m.group(2))); n_img += 1
                out.append(f"- `{IMG_REL}/{name}`" + (f" — {im['caption']}" if im.get("caption") else "") + (f" (from {im.get('name','')})" if im.get("name") else ""))
        out.append("")

canonical.write_text("\n".join(out))

# Raw copy with images stripped (they are saved as files above). Never rewrite the file in place.
if raw_copy.resolve() != src.resolve():
    stripped = json.loads(json.dumps(data))
    for k, v in stripped.get("answers", {}).items():
        if isinstance(v, list):
            for im in v:
                if isinstance(im, dict) and "dataUrl" in im: im["dataUrl"] = f"(saved to {IMG_REL})"
    raw_copy.write_text(json.dumps(stripped, indent=2, ensure_ascii=False))

n_links = 0
if links_out and refs.exists():
    text = refs.read_text()
    new = [(u, s, n) for u, s, n in links_out if f"| {u} |" not in text]  # re-ingest adds no duplicates
    n_links = len(new)
    rows = "".join(f"| {u} | client, questionnaire: {src_q} | {note} |\n" for u, src_q, note in new)
    marker = "| https://… |"
    text = text.replace(marker, rows + marker, 1) if marker in text else text + "\n" + rows
    refs.write_text(text)

# Protocol log entry skeleton, one per returned answers file (format: docs/folder-spec.md § Protocol).
link = args.link or raw_rel
existing = [p for p in sorted(log_dir.glob("*.md")) if f"\nlink: {link}\n" in p.read_text()]
if existing:
    log_path = existing[0]
    log_note = f"log entry exists, left as is: {log_path.relative_to(root).as_posix()}"
else:
    day = returned or date.today().isoformat()
    base = f"{day}-{args.source}-questionnaire-answers"
    log_path, n = log_dir / f"{base}.md", 2
    while log_path.exists():
        log_path, n = log_dir / f"{base}-{n}.md", n + 1
    people = ", ".join(p.strip() for p in args.people.split(",") if p.strip())
    changes = [f"- `01-discovery/questionnaire.md` written from `{raw_rel}`"]
    if n_img: changes.append(f"- images saved to `{IMG_REL}/`: {n_img}")
    if n_links: changes.append(f"- {n_links} links added to `02-immersion/references/references.md`")
    log_path.write_text("\n".join([
        "---", f"date: {day}", "phase: discovery", f"source: {args.source}", f"link: {link}",
        f"people: [{people}]", "kind: review", "---", "",
        "## Summary", f"_[Questionnaire answers returned for {spec.get('project','')}: {len(missing)} unanswered. Two or three sentences.]_", "",
        "## Verbatim", "_[three to five key answers, quoted exactly]_", "",
        "## Feedback", "_[- [ ] what the studio has to act on → file]_", "",
        "## Decisions", "- none", "",
        "## Changes", *changes, ""]))
    log_note = f"log entry {log_path.relative_to(root).as_posix()}"

print(f"wrote 01-discovery/questionnaire.md, {n_img} images, {n_links} new reference links ({len(links_out)} in answers); {log_note}; {len(missing)} unanswered")
for m in missing: print(f"  - {m}")
