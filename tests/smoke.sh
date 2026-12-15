#!/usr/bin/env bash
# Smoke test for brand-system-engine: syntax, scaffold, questionnaire pipeline, app API, brand kit, foundation check, v1 path guard.
# Needs only bash, python3, node, curl, git. Never calls Claude (a fake `claude` is put on the server's PATH).
#
#   bash tests/smoke.sh
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SCAFFOLD="$REPO/skills/st-new-project/scripts/scaffold.sh"
QDIR="$REPO/skills/brand-questionnaire/scripts"
ENGINE="$REPO/apps/engine/engine.mjs"
export PYTHONDONTWRITEBYTECODE=1

# mktemp -d, never a synced folder: the scaffold's cloud guard refuses those.
TMP="$(mktemp -d "${TMPDIR:-/tmp}/brand-engine-smoke.XXXXXX")"
SERVER_PID=""
cleanup() {
  if [ -n "$SERVER_PID" ] && kill -0 "$SERVER_PID" 2>/dev/null; then
    kill "$SERVER_PID" 2>/dev/null || true
    wait "$SERVER_PID" 2>/dev/null || true
  fi
  rm -rf "$TMP"
}
trap cleanup EXIT

START=$(date +%s)
NAME='Müller & "Söhne" / O'"'"'Brien'
SLUG='mueller-soehne-o-brien'
PHASES='discovery immersion exploration direction system expression handover'

ok()   { printf '✓ %s\n' "$*"; }
fail() {
  printf '✗ %s\n' "$*" >&2
  if [ -n "$SERVER_PID" ] && [ -f "$TMP/server.log" ]; then
    printf -- '--- engine log (tail) ---\n' >&2; tail -n 20 "$TMP/server.log" >&2
  fi
  exit 1
}

# jcheck FILE EXPR MESSAGE [ARGS...] — EXPR is a Python expression over `d` (the parsed JSON) and `args`.
jcheck() {
  local file="$1" expr="$2" msg="$3"; shift 3
  python3 - "$file" "$expr" "$@" <<'PY' || fail "$msg"
import json, os, sys
d = json.load(open(sys.argv[1], encoding="utf-8"))
args = sys.argv[3:]
PHASES = "discovery immersion exploration direction system expression handover".split()
if not eval(sys.argv[2]):
    sys.exit(1)
PY
}

# ---------------------------------------------------------------------------
# 1. Syntax
# ---------------------------------------------------------------------------

n=0
while IFS= read -r -d '' f; do
  bash -n "$f" || fail "bash -n: $f"; n=$((n + 1))
done < <(find "$REPO/skills" "$REPO/tests" -name '*.sh' -print0)
ok "bash -n on $n shell scripts"

python3 - "$REPO/skills" "$TMP/pyc" <<'PY' || fail "python3 py_compile failed (see above)"
import pathlib, py_compile, sys
root, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
files = sorted(root.rglob("*.py"))
for i, f in enumerate(files):
    py_compile.compile(str(f), cfile=str(out / f"{i}.pyc"), doraise=True)
print(f"✓ py_compile on {len(files)} Python files")
PY

