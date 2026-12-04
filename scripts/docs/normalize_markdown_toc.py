#!/usr/bin/env python3
"""Normalize ``## Índice`` TOC sections across ``docs/**/*.md``.

Canonical format (docs/01-getting-started.md):

    # Title

    ## Índice

    - [1. Resumen](#1-resumen)
      - [1.1 Objetivo](#11-objetivo)

Rules:
- TOC lists every ``##`` and ``###`` heading (except ``## Índice`` itself)
  with GitHub-style anchors (lowercase, punctuation stripped, spaces -> ``-``,
  unicode letters preserved, duplicates suffixed ``-1``, ``-2`` ...).
- If a ``## Índice`` section exists it is replaced in place; otherwise the
  TOC is inserted after the H1 + leading blockquote/intro, before the first
  ``##`` heading.
- Headings inside fenced code blocks are ignored.
- ``docs/thesis/`` is skipped (academic TFM — editorial freeze per AGENTS.md).

Usage: ``python scripts/docs/normalize_markdown_toc.py [--dry-run]``
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
DOCS_DIR = REPO_ROOT / "docs"
SKIP_DIRS = {"thesis"}
TOC_TITLE = "## Índice"

_HEADING_RE = re.compile(r"^(#{2,4})\s+(.+?)\s*#*\s*$")
_FENCE_RE = re.compile(r"^\s*```")


_MD_LINK_RE = re.compile(r"\[([^\]]*)\]\([^)]*\)")
_MD_FMT_RE = re.compile(r"[`*]")


def gh_slug(text: str) -> str:
    """GitHub-style anchor: lowercase, drop punctuation, spaces -> '-'.

    Unicode letters are preserved (``qué`` -> ``qué``); markdown inline
    formatting and links are flattened to their visible text first.
    """
    text = _MD_LINK_RE.sub(r"\1", text)
    text = _MD_FMT_RE.sub("", text)
    text = text.strip().lower()
    kept = [ch for ch in text if ch.isalnum() or ch in " -_;"]
    # ';' is not part of github slugs — drop it defensively
    slug = "".join(ch for ch in kept if ch != ";")
    # GitHub replaces EACH space with a dash (no collapsing): a heading
    # like "V1 — Architecture" yields "v1--architecture" because the
    # em-dash leaves two adjacent spaces.
    return slug.strip().replace(" ", "-")


def extract_headings(lines: list[str]) -> list[tuple[int, str, int]]:
    """``(level, text, line_index)`` for ##/### headings outside code fences."""
    heads: list[tuple[int, str, int]] = []
    in_fence = False
    for i, line in enumerate(lines):
        if _FENCE_RE.match(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        m = _HEADING_RE.match(line)
        if not m:
            continue
        text = m.group(2).strip()
        if text.lower() in {"índice", "indice"}:
            continue
        heads.append((len(m.group(1)), text, i))
    return heads


_EXPLICIT_ID_RE = re.compile(r"\s*\{#([A-Za-z0-9_-]+)\}\s*$")


def build_toc(heads: list[tuple[int, str, int]]) -> list[str]:
    seen: dict[str, int] = {}
    out = [TOC_TITLE, ""]
    for lvl, text, _idx in heads:
        # Docusaurus explicit anchor: ``### Title {#custom-id}`` renders
        # with id ``custom-id`` and hides the marker from the heading.
        m = _EXPLICIT_ID_RE.search(text)
        if m:
            anchor, text = m.group(1), _EXPLICIT_ID_RE.sub("", text).strip()
        else:
            base = gh_slug(text) or "section"
            n = seen.get(base, 0)
            seen[base] = n + 1
            anchor = base if n == 0 else f"{base}-{n}"
        prefix = "  " * (lvl - 2) + "- "
        out.append(f"{prefix}[{text}](#{anchor})")
    return out


def toc_section_bounds(lines: list[str]) -> tuple[int, int] | None:
    """``(start, end)`` line range of an existing ``## Índice`` section."""
    start = next(
        (i for i, l in enumerate(lines) if re.match(r"^##\s+Índice\s*$", l)), None
    )
    if start is None:
        return None
    end = len(lines)
    for j in range(start + 1, len(lines)):
        if re.match(r"^##\s+", lines[j]) and not lines[j].startswith("###"):
            end = j
            break
    return start, end


def _front_matter_end(lines: list[str]) -> int:
    """Line index after a leading ``---`` YAML front-matter block (0 if none)."""
    if lines and lines[0].strip() == "---":
        for j in range(1, len(lines)):
            if lines[j].strip() == "---":
                return j + 1
    return 0


def _is_h1(line: str) -> bool:
    return line.lstrip("﻿").startswith("# ")


def insert_position(lines: list[str]) -> int:
    """Line index where a new TOC should be inserted: after front matter,
    the H1 and any leading blockquote/blank/HTML-comment lines, before the
    first ``##`` heading."""
    i = _front_matter_end(lines)
    if i < len(lines) and _is_h1(lines[i]):
        i += 1
    # skip blank lines, blockquotes, html comments, horizontal rules
    while i < len(lines):
        s = lines[i].strip()
        if (
            s == ""
            or s.startswith(">")
            or s.startswith("<!--")
            or s in {"---", "***"}
        ):
            i += 1
            continue
        break
    return i


def normalize_file(path: Path) -> tuple[str, int, int]:
    """Return ``(status, toc_entries, headings)``; writes file unless dry-run."""
    text = path.read_text(encoding="utf-8")
    eol = "\r\n" if "\r\n" in text else "\n"
    lines = text.splitlines()
    heads = extract_headings(lines)
    toc = build_toc(heads)

    bounds = toc_section_bounds(lines)
    if bounds is not None:
        start, end = bounds
        # preserve a single trailing blank line before next section
        new_lines = lines[:start] + toc + [""] + lines[end:]
        status = "replaced"
    else:
        pos = insert_position(lines)
        new_lines = lines[:pos] + toc + [""] + lines[pos:]
        status = "inserted"

    new_text = eol.join(new_lines)
    if not text.endswith(("\n", "\r\n")) and new_text.endswith(eol):
        new_text = new_text[: -len(eol)]
    if new_text != text:
        path.write_text(new_text, encoding="utf-8", newline="")
    return status, len(heads), len(lines)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    files = [
        f
        for f in sorted(DOCS_DIR.rglob("*.md"))
        if not (set(f.relative_to(DOCS_DIR).parts[:-1]) & SKIP_DIRS)
    ]
    stats = {"inserted": 0, "replaced": 0, "unchanged": 0, "no_headings": 0}
    for f in files:
        rel = f.relative_to(REPO_ROOT)
        if args.dry_run:
            text = f.read_text(encoding="utf-8")
            lines = text.splitlines()
            heads = extract_headings(lines)
            if not heads:
                stats["no_headings"] += 1
                print(f"NO-HEADINGS {rel}")
                continue
            bounds = toc_section_bounds(lines)
            status = "replaced" if bounds else "inserted"
            stats[status] += 1
            print(f"{status.upper():9} {rel} ({len(heads)} headings)")
            continue
        status, n_heads, _ = normalize_file(f)
        if n_heads == 0:
            stats["no_headings"] += 1
            print(f"NO-HEADINGS {rel}")
        else:
            stats[status] += 1
    print(
        f"\n{stats['inserted']} inserted, {stats['replaced']} replaced, "
        f"{stats['no_headings']} without headings, "
        f"{len(files)} files scanned"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
