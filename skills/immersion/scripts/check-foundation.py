#!/usr/bin/env python3
"""Check 02-immersion/foundation.md: structure, open placeholders, source markers.

  check-foundation.py <project dir | foundation.md> [--json] [--strict]

Per section it reports the status (filled | partial | open), the content lines, the open
_[…]_ placeholders, the lines without a source marker, the markers that do not resolve
and the quotes that are not in the file they cite.

A source marker ends the line: <!-- src: path[ § section][; path …] --> with paths relative
to the project folder, or a registered decision (D-###). Open questions need none.

Exit 0 unless the structure is malformed (1). --strict also exits 1 on a line without a
marker, a marker that does not resolve or a quote that is not in its source.
"""
import argparse
import json
import pathlib
import re
import sys

# (section, bullet labels the template carries; "* is" stands for "<Project> is")
SECTIONS = [
    ("Positioning", ["For", "Who need", "* is", "That", "Unlike", "Because"]),
    ("Brand core", ["Purpose", "Promise", "Personality"]),
    ("Values", []),
    ("Voice", ["Sounds like", "Never sounds like", "Examples", "Address", "Calls to action", "Claims"]),
    ("Vocabulary", []),
    ("Approved lines", []),
    ("Open questions", []),
]
UNTRACED = ("Open questions",)  # questions carry no source
VOCAB_HEADER = ["use", "not", "why"]

PLACEHOLDER = re.compile(r"_\[[^\]]*\]_")
SRC = re.compile(r"<!--\s*src:(.*?)-->")
SRC_OPEN = re.compile(r"<!--\s*src\b")
DECISION = re.compile(r"\bD-\d{3,}\b")
LABEL = re.compile(r"^\s*[-*]\s+\*\*(.+?):\*\*")
BULLET = re.compile(r"^\s*[-*]\s+")
QUOTE = re.compile(r"[\"“„]([^\"“”„]{12,})[\"”“]")