for f in "$REPO"/apps/engine/*.mjs "$REPO"/apps/engine/ui/*.mjs; do
  [ -f "$f" ] || continue
  node --check "$f" || fail "node --check: $f"
done
ok "node --check on apps/engine/*.mjs"

python3 - "$REPO" <<'PY' || fail "invalid JSON (see above)"
import json, pathlib, re, sys
repo = pathlib.Path(sys.argv[1])
files = [repo / "apps/engine/stages.json"] + sorted((repo / "skills").rglob("*.json"))
for f in files:
    text = f.read_text(encoding="utf-8")
    if "/templates/" in f.as_posix():
        text = re.sub(r"\{\{[A-Z_]+\}\}", "null", text)  # scaffold placeholders, e.g. {{STACK_JSON}}
    try:
        json.loads(text)
    except ValueError as e:
        sys.exit(f"{f}: {e}")
print(f"✓ JSON valid: stages.json + {len(files) - 1} files under skills/")
PY

jcheck "$REPO/apps/engine/stages.json" \
  '[p["id"] for p in d["phases"] if not p.get("pseudo")] == PHASES and any(p["id"] == "protocol" for p in d["phases"])' \
  "stages.json does not list the seven phases in order plus protocol"
ok "stages.json: seven phases + protocol"

jcheck "$REPO/apps/engine/stages.json" \
  '(lambda s: [x["id"] for x in s["handover"]] == ["kit", "kit-test", "handover"] and s["handover"][0]["output"] == s["handover"][0]["actions"][0]["output"] == "07-handover/{{project.slug}}-brand-kit/kit.json" and "`handover` skill" in s["handover"][0]["actions"][0]["prompt"] and s["handover"][1]["output"] == "07-handover/kit-test.md" and [(x["output"], "`immersion` skill" in x["actions"][0]["prompt"]) for x in s["immersion"] if x["id"] == "foundation"] == [("02-immersion/foundation.md", True)])({p["id"]: p["steps"] for p in d["phases"]})' \
  "stages.json: foundation step without the immersion action, or handover without the kit and kit-test steps"
for f in '07-handover/{{slug}}-brand-kit/kit.json' '07-handover/kit-test.md' '02-immersion/foundation.md'; do
  grep -qF "$f" "$REPO/apps/engine/ui/index.html" || fail "ui/index.html does not list $f"
done
ok "stages.json + UI: foundation (immersion), kit and kit-test steps"

# ---------------------------------------------------------------------------
# 2. Scaffold
# ---------------------------------------------------------------------------

CANONICAL=(
  01-discovery/briefing.md 02-immersion/foundation.md 02-immersion/sources.md
  03-exploration/territories.md 04-direction/directions.md 06-expression/website/build.md
  07-handover/handover.md protocol/decisions.md protocol/log/README.md DESIGN.md CLAUDE.md TODO.md
)

for stack in none-given none nextjs framer webflow custom; do
  dir="$TMP/scaffold-$stack/Müller & Söhne (test)"
  mkdir -p "$dir"
  if [ "$stack" = none-given ]; then
    (cd "$dir" && bash "$SCAFFOLD" "$NAME" >"$TMP/scaffold.out" 2>&1) || { cat "$TMP/scaffold.out" >&2; fail "scaffold ($stack) exited non-zero"; }
    want=null
  else
    (cd "$dir" && bash "$SCAFFOLD" "$NAME" --stack "$stack" >"$TMP/scaffold.out" 2>&1) || { cat "$TMP/scaffold.out" >&2; fail "scaffold ($stack) exited non-zero"; }
    want="$stack"
  fi
  jcheck "$dir/project.json" 'd["schema"] == 2' "[$stack] project.json schema is not 2"
  jcheck "$dir/project.json" 'd["name"] == args[0]' "[$stack] name does not round-trip" "$NAME"
  jcheck "$dir/project.json" 'd["slug"] == args[0]' "[$stack] slug is not $SLUG" "$SLUG"
  jcheck "$dir/project.json" 'd["stack"]["website"] == (None if args[0] == "null" else args[0])' \
    "[$stack] stack.website is not $want" "$want"
  jcheck "$dir/project.json" \
    'list(d["phases"]) == PHASES and all(set(("status", "steps", "gate")) <= set(d["phases"][p]) for p in PHASES)' \
    "[$stack] project.json phases incomplete"
  for f in "${CANONICAL[@]}"; do
    [ -f "$dir/$f" ] || fail "[$stack] missing canonical file $f"
  done
  if [ "$stack" = framer ]; then
    [ -d "$dir/06-expression/website/framer/components" ] || fail "[framer] adapter folder missing"
    ls "$dir/06-expression/website/framer/components/"*.tsx >/dev/null 2>&1 || fail "[framer] no components copied"
  else
    [ ! -e "$dir/06-expression/website/framer" ] || fail "[$stack] Framer adapter folder present"
  fi
  [ -z "$(git -C "$dir" status --porcelain)" ] || fail "[$stack] git tree not clean after scaffold"
  git -C "$dir" rev-parse --verify -q HEAD >/dev/null || fail "[$stack] no scaffold commit"
  ok "scaffold --stack $stack: schema 2, name/slug/stack, 7 phases, canonical files, adapter, clean git"
done

dir="$TMP/scaffold-framer/Müller & Söhne (test)"
if (cd "$dir" && bash "$SCAFFOLD" "$NAME" --stack framer >/dev/null 2>&1); then fail "scaffolding twice into the same folder succeeded"; fi
ok "scaffold refuses an existing project"

mkdir -p "$TMP/scaffold-bad"
if (cd "$TMP/scaffold-bad" && bash "$SCAFFOLD" "Bad" --stack foo >/dev/null 2>&1); then fail "--stack foo was accepted"; fi
[ ! -e "$TMP/scaffold-bad/project.json" ] || fail "--stack foo wrote project.json"
ok "scaffold rejects --stack foo"

dir="$TMP/scaffold-none-given/Müller & Söhne (test)"
(cd "$dir" && bash "$SCAFFOLD" --adapter-only --stack framer >/dev/null 2>&1) || fail "--adapter-only --stack framer failed"
[ -d "$dir/06-expression/website/framer/components" ] || fail "--adapter-only did not add the Framer adapter"
ok "scaffold --adapter-only --stack framer adds the adapter"

out="$TMP/printout.md"
python3 "$REPO/skills/capture/scripts/print-protocol.py" "$dir" --out "$out" >/dev/null || fail "print-protocol failed"
grep -q "^# Discovery" "$out" && grep -q "^# Decisions" "$out" || fail "printout misses Discovery or Decisions"
[ -z "$(git -C "$dir" status --porcelain -- . ':!06-expression')" ] || fail "print-protocol wrote into the project"
ok "capture print-protocol renders a scaffolded project"

# ---------------------------------------------------------------------------
# 3. Questionnaire pipeline
# ---------------------------------------------------------------------------

P="$TMP/scaffold-nextjs/Müller & Söhne (test)"
SPEC="01-discovery/questionnaire/spec.json"
(cd "$P" && python3 "$QDIR/build-questionnaire.py" init --project "$NAME" --modules brand,website --out "$SPEC" >/dev/null) \
  || fail "build-questionnaire init failed"
jcheck "$P/$SPEC" '"core" in d["modules"] and "website" in d["modules"] and d["slug"] == args[0]' \
  "spec.json: modules or slug wrong (slug must match project.json)" "$SLUG"
(cd "$P" && python3 "$QDIR/build-questionnaire.py" build "$SPEC" >/dev/null 2>"$TMP/build.err") \
  || { cat "$TMP/build.err" >&2; fail "build-questionnaire build failed"; }
HTML="$P/01-discovery/questionnaire/$SLUG-questionnaire.html"
[ -s "$HTML" ] || fail "questionnaire HTML missing at 01-discovery/questionnaire/$SLUG-questionnaire.html"
grep -q '__SPEC__' "$HTML" && fail "questionnaire HTML still contains __SPEC__"
ok "questionnaire init + build (brand,website) → $SLUG-questionnaire.html"

# Answers in the shape the HTML exports: { project, slug, exportedAt, answers: { <id>: value } }.
ANS="$TMP/downloads/$SLUG-answers.json"
mkdir -p "$TMP/downloads"
python3 - "$P/$SPEC" "$ANS" <<'PY' || fail "could not craft answers JSON"
import json, sys
spec = json.load(open(sys.argv[1], encoding="utf-8"))
qs = [q for s in spec["sections"] for q in s["questions"]]
first = lambda *types: next(q for q in qs if q["type"] in types)
png = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="
answers = {
    first("text", "long")["id"]: "We make calm tools for loud industries.",
    first("slider")["id"]: 70,
    first("links")["id"]: [{"url": "https://example.com/liked", "note": "clear and quiet"}],
    first("images")["id"]: [{"name": "mood.png", "type": "image/png", "dataUrl": png, "caption": "this mood"}],
}
c = first("choice")
answers[c["id"]] = c["options"][0]
json.dump({"project": spec["project"], "slug": spec["slug"], "exportedAt": "2026-09-20T10:00:00.000Z", "answers": answers},
          open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False)
PY

ingest() { (cd "$P" && python3 "$QDIR/ingest-answers.py" "$ANS" --spec "$SPEC" --source mail \
  --link "https://mail.example.com/thread/1" --people "Anna (Client), Justin (smalltribe)" "$@"); }
logs() { find "$P/protocol/log" -name '*questionnaire*.md' | wc -l | tr -d ' '; }

ingest >/dev/null || fail "ingest-answers failed"
[ -s "$P/01-discovery/questionnaire.md" ] || fail "01-discovery/questionnaire.md not written"
grep -q 'We make calm tools for loud industries.' "$P/01-discovery/questionnaire.md" || fail "questionnaire.md lacks the text answer"
[ "$(logs)" = 1 ] || fail "expected one questionnaire log entry, found $(logs)"
LOG="$(find "$P/protocol/log" -name '*questionnaire*.md')"
python3 - "$LOG" <<'PY' || fail "log entry frontmatter incomplete: $LOG"
import sys
text = open(sys.argv[1], encoding="utf-8").read()
assert text.startswith("---\n"), "no frontmatter"
front = text.split("---\n")[1]
keys = {line.split(":", 1)[0] for line in front.splitlines() if ":" in line}
missing = {"date", "phase", "source", "link", "people", "kind"} - keys
assert not missing, f"missing {missing}"
PY
ls "$P/02-immersion/references/images/"q-*.png >/dev/null 2>&1 || fail "ingest did not save the dropped image"
grep -q '| https://example.com/liked |' "$P/02-immersion/references/references.md" || fail "ingest did not add the link to references.md"
[ -f "$P/01-discovery/questionnaire/$SLUG-answers.json" ] || fail "ingest did not store the raw answers copy"
grep -q 'data:image' "$P/01-discovery/questionnaire/$SLUG-answers.json" && fail "raw answers copy still carries image data"
ok "ingest → questionnaire.md, log entry (date/phase/source/link/people/kind), image, reference link, stripped raw copy"

before="$(shasum "$P/01-discovery/questionnaire.md")"
if ingest >/dev/null 2>&1; then fail "re-ingest without --replace succeeded"; fi
[ "$before" = "$(shasum "$P/01-discovery/questionnaire.md")" ] || fail "re-ingest without --replace changed questionnaire.md"
ok "re-ingest without --replace refuses"

ingest --replace >/dev/null || fail "ingest --replace failed"
[ "$(logs)" = 1 ] || fail "ingest --replace created a duplicate log entry ($(logs) entries)"
[ "$(grep -c '| https://example.com/liked |' "$P/02-immersion/references/references.md")" = 1 ] || fail "ingest --replace duplicated the reference link"
ok "ingest --replace: no duplicate log entry or reference link"

V1="$TMP/v1-project"
mkdir -p "$V1"
printf '{\n  "name": "Legacy",\n  "stages": { "briefing": { "status": "done" } }\n}\n' > "$V1/project.json"
if python3 "$QDIR/ingest-answers.py" "$ANS" --spec "$P/$SPEC" --project-dir "$V1" >/dev/null 2>&1; then fail "ingest accepted a v1 project.json"; fi
[ ! -e "$V1/01-discovery" ] || fail "ingest wrote into a v1 project"
ok "ingest refuses a v1 project.json and writes nothing"

# ---------------------------------------------------------------------------
# 4. App API (own port, own root, fake claude; never touches port 4321)
# ---------------------------------------------------------------------------

ROOT="$TMP/clients"
mkdir -p "$ROOT" "$TMP/bin"
cat > "$TMP/bin/claude" <<'SH'
#!/bin/sh
# Fake claude for the smoke test: answers --version, otherwise reports an empty successful run.
if [ "${1:-}" = "--version" ]; then echo "0.0.0 (smoke-test fake)"; exit 0; fi
echo '{"type":"result","subtype":"success","is_error":false,"result":"fake"}'
SH
chmod +x "$TMP/bin/claude"

PORT="$(python3 -c 'import socket; s = socket.socket(); s.bind(("127.0.0.1", 0)); print(s.getsockname()[1]); s.close()')"
[ "$PORT" != 4321 ] || fail "picked port 4321"
PATH="$TMP/bin:$PATH" BRAND_ENGINE_ROOT="$ROOT" node "$ENGINE" --port "$PORT" >"$TMP/server.log" 2>&1 &
SERVER_PID=$!
BASE="http://127.0.0.1:$PORT"

for _ in $(seq 1 100); do
  curl -sf "$BASE/api/health" -o "$TMP/health.json" 2>/dev/null && break
  kill -0 "$SERVER_PID" 2>/dev/null || fail "engine exited during start-up"
  sleep 0.1
done
[ -s "$TMP/health.json" ] || fail "engine did not answer /api/health within 10 s"
jcheck "$TMP/health.json" 'd["ok"] is True and os.path.realpath(d["root"]) == os.path.realpath(args[0])' "health: ok/root wrong" "$ROOT"
ok "engine up on port $PORT (/api/health, root = temp dir)"

# api METHOD PATH [JSON] → prints the HTTP status, body in $TMP/body.json
api() {
  local method="$1" path="$2" data="${3:-}"
  if [ -n "$data" ]; then
    curl -s -X "$method" -H 'Content-Type: application/json' --data-binary "$data" -o "$TMP/body.json" -w '%{http_code}' "$BASE$path"
  else
    curl -s -X "$method" -o "$TMP/body.json" -w '%{http_code}' "$BASE$path"
  fi
}
expect() { # expect STATUS METHOD PATH [JSON]
  local want="$1"; shift
  local got; got="$(api "$@")"
  [ "$got" = "$want" ] || { cat "$TMP/body.json" >&2; fail "$1 $2 → $got, expected $want"; }
}

expect 200 GET /api/stages
jcheck "$TMP/body.json" '[p["id"] for p in d["phases"]] == PHASES + ["protocol"]' "/api/stages: not the seven phases + protocol"
ok "GET /api/stages → seven phases + protocol"

BODY="$(python3 -c 'import json, sys; print(json.dumps({"name": sys.argv[1], "stack": "framer"}))' "$NAME")"
expect 201 POST /api/projects "$BODY"
jcheck "$TMP/body.json" 'd["slug"] == args[0] and d["schema"] == 2' "POST /api/projects: slug/schema wrong" "$SLUG"
PJ="$ROOT/$SLUG/project.json"
jcheck "$PJ" 'd["schema"] == 2 and d["name"] == args[0] and d["stack"]["website"] == "framer" and list(d["phases"]) == PHASES' \
  "created project.json is not v2 / framer" "$NAME"
[ -d "$ROOT/$SLUG/06-expression/website/framer/components" ] || fail "created project has no Framer adapter"
[ -f "$ROOT/$SLUG/01-discovery/briefing.md" ] || fail "created project has no v2 tree"
ok "POST /api/projects {stack: framer} → 201, v2 folder with Framer adapter"

expect 409 POST /api/projects "$BODY"
ok "POST /api/projects twice → 409"

expect 200 GET "/api/projects/$SLUG"
jcheck "$TMP/body.json" 'd["schema"] == 2 and d["legacy"] is None and d["project"]["slug"] == args[0] and "01-discovery/briefing.md" in d["files"]' \
  "GET /api/projects/:slug: wrong shape" "$SLUG"
ok "GET /api/projects/$SLUG"

jcheck "$TMP/body.json" 'd["files"]["02-immersion/foundation.md"]["exists"] and d["files"]["02-immersion/foundation.md"]["placeholders"] > 0 and d["files"]["07-handover/" + args[0] + "-brand-kit/kit.json"]["exists"] is False and d["files"]["07-handover/kit-test.md"]["exists"] is False' \
  "GET /api/projects/:slug: foundation, kit.json or kit-test.md not reported" "$SLUG"
mkdir -p "$ROOT/$SLUG/07-handover/$SLUG-brand-kit"
echo '{"status": "draft"}' > "$ROOT/$SLUG/07-handover/$SLUG-brand-kit/kit.json"
echo '# Kit test' > "$ROOT/$SLUG/07-handover/kit-test.md"
expect 200 GET "/api/projects/$SLUG"
jcheck "$TMP/body.json" 'd["files"]["07-handover/" + args[0] + "-brand-kit/kit.json"]["exists"] and d["files"]["07-handover/kit-test.md"]["exists"]' \
  "GET /api/projects/:slug: an existing kit.json or kit-test.md is not reported" "$SLUG"
expect 400 POST "/api/projects/$SLUG/run" '{"step": "kit", "action": "build-kit", "inputs": {}}'
jcheck "$TMP/body.json" '"tokens.json" in d["error"]' "kit run rejection is not about the missing tokens.json"
ok "foundation, kit.json (path with the slug) and kit-test.md reported; kit build without tokens.json → 400"

expect 200 PATCH "/api/projects/$SLUG" '{"phases": {"discovery": {"steps": {"intake": "review"}}}}'
jcheck "$PJ" 'd["phases"]["discovery"]["steps"]["intake"] == "review" and "updated" in d' "PATCH step status not in project.json"
ok "PATCH step status → written to project.json"

status="$(api PATCH "/api/projects/$SLUG" '{"phases": {"discovery": {"steps": {"intake": "bogus"}}}}')"
case "$status" in 4??) ;; *) fail "PATCH invalid step status → $status, expected 4xx";; esac
jcheck "$PJ" 'd["phases"]["discovery"]["steps"]["intake"] == "review"' "invalid PATCH changed project.json"
ok "PATCH invalid status → $status, project.json unchanged"

mkdir -p "$ROOT/legacy-v1"
printf '{\n  "name": "Legacy",\n  "stages": { "briefing": { "status": "done" }, "proposal": { "status": "todo" } }\n}\n' > "$ROOT/legacy-v1/project.json"
cp "$ROOT/legacy-v1/project.json" "$TMP/v1.orig"
expect 200 GET /api/projects
jcheck "$TMP/body.json" 'any(p["slug"] == "legacy-v1" and p["legacy"] == "v1" and p["schema"] == 1 for p in d) and any(p["slug"] == args[0] for p in d)' \
  "GET /api/projects: v1 project not listed as v1" "$SLUG"
expect 200 GET /api/projects/legacy-v1
expect 409 PATCH /api/projects/legacy-v1 '{"phases": {"discovery": {"status": "active"}}}'
expect 409 POST /api/projects/legacy-v1/run '{"step": "intake", "action": "build-briefing", "inputs": {}}'
cmp -s "$TMP/v1.orig" "$ROOT/legacy-v1/project.json" || fail "v1 project.json was modified"
ok "v1 project listed as v1, PATCH/run → 409, file byte-identical"

expect 201 POST /api/projects '{"name": "Next Co", "stack": "nextjs"}'
expect 400 POST /api/projects/next-co/run '{"step": "website", "action": "bootstrap", "inputs": {}}'
jcheck "$TMP/body.json" '"stack.website" in d["error"]' "run rejection is not about stack.website"
[ ! -e "$ROOT/next-co/.engine/runs.log" ] || fail "rejected run still started"
ok "POST /run Framer bootstrap on a nextjs project → 400 (stack.website)"

# ---------------------------------------------------------------------------
# 5. Brand kit: derived tokens, kit build and lint, kit test, gate, zip
# ---------------------------------------------------------------------------

FIX="$REPO/tests/fixtures/kit"
TOKENS_PY="$REPO/skills/handover/scripts/build-tokens.py"
KIT_PY="$REPO/skills/handover/scripts/build-kit.py"
KT_PY="$REPO/skills/kit-test/scripts/kit-test.py"

mkdir -p "$TMP/tok"
cp "$FIX/tokens.json" "$TMP/tok/tokens.json"
python3 "$TOKENS_PY" "$TMP/tok/tokens.json" >/dev/null || fail "build-tokens failed on the fixture"
grep -q -- '--color-accent: #FF5A1F;' "$TMP/tok/tokens.css" || fail "tokens.css lacks --color-accent"
grep -q -- '--color-link: var(--color-accent);' "$TMP/tok/tokens.css" || fail "tokens.css does not keep the reference as var()"
grep -q -- '--typography-display-h1-font-size: 64px;' "$TMP/tok/tokens.css" || fail "tokens.css does not flatten the typography composite"
grep -q -- '--text-display-h1--line-height: 1.05;' "$TMP/tok/tailwind.css" || fail "tailwind.css lacks the text theme variable"
grep -q -- '--ease-out: cubic-bezier(0.16, 1, 0.3, 1);' "$TMP/tok/tailwind.css" || fail "tailwind.css lacks the ease theme variable"
python3 "$TOKENS_PY" "$TMP/tok/tokens.json" --check >/dev/null || fail "build-tokens --check fails right after a build"
echo '/* hand edit */' >> "$TMP/tok/tokens.css"
if python3 "$TOKENS_PY" "$TMP/tok/tokens.json" --check >/dev/null 2>&1; then fail "build-tokens --check accepted a hand-edited tokens.css"; fi
printf '{ "color": { "$type": "color", "a": { "$value": "{color.nope}" } } }\n' > "$TMP/tok/bad.json"
if python3 "$TOKENS_PY" "$TMP/tok/bad.json" --out "$TMP/tok/bad" >/dev/null 2>&1; then fail "build-tokens accepted an unknown reference"; fi
printf '{ "color": { "a": { "$value": "#fff" } } }\n' > "$TMP/tok/bad.json"
if python3 "$TOKENS_PY" "$TMP/tok/bad.json" --out "$TMP/tok/bad" >/dev/null 2>&1; then fail "build-tokens accepted a token without \$type"; fi
ok "build-tokens: css + tailwind from the fixture, --check catches a hand edit, invalid tokens refused"

