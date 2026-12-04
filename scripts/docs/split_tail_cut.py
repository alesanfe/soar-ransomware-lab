#!/usr/bin/env python3
"""Tail-cut splitter: move ``lines[start-1:]`` of a doc into a new file.

Used for docs whose oversized tail is a contiguous run of same-level
headings (``###`` problem groups, ``##`` TC sections). Heading level is
shifted by ``promote`` (-1 promotes ``###``->``##``); anchors are
unchanged because slugs ignore heading level.

Builds a GitHub-style anchor map (old anchor -> target file + new
anchor), rewrites ``](#x)`` self-links in BOTH files, and fixes
``](src.md#x)`` references in other docs that pointed at moved anchors.

New files get no front matter / TOC — run inject_frontmatter.py and
normalize_markdown_toc.py afterwards. Idempotent via ``<!-- tail-cut:v1 -->``.
"""

from __future__ import annotations

import json
import posixpath
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
DOCS = REPO / "docs"
MARKER = "<!-- tail-cut:v1 -->"

# doc_rel -> {"subdir": str|None, "cuts": [(file, title, promote, start_1based)]}
# The LAST cut's content runs to EOF; earlier cuts end where the next
# cut's content begins (not needed yet — all plans are single tail cuts).
PLANS = {
    "operations/configuration.md": {
        "subdir": "operations",
        "cuts": [("configuration-ops.md",
                  "Configuration — operational reference, env files & ports",
                  -1, 913)],
    },
    "operations/troubleshooting.md": {
        "subdir": "operations",
        "cuts": [("troubleshooting-advanced.md",
                  "Troubleshooting — advanced diagnostics, performance & CI",
                  -1, 590)],
    },
    "operations/playbook-forensics.md": {
        "subdir": "operations",
        "cuts": [("forensics-case-study.md",
                  "Forensic Addendum & Ransomware Case Study (gminst4ll)",
                  0, 714)],
    },
    "22-subtest-evaluation.md": {
        "subdir": None,  # top-level sibling
        "cuts": [("22-subtest-evaluation-2.md",
                  "22 — Subtest Evaluation (part 2: TC-21 onwards)",
                  0, 531)],
    },
}

_HEAD_RE = re.compile(r"^(#{1,6})(\s+)(.+?)\s*$")


def gh_slug(text: str) -> str:
    s = text.strip().lower()
    s = re.sub(r"[^\w\- ]", "", s, flags=re.UNICODE)
    return s.replace(" ", "-")


def slug_with_dedup(heads: list[str]) -> list[str]:
    seen: dict[str, int] = {}
    out = []
    for h in heads:
        base = gh_slug(h) or "section"
        n = seen.get(base, 0)
        seen[base] = n + 1
        out.append(base if n == 0 else f"{base}-{n}")
    return out


def headings(lines: list[str]) -> list[tuple[int, str]]:
    """(0-based idx, title) for all headings outside code fences."""
    out, in_fence = [], False
    for i, ln in enumerate(lines):
        s = ln.strip()
        if s.startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        m = _HEAD_RE.match(ln)
        if m:
            out.append((i, m.group(3)))
    return out


def transform(lines: list[str], promote: int) -> list[str]:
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
        m = _HEAD_RE.match(ln)
        if m and promote:
            lvl = max(1, min(6, len(m.group(1)) + promote))
            out.append("#" * lvl + " " + m.group(3))
        else:
            out.append(ln)
    return out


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


