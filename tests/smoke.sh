#!/usr/bin/env bash
# Smoke test for brand-system-engine: syntax, scaffold, questionnaire pipeline, app API, v1 path guard.
# Needs only bash, python3, node, curl, git. Never calls Claude (a fake `claude` is put on the server's PATH).
#
#   bash tests/smoke.sh
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SCAFFOLD="$REPO/skills/new-brand-project/scripts/scaffold.sh"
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
# 5. v1 path guard
# ---------------------------------------------------------------------------

V1_PATHS='brand/briefing|brand/questionnaire|brand/references|brand/sources|proposal/proposal|framer/notes|content/source'
if hits="$(grep -rnIE "$V1_PATHS" "$REPO/skills" "$REPO/apps/engine" "$REPO/README.md" "$REPO/CLAUDE.md")"; then
  printf '%s\n' "$hits" >&2
  fail "v1 paths found outside docs/ (see above)"
fi
ok "no v1 paths in skills/, apps/engine/, README.md, CLAUDE.md"

printf '\nAll smoke checks passed in %ss.\n' "$(( $(date +%s) - START ))"
