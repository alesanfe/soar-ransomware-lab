#!/usr/bin/env python3
"""Split a doc at ``##`` boundaries into themed files (DOC-01, variant B).

For docs whose content units are top-level ``##`` sections (bug registry,
epic backlog), each ``##`` block is moved verbatim — headings are NOT
demoted, so anchors stay identical and ``](#x)`` links only need their
target file rewritten.

Config: DOC -> list of (target_file, title, [## heading prefixes]).
A ``##`` block belongs to the group whose prefix matches its heading text.
Everything else stays in the source doc, whose moved ``##`` sections are
replaced by a link map (same convention as split_doc_sections.py).
"""

from __future__ import annotations

import json
import posixpath
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
DOCS = REPO / "docs"
MARKER = "<!-- split-h2:v1 -->"

# doc -> (subdir, [(file, title, spec)]) where spec is
#   {"prefixes": [...]} or {"lines": [(start, end), ...]}
PLANS = {
    "13-defect-driven-testing.md": ("defects", [
        ("bug-registry-1.md", "Registro de defectos — BUG-076 a BUG-112",
         {"lines": [(448, 1069)]}),
        ("bug-registry-2.md", "Registro de defectos — BUG-113 en adelante",
         {"lines": [(1070, 10**9)]}),
    ]),
    "18-e2e-suite-backlog-9of10.md": ("e2e-backlog", [
        ("epics-1.md", "Épicas E2E — oráculo, correlación, aislamiento, ejecución, tiempo",
         {"prefixes": ["4.", "5.", "6.", "7.", "8."]}),
        ("epics-2.md", "Épicas E2E — HTTP, evidencia y correcciones por caso",
         {"prefixes": ["9.", "10.", "11."]}),
        ("kpi-quality.md", "Backlog KPI, automatizaciones y reorganización",
         {"prefixes": ["12.", "13.", "14."]}),
        ("execution-gates.md", "Pipeline CI, fases, DoD y gates del 9",
         {"prefixes": ["15.", "16.", "17.", "18.", "19.", "20.", "21."]}),
    ]),
}


def gh_slug(text: str) -> str:
    s = text.strip().lower()
    s = re.sub(r"[^\w\- ]", "", s, flags=re.UNICODE)
    return s.replace(" ", "-")


def slug_with_dedup(headings: list[str]) -> list[str]:
    seen: dict[str, int] = {}
    out = []
    for h in headings:
        base = gh_slug(h)
        n = seen.get(base, 0)
        seen[base] = n + 1
        out.append(base if n == 0 else f"{base}-{n}")
    return out


def headings_of(lines: list[str]) -> list[tuple[int, str]]:
    out, in_fence = [], False
    for i, ln in enumerate(lines):
        s = ln.strip()
        if s.startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        m = re.match(r"^##\s+(.+?)\s*#*\s*$", ln)
        if m:
            out.append((i, m.group(1)))
    return out


