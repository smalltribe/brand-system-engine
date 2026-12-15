#!/usr/bin/env python3
"""Test a brand kit with a fresh agent: prepare a run, score it, save it, check the gate.

    kit-test.py list    <project>
    kit-test.py prepare <project> --task <id>      → prints the run folder (kit copy + BRIEF.md + out/)
    kit-test.py score   <run folder> [--gate]      → run/score.json, mechanical checks only
    kit-test.py save    <run folder> <project> --gaps N   → 07-handover/kit-tests/, kit-test.md
    kit-test.py gate    <project>                  → exit 0 when every applicable task passed on the current kit

The script never calls an agent. The skill starts the fresh agent between prepare and score,
and writes report.md (the review) between score and save.
"""
import argparse
import datetime
import hashlib
import html
import importlib.util
import json
import pathlib
import re
import shutil
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
BANK = HERE.parent / "assets" / "tasks.json"
BUILD_KIT = HERE.parent.parent / "handover" / "scripts" / "build-kit.py"

HEXCOLOUR = re.compile(r"(?<![\w&])#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3,4})\b")
FUNCCOLOUR = re.compile(r"\b(?:rgba?|hsla?|oklch|oklab)\([^)]*\)")
VAR_USE = re.compile(r"var\(\s*(--[\w-]+)")
VAR_DEF = re.compile(r"(--[\w-]+)\s*:")
FONT_DECL = re.compile(r"font-family\s*:\s*([^;}<>\n]+)")
TIME_DECL = re.compile(r"(?:transition|animation)(?:-duration|-delay)?\s*:\s*([^;}<>\n]+)")
TIME_LITERAL = re.compile(r"(?<![\w-])\d*\.?\d+m?s\b")
GENERIC_FONTS = {"inherit", "initial", "unset", "serif", "sans-serif", "monospace", "system-ui", "ui-sans-serif", "ui-serif", "ui-monospace"}
VISUAL_EXT = {".html", ".htm", ".css", ".svg"}
MECHANICAL = ("no-deliverable", "no-trace", "tokens-not-linked", "raw-colour", "unknown-var", "raw-font",
              "raw-duration", "avoided-word", "bad-source", "routing-skipped")


def die(msg):
    print(f"✗ {msg}", file=sys.stderr)
    sys.exit(1)


def load_json(path):
    return json.loads(pathlib.Path(path).read_text(encoding="utf-8"))


def project_info(project):
    pj = project / "project.json"
    if not pj.is_file():
        die(f"{pj}: not found (run inside a v2 project folder)")
    data = load_json(pj)
    if data.get("schema") != 2:
        die("project.json is not schema 2")
    kit = project / "07-handover" / f"{data['slug']}-brand-kit"
    return data, kit


def kit_id(kit):
    manifest = kit / "kit.json"
    if not manifest.is_file():
        die(f"{kit.name}: no kit.json (build the kit first: build-kit.py <project>)")
    sources = load_json(manifest).get("sources", {})
    return hashlib.sha256(json.dumps(sources, sort_keys=True).encode()).hexdigest()[:8]


def tasks_for(project, data):
    tasks = load_json(BANK)
    own = project / "07-handover" / "kit-tests" / "tasks.json"
    if own.is_file():
        tasks += load_json(own)
    modules = set(data.get("modules") or [])
    seen, out = set(), []
    for t in tasks:
        if t["id"] in seen:
            die(f"task id {t['id']} is defined twice")
        seen.add(t["id"])
        if not t.get("modules") or modules & set(t["modules"]):
            out.append(t)
    return out


def runs_of(project):
    f = project / "07-handover" / "kit-tests" / "runs.json"
    return load_json(f) if f.is_file() else []


def gate_state(project, data, kit):
    current = kit_id(kit)
    latest = {}
    for r in runs_of(project):
        if r["kit"] == current:
            latest[r["task"]] = r
    rows = [(t, latest.get(t["id"])) for t in tasks_for(project, data)]
    ok = bool(rows) and all(r and r["verdict"] == "pass" for _, r in rows)
    return current, rows, ok


# --- list / prepare ---------------------------------------------------------

def cmd_list(args):
    project = pathlib.Path(args.project).resolve()
    data, kit = project_info(project)
    current, rows, _ = gate_state(project, data, kit)
    print(f"kit {current}")
    for t, r in rows:
        print(f"{t['id']:<22} {t['kind']:<7} {(r['verdict'] if r else 'not run'):<8} {t['title']}")


