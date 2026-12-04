#!/usr/bin/env python3
"""Curate FM ``related``/``tags`` from real doc relations (DOC-09 light).

Relation sources, in priority order:

1. Outbound ``](x.md)`` links resolved to FM ``id`` values.
2. Split families: docs listed in a parent's ``<!-- split-* -->`` nav
   table relate to the parent index and to each other (same source doc).
3. Section index: a doc relates to its directory's ``README.md`` /
   ``0000-index.md`` / ``index.md``, or to the split parent that owns
   the directory when no README exists.
4. Inbound links: docs that reference this file.
5. Explicit ID citations: ``DOC-*``/``ADR-*``/``RB-*``/``CTL-*``… ids
   mentioned in the prose body (strongest semantic signal).
6. Catalog siblings: other docs in the same named subdirectory (same
   catalog section = "see also" relations). Root-level docs are exempt —
   docs/ root is not a catalog section.
7. Title-token affinity: docs whose FM ``title`` shares a rare domain
   token (e.g. ``misp``, ``taxii``, ``forensics``) — weakest signal,
   only fills leftover slots.

Fill rule: existing ``related`` entries are always preserved (manual
curation wins); missing candidates are appended up to ``MAX_RELATED``.

``tags``: ``[type, subtype]`` plus a directory tag for files inside a
named subtree (``operations``, ``runbooks``…). Existing extra tags are
preserved.

Re-runnable: inject_frontmatter.py preserves related/tags on re-run.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
DOCS = REPO / "docs"
MAX_RELATED = 8

FM_RE = re.compile(r"\A---\n(.*?)\n---\n", re.DOTALL)
LINK_RE = re.compile(r"\]\(([^)\s]+\.md)(?:#[^)\s]*)?\)")
SPLIT_MARKER_RE = re.compile(r"<!--\s*split-(?:monolith|h2):v\d+\s*-->")

INDEX_NAMES = ("README.md", "0000-index.md", "index.md")

# Generic tokens that carry no domain signal for title affinity.
TITLE_STOP = {
    "eval", "evaluation", "evaluacion", "stack", "lab", "labs", "docs",
    "doc", "guide", "guia", "overview", "index", "report", "reports",
    "reporte", "backlog", "test", "tests", "testing", "suite", "project",
    "proyecto", "management", "gestion", "operations", "operaciones",
    "audit", "auditoria", "analysis", "analisis", "framework", "validacion",
    "validation", "final", "extended", "exhaustive", "iso", "models",
    "modelo", "technical", "tecnico", "core", "new", "nueva", "the", "and",
    "for", "with", "from", "del", "los", "las", "una", "uno", "por", "para",
    "con", "sin", "sobre", "entre", "documento", "documentos", "version",
    "v1", "v2", "nn", "n", "de", "en", "el", "la", "y", "o", "a", "al",
    "md", "pdf", "2024", "2025", "2026", "2027", "2028",
}
TOKEN_RE = re.compile(r"[a-záéíóúñü0-9]{3,}")


def fm_field(block: str, key: str) -> str:
    m = re.search(rf"^{key}:\s*(.*)$", block, re.MULTILINE)
    return m.group(1).strip() if m else ""


def parse_list(val: str) -> list[str]:
    val = val.strip()
    if val.startswith("[") and val.endswith("]"):
        inner = val[1:-1].strip()
        return [x.strip().strip('"\'') for x in inner.split(",") if x.strip()]
    return []


def set_field(block: str, key: str, value: str) -> str:
    return re.sub(rf"^{key}:.*$", f"{key}: {value}", block,
                  count=1, flags=re.MULTILINE)


def fmt_list(items: list[str]) -> str:
    return "[" + ", ".join(items) + "]" if items else "[]"


def resolve_doc_link(src: Path, target: str) -> Path | None:
    """Resolve a relative .md link to a path inside docs/, or None."""
    if target.startswith(("http", "#", "/")):
        return None
    tp = (src.parent / target).resolve()
    try:
        tp.relative_to(DOCS.resolve())
    except ValueError:
        return None
    return tp if tp.suffix == ".md" else None


def main() -> int:
    files = [p for p in DOCS.rglob("*.md") if "thesis" not in p.parts]
    # pass 1: collect id + current related/tags per file
    info: dict[Path, dict] = {}
    id_of: dict[Path, str] = {}
    for f in files:
        txt = f.read_text(encoding="utf-8")
        m = FM_RE.match(txt)
        if not m:
            continue
        block = m.group(1)
        info[f] = {
            "block": block,
            "id": fm_field(block, "id"),
            "title": fm_field(block, "title").strip('"'),
            "type": fm_field(block, "type"),
            "subtype": fm_field(block, "subtype"),
            "related": parse_list(fm_field(block, "related")),
            "tags": parse_list(fm_field(block, "tags")),
        }
        if info[f]["id"]:
            id_of[f.resolve()] = info[f]["id"]

    # pass 2: split families from <!-- split-* --> nav tables + inbound map
    family_parent: dict[Path, Path] = {}   # member -> parent
    family_members: dict[Path, list[Path]] = {}  # parent -> [members]
    dir_owner: dict[Path, Path] = {}        # dir -> split parent
    inbound: dict[Path, list[Path]] = {}    # target -> [sources]
    for f in files:
        txt = f.read_text(encoding="utf-8")
        marker = SPLIT_MARKER_RE.search(txt)
        if marker:
            # scan the ~80 lines after the marker for table links
            tail = txt[marker.end():].splitlines()[:80]
            members: list[Path] = []
            for line in tail:
                if line.startswith("## ") and members:
                    break
                for lm in LINK_RE.finditer(line):
                    mp = resolve_doc_link(f, lm.group(1))
                    if mp and mp != f.resolve() and mp not in members:
                        members.append(mp)
            if members:
                parent = f.resolve()
                family_members[parent] = members
                for mp in members:
                    family_parent[mp] = parent
                    dir_owner.setdefault(mp.parent, parent)
        for lm in LINK_RE.finditer(txt):
            tp = resolve_doc_link(f, lm.group(1))
            if tp and tp != f.resolve():
                inbound.setdefault(tp, []).append(f.resolve())

    # pass 3: explicit FM-id citations in prose + title-token index
    id_cite_re = re.compile(
        r"\b(" + "|".join(re.escape(i) for i in
                         sorted(id_of.values(), key=len, reverse=True)) + r")\b"
    ) if id_of else None
    cites: dict[Path, list[str]] = {}
    title_tokens: dict[Path, set[str]] = {}
    for f in files:
        if f not in info:
            continue
        fres = f.resolve()
        txt = f.read_text(encoding="utf-8")
        m = FM_RE.match(txt)
        body = txt[m.end():] if m else txt
        if id_cite_re:
            cites[fres] = [
                c for c in dict.fromkeys(id_cite_re.findall(body))
                if c != info[f]["id"]
            ]
        # tokens from FM title + filename stem (stems stay English even
        # when titles are Spanish — bridges the ES/EN token gap)
        stem = f.stem.lower()
        stem = re.sub(r"^\d+[-_. ]*", "", stem)  # drop leading doc number
        text = info[f]["title"].lower() + " " + stem
        toks = {t for t in TOKEN_RE.findall(text) if t not in TITLE_STOP}
        title_tokens[fres] = toks
    # inverted index token -> docs, keep only rare tokens (df <= 10)
    tok_docs: dict[str, list[Path]] = {}
    for fres, toks in title_tokens.items():
        for tok in toks:
            tok_docs.setdefault(tok, []).append(fres)
    rare_tok_docs = {t: ps for t, ps in tok_docs.items() if len(ps) <= 10}

    def section_index(f: Path) -> Path | None:
        """Directory README/index, else the split parent owning the dir.

        Root-level docs are skipped: docs/README.md + index.md are the
        catalog, not a meaningful ``related`` target for every root doc.
        """
        if f.parent == DOCS:
            return None
        for name in INDEX_NAMES:
            cand = f.parent / name
            if cand.exists() and cand.resolve() != f.resolve():
                return cand.resolve()
        owner = dir_owner.get(f.parent)
        if owner and owner != f.resolve():
            return owner
        return None

    updated = 0
    for f in files:
        if f not in info:
            continue
        meta = info[f]
        fres = f.resolve()
        # candidate relations, deduped, self excluded
        cands: list[str] = []

        def add(pid: str | None) -> None:
            if pid and pid != meta["id"] and pid not in cands:
                cands.append(pid)

        # 1. outbound links
        for m in LINK_RE.finditer(f.read_text(encoding="utf-8")):
            tp = resolve_doc_link(f, m.group(1))
            if tp:
                add(id_of.get(tp))
        # 2. explicit id citations in prose
        for cid in cites.get(fres, []):
            add(cid)
        # 3. split family: parent + siblings (or children for the parent)
        if fres in family_parent:
            add(id_of.get(family_parent[fres]))
            for mp in family_members.get(family_parent[fres], []):
                if mp != fres:
                    add(id_of.get(mp))
        if fres in family_members:
            for mp in family_members[fres]:
                add(id_of.get(mp))
        # 4. section index
        idx = section_index(f)
        if idx:
            add(id_of.get(idx))
        # 5. inbound links (docs referencing this file)
        for src in inbound.get(fres, [])[:4]:
            add(id_of.get(src))
        # 6. catalog siblings (same named subdirectory, excl. root)
        if f.parent != DOCS:
            for sib in sorted(f.parent.glob("*.md")):
                sres = sib.resolve()
                if sres != fres and sres in id_of:
                    add(id_of[sres])
        # 7. title-token affinity (weakest — fills leftover slots)
        scored: dict[Path, int] = {}
        for tok in title_tokens.get(fres, set()):
            for other in rare_tok_docs.get(tok, []):
                if other != fres:
                    scored[other] = scored.get(other, 0) + 1
        for other, _score in sorted(
                scored.items(), key=lambda kv: (-kv[1], str(kv[0]))):
            add(id_of.get(other))

        # merge: keep existing entries first, append new candidates
        merged = list(meta["related"])
        for cid in cands:
            if cid not in merged:
                merged.append(cid)
        rel_ids = merged[:MAX_RELATED]
        block = meta["block"]
        new_block = block
        changed = False
        if rel_ids != meta["related"]:
            new_block = set_field(new_block, "related", fmt_list(rel_ids))
            changed = True
        # tags: ensure type/subtype + dir tag present
        tags = list(meta["tags"])
        for t in (meta["type"], meta["subtype"]):
            if t and t not in tags:
                tags.append(t)
        rel_parts = f.relative_to(DOCS).parts
        if len(rel_parts) > 1:
            dtag = rel_parts[0]
            if dtag not in tags:
                tags.append(dtag)
        if tags != meta["tags"]:
            new_block = set_field(new_block, "tags", fmt_list(tags))
            changed = True
        if changed:
            txt = f.read_text(encoding="utf-8")
            f.write_text(FM_RE.sub("---\n" + new_block + "\n---\n", txt, 1),
                         encoding="utf-8")
            updated += 1
    print(f"curated related/tags in {updated} files")
    return 0


if __name__ == "__main__":
    sys.exit(main())