K="$TMP/kit-project"
cp -R "$TMP/scaffold-webflow/Müller & Söhne (test)" "$K"
KIT="$K/07-handover/$SLUG-brand-kit"
if python3 "$KIT_PY" "$K" >/dev/null 2>&1; then fail "build-kit built a kit without tokens.json"; fi
cp "$FIX/DESIGN.md" "$K/DESIGN.md"
cp "$FIX/tokens.json" "$K/05-system/tokens/tokens.json"
cp "$FIX/foundation.md" "$K/02-immersion/foundation.md"
cp "$FIX/decisions.md" "$K/protocol/decisions.md"
echo '<svg xmlns="http://www.w3.org/2000/svg"/>' > "$K/05-system/logo/logo.svg"
if python3 "$KIT_PY" "$K" --final >"$TMP/kit.out" 2>&1; then fail "--final passed with the scaffold's unfilled logo/usage.md"; fi
grep -qF '05-system/logo/usage.md' "$TMP/kit.out" || fail "report does not name the open placeholders in logo/usage.md"
cp "$FIX/logo-usage.md" "$K/05-system/logo/usage.md"
if python3 "$KIT_PY" "$K" --final >"$TMP/kit.out" 2>&1; then fail "--final passed although guidance names motif files the kit lacks"; fi
grep -qF 'points at `assets/motifs/`, which has no files in the kit' "$TMP/kit.out" || { cat "$TMP/kit.out" >&2; fail "report does not flag the missing motif files"; }
echo '<svg xmlns="http://www.w3.org/2000/svg"/>' > "$K/05-system/assets/motifs/hatch.svg"

