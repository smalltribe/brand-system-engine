#!/usr/bin/env python3
"""Turn a Figma metadata dump of a dash/hatch pattern frame into the DATA string
used by HatchField.tsx.

Usage:
  1. In Claude Code, call the Figma MCP `get_metadata` on the pattern frame
     (e.g. node 285:439). The result is saved to a tool-results file.
  2. python3 hatch-extract.py <that-file> > hatch-data.txt
  3. Paste the contents into HatchField.tsx as DATA and update COLS,
     COL_PITCH, DASH_LEN, ROW_PITCH, ROW_SLOTS from the printed summary.

Assumptions: the frame contains one <vector> per dash; dashes are thin
rectangles; "columns" are the distinct y positions (the frame is rotated in
the source), rows run along x. Adjust if the new brand's frame differs.
"""
import json, re, sys, statistics as st

path = sys.argv[1]
raw = open(path, encoding="utf-8").read()
try:
    parts = json.loads(raw)
    txt = "".join(p.get("text", "") for p in parts) if isinstance(parts, list) else raw
except Exception:
    txt = raw

vec = re.findall(r'<vector id="([^"]+)" name="[^"]*" x="([-\d.]+)" y="([-\d.]+)" width="([-\d.]+)" height="([-\d.]+)"', txt)
rects = [(float(x), float(y), float(w), float(h)) for _, x, y, w, h in vec]
small = [r for r in rects if r[2] < 1000 and r[3] < 1000]
if not small:
    sys.exit("no dash vectors found")

cols = sorted(set(round(y, 1) for _, y, _, _ in small))          # thin → thick as in the source order
col_pitch = st.mean(b - a for a, b in zip(cols, cols[1:])) if len(cols) > 1 else 0
dash_len = st.mean(w for _, _, w, _ in small)
# row pitch: median gap between neighbouring dashes *within one column* (the fullest column)
by_col = {}
for x, y, w, h in small:
    by_col.setdefault(round(y, 1), []).append(x)
fullest = max(by_col.values(), key=len)
xs_col = sorted(fullest)
gaps = [b - a for a, b in zip(xs_col, xs_col[1:])]
row_pitch = st.median(gaps) if gaps else 0
xs = [x for x, _, _, _ in small]
row_slots = int(round((max(xs) - min(xs)) / row_pitch)) + 1 if row_pitch else 0

data = []
for x, y, w, h in small:
    c = cols.index(round(y, 1))
    data.append((c, round(x, 1), round(h, 2)))
data.sort()
sys.stdout.write(";".join(f"{c}:{p}:{t}" for c, p, t in data))
print(f"# dashes={len(data)} COLS={len(cols)} COL_PITCH={col_pitch:.2f} DASH_LEN={dash_len:.1f} ROW_PITCH={row_pitch:.2f} ROW_SLOTS={row_slots}", file=sys.stderr)