def cells_of(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def norm(text):
    return re.sub(r"\s+", " ", re.sub(r"[“”„\"’']", "", text)).strip().lower()


def src_paths(line):
    paths = []
    for m in SRC.finditer(line):
        for part in m.group(1).split(";"):
            path = part.split("§")[0].strip()
            if path:
                paths.append(path)
    return paths


def has_content(line):
    text = SRC.sub("", line)
    text = PLACEHOLDER.sub("", text)
    text = re.sub(r"\(\s*D-\d+(?:\s*,\s*D-\d+)*\s*\)", "", text)
    text = re.sub(r"\*\*.+?:\*\*", "", text, count=1)
    return bool(re.search(r"\w", text.replace("|", " ")))


def check(foundation, project):
    report = {"file": str(foundation), "malformed": [], "sections": [], "untraced": [], "unresolved": [], "quotes": []}
    bad = report["malformed"]
    if not foundation.is_file():
        bad.append(f"{foundation} does not exist")
        return report
    lines = foundation.read_text(encoding="utf-8").splitlines()
    if not any(l.startswith("# ") for l in lines):
        bad.append("no `# <Project> — foundation` title")

    register = project / "protocol/decisions.md"
    known = set()
    if register.is_file():
        for row in register.read_text(encoding="utf-8").splitlines():
            first = cells_of(row)[0] if row.strip().startswith("|") else ""
            if re.fullmatch(r"D-\d+", first):
                known.add(first)

    # split into ## sections, keeping line numbers
    found, title = [], None
    for no, line in enumerate(lines, 1):
        if line.startswith("## "):
            title = line[3:].strip()
            found.append((title, []))
        elif title is not None:
            found[-1][1].append((no, line))
    titles = [t for t, _ in found]
    expected = [s for s, _ in SECTIONS]
    for s in expected:
        if titles.count(s) == 0:
            bad.append(f"section `## {s}` is missing")
        elif titles.count(s) > 1:
            bad.append(f"section `## {s}` appears {titles.count(s)} times")
    if [t for t in titles if t in expected] != expected and not bad:
        bad.append("sections are not in the template order: " + " · ".join(expected))

    cache = {}

    def source_text(path):
        if path not in cache:
            f = project / path
            cache[path] = norm(f.read_text(encoding="utf-8", errors="replace")) if f.is_file() else None
        return cache[path]

    for title, body in found:
        labels = dict(SECTIONS).get(title, [])
        seen_labels, table_head, had_table = [], None, False
        sec = {"section": title, "lines": 0, "open": 0, "untraced": 0, "unresolved": 0, "quotes": 0}
        for no, line in body:
            is_row = line.strip().startswith("|")
            if not is_row:
                table_head = None
            if not (is_row or BULLET.match(line)):
                continue
            if is_row:
                cells = cells_of(line)
                if table_head is None:
                    table_head, had_table = [c.lower() for c in cells], True
                    if title == "Vocabulary" and table_head != VOCAB_HEADER:
                        bad.append(f"L{no} vocabulary table header is not `| Use | Not | Why |`")
                    continue
                if all(set(c) <= set("-: ") for c in cells):
                    continue
                if title == "Vocabulary":
                    if len(cells) != 3:
                        bad.append(f"L{no} vocabulary row has {len(cells)} cells, not 3")
                    elif any(SRC_OPEN.search(c) or DECISION.search(c) for c in cells[:2]):
                        bad.append(f"L{no} source marker outside the Why column")
            m = LABEL.match(line)
            if m:
                seen_labels.append(m.group(1).strip())
            if len(SRC_OPEN.findall(line)) != len(SRC.findall(line)) or any(not src_paths(x.group(0)) for x in SRC.finditer(line)):
                bad.append(f"L{no} malformed source marker, expected `<!-- src: path -->`")
            sec["open"] += len(PLACEHOLDER.findall(line))
            if not has_content(line):
                continue
            sec["lines"] += 1
            if title in UNTRACED:
                continue
            paths, ids = src_paths(line), DECISION.findall(line)
            if not paths and not ids:
                sec["untraced"] += 1
                report["untraced"].append(f"L{no} {line.strip()}")
            for p in paths:
                if source_text(p) is None:
                    sec["unresolved"] += 1
                    report["unresolved"].append(f"L{no} src {p}: no such file")
            for d in ids:
                if d not in known:
                    sec["unresolved"] += 1
                    report["unresolved"].append(f"L{no} {d} is not in protocol/decisions.md")
            texts = [t for t in (source_text(p) for p in paths) if t is not None]
            if texts:
                for q in QUOTE.findall(SRC.sub("", line)):
                    if not any(norm(q) in t for t in texts):
                        sec["quotes"] += 1
                        report["quotes"].append(f"L{no} \"{q}\" is not in {', '.join(paths)}")
        for want in labels:
            ok = any(l.endswith(" is") for l in seen_labels) if want == "* is" else want in seen_labels
            if not ok:
                bad.append(f"`## {title}` lost its `**{'<Project> is' if want == '* is' else want}:**` line")
        if title == "Vocabulary" and not had_table:
            bad.append("`## Vocabulary` has no `| Use | Not | Why |` table")
        sec["status"] = "open" if sec["lines"] == 0 else ("partial" if sec["open"] else "filled")
        report["sections"].append(sec)

    keys = ("lines", "open", "untraced", "unresolved", "quotes")
    report["total"] = {k: sum(s[k] for s in report["sections"]) for k in keys}
    return report


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("path", help="project folder or foundation.md")
    ap.add_argument("--json", action="store_true", help="print the report as JSON")
    ap.add_argument("--strict", action="store_true", help="also fail on untraced lines, unresolved markers and unverified quotes")
    a = ap.parse_args()
    path = pathlib.Path(a.path)
    if path.is_dir():
        project, foundation = path, path / "02-immersion/foundation.md"
    else:
        project, foundation = path.resolve().parent.parent, path
    r = check(foundation, project)
    t = r.get("total", {})
    failed = bool(r["malformed"]) or (a.strict and any(t.get(k) for k in ("untraced", "unresolved", "quotes")))
    if a.json:
        print(json.dumps(r, indent=2, ensure_ascii=False))
        return 1 if failed else 0
    print(r["file"])
    if r["sections"]:
        print(f"{'section':<16} {'status':<8} {'lines':>5} {'open':>5} {'untraced':>9} {'unresolved':>11} {'quotes':>7}")
        for s in r["sections"] + [dict(t, section="total", status="")]:
            print(f"{s['section']:<16} {s['status']:<8} {s['lines']:>5} {s['open']:>5} {s['untraced']:>9} {s['unresolved']:>11} {s['quotes']:>7}")
    for key, head in (("untraced", "lines without a source marker"), ("unresolved", "markers that do not resolve"),
                      ("quotes", "quotes not in the cited file"), ("malformed", "malformed structure")):
        if r[key]:
            print(f"\n{head}:")
            for item in r[key]:
                print(f"  {item}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