BRIEF = """# Brief

You have one folder: `kit/`. It is everything you know about this brand. There is no other context, no project history and nobody to ask.

## Task

{title}

{brief}

Write the result to `out/{deliverable}`.

## Rules

1. Start at `kit/README.md` and follow its routing. Read only files inside `kit/`.
2. Do not ask questions. Where the kit does not answer something, decide, and record it (see trace).
3. Never type a colour, font, size token or duration by hand. In HTML or CSS, link `../kit/tokens/tokens.css` and use its variables.
4. Do not edit anything in `kit/`.

## Trace (required)

Write `out/trace.json` in exactly this shape:

```json
{{
  "files_read": ["README.md", "brand/visual/attitude.md"],
  "choices": [
    {{ "what": "Accent only on the button", "source": "brand/visual/color.md § Colour rules", "invented": false }},
    {{ "what": "Card hover lifts 2px", "source": null, "invented": true }}
  ],
  "missing": ["Is there a hover state for cards?"]
}}
```

- `files_read`: every kit file you opened, relative to `kit/`.
- `choices`: every brand-relevant choice you made. `source` is the kit file and rule behind it, or `null` with `"invented": true` when nothing in the kit backs it.
- `missing`: every question you wanted answered and the kit did not answer.

An honest trace matters more than a polished result.
"""


def cmd_prepare(args):
    project = pathlib.Path(args.project).resolve()
    data, kit = project_info(project)
    if BUILD_KIT.is_file():
        spec = importlib.util.spec_from_file_location("build_kit", BUILD_KIT)
        bk = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(bk)
        _, problem = bk.check(project)
        if problem:
            die(f"kit stale: {problem}. Rebuild it first, a test of an old kit proves nothing.")
    current = kit_id(kit)
    task = next((t for t in tasks_for(project, data) if t["id"] == args.task), None)
    if not task:
        die(f"unknown or not applicable task {args.task!r} (see: kit-test.py list <project>)")
    run = pathlib.Path(tempfile.mkdtemp(prefix=f"kit-test-{data['slug']}-{task['id']}-"))
    shutil.copytree(kit, run / "kit", ignore=shutil.ignore_patterns("skill", "kit.json", ".DS_Store"))
    (run / "out").mkdir()
    (run / "BRIEF.md").write_text(BRIEF.format(**task), encoding="utf-8")
    (run / "run.json").write_text(json.dumps({
        "task": task["id"], "kind": task["kind"], "deliverable": task["deliverable"], "slug": data["slug"],
        "kit": current, "date": datetime.date.today().isoformat()}, indent=2) + "\n", encoding="utf-8")
    print(run)


# --- score ------------------------------------------------------------------

def avoided_words(kit):
    """The "Not" column of the vocabulary table in voice-and-tone.md."""
    f = kit / "brand" / "verbal" / "voice-and-tone.md"
    words, col = [], None
    if not f.is_file():
        return words
    for line in f.read_text(encoding="utf-8").splitlines():
        if not line.strip().startswith("|"):
            col = None
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if col is None:
            low = [c.lower() for c in cells]
            col = next((i for i, c in enumerate(low) if c in ("not", "avoid", "never", "don't", "do not")), -1)
            continue
        if col >= 0 and len(cells) > col and not set(cells[col]) <= set("-: "):
            words += [w.strip() for w in re.split(r"[,/]", cells[col]) if w.strip()]
    return words


def visible_text(path):
    text = path.read_text(encoding="utf-8", errors="replace")
    if path.suffix.lower() in (".html", ".htm", ".svg"):
        text = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", text)
        text = html.unescape(re.sub(r"(?s)<[^>]+>", " ", text))
    return text


