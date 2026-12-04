#!/usr/bin/env python3
"""Split a monolithic doc's ``## 3.`` section into themed files (DOC-01).

For each ``### 3.x`` subsection, the block is moved to a target file where
headings are promoted one level (``###`` -> ``##``) and the ``3.x`` numeric
prefix is stripped. A GitHub-style anchor map is built so inline
``](#old-anchor)`` links are rewritten to the correct ``file.md#new-anchor``.

The source doc keeps sections 1, 2, 4, 5, 6; section 3 becomes a map of
the extracted documents. New files get no front matter / TOC —
``inject_frontmatter.py`` and ``normalize_markdown_toc.py`` fill those.

Idempotent-ish: refuses to run twice on the same doc (detects the map
marker). Run once per doc.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
DOCS = REPO / "docs"

# ---------------------------------------------------------------------------
# Per-doc split plans. sections = list of "3.x" prefixes (in order) grouped
# into target files. Anything in sec3 not listed stays (shouldn't happen —
# the plan must cover every ### 3.x).
# ---------------------------------------------------------------------------

PLANS = {
    "04-operations.md": {
        "subdir": "operations",
        "index_rel": None,  # the doc itself is the index
        "groups": [
            ("configuration.md", "Configuration, Ports & Technical Annex",
             ["3.1", "3.3"]),
            ("annex-configuration.md", "Technical Configuration Annex",
             ["3.16"]),
            ("infrastructure.md", "Infrastructure & OpenSearch Migration",
             ["3.2", "3.10"]),
            ("management.md", "Web Console & CLI",
             ["3.4", "3.5"]),
            ("backup-restore.md", "Backups, Restore & Certificates",
             ["3.6", "3.7"]),
            ("observability.md", "Logging, Observability & Quality Checks",
             ["3.8", "3.9", "3.11"]),
            ("troubleshooting.md", "Troubleshooting",
             ["3.12"]),
            ("playbook-forensics.md", "Incident Playbooks, Forensics & Case Study",
             ["3.13", "3.14", "3.15"]),
            ("annex-workflow.md", "SOAR Workflow Annex",
             ["3.17"]),
            ("repro-tfm.md", "TFM Reproduction Package (REPOD)",
             ["3.19"]),
            ("annex-metrics.md", "Metrics, KPI Analysis & Mutation Audit Annexes",
             ["3.18", "3.20", "3.21"]),
        ],
    },
    "02-architecture.md": {
        "subdir": "architecture",
        "index_rel": None,
        "groups": [
            ("system-overview.md", "System Overview",
             ["3.1"]),
            ("components.md", "Applications, Components & Domain Inventory",
             ["3.2", "3.7"]),
            ("code-structure.md", "Code Structure & Composition Root",
             ["3.3", "3.4"]),
            ("docker-architecture.md", "Docker Architecture",
             ["3.5"]),
            ("hexagonal.md", "Hexagonal Architecture",
             ["3.6"]),
            ("search-engines.md", "Search Engine Coexistence",
             ["3.8"]),
            ("security-architecture.md", "Security Architecture",
             ["3.9"]),
            ("version-matrix.md", "Version Matrix",
             ["3.10"]),
            ("annex-diagrams.md", "Canonical Architecture & Flow Diagrams",
             ["3.11"]),
            ("annex-development.md", "Development Annex",
             ["3.12"]),
        ],
    },
    "05-testing.md": {
        "subdir": "testing",
        "index_rel": None,
        "groups": [
            ("strategy.md", "Test Strategy & Consolidated Annex",
             ["3.1", "3.8"]),
            ("suite.md", "Test Suite Overview",
             ["3.2"]),
            ("unit-integration.md", "Unit & Integration Tests",
             ["3.3", "3.4"]),
            ("e2e-docker.md", "E2E & Docker Tests",
             ["3.5", "3.6"]),
            ("execution-evidence.md", "Execution & Evidence",
             ["3.7"]),
        ],
    },
    "03-api-and-integrations.md": {
        "subdir": "api",
        "index_rel": None,
        "groups": [
            ("overview-endpoints.md", "API Overview & Main Endpoints",
             ["3.1", "3.2"]),
            ("contracts.md", "Integration Contracts",
             ["3.3"]),
            ("auth.md", "Authentication & Authorization",
             ["3.4"]),
            ("integrations.md", "TheHive, Cortex, Shuffle & Technical References",
             ["3.5", "3.6", "3.7", "3.8"]),
        ],
    },
    "17-technical-backlog-9of10.md": {
        "subdir": "backlog",
        "index_rel": None,
        "groups": [
            ("conventions-backlog.md", "Convenciones, estado y backlog priorizado",
             ["3.1", "3.2", "3.3", "3.4", "3.5", "3.6"]),
            ("session-logs-1.md", "Registro de sesiones 2026-11-07/08 (1)",
             ["3.7", "3.8", "3.9", "3.10", "3.11", "3.12", "3.13",
              "3.14", "3.15", "3.16"]),
            ("session-logs-2.md", "Registro de sesiones 2026-11-08 (2)",
             ["3.17", "3.18", "3.19", "3.20", "3.21", "3.22", "3.23",
              "3.24", "3.25", "3.26", "3.28", "3.29", "3.30", "3.31",
              "3.32"]),
        ],
    },
    "06-project-management.md": {
        "subdir": "project",
        "index_rel": None,
        "groups": [
            ("objectives-scope.md", "Objectives & Scope",
             ["3.1", "3.2"]),
            ("plan-matrix.md", "Work Plan & Requirements Matrix",
             ["3.3", "3.4"]),
            ("governance.md", "Governance, Review Status & Final Audit",
             ["3.5", "3.10", "3.11"]),
            ("risks-debt.md", "Risks, Technical Debt & Inconsistencies",
             ["3.6", "3.7", "3.8", "3.9"]),
            ("annexes.md", "Project Annexes (State of the Art, Methodology, Results)",
             ["3.12", "3.13", "3.14", "3.15", "3.16"]),
        ],
    },
}

MARKER = "<!-- split-monolith:v1 -->"

NUM_PREFIX = re.compile(r"^(\d+\.\d+(?:\.\d+)*)\s+")


def gh_slug(text: str) -> str:
    """GitHub-style anchor slug."""
    s = text.strip().lower()
    s = re.sub(r"[^\w\- ]", "", s, flags=re.UNICODE)
    return s.replace(" ", "-")


def slug_with_dedup(headings: list[str]) -> list[str]:
    """Return anchor per heading text, applying GitHub -1/-2 dedup."""
    seen: dict[str, int] = {}
    out = []
    for h in headings:
        base = gh_slug(h)
        n = seen.get(base, 0)
        seen[base] = n + 1
        out.append(base if n == 0 else f"{base}-{n}")
    return out


def heading_level(line: str) -> int:
    return len(line) - len(line.lstrip("#"))


def strip_num_prefix(text: str) -> str:
    return NUM_PREFIX.sub("", text).strip()


def collect_headings(block_lines: list[str]) -> list[tuple[int, str, str]]:
    """(line_idx, level, raw_title) for every heading in a block."""
    out = []
    in_fence = False
    for i, ln in enumerate(block_lines):
        s = ln.strip()
        if s.startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        m = re.match(r"^(#{1,6})\s+(.+?)\s*#*\s*$", ln)
        if m:
            out.append((i, len(m.group(1)), m.group(2)))
    return out


def transform_block(block: list[str]) -> list[str]:
    """Promote headings one level and strip 3.x numeric prefixes."""
    out = []
    in_fence = False
    for ln in block:
        s = ln.strip()
        if s.startswith("```"):
            in_fence = not in_fence
            out.append(ln)
            continue
        if in_fence:
            out.append(ln)
            continue
        m = re.match(r"^(#{1,6})(\s+)(.+?)\s*$", ln)
        if m:
            level = min(len(m.group(1)) - 1, 6)
            title = strip_num_prefix(m.group(3))
            out.append("#" * level + " " + title)
        else:
            out.append(ln)
    return out


def rewrite_self_links(lines: list[str], resolve) -> list[str]:
    """Rewrite ``](#anchor)`` using resolve(anchor) -> '](target)' or None."""
    out = []
    in_fence = False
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
            anchor = m.group(1)
            new = resolve(anchor)
            return new if new is not None else m.group(0)
        out.append(re.sub(r"\]\(#([^)\s]+)\)", repl, ln))
    return out


def split_doc(src_name: str, plan: dict) -> dict:
    src = DOCS / src_name
    text = src.read_text(encoding="utf-8")
    lines = text.splitlines()

    # locate ## 3. Contenido principal .. ## 4.
    i3 = next(i for i, l in enumerate(lines)
              if re.match(r"^## 3\.\s", l))
    i4 = next(i for i, l in enumerate(lines)
              if re.match(r"^## 4\.", l))
    sec3 = lines[i3:i4]
    head = lines[:i3]
    tail = lines[i4:]

    # index of ### 3.x blocks inside sec3 (skip ## 3. heading itself)
    marks = []
    for i, l in enumerate(sec3):
        m = re.match(r"^### (3\.\d+)", l)
        if m:
            marks.append((i, m.group(1)))
    if not marks:
        print(f"{src_name}: no ### 3.x sections found")
        return {}

    # build blocks: (secnum, start, end_exclusive) within sec3 coords
    blocks = []
    for j, (pos, num) in enumerate(marks):
        end = marks[j + 1][0] if j + 1 < len(marks) else len(sec3)
        blocks.append((num, pos, end))

    covered = {n for n, _, _ in blocks}
    planned = {s for _, _, secs in plan["groups"] for s in secs}
    missing = planned - covered
    extra = covered - planned
    if missing or extra:
        print(f"{src_name}: PLAN MISMATCH missing={sorted(missing)} "
              f"unplanned={sorted(extra)}")
        return {}

    # --- global anchor map -------------------------------------------------
    # Walk the ORIGINAL doc's headings in order, tag each with its
    # destination (index vs moved file + transformed title), dedup old
    # anchors GitHub-style across the whole doc, then dedup new anchors
    # per target file.
    group_of = {}
    for fname, _title, secs in plan["groups"]:
        for s in secs:
            group_of[s] = fname

    # block lookup: line index within whole doc -> (secnum, group file)
    # sec3 starts at i3; block positions are relative to sec3
    block_at = {}  # abs line idx -> secnum
    for num, start, end in blocks:
        for i in range(i3 + start, i3 + end):
            block_at[i] = num

    # gather (abs_idx, level, raw_title, dest_file_or_None, new_title)
    entries = []
    in_fence = False
    for i, ln in enumerate(lines):
        s = ln.strip()
        if s.startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        m = re.match(r"^(#{1,6})\s+(.+?)\s*#*\s*$", ln)
        if not m:
            continue
        raw = m.group(2)
        num = block_at.get(i)
        if num is not None:
            fname = group_of[num]
            new_title = strip_num_prefix(raw)
            # demoted headings keep level-1; compute later
            entries.append((i, fname, new_title))
        else:
            entries.append((i, None, raw))

    # OLD anchors derive from ORIGINAL titles (with 3.x prefix).
    old_titles = []
    for i, fname, _t in entries:
        ln = lines[i]
        m = re.match(r"^#{1,6}\s+(.+?)\s*#*\s*$", ln)
        old_titles.append(m.group(1) if m else "")
    old_anchors = slug_with_dedup(old_titles)

    # new anchors: per-file dedup over transformed titles, in doc order
    per_file: dict[str, list[str]] = {}
    for (_i, fname, new_title) in entries:
        if fname is not None:
            per_file.setdefault(fname, []).append(new_title)
    new_anchor_map: dict[tuple[str, int], str] = {}
    for fname, titles in per_file.items():
        for idx, a in enumerate(slug_with_dedup(titles)):
            new_anchor_map[(fname, idx)] = a

    final_map: dict[str, tuple[str, str]] = {}
    file_seen: dict[str, int] = {}
    for (i, fname, new_title), oa in zip(entries, old_anchors):
        if fname is None:
            final_map[oa] = (src_name, oa)  # stays, same anchor
        else:
            k = file_seen.get(fname, 0)
            file_seen[fname] = k + 1
            na = new_anchor_map[(fname, k)]
            final_map[oa] = (f"{plan['subdir']}/{fname}", na)

    # assemble transformed blocks per target file
    new_files: dict[str, list[str]] = {f: [] for f, _, _ in plan["groups"]}
    for num, start, end in blocks:
        new_files[group_of[num]].extend(transform_block(sec3[start:end]))

    # --- rewrite links inside each new file ---
    def make_resolver(cur_rel: str):
        cur_dir = str(Path(cur_rel).parent)
        def resolve(anchor: str):
            if anchor not in final_map:
                return None
            tgt_rel, tgt_anchor = final_map[anchor]
            if tgt_rel == cur_rel:
                return f"](#{tgt_anchor})"
            # repo-relative path from cur file to target (posix)
            import posixpath
            tgt_repo = f"docs/{tgt_rel}"
            cur_repo = f"docs/{cur_rel}"
            rel = posixpath.relpath(tgt_repo, posixpath.dirname(cur_repo))
            return f"]({rel}#{tgt_anchor})"
        return resolve

    written = []
    for fname, _title, secs in plan["groups"]:
        body = new_files[fname]
        cur_rel = f"{plan['subdir']}/{fname}"
        body = rewrite_self_links(body, make_resolver(cur_rel))
        # build file: H1 + intro + content
        title = next(t for f, t, _ in plan["groups"] if f == fname)
        intro = (f"> Extraído de `{src_name}` §3 "
                 f"({', '.join(secs)}). Documento temático — "
                 f"índice en [`../{src_name}`](../{src_name}).")
        content = [f"# {title}", "", intro, ""] + body
        out = DOCS / plan["subdir"] / fname
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text("\n".join(content).rstrip() + "\n", encoding="utf-8")
        written.append(str(out.relative_to(REPO)))

    # --- rewrite index doc ---
    # section 3 becomes a map; self-links to moved anchors -> new paths
    map_rows = []
    for fname, title, secs in plan["groups"]:
        sec_list = ", ".join(secs)
        map_rows.append(
            f"| [`{plan['subdir']}/{fname}`]({plan['subdir']}/{fname}) "
            f"| {title} — secciones {sec_list} |")
    new_sec3 = [
        "## 3. Contenido principal", "",
        MARKER,
        "",
        "> Este documento era un monolito. El contenido se dividió en "
        "documentos temáticos — este índice es el mapa de navegación.",
        "",
        "| Documento | Contenido |",
        "|---|---|",
        *map_rows,
        "",
    ]
    # index self-links: anchors that moved -> link to new file
    def resolve_index(anchor: str):
        if anchor not in final_map:
            return None
        tgt_rel, tgt_anchor = final_map[anchor]
        return f"]({tgt_rel}#{tgt_anchor})"

    index_body = rewrite_self_links(head + new_sec3 + tail, resolve_index)
    src.write_text("\n".join(index_body).rstrip() + "\n", encoding="utf-8")

    # persist anchor map for verification
    map_path = DOCS / plan["subdir"] / "_anchor-map.json"
    import json
    map_path.write_text(json.dumps(
        {k: list(v) for k, v in final_map.items()}, indent=1, ensure_ascii=False),
        encoding="utf-8")

    print(f"{src_name}: split into {len(written)} files under {plan['subdir']}/")
    for w in written:
        print("   +", w)
    return final_map


def main() -> int:
    only = sys.argv[1:] or list(PLANS)
    for name in only:
        plan = PLANS.get(name)
        if not plan:
            print(f"no plan for {name}")
            continue
        src = DOCS / name
        if MARKER in src.read_text(encoding="utf-8"):
            print(f"{name}: already split (marker present), skipping")
            continue
        split_doc(name, plan)
    return 0


if __name__ == "__main__":
    sys.exit(main())