python3 "$KIT_PY" "$K" --final >"$TMP/kit.out" 2>&1 || { cat "$TMP/kit.out" >&2; fail "build-kit --final failed on the fixture"; }
for f in README.md how-to-prompt.md kit.json brand/decisions.md brand/verbal/positioning.md brand/verbal/voice-and-tone.md \
         brand/visual/attitude.md brand/visual/color.md brand/visual/typography.md brand/visual/layout.md brand/visual/motion.md \
         brand/visual/motifs.md brand/visual/checklist.md tokens/tokens.json tokens/tokens.css tokens/tailwind.css logo/logo.svg logo/usage.md assets/motifs/hatch.svg brand/visual/components.md \
         "skill/$SLUG-brand/SKILL.md" "skill/$SLUG-brand/README.md" "skill/$SLUG-brand/brand/visual/color.md" "skill/$SLUG-brand/tokens/tokens.css"; do
  [ -s "$KIT/$f" ] || fail "kit misses $f"
done
jcheck "$KIT/kit.json" 'd["status"] == "final" and d["tested"] is False and not d["lint"]["errors"] and not d["lint"]["open"] and d["lint"]["rules_with_reason"] == 2 and "DESIGN.md" in d["sources"]' \
  "kit.json: status, tested, lint or sources wrong"