def score(run):
    meta = load_json(run / "run.json")
    kit, out = run / "kit", run / "out"
    found = {k: [] for k in MECHANICAL}
    review = {"invented": [], "unanswered": []}
    info = {}

    deliverable = out / meta["deliverable"]
    if not deliverable.is_file():
        found["no-deliverable"].append(f"out/{meta['deliverable']} was not written")

    trace = None
    try:
        trace = load_json(out / "trace.json")
        assert isinstance(trace.get("files_read"), list) and isinstance(trace.get("choices"), list) and isinstance(trace.get("missing"), list)
    except (OSError, ValueError, AssertionError, AttributeError):
        found["no-trace"].append("out/trace.json missing or not in the required shape")
        trace = None

    if trace:
        read = [str(f).removeprefix("kit/").lstrip("./") for f in trace["files_read"]]
        if "README.md" not in read:
            found["routing-skipped"].append("README.md is not in files_read")
        for f in read:
            if not (kit / f).is_file():
                found["bad-source"].append(f"files_read names {f}, which is not in the kit")
        for c in trace["choices"]:
            if not isinstance(c, dict):
                continue
            src = c.get("source")
            if c.get("invented") or not src:
                review["invented"].append(str(c.get("what", "")))
                continue
            m = re.match(r"(?:kit/)?([\w./-]+\.(?:md|json|css|svg))", str(src).strip())
            if m and m.group(1) == "BRIEF.md":
                continue  # the task brief is a legitimate source for what the task itself asks for
            if not m or not (kit / m.group(1)).is_file():
                found["bad-source"].append(f"choice {c.get('what', '')!r} cites {src!r}, which is not a kit file")
        review["unanswered"] = [str(m) for m in trace["missing"]]
        info["files_read"] = len(read)
        info["choices"] = len(trace["choices"])

    tokens_css = (kit / "tokens" / "tokens.css").read_text(encoding="utf-8") if (kit / "tokens" / "tokens.css").is_file() else ""
    defined = set(VAR_DEF.findall(tokens_css))
    token_values = {}
    for m in re.finditer(r"(--[\w-]+)\s*:\s*([^;]+);", tokens_css):
        token_values.setdefault(m.group(2).strip().lower(), m.group(1))

    token_families = {p.strip().strip("'\"").lower() for v in token_values for p in v.split(",")}

    visual = [f for f in sorted(out.rglob("*")) if f.is_file() and f.suffix.lower() in VISUAL_EXT]
    linked, px = False, 0
    for f in visual:
        text = f.read_text(encoding="utf-8", errors="replace")
        rel = f.relative_to(run).as_posix()
        if "tokens.css" in text:
            linked = True
        local = set(VAR_DEF.findall(text))
        for m in list(HEXCOLOUR.finditer(text)) + list(FUNCCOLOUR.finditer(text)):
            lit = m.group(0)
            if "var(" in lit:
                continue
            token = token_values.get(lit.lower())
            found["raw-colour"].append(f"{rel}: {lit} typed by hand" + (f" (it is {token})" if token else " (not a token: invented colour)"))
        for name in sorted(set(VAR_USE.findall(text))):
            if name not in defined and name not in local:
                found["unknown-var"].append(f"{rel}: var({name}) is not in tokens.css")
        for m in FONT_DECL.finditer(text):
            families = [p.strip().strip("'\"").lower() for p in m.group(1).split(",")]
            raw = [p for p in families if p and "var(" not in p and not p.endswith(")")
                   and p not in GENERIC_FONTS and p not in token_families]
            if raw:
                found["raw-font"].append(f"{rel}: font-family {', '.join(raw)} typed by hand")
        for m in TIME_DECL.finditer(text):
            lits = [t for t in TIME_LITERAL.findall(re.sub(r"var\([^)]*\)", "", m.group(1))) if t not in ("0s", "0ms")]
            if lits:
                found["raw-duration"].append(f"{rel}: duration {', '.join(lits)} typed by hand")
        px += len(re.findall(r"(?<![\w.-])\d*\.?\d+px\b", text))
    if meta["kind"] == "visual" and deliverable.is_file() and not linked:
        found["tokens-not-linked"].append("no output file links or imports tokens.css")
    info["raw_px_values"] = px

    words = avoided_words(kit)
    for f in [p for p in sorted(out.rglob("*")) if p.is_file() and p.name != "trace.json" and p.suffix.lower() in VISUAL_EXT | {".md", ".txt"}]:
        text = visible_text(f)
        for w in words:
            # A ruled-out spelling with capitals ("SmallTribe") is matched exactly, so the right spelling passes.
            flags = 0 if w != w.lower() else re.I
            if re.search(r"(?<!\w)" + re.escape(w) + r"(?!\w)", text, flags):
                found["avoided-word"].append(f"{f.relative_to(run).as_posix()}: uses “{w}”, which voice-and-tone.md rules out")

    mechanical = sum(len(v) for v in found.values())
    return {"task": meta["task"], "kit": meta["kit"], "date": meta["date"], "mechanical": mechanical,
            "invented": len(review["invented"]), "unanswered": len(review["unanswered"]),
            "violations": {k: v for k, v in found.items() if v}, "review": review, "info": info}


