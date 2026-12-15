#!/usr/bin/env bash
# Scaffold a brand project (project folder spec v2) in the current directory.
# Usage:
#   bash scripts/scaffold.sh "<Project name>" [--stack <nextjs|framer|webflow|custom|none>]   # none: no content/, launch.md or website asks
#   bash scripts/scaffold.sh --adapter-only --stack <stack>   # add the website adapter to an existing project
set -euo pipefail

NAME=""
STACK=""
ADAPTER_ONLY=0
while [ $# -gt 0 ]; do
  case "$1" in
    --stack)
      [ $# -ge 2 ] || { echo "--stack needs a value: nextjs | framer | webflow | custom | none" >&2; exit 1; }
      STACK="$2"; shift 2;;
    --stack=*) STACK="${1#--stack=}"; shift;;
    --adapter-only) ADAPTER_ONLY=1; shift;;
    --*) echo "Unknown option: $1" >&2; exit 1;;
    *)
      if [ -n "$NAME" ]; then echo "Unexpected argument: $1 (quote the project name)" >&2; exit 1; fi
      NAME="$1"; shift;;
  esac
done

case "$STACK" in
  ""|nextjs|framer|webflow|custom|none) ;;
  *) echo "Unknown stack '$STACK'. Use one of: nextjs | framer | webflow | custom | none" >&2; exit 1;;
esac

NAME="${NAME:-$(basename "$PWD")}"
SKILL_DIR="$(cd "$(dirname "$0")/.." && pwd)"
TPL="$SKILL_DIR/assets/templates"
WEB="06-expression/website"
TODAY="$(date +%d.%m.%Y)"
DATE_ISO="$(date +%Y-%m-%d)"
# German umlauts and ß are transliterated before non-ASCII is dropped ("Müller" → muller would lose meaning; → mueller).
SLUG="$(printf '%s' "$NAME" | sed -e 's/ä/ae/g' -e 's/ö/oe/g' -e 's/ü/ue/g' -e 's/Ä/ae/g' -e 's/Ö/oe/g' -e 's/Ü/ue/g' -e 's/ß/ss/g' | LC_ALL=C tr '[:upper:]' '[:lower:]' | LC_ALL=C tr -cs 'a-z0-9' '-' | sed -e 's/^-*//' -e 's/-*$//')"

# The website adapter is the stack-specific folder under 06-expression/website/.
# Only Framer ships one today; the other stacks are recorded and get theirs from a stack adapter later.
install_adapter() {
  case "$STACK" in
    framer)
      mkdir -p "$WEB/framer/components/examples" "$WEB/framer/guides"
      cp "$SKILL_DIR/assets/components/core/"*.tsx "$WEB/framer/components/"
      cp "$SKILL_DIR/assets/components/core/README.md" "$WEB/framer/components/README.md"
      cp "$SKILL_DIR/assets/components/examples/README.md" "$WEB/framer/components/examples/README.md"
      cp "$SKILL_DIR/references/framer-bootstrap.md" "$WEB/framer/guides/"
      cp "$SKILL_DIR/references/taste-layer.md" "$WEB/framer/guides/"
      echo "Installed the Framer adapter in $WEB/framer/ (components, guides).";;
    nextjs|webflow|custom)
      echo "Stack '$STACK' recorded. Its adapter folder comes from a stack adapter that is not part of this skill yet.";;
    none)
      echo "No website: no adapter folder.";;
    "")
      echo "Stack not decided yet: no adapter folder. Run again with --adapter-only --stack <stack> once it is.";;
  esac
}

if [ "$ADAPTER_ONLY" = 1 ]; then
  [ -f project.json ] || { echo "No project.json in $PWD: --adapter-only works on an existing project." >&2; exit 1; }
  [ -n "$STACK" ] || { echo "--adapter-only needs --stack <stack>." >&2; exit 1; }
  if [ "$STACK" = framer ] && [ -d "$WEB/framer" ]; then
    echo "$WEB/framer already exists; not overwriting it." >&2; exit 1
  fi
  install_adapter
  echo "Now set project.json → stack.website and $WEB/build.md § Stack to match."
  exit 0
fi

# Names carry "&", "/" and quotes; escape them before they reach sed and JSON.
sed_escape() { printf '%s' "$1" | sed -e 's/[\/&\\]/\\&/g'; }
json_escape() { printf '%s' "$1" | sed -e 's/\\/\\\\/g' -e 's/"/\\"/g'; }
NAME_SED="$(sed_escape "$NAME")"
NAME_JSON_SED="$(sed_escape "$(json_escape "$NAME")")"

if [ -f "project.json" ] || [ -f "DESIGN.md" ]; then
  echo "project.json or DESIGN.md already exists in $PWD; refusing to scaffold over an existing project." >&2
  exit 1
fi

case "$PWD" in
  *CloudStorage*|*"Google Drive"*|*Dropbox*|*iCloud*)
    echo "$PWD is inside a synced cloud folder. Project folders are git repositories and live under ~/dev; heavy media stays on the drive and is linked from 02-immersion/sources.md." >&2
    echo "Create the folder under ~/dev and run the scaffold there." >&2
    exit 1;;
esac

