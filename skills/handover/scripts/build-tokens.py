#!/usr/bin/env python3
"""Derive tokens.css and tailwind.css from tokens.json (W3C DTCG).

    build-tokens.py <project folder | tokens.json> [--check] [--out DIR]

tokens.json is the only place values live. This script regenerates the two
derived files next to it. Output is deterministic (no timestamps), so
--check can tell whether the derived files are stale (exit 1) without writing.

Exit codes: 0 ok, 1 stale (--check) or invalid tokens, 2 usage.
"""
import argparse
import json
import pathlib
import re
import sys

HEADER = "/* Generated from tokens.json by build-tokens.py. Do not edit: change tokens.json and regenerate. */\n"
REF = re.compile(r"^\{([^{}]+)\}$")
HEX = re.compile(r"^#(?:[0-9a-fA-F]{3,4}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})$")


class TokenError(Exception):
    pass


def kebab(name):
    name = re.sub(r"([a-z0-9])([A-Z])", r"\1-\2", str(name))
    return re.sub(r"[^a-zA-Z0-9]+", "-", name).strip("-").lower()


def var_name(path):
    return "--" + "-".join(kebab(p) for p in path)


def load(path):
    try:
        data = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    except ValueError as e:
        raise TokenError(f"{path}: not valid JSON ({e})")
    if not isinstance(data, dict):
        raise TokenError(f"{path}: top level must be an object")
    return data


def collect(node, path=(), inherited=None, out=None):
    """Flatten the DTCG tree into {dotted.name: {"path", "type", "value", "description"}}."""
    out = {} if out is None else out
    ttype = node.get("$type", inherited)
    if "$value" in node:
        out[".".join(path)] = {
            "path": path,
            "type": ttype,
            "value": node["$value"],
            "description": node.get("$description", ""),
        }
        return out
    for key, child in node.items():
        if key.startswith("$"):
            continue
        if not isinstance(child, dict):
            raise TokenError(f"{'.'.join(path + (key,))}: expected a group or a token with $value")
        collect(child, path + (key,), ttype, out)
    return out


def resolve(tokens, name, seen=()):
    """Follow whole-value references to the final value and type."""
    if name in seen:
        raise TokenError("circular reference: " + " → ".join(seen + (name,)))
    if name not in tokens:
        origin = f" (referenced from {seen[-1]})" if seen else ""
        raise TokenError(f"unknown token {{{name}}}{origin}")
    tok = tokens[name]
    m = REF.match(tok["value"]) if isinstance(tok["value"], str) else None
    if m:
        value, ttype = resolve(tokens, m.group(1).strip(), seen + (name,))
        return value, tok["type"] or ttype
    return tok["value"], tok["type"]


def is_dimension(v):
    return isinstance(v, dict) and set(v) == {"value", "unit"}


def css_value(v, ttype, tokens, alias=True):
    """One CSS value for a leaf. Returns None when v is a composite that must be flattened."""
    if isinstance(v, str):
        m = REF.match(v)
        if m:
            target = m.group(1).strip()
            if target not in tokens:
                raise TokenError(f"unknown token {{{target}}}")
            if alias:
                return f"var({var_name(tokens[target]['path'])})"
            rv, rt = resolve(tokens, target)
            return css_value(rv, rt, tokens, alias=False)
        if ttype == "fontFamily":
            return quote_family(v)
        return v
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return fmt_num(v)
    if is_dimension(v):
        return f"{fmt_num(v['value'])}{v['unit']}"
    if isinstance(v, dict) and "hex" in v and isinstance(v["hex"], str):
        return v["hex"]
    if isinstance(v, list):
        if ttype == "cubicBezier" or (len(v) == 4 and all(isinstance(n, (int, float)) for n in v) and ttype in (None, "cubicBezier")):
            return "cubic-bezier(" + ", ".join(fmt_num(n) for n in v) + ")"
        if all(isinstance(n, str) for n in v):
            return ", ".join(quote_family(n) for n in v)
        return None
    return None


def fmt_num(n):
    if isinstance(n, float) and n.is_integer():
        n = int(n)
    return str(n)


def quote_family(name):
    name = name.strip()
    if "," in name or name.startswith(("'", '"')) or re.fullmatch(r"[a-zA-Z-]+", name):
        return name
    return f'"{name}"'


SUBTYPE = {"fontFamily": "fontFamily", "fontWeight": "fontWeight", "fontSize": "dimension",
           "lineHeight": "number", "letterSpacing": "dimension", "duration": "duration",
           "delay": "duration", "timingFunction": "cubicBezier", "color": "color"}


def flatten(path, v, ttype, tokens, alias=True):
    """Yield (path, css value) pairs; composites become one variable per sub-key."""
    out = css_value(v, ttype, tokens, alias)
    if out is not None:
        yield path, out
        return
    if isinstance(v, dict):
        for key, sub in v.items():
            if key.startswith("$"):
                continue
            yield from flatten(path + (key,), sub, SUBTYPE.get(key), tokens, alias)
    elif isinstance(v, list):
        for i, sub in enumerate(v):
            yield from flatten(path + (str(i + 1),), sub, ttype, tokens, alias)
    else:
        raise TokenError(f"{'.'.join(path)}: cannot express value {v!r} in CSS")