grep -q -- '| `color.accent` | `--color-accent` | #FF5A1F |' "$KIT/brand/visual/color.md" || fail "color.md lacks the generated values table"
grep -q 'D-001.*Why: As a fill it drowned the figures' "$KIT/brand/visual/color.md" || fail "color.md lacks the reason of the cited decision"
grep -q 'motion.ease-out' "$KIT/brand/visual/motion.md" || fail "### Motion was not split out into motion.md"
if grep -q 'motion.ease-out' "$KIT/brand/visual/layout.md"; then fail "### Motion is still in layout.md"; fi
grep -q 'plant managers in mid-sized factories$' "$KIT/brand/verbal/positioning.md" || fail "positioning.md lost the positioning line"
if grep -rq -- '<!-- src' "$KIT"; then fail "foundation source markers leaked into the kit"; fi
if grep -q 'Open questions' "$KIT/brand/verbal/positioning.md" "$KIT/brand/verbal/voice-and-tone.md"; then fail "foundation's open questions leaked into the kit"; fi
grep -q 'assets/motifs/' "$KIT/brand/visual/motifs.md" || fail "project path not rewritten to its kit path"
if grep -rnE '`(0[1-7]-[a-z]+|protocol)/' "$KIT/brand" "$KIT/README.md" >/dev/null; then fail "kit guidance still points at project paths"; fi
if grep -q 'log/2026' "$KIT/brand/decisions.md"; then fail "kit decisions.md leaks internal log links"; fi
grep -q '`brand/visual/color.md`' "$KIT/README.md" || fail "README routing lacks the colour row"
grep -q '`logo/usage.md`' "$KIT/README.md" || fail "README routing does not send logo work to logo/usage.md"
jcheck "$KIT/kit.json" 'not d["lint"]["warnings"]' "the complete fixture still produces warnings"
python3 "$KIT_PY" "$K" --check >/dev/null || fail "build-kit --check fails right after a build"
ok "build-kit --final: unfilled logo rules and missing motif files refused; then files, values tables, reasons, motion split, paths rewritten, routing, kit.json, --check"