def split_h2(src_name: str, subdir: str, groups: list) -> None:
    src = DOCS / src_name
    lines = src.read_text(encoding="utf-8").splitlines()

    # all ## headings with their section titles
    h2s = headings_of(lines)
    # build blocks: heading idx -> end (next ## or EOF)
    blocks = []
    for j, (pos, title) in enumerate(h2s):
        end = h2s[j + 1][0] if j + 1 < len(h2s) else len(lines)
        blocks.append((pos, end, title))

    # classify each block: group by prefix match on heading text, or by
    # the heading's absolute line number falling inside a range.
    def group_for(title: str, pos: int):
        t = title.strip()
        for fname, _gt, spec in groups:
            for p in spec.get("prefixes", []):
                if re.match(rf"^{re.escape(p)}", t):
                    return fname
            for lo, hi in spec.get("lines", []):
                if lo <= pos + 1 <= hi:  # pos is 0-based, ranges 1-based
                    return fname
        return None

    moved = {}   # fname -> list of (title, block_lines)
    for pos, end, title in blocks:
        fname = group_for(title, pos)
        if fname is not None:
            moved.setdefault(fname, []).append((title, lines[pos:end]))

    planned = {f for f, _, _ in groups}
    got = set(moved)
    if planned - got:
        print(f"{src_name}: groups with no content: {sorted(planned-got)}")

    # --- anchor map: every heading in ORIGINAL doc (## and deeper) ---
    # Headings are NOT transformed, so anchors only need per-file dedup:
    # old anchor -> (target_rel, new_anchor)
    dest_of_line = {}
    for pos, end, title in blocks:
        fname = group_for(title, pos)
        for i in range(pos, end):
            dest_of_line[i] = fname  # None stays in source

    all_heads = []  # (abs_idx, title, dest or None)
    in_fence = False
    for i, ln in enumerate(lines):
        s = ln.strip()
        if s.startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        m = re.match(r"^(#{1,6})\s+(.+?)\s*#*\s*$", ln)
        if m:
            all_heads.append((i, m.group(2), dest_of_line.get(i)))

    old_anchors = slug_with_dedup([h[1] for h in all_heads])
    # per-dest dedup of (unchanged) titles -> new anchors
    dest_titles: dict = {}
    for (_i, title, dest) in all_heads:
        key = dest if dest is not None else src_name
        dest_titles.setdefault(key, []).append(title)
    dest_anchors: dict = {k: slug_with_dedup(v)
                          for k, v in dest_titles.items()}
    final_map = {}
    seq2: dict = {}
    for (i, title, dest), oa in zip(all_heads, old_anchors):
        key = dest if dest is not None else src_name
        n = seq2.get(key, 0)
        seq2[key] = n + 1
        final_map[oa] = (key, dest_anchors[key][n])

    # --- write moved files ---
    written = []
    for fname, gtitle, _p in groups:
        items = moved.get(fname, [])
        if not items:
            continue
        body = []
        for _t, blines in items:
            body.extend(blines)
            body.append("")
        cur_rel = f"{subdir}/{fname}"

        def resolve(anchor, cur=cur_rel):
            if anchor not in final_map:
                return None
            tgt, ta = final_map[anchor]
            tgt_rel = tgt if tgt == src_name else f"{subdir}/{tgt}"
            if tgt_rel == cur:
                return f"](#{ta})"
            rel = posixpath.relpath(f"docs/{tgt_rel}",
                                    posixpath.dirname(f"docs/{cur}"))
            return f"]({rel}#{ta})"

        out_lines = rewrite_self_links(body, resolve)
        intro = (f"> Extraído de `{src_name}`. Documento temático — "
                 f"índice en [`../{src_name}`](../{src_name}).")
        content = [f"# {gtitle}", "", intro, ""] + out_lines
        out = DOCS / subdir / fname
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text("\n".join(content).rstrip() + "\n", encoding="utf-8")
        written.append(str(out.relative_to(REPO)))

    # --- rewrite source: replace moved ## blocks with map ---
    # rebuild source: keep everything, but for each moved block replace
    # its lines with nothing and inject map after the last staying ## before
    # first moved block. Simpler: rebuild from blocks list.
    new_lines = []
    inserted = False
    for pos, end, title in blocks:
        fname = group_for(title, pos)
        if fname is None:
            new_lines.extend(lines[pos:end])
        elif not inserted:
            # inject map at position of first moved block
            rows = []
            for f2, gt2, _p2 in groups:
                secs = [t for t, _b in moved.get(f2, [])]
                rows.append(
                    f"| [`{subdir}/{f2}`]({subdir}/{f2}) | {gt2} "
                    f"({len(secs)} secciones) |")
            new_lines.extend([
                MARKER, "",
                "> Contenido movido a documentos temáticos — mapa:", "",
                "| Documento | Contenido |", "|---|---|", *rows, "",
            ])
            inserted = True
    # head before first ## (title + Índice + ## 1-3 stay as blocks too)
    first_h2 = h2s[0][0] if h2s else len(lines)
    # 'blocks' covers from first ## to EOF; prepend preamble
    preamble = lines[:first_h2]
    # BUT Índice TOC (## Índice) is itself a block — it stays (group_for
    # returns None for 'Índice') ✓

    # resolve for index doc
    def resolve_idx(anchor):
        if anchor not in final_map:
            return None
        tgt, ta = final_map[anchor]
        tgt_rel = tgt if tgt == src_name else f"{subdir}/{tgt}"
        if tgt_rel == src_name:
            return f"](#{ta})"
        return f"]({tgt_rel}#{ta})"

    full = rewrite_self_links(preamble + new_lines, resolve_idx)
    src.write_text("\n".join(full).rstrip() + "\n", encoding="utf-8")

    # drop _anchor-map helper
    map_path = DOCS / subdir / "_anchor-map.json"
    map_path.write_text(json.dumps(
        {k: list(v) for k, v in final_map.items()},
        indent=1, ensure_ascii=False), encoding="utf-8")

    print(f"{src_name}: -> {len(written)} files in {subdir}/")
    for w in written:
        print("   +", w)


def rewrite_self_links(lines: list[str], resolve) -> list[str]:
    out, in_fence = [], False
    for ln in lines:
        s = ln.strip()
        if s.startswith("```"):
            in_fence = not in_fence
            out.append(ln)
            continue
        if in_fence:
            out.append(ln)
            continue
        def repl(m):
            r = resolve(m.group(1))
            return r if r is not None else m.group(0)
        out.append(re.sub(r"\]\(#([^)\s]+)\)", repl, ln))
    return out


def main() -> int:
    for name, (subdir, groups) in PLANS.items():
        src = DOCS / name
        if MARKER in src.read_text(encoding="utf-8"):
            print(f"{name}: already split")
            continue
        split_h2(name, subdir, groups)
    return 0


if __name__ == "__main__":
    sys.exit(main())