def validate(tokens):
    errors = []
    for name, tok in tokens.items():
        try:
            value, ttype = resolve(tokens, name)
        except TokenError as e:
            errors.append(f"{name}: {e}")
            continue
        if ttype is None:
            errors.append(f"{name}: no $type on the token or any parent group")
        if ttype == "color" and isinstance(value, str) and not (HEX.match(value) or re.match(r"^(rgb|hsl|oklch|oklab|color)\(", value)):
            errors.append(f"{name}: {value!r} is not a colour value")
        try:
            list(flatten(tok["path"], tok["value"], tok["type"], tokens))
        except TokenError as e:
            errors.append(str(e))
    seen = {}
    for name, tok in tokens.items():
        for path, _ in _safe_flatten(tok, tokens):
            v = var_name(path)
            if v in seen and seen[v] != name:
                errors.append(f"{name} and {seen[v]} both become {v}")
            seen[v] = name
    return errors


def _safe_flatten(tok, tokens):
    try:
        return list(flatten(tok["path"], tok["value"], tok["type"], tokens))
    except TokenError:
        return []


def render_css(tokens):
    lines = [HEADER, ":root {"]
    group = None
    for name, tok in tokens.items():
        if tok["path"][0] != group:
            if group is not None:
                lines.append("")
            group = tok["path"][0]
            lines.append(f"  /* {group} */")
        for path, value in flatten(tok["path"], tok["value"], tok["type"], tokens):
            lines.append(f"  {var_name(path)}: {value};")
    lines.append("}")
    return "\n".join(lines) + "\n"


# Tailwind v4 theme namespaces. Only values that map onto one get a theme variable;
# everything else stays reachable through tokens.css.
def tailwind_vars(tokens):
    out = []
    for name, tok in tokens.items():
        path = tok["path"]
        value, ttype = resolve(tokens, name)
        tail = "-".join(kebab(p) for p in path[1:]) or kebab(path[0])
        head = kebab(path[0])
        flat = dict(("/".join(p[len(path):]), v) for p, v in flatten(path, value, ttype, tokens, alias=False))
        if ttype == "color":
            out.append((f"--color-{tail}", flat[""]))
        elif ttype == "fontFamily":
            out.append((f"--font-{strip(tail, 'font', 'family')}", flat[""]))
        elif ttype == "fontWeight":
            out.append((f"--font-weight-{strip(tail, 'font', 'weight')}", flat[""]))
        elif ttype == "cubicBezier":
            out.append((f"--ease-{strip(tail, 'ease')}", flat[""]))
        elif ttype == "typography" and isinstance(flat.get("fontSize"), str):
            out.append((f"--text-{tail}", flat["fontSize"]))
            for key, suffix in (("lineHeight", "line-height"), ("fontWeight", "font-weight"), ("letterSpacing", "letter-spacing")):
                if isinstance(flat.get(key), str):
                    out.append((f"--text-{tail}--{suffix}", flat[key]))
        elif ttype == "dimension" and "" in flat:
            if head in ("radius", "radii"):
                out.append((f"--radius-{tail}", flat[""]))
            elif head in ("breakpoint", "breakpoints", "screen", "screens"):
                out.append((f"--breakpoint-{tail}", flat[""]))
            elif head in ("space", "spacing", "size"):
                out.append((f"--spacing-{tail}", flat[""]))
    return out


def strip(tail, *words):
    parts = [p for p in tail.split("-") if p not in words]
    return "-".join(parts) or tail


def render_tailwind(tokens):
    lines = [HEADER, "@theme {"]
    for name, value in tailwind_vars(tokens):
        lines.append(f"  {name}: {value};")
    lines.append("}")
    return "\n".join(lines) + "\n"


def locate(arg):
    p = pathlib.Path(arg)
    if p.is_dir():
        p = p / "05-system" / "tokens" / "tokens.json"
    if not p.is_file():
        raise TokenError(f"{p}: not found")
    return p


def build(tokens_path):
    """Return ({filename: content}, tokens). Raises TokenError when tokens.json is invalid."""
    tokens = collect(load(tokens_path))
    if not tokens:
        raise TokenError(f"{tokens_path}: no tokens ($value) found")
    errors = validate(tokens)
    if errors:
        raise TokenError("\n".join(errors))
    return {"tokens.css": render_css(tokens), "tailwind.css": render_tailwind(tokens)}, tokens


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("source", help="project folder or path to tokens.json")
    ap.add_argument("--check", action="store_true", help="write nothing; exit 1 when the derived files are missing or stale")
    ap.add_argument("--out", help="directory for the derived files (default: next to tokens.json)")
    args = ap.parse_args()
    try:
        src = locate(args.source)
        files, tokens = build(src)
    except TokenError as e:
        print(f"✗ tokens invalid:\n{e}", file=sys.stderr)
        return 1
    out = pathlib.Path(args.out) if args.out else src.parent
    stale = [n for n, c in files.items() if not (out / n).is_file() or (out / n).read_text(encoding="utf-8") != c]
    if args.check:
        if stale:
            print("✗ stale: " + ", ".join(stale) + " (run build-tokens.py)", file=sys.stderr)
            return 1
        print(f"✓ derived files match tokens.json ({len(tokens)} tokens)")
        return 0
    out.mkdir(parents=True, exist_ok=True)
    for n, c in files.items():
        (out / n).write_text(c, encoding="utf-8")
    print(f"✓ {len(tokens)} tokens → {out / 'tokens.css'}, {out / 'tailwind.css'}" + ("" if stale else " (unchanged)"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