# lint_case NAME FILE LINE EXPECTED-TEXT [HEADING]: add LINE to FILE (at the end, or right under HEADING),
# expect --final to fail with EXPECTED-TEXT, restore.
lint_case() {
  local name="$1" file="$2" line="$3" want="$4" under="${5:-}"
  cp "$K/$file" "$TMP/lint.orig"
  if [ -n "$under" ]; then
    awk -v h="$under" -v l="$line" '{ print } $0 == h { print ""; print l }' "$TMP/lint.orig" > "$K/$file"
  else
    printf '\n%s\n' "$line" >> "$K/$file"
  fi
  if python3 "$KIT_PY" "$K" --final >"$TMP/lint.out" 2>&1; then cat "$TMP/lint.out" >&2; fail "lint ($name): --final passed"; fi
  grep -qF -- "$want" "$TMP/lint.out" || { cat "$TMP/lint.out" >&2; fail "lint ($name): report lacks '$want'"; }
  python3 "$KIT_PY" "$K" >/dev/null 2>&1 || fail "lint ($name): the draft build failed"
  jcheck "$KIT/kit.json" 'd["status"] == "draft"' "lint ($name): kit not marked draft"
  cp "$TMP/lint.orig" "$K/$file"
}
lint_case "raw colour"       DESIGN.md '- Hover uses #FF0000.' 'raw colour #FF0000'
lint_case "unknown token"    DESIGN.md '- Use `color.nope` for links.' 'names token `color.nope`'
lint_case "unknown decision" DESIGN.md '- Square bands (D-999).' 'cites D-999'
lint_case "placeholder"      DESIGN.md '- _[hover state]_' 'placeholder _[hover state]_'
lint_case "placeholder in foundation" 02-immersion/foundation.md '- _[tagline]_' '02-immersion/foundation.md' '## Voice'
python3 "$KIT_PY" "$K" --final >/dev/null 2>&1 || fail "build-kit --final fails after the sources were restored"
ok "build-kit lint: raw colour, unknown token, unknown decision, open placeholder → no final kit, draft still builds"

mkdir -p "$TMP/foreign/07-handover/$SLUG-brand-kit" "$TMP/foreign/05-system/tokens"
cp "$K/project.json" "$TMP/foreign/project.json"
cp "$K/DESIGN.md" "$TMP/foreign/DESIGN.md"
cp "$FIX/tokens.json" "$TMP/foreign/05-system/tokens/"
echo "hand-made" > "$TMP/foreign/07-handover/$SLUG-brand-kit/notes.md"
if python3 "$KIT_PY" "$TMP/foreign" >/dev/null 2>&1; then fail "build-kit replaced a folder that is not a built kit"; fi
[ -f "$TMP/foreign/07-handover/$SLUG-brand-kit/notes.md" ] || fail "build-kit deleted a hand-made folder"
ok "build-kit refuses to replace a folder without kit.json"

if python3 "$KIT_PY" "$K" --final --zip >/dev/null 2>&1; then fail "--zip succeeded with the kit-test gate open"; fi
[ ! -e "$K/07-handover/$SLUG-brand-kit.zip" ] || fail "a zip was written with the gate open"
if python3 "$KT_PY" gate "$K" >/dev/null 2>&1; then fail "kit-test gate passed without a run"; fi
ok "zip and gate refuse an untested kit"