def split_tail(src_rel: str, plan: dict) -> None:
    src = DOCS / src_rel
    lines = src.read_text(encoding="utf-8").splitlines()
    subdir = plan["subdir"]
    fname, title, promote, start = plan["cuts"][0]
    cut0 = start - 1  # 0-based index of first moved line

    moved_raw = lines[cut0:]
    moved = transform(moved_raw, promote)
    kept = lines[:cut0]
    # trim trailing blanks of kept part
    while kept and not kept[-1].strip():
        kept.pop()

    cur_rel = f"{subdir}/{fname}" if subdir else fname
    src_rel_posix = src_rel.replace("\\", "/")

    # --- anchor map -------------------------------------------------------
    # every heading in ORIGINAL doc -> old anchor (dedup over whole doc)
    all_heads = headings(lines)  # (idx, title)
    old_anchors = slug_with_dedup([t for _, t in all_heads])
    # destination per heading: moved headings -> new file, others -> src
    dest_of_idx = {}
    for i, _t in all_heads:
        dest_of_idx[i] = cur_rel if i >= cut0 else src_rel_posix
    # new anchors: dedup per destination file, in doc order
    per_dest: dict[str, list[str]] = {}
    for (i, t), dest in zip(all_heads, [dest_of_idx[i] for i, _ in all_heads]):
        per_dest.setdefault(dest, []).append(t)
    dest_anchors = {d: slug_with_dedup(ts) for d, ts in per_dest.items()}
    seq: dict[str, int] = {}
    final_map: dict[str, tuple[str, str]] = {}
    for (i, _t), oa in zip(all_heads, old_anchors):
        dest = dest_of_idx[i]
        n = seq.get(dest, 0)
        seq[dest] = n + 1
        final_map[oa] = (dest, dest_anchors[dest][n])

    # --- rewrite self-links ----------------------------------------------
    def make_resolver(cur: str):
        def resolve(anchor: str):
            if anchor not in final_map:
                return None
            tgt, ta = final_map[anchor]
            tgt_rel = tgt if tgt == src_rel_posix else tgt
            if tgt_rel == cur:
                return f"](#{ta})"
            rel = posixpath.relpath(f"docs/{tgt_rel}",
                                    posixpath.dirname(f"docs/{cur}"))
            return f"]({rel}#{ta})"
        return resolve

    moved_out = rewrite_self_links(moved, make_resolver(cur_rel))
    kept_out = rewrite_self_links(kept, make_resolver(src_rel_posix))

    # --- write new file ----------------------------------------------------
    intro = (f"> Extraído de `{src_rel}` (cola del documento). "
             f"Índice en [`../{Path(src_rel).name}`](../{Path(src_rel).name})."
             if subdir else
             f"> Extraído de `{src_rel}` (segunda parte). "
             f"Índice en [{Path(src_rel).name}]({Path(src_rel).name}).")
    content = [f"# {title}", "", intro, "", MARKER, ""] + moved_out
    out = DOCS / cur_rel
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(content).rstrip() + "\n", encoding="utf-8")

    src.write_text("\n".join(kept_out).rstrip() + "\n", encoding="utf-8")

    # --- fix external `](src.md#anchor)` refs to moved anchors ------------
    moved_anchors = {oa: (cur_rel, ta)
                     for oa, (d, ta) in final_map.items() if d == cur_rel}
    if moved_anchors:
        src_stem = Path(src_rel).name
        for f in DOCS.rglob("*.md"):
            if "thesis" in f.parts or f == src or f == out:
                continue
            txt = f.read_text(encoding="utf-8")
            changed = False
            def repl2(m):
                nonlocal changed
                tgt_name, anchor = m.group(1), m.group(2)
                if tgt_name != src_stem or not anchor:
                    return m.group(0)
                key = anchor.lstrip("#")
                if key in moved_anchors:
                    changed = True
                    new_rel, new_anchor = moved_anchors[key]
                    cur_dir = f.parent.resolve().relative_to(
                        DOCS.resolve()).as_posix()
                    rel = posixpath.relpath(new_rel, cur_dir)
                    return f"]({rel}#{new_anchor})"
                return m.group(0)
            new_txt = re.sub(
                r"\]\((" + re.escape(src_stem) + r")(#[^)\s]*)?\)",
                lambda m: (repl2(m) if m.group(2) else m.group(0)), txt)
            if new_txt != txt:
                f.write_text(new_txt, encoding="utf-8")
                print(f"   ~ refs actualizadas en {f.relative_to(REPO)}")

    # persist map for audit
    map_path = out.parent / "_tailcut-map.json"
    map_path.write_text(json.dumps(
        {k: list(v) for k, v in final_map.items()},
        indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"{src_rel}: tail -> {cur_rel} "
          f"({len(moved_out)} moved lines, {len(kept_out)} kept)")


def main() -> int:
    for rel, plan in PLANS.items():
        src = DOCS / rel
        if MARKER in src.read_text(encoding="utf-8") or any(
                (DOCS / (f"{plan['subdir']}/" if plan["subdir"] else "") / c[0])
                .exists() for c in plan["cuts"]):
            print(f"{rel}: already split, skipping")
            continue
        split_tail(rel, plan)
    return 0


if __name__ == "__main__":
    sys.exit(main())