# Stack-dependent values for project.json and build.md.
case "$STACK" in
  "")      STACK_JSON='null';      STACK_LABEL='_[not decided yet: Claude Code + Next.js / Framer / Webflow / custom / no website]_'; BUILD_HOME='_[decided with the stack]_';;
  nextjs)  STACK_JSON='"nextjs"';  STACK_LABEL='Claude Code + Next.js'; BUILD_HOME="\`$WEB/site/\` (Next.js app, created by the stack adapter)";;
  framer)  STACK_JSON='"framer"';  STACK_LABEL='Framer';                BUILD_HOME="The Framer project (URL below); components and guides in \`$WEB/framer/\`";;
  webflow) STACK_JSON='"webflow"'; STACK_LABEL='Webflow';               BUILD_HOME="The Webflow site (URL below); notes in \`$WEB/webflow/\` (created by the stack adapter)";;
  custom)  STACK_JSON='"custom"';  STACK_LABEL='custom';                BUILD_HOME="_[repository / tool]_; notes in \`$WEB/custom/\` (created by the stack adapter)";;
  none)    STACK_JSON='"none"';    STACK_LABEL='no website';            BUILD_HOME='No website in scope.';;
esac
if [ "$STACK" = none ]; then MODULES_JSON='["brand"]'; else MODULES_JSON='["brand", "website"]'; fi
STACK_LABEL_SED="$(sed_escape "$STACK_LABEL")"
BUILD_HOME_SED="$(sed_escape "$BUILD_HOME")"

DIRS=(
  01-discovery/call 01-discovery/questionnaire
  02-immersion/research 02-immersion/audit/content 02-immersion/references/images 02-immersion/references/captures
  03-exploration/moodboards 03-exploration/experiments
  04-direction
  05-system/tokens 05-system/logo 05-system/assets/photos 05-system/assets/icons 05-system/assets/motifs 05-system/assets/fonts 05-system/assets/video 05-system/generators 05-system/exports
  07-handover
  protocol/log
)
# Without a website only build.md stays, as the record of that decision.
if [ "$STACK" = none ]; then DIRS+=("$WEB"); else DIRS+=("$WEB/content/pages"); fi
mkdir -p "${DIRS[@]}"

render() { # render <template> <target>
  sed -e "s/{{PROJECT}}/$NAME_SED/g" -e "s/{{SLUG}}/$SLUG/g" -e "s/{{DATE}}/$TODAY/g" -e "s/{{DATE_ISO}}/$DATE_ISO/g" \
      -e "s/{{STACK}}/$STACK_LABEL_SED/g" -e "s/{{BUILD_HOME}}/$BUILD_HOME_SED/g" "$1" > "$2"
}

render_json() { # render_json <template> <target>: as render, with the name JSON-escaped
  sed -e "s/{{PROJECT}}/$NAME_JSON_SED/g" -e "s/{{SLUG}}/$SLUG/g" -e "s/{{DATE}}/$TODAY/g" -e "s/{{DATE_ISO}}/$DATE_ISO/g" \
      -e "s/{{STACK_JSON}}/$STACK_JSON/g" -e "s/{{MODULES_JSON}}/$MODULES_JSON/g" "$1" > "$2"
}

render_json "$TPL/project.json" project.json
render "$TPL/CLAUDE.md"       CLAUDE.md
render "$TPL/DESIGN.md"       DESIGN.md
render "$TPL/TODO.md"         TODO.md
render "$TPL/briefing.md"     01-discovery/briefing.md
render "$TPL/foundation.md"   02-immersion/foundation.md
render "$TPL/sources.md"      02-immersion/sources.md
render "$TPL/references.md"   02-immersion/references/references.md
render "$TPL/territories.md"  03-exploration/territories.md
render "$TPL/directions.md"   04-direction/directions.md
if [ "$STACK" != none ]; then
  render "$TPL/sitemap.md"      "$WEB/content/sitemap.md"
  render "$TPL/launch.md"       "$WEB/launch.md"
fi
render "$TPL/build.md"        "$WEB/build.md"
render "$TPL/handover.md"     07-handover/handover.md
render "$TPL/logo-usage.md"   05-system/logo/usage.md
render "$TPL/use.md"          05-system/use.md
render "$TPL/decisions.md"    protocol/decisions.md
render "$TPL/log-README.md"   protocol/log/README.md
cp "$SKILL_DIR/scripts/hatch-extract.py" 05-system/exports/hatch-extract.py

# build.md carries a Framer section between markers: kept for Framer (markers dropped),
# dropped for any other decided stack, left marked while the stack is open.
case "$STACK" in
  framer) sed -i.bak -e '/<!-- framer:start -->/d' -e '/<!-- framer:end -->/d' "$WEB/build.md";;
  "")     ;;
  *)      sed -i.bak -e '/<!-- framer:start -->/,/<!-- framer:end -->/d' "$WEB/build.md";;
esac
rm -f "$WEB/build.md.bak"

# Website-only asks leave TODO.md when there is no website.
if [ "$STACK" = none ]; then
  sed -i.bak -e '/Hero footage/d' -e '/Customer video files/d' -e '/Copy approval per page/d' \
             -e 's/plus CMS exports for blog \/ news \/ jobs if they exist/content authority only/' \
             -e 's/Website stack confirmed and recorded in `project.json` → `stack.website`/Website stack: none (recorded in `project.json`)/' TODO.md
  rm -f TODO.md.bak
fi

install_adapter

cp "$TPL/gitignore" .gitignore

# Keep empty folders visible in git and Finder.
find "${DIRS[@]}" -type d -empty -exec touch {}/.keep \;

if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  echo "Already inside a git repository; not initialising a new one."
else
  git init -q -b main
  git add -A
  git -c user.useConfigOnly=false commit -q -m "Scaffold $NAME"
  echo "Initialised git repository with the scaffold commit."
fi

echo "Scaffolded '$NAME' in $PWD (stack: ${STACK:-not decided})"
find . -maxdepth 3 -not -path '*/.*' | sort