RUN="$(python3 "$KT_PY" prepare "$K" --task page-404)" || fail "kit-test prepare failed"
[ -f "$RUN/BRIEF.md" ] && [ -f "$RUN/kit/README.md" ] && [ -d "$RUN/out" ] || fail "run folder incomplete"
[ ! -e "$RUN/kit/skill" ] && [ ! -e "$RUN/kit/kit.json" ] || fail "run kit copy carries skill/ or kit.json"
case "$RUN" in "$K"/*) fail "run folder is inside the project";; esac
cat > "$RUN/out/index.html" <<'HTML'
<!doctype html><html><head><link rel="stylesheet" href="../kit/tokens/tokens.css"><style>
body { background: var(--color-paper); color: #111111; font-family: "Comic Sans", sans-serif; transition: opacity 300ms; }
h1 { color: var(--color-brand); background: rgb(255, 0, 0); }
</style></head><body><h1>Outage</h1><p>We optimise.</p></body></html>
HTML
cat > "$RUN/out/trace.json" <<'JSON'
{ "files_read": ["brand/visual/color.md", "brand/visual/nope.md"],
  "choices": [ { "what": "hover lift", "source": null, "invented": true }, { "what": "x", "source": "somewhere", "invented": false } ],
  "missing": ["What does a 404 sound like?"] }
JSON
python3 "$KT_PY" score "$RUN" >/dev/null || fail "kit-test score failed"
jcheck "$RUN/score.json" 'all(k in d["violations"] for k in ("raw-colour", "unknown-var", "raw-font", "raw-duration", "avoided-word", "bad-source", "routing-skipped")) and len(d["violations"]["raw-colour"]) == 2 and len(d["violations"]["avoided-word"]) == 2 and d["invented"] == 1 and d["unanswered"] == 1' \
  "score.json misses a violation class on the broken run"
if python3 "$KT_PY" score "$RUN" --gate >/dev/null 2>&1; then fail "score --gate passed a broken run"; fi
if python3 "$KT_PY" save "$RUN" "$K" --gaps 2 >/dev/null 2>&1; then fail "save accepted a run without report.md"; fi
echo "# page-404: gaps" > "$RUN/report.md"
python3 "$KT_PY" save "$RUN" "$K" --gaps 2 >/dev/null || fail "kit-test save failed"
jcheck "$K/07-handover/kit-tests/runs.json" 'len(d) == 1 and d[0]["verdict"] == "gaps" and d[0]["gaps"] == 2' "runs.json: broken run not recorded as gaps"
rm -rf "$RUN"
ok "kit-test: broken run → every violation class found, --gate fails, saved as gaps"

# good_run TASK: a clean run of one task, saved with zero gaps.
good_run() {
  local run; run="$(python3 "$KT_PY" prepare "$K" --task "$1")" || fail "prepare $1 failed"
  python3 - "$run" <<'PY' || fail "could not write the clean run for $1"
import json, pathlib, sys
run = pathlib.Path(sys.argv[1]); meta = json.load(open(run / "run.json"))
page = ('<!doctype html><html><head><link rel="stylesheet" href="../kit/tokens/tokens.css"><style>'
        'body { background: var(--color-paper); color: var(--color-ink); font-family: var(--font-body), sans-serif; '
        'transition: opacity var(--motion-duration-state) var(--motion-ease-out); }</style></head><body><h1>No surprise downtime</h1></body></html>')
text = page if meta["deliverable"].endswith(".html") else "Subject: Plan your downtime\n"
(run / "out" / meta["deliverable"]).write_text(text, encoding="utf-8")
json.dump({"files_read": ["README.md", "brand/visual/attitude.md", "brand/visual/color.md"],
           "choices": [{"what": "Paper canvas", "source": "brand/visual/color.md § Colour", "invented": False}], "missing": []},
          open(run / "out" / "trace.json", "w"))
PY
  python3 "$KT_PY" score "$run" --gate >/dev/null || fail "score --gate failed on the clean run of $1"
  echo "# $1: pass" > "$run/report.md"
  python3 "$KT_PY" save "$run" "$K" --gaps 0 >/dev/null || fail "save failed for $1"
  rm -rf "$run"
}
TASKS="$(python3 "$KT_PY" list "$K" | awk 'NR > 1 { print $1 }')"
[ "$(echo "$TASKS" | wc -w | tr -d ' ')" -ge 2 ] || fail "kit-test list shows fewer than two applicable tasks"
first=1
for t in $TASKS; do
  good_run "$t"
  if [ "$first" = 1 ]; then
    if python3 "$KT_PY" gate "$K" >/dev/null 2>&1; then fail "gate passed with tasks still not run"; fi
    first=0
  fi
done
python3 "$KT_PY" gate "$K" >/dev/null || fail "gate still open after a clean run of every task"
grep -q '^\*\*Gate:\*\* passed' "$K/07-handover/kit-test.md" || fail "kit-test.md does not show the gate as passed"
python3 "$KIT_PY" "$K" --final --zip >/dev/null 2>&1 || fail "--zip failed with the gate passed"
[ -s "$K/07-handover/$SLUG-brand-kit.zip" ] || fail "zip missing"
jcheck "$KIT/kit.json" 'd["tested"] is True' "kit.json not marked tested"
python3 - "$K/07-handover/$SLUG-brand-kit.zip" "$SLUG" <<'PY' || fail "zip content wrong"
import sys, zipfile
names = zipfile.ZipFile(sys.argv[1]).namelist()
root = sys.argv[2] + "-brand-kit/"
assert all(n.startswith(root) for n in names) and root + "README.md" in names and root + "tokens/tokens.css" in names, names[:5]
PY
ok "kit-test: clean run of every applicable task → gate passed, kit.json tested, zip written"

printf '\n- Links are underlined.\n' >> "$K/DESIGN.md"
if python3 "$KIT_PY" "$K" --check >/dev/null 2>&1; then fail "build-kit --check missed a changed source"; fi
if python3 "$KT_PY" prepare "$K" --task page-404 >/dev/null 2>&1; then fail "kit-test prepare accepted a stale kit"; fi
python3 "$KIT_PY" "$K" --final >/dev/null 2>&1 || fail "rebuild after a source change failed"
if python3 "$KT_PY" gate "$K" >/dev/null 2>&1; then fail "gate stayed passed after the sources changed"; fi
jcheck "$KIT/kit.json" 'd["tested"] is False' "kit.json still marked tested after the sources changed"
ok "a source change makes the kit stale and reopens the gate"

# ---------------------------------------------------------------------------
# 6. Foundation check (immersion)
# ---------------------------------------------------------------------------

CF_PY="$REPO/skills/immersion/scripts/check-foundation.py"
FFIX="$REPO/tests/fixtures/foundation"
# cf DIR EXPR MESSAGE: the JSON report of DIR has to satisfy EXPR (over d["total"] as t and d).
cf() {
  python3 "$CF_PY" "$1" --json > "$TMP/cf.json" || true
  jcheck "$TMP/cf.json" "(lambda t: $2)(d['total'])" "$3"
}
# cf_case NAME PYTHON-EDIT: a copy of the fixture whose foundation text `s` is rewritten by the edit.
cf_case() {
  rm -rf "$TMP/cf-$1"; cp -R "$FFIX" "$TMP/cf-$1"
  python3 - "$TMP/cf-$1/02-immersion/foundation.md" "$2" <<'PY'
import pathlib, sys
p = pathlib.Path(sys.argv[1]); s = p.read_text(encoding="utf-8")
before = s
exec(sys.argv[2])
assert s != before, "edit changed nothing"
p.write_text(s, encoding="utf-8")
PY
}

SCAF="$TMP/scaffold-webflow/Müller & Söhne (test)"
python3 "$CF_PY" "$SCAF" --strict >/dev/null || fail "check-foundation fails on the scaffolded template"
cf "$SCAF" 't["lines"] == 0 and t["open"] == 21 and not d["malformed"] and all(s["status"] == "open" for s in d["sections"])' \
  "check-foundation: the template is not seven open sections with 21 placeholders"
python3 "$CF_PY" "$FFIX" --strict >/dev/null || fail "check-foundation --strict fails on the traced fixture"
python3 "$CF_PY" "$FFIX/02-immersion/foundation.md" | grep -q '^Vocabulary  *filled ' || fail "check-foundation: file argument or the text report is wrong"
cf "$FFIX" 't == {"lines": 8, "open": 12, "untraced": 0, "unresolved": 0, "quotes": 0} and [s["status"] for s in d["sections"]] == ["partial", "partial", "open", "partial", "filled", "open", "partial"]' \
  "check-foundation: fixture totals or section statuses wrong"

cf_case untraced 's = s.replace("- _[value —", "- Reliability: plans hold\n- _[value —")'
python3 "$CF_PY" "$TMP/cf-untraced" >/dev/null || fail "check-foundation exits non-zero on an untraced line without --strict"
if python3 "$CF_PY" "$TMP/cf-untraced" --strict >/dev/null; then fail "check-foundation --strict accepted an untraced line"; fi
cf "$TMP/cf-untraced" 't["untraced"] == 1 and "Reliability" in d["untraced"][0] and not d["malformed"]' "check-foundation: untraced line not reported"

cf_case unresolved 's = s.replace("01-discovery/briefing.md § Audience", "01-discovery/nope.md").replace("(D-003)", "(D-099)")'
python3 "$CF_PY" "$TMP/cf-unresolved" >/dev/null || fail "check-foundation exits non-zero on an unresolved marker without --strict"
cf "$TMP/cf-unresolved" 't["unresolved"] == 2 and not d["malformed"]' "check-foundation: missing source file or unregistered decision not reported"

cf_case quote 's = s.replace("a startup pitch", "a late-night infomercial")'
cf "$TMP/cf-quote" 't["quotes"] == 1 and t["untraced"] == 0' "check-foundation: a quote that is not in its source is not reported"

cf_case section 's = s.replace("## Values\n", "")'
if python3 "$CF_PY" "$TMP/cf-section" >/dev/null; then fail "check-foundation accepted a foundation without ## Values"; fi
cf_case label 's = s.replace("- **Unlike:** _[alternatives, named]_\n", "")'
if python3 "$CF_PY" "$TMP/cf-label" >/dev/null; then fail "check-foundation accepted a foundation without the Unlike line"; fi
cf_case column 's = s.replace("| downtime | outage |", "| downtime | outage (D-003) |")'
if python3 "$CF_PY" "$TMP/cf-column" >/dev/null; then fail "check-foundation accepted a marker in the Not column"; fi
cf_case marker 's = s.replace("<!-- src: 02-immersion/audit/content/home.md -->", "<!-- src: -->", 1)'
if python3 "$CF_PY" "$TMP/cf-marker" >/dev/null; then fail "check-foundation accepted an empty source marker"; fi
if python3 "$CF_PY" "$TMP/no-such-project" >/dev/null; then fail "check-foundation accepted a missing foundation"; fi
ok "check-foundation: template, traced fixture, untraced line, unresolved marker, wrong quote; malformed structure (section, label, column, marker, file) → exit 1"

# ---------------------------------------------------------------------------
# 7. v1 path guard
# ---------------------------------------------------------------------------

V1_PATHS='brand/briefing|brand/questionnaire|brand/references|brand/sources|proposal/proposal|framer/notes|content/source'
if hits="$(grep -rnIE "$V1_PATHS" "$REPO/skills" "$REPO/apps/engine" "$REPO/README.md" "$REPO/CLAUDE.md")"; then
  printf '%s\n' "$hits" >&2
  fail "v1 paths found outside docs/ (see above)"
fi
ok "no v1 paths in skills/, apps/engine/, README.md, CLAUDE.md"

printf '\nAll smoke checks passed in %ss.\n' "$(( $(date +%s) - START ))"