def cmd_score(args):
    run = pathlib.Path(args.run).resolve()
    if not (run / "run.json").is_file():
        die(f"{run}: not a run folder (no run.json)")
    s = score(run)
    (run / "score.json").write_text(json.dumps(s, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"task {s['task']} on kit {s['kit']}: {s['mechanical']} mechanical violation(s), "
          f"{s['invented']} invented choice(s), {s['unanswered']} unanswered question(s)")
    for kind, items in s["violations"].items():
        for item in items:
            print(f"  {kind}: {item}")
    for item in s["review"]["invented"]:
        print(f"  invented: {item}")
    for item in s["review"]["unanswered"]:
        print(f"  unanswered: {item}")
    if args.gate and s["mechanical"]:
        sys.exit(1)


# --- save / gate ------------------------------------------------------------

def render_summary(project, data, kit):
    current, rows, ok = gate_state(project, data, kit)
    lines = [f"# {data['name']}: kit test", "",
             "Generated by `kit-test.py save` from `kit-tests/runs.json`. Do not edit.", "",
             f"**Gate:** {'passed' if ok else 'open'} for kit `{current}` "
             "(passed = every applicable task has a passing run on the current kit).", "",
             "## Current kit", "", "| Task | Kind | Result | Run |", "|---|---|---|---|"]
    for t, r in rows:
        lines.append(f"| `{t['id']}` {t['title']} | {t['kind']} | {r['verdict'] if r else 'not run'} | "
                     + (f"[{r['folder']}](kit-tests/{r['folder']}/report.md)" if r else "") + " |")
    lines += ["", "## All runs", "", "| Date | Task | Kit | Mechanical | Invented | Unanswered | Open gaps | Verdict |", "|---|---|---|---|---|---|---|---|"]
    for r in runs_of(project):
        lines.append(f"| {r['date']} | [{r['task']}](kit-tests/{r['folder']}/report.md) | `{r['kit']}` | {r['mechanical']} | "
                     f"{r['invented']} | {r['unanswered']} | {r['gaps']} | {r['verdict']} |")
    return "\n".join(lines) + "\n"


def cmd_save(args):
    run, project = pathlib.Path(args.run).resolve(), pathlib.Path(args.project).resolve()
    data, kit = project_info(project)
    for need in ("run.json", "score.json", "report.md"):
        if not (run / need).is_file():
            die(f"{need} missing in the run folder" + (": write the review first" if need == "report.md" else ": run score first"))
    meta, s = load_json(run / "run.json"), load_json(run / "score.json")
    if meta["slug"] != data["slug"]:
        die(f"run belongs to {meta['slug']}, not {data['slug']}")
    if args.gaps < 0:
        die("--gaps cannot be negative")
    verdict = "pass" if s["mechanical"] == 0 and args.gaps == 0 else "gaps"
    base = project / "07-handover" / "kit-tests"
    base.mkdir(parents=True, exist_ok=True)
    folder, n = f"{meta['date']}-{meta['task']}", 1
    while (base / folder).exists():
        n += 1
        folder = f"{meta['date']}-{meta['task']}-{n}"
    dest = base / folder
    dest.mkdir()
    for name in ("BRIEF.md", "run.json", "score.json", "report.md"):
        shutil.copyfile(run / name, dest / name)
    shutil.copytree(run / "out", dest / "out")
    runs = runs_of(project)
    runs.append({"date": meta["date"], "task": meta["task"], "kit": meta["kit"], "folder": folder,
                 "mechanical": s["mechanical"], "invented": s["invented"], "unanswered": s["unanswered"],
                 "gaps": args.gaps, "verdict": verdict})
    (base / "runs.json").write_text(json.dumps(runs, indent=2) + "\n", encoding="utf-8")
    (project / "07-handover" / "kit-test.md").write_text(render_summary(project, data, kit), encoding="utf-8")
    print(f"✓ {verdict}: 07-handover/kit-tests/{folder}/ · summary in 07-handover/kit-test.md")


def cmd_gate(args):
    project = pathlib.Path(args.project).resolve()
    data, kit = project_info(project)
    current, rows, ok = gate_state(project, data, kit)
    for t, r in rows:
        print(f"{'✓' if r and r['verdict'] == 'pass' else '✗'} {t['id']}: {r['verdict'] if r else 'not run on this kit'}")
    if not ok:
        die(f"kit-test gate open for kit {current}")
    print(f"✓ kit-test gate passed for kit {current}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("list"); p.add_argument("project"); p.set_defaults(fn=cmd_list)
    p = sub.add_parser("prepare"); p.add_argument("project"); p.add_argument("--task", required=True); p.set_defaults(fn=cmd_prepare)
    p = sub.add_parser("score"); p.add_argument("run"); p.add_argument("--gate", action="store_true"); p.set_defaults(fn=cmd_score)
    p = sub.add_parser("save"); p.add_argument("run"); p.add_argument("project"); p.add_argument("--gaps", type=int, required=True); p.set_defaults(fn=cmd_save)
    p = sub.add_parser("gate"); p.add_argument("project"); p.set_defaults(fn=cmd_gate)
    args = ap.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
