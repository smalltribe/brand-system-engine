#!/usr/bin/env python3
"""Print a Figma file's comments as Markdown threads, oldest first.

Usage: figma-comments.py <file-url-or-key> [--since YYYY-MM-DD]
Needs FIGMA_TOKEN (a personal access token with file_comments:read).
"""
import json, os, re, sys, urllib.request

args = sys.argv[1:]
if not args:
    sys.exit(__doc__)
since = None
if "--since" in args:
    i = args.index("--since")
    since = args[i + 1]
    del args[i:i + 2]
m = re.search(r"figma\.com/(?:design|file|board)/([A-Za-z0-9]+)", args[0])
key = m.group(1) if m else args[0]
token = os.environ.get("FIGMA_TOKEN")
if not token:
    sys.exit("FIGMA_TOKEN is not set")

req = urllib.request.Request(f"https://api.figma.com/v1/files/{key}/comments",
                             headers={"X-Figma-Token": token})
comments = json.load(urllib.request.urlopen(req))["comments"]

roots = [c for c in comments if not c.get("parent_id")]
replies = {}
for c in comments:
    if c.get("parent_id"):
        replies.setdefault(c["parent_id"], []).append(c)

def line(c):
    who = c["user"].get("handle", "?")
    return f'{c["created_at"][:10]} {who}: {c["message"].strip()}'

print(f"# Figma comments: https://www.figma.com/design/{key}\n")
for r in sorted(roots, key=lambda c: c["created_at"]):
    thread = [r] + sorted(replies.get(r["id"], []), key=lambda c: c["created_at"])
    if since and max(c["created_at"][:10] for c in thread) < since:
        continue
    node = (r.get("client_meta") or {}).get("node_id", "")
    state = "resolved" if r.get("resolved_at") else "open"
    link = f"https://www.figma.com/design/{key}?node-id={node.replace(':', '-')}" if node else ""
    print(f"## {r['id']} ({state}) {link}".rstrip())
    for c in thread:
        print(f"- {line(c)}")
    print()
