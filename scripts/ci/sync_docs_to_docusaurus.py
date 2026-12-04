#!/usr/bin/env python3
"""Sync docs/ → apps/docs-site/docs/

Copia los documentos Markdown de docs/ al directorio de Docusaurus,
organizándolos en la estructura de carpetas que espera el sidebar.

Estructura de destino:
  apps/docs-site/docs/
    intro.md                    ← docs/index.md
    getting_started/            ← docs/01-getting-started.md
    architecture/               ← docs/02-architecture.md
    integrations/               ← docs/03-api-and-integrations.md
    operations/                 ← docs/04-operations.md
    testing/                    ← docs/05-testing.md
    project/                    ← docs/06-project-management.md
    GLOSSARY/                   ← docs/glossary.md
"""

from __future__ import annotations

import re
import shutil
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
SOURCE_DIR = REPO_ROOT / "docs"
TARGET_DIR = REPO_ROOT / "apps" / "docs-site" / "docs"

# Mapping: source file → (target dir, target filename, slug). The slug
# pins the production route — Docusaurus strips ``NN-`` filename prefixes
# at build time, so ``01-getting-started.md`` serves ``/docs/getting-started``
# while the synced ``getting_started/intro.md`` would land elsewhere.
DOC_MAPPING = {
    "index.md": ("index.md", None, None),
    "01-getting-started.md": ("getting_started", "intro.md", "/getting-started"),
    "02-architecture.md": ("architecture", "overview.md", "/architecture"),
    "03-api-and-integrations.md": ("integrations", "intro.md", "/api-and-integrations"),
    "04-operations.md": ("operations", "intro.md", "/operations"),
    "05-testing.md": ("testing", "intro.md", "/testing"),
    "06-project-management.md": ("project", "intro.md", "/project-management"),
    "glossary.md": ("GLOSSARY", "intro.md", "/glossary"),
}

# Asset passthrough roots: image refs like ](thesis/figures/x.png) or
# ](assets/images/y.png) resolve relative to the site docs root in the
# production build (root docs/ is copied wholesale). The synced local
# tree must mirror them at root so depth-prefixed rewrites resolve.
_ASSET_DIRS = ("assets", "thesis")

# Doc subtrees published verbatim (``adr``, ``runbooks`` were the original
# pair; ``controls``, ``demo``, ``evidence`` and ``security`` round out
# the corpus — without them ~28 docs, including the whole demo section
# the navbar links to, never reach the site). ``thesis`` stays excluded
# by design (academic TFM, not ops docs — see test_excluded_subtrees).
SUBTREES = (
    "adr", "api", "architecture", "backlog", "contributing", "controls",
    "defects", "demo", "e2e-backlog", "evidence", "operations", "project",
    "runbooks", "security", "testing",
)

# Route-pinning slugs for subtree landing pages — without them
# ``demo/README.md`` would serve ``/docs/demo/README`` and the navbar
# ``/docs/demo`` link would break.
SLUG_OVERRIDES = {
    "adr/README.md": "/adr",
    "contributing/README.md": "/contributing",
    "controls/README.md": "/controls",
    "demo/README.md": "/demo",
    "evidence/README.md": "/evidence",
    "runbooks/README.md": "/runbooks",
    "security/README.md": "/security",
}
_IMG_REF = re.compile(
    r"\(\s*(?:\./)?((?:assets|thesis)/[^)\s]+\.(?:png|jpe?g|gif|svg|webp|json))\s*\)",
    re.IGNORECASE,
)


_FM_BLOCK = re.compile(r"\A(\ufeff)?---\r?\n.*?\r?\n---\r?\n?", re.DOTALL)


def _merge_slug(content: str, slug: str) -> str:
    """Pin the Docusaurus route by merging ``slug:`` into the doc's own
    front matter. Source docs carry governance metadata (id/type/owner…)
    since DOC-07 — prepending a second ``---`` block would emit invalid
    YAML front matter, so we inject the key inside the existing block or
    create one when absent."""
    m = _FM_BLOCK.match(content)
    if m:
        block = m.group(0)
        if re.search(r"^slug:", block, re.MULTILINE):
            block = re.sub(r"^slug:.*$", f"slug: {slug}", block, flags=re.MULTILINE)
        else:
            block = block.rstrip("\n")
            block = block[:-3].rstrip("\n") + f"\nslug: {slug}\n---\n"
        return block + content[m.end():]
    return f"---\nslug: {slug}\n---\n\n{content}"


def _is_eval_doc(name: str) -> bool:
    return bool(re.match(r"^\d+-eval-", name) or re.match(r"^\d+-.*eval", name))


def _eval_subdir(name: str) -> str:
    """Wave-based subgrouping inside ``evaluations/`` — the ~49 eval docs
    arrive in numbered waves: methodology/misc (<25), per-stack evals
    (25-45), standards-mapped re-evaluations (46-64) and zero-residual
    closure (>=65)."""
    m = re.match(r"^(\d+)-", name)
    n = int(m.group(1)) if m else 0
    if n <= 24:
        return "general"
    if n <= 45:
        return "stack"
    if n <= 64:
        return "standards"
    return "closure"


_RESOURCE_SUBDIR_RULES = [
    ("audits", re.compile(r"valid|audit|defect-driven", re.IGNORECASE)),
    ("backlogs", re.compile(r"backlog", re.IGNORECASE)),
    (
        "governance",
        re.compile(
            r"references|risk-register|rbac|adapter-inventory|manifest|readme"
            r"|traceability|smart-objectives|execution-profiles",
            re.IGNORECASE,
        ),
    ),
]


def _resource_subdir(name: str) -> str | None:
    """Subgroup ``resources/`` — audits/validations, backlogs and
    governance artifacts (matrices, registers, manifests) get their own
    categories; operational docs stay at the resources root."""
    for subdir, pattern in _RESOURCE_SUBDIR_RULES:
        if pattern.search(name):
            return subdir
    return None


def _top_level_dests() -> dict[str, str]:
    """Link-path → published path (relative to site docs root) for every
    top-level ``docs/*.md`` — the single source both fixers and emitters
    agree on, so a renamed category can't silently break links."""
    dests: dict[str, str] = {}
    for f in SOURCE_DIR.glob("*.md"):
        name = f.name
        if name in DOC_MAPPING:
            tp, tf, _slug = DOC_MAPPING[name]
            dests[name] = tp if tf is None else f"{tp}/{tf}"
        elif _is_eval_doc(name):
            dests[name] = f"evaluations/{_eval_subdir(name)}/{name}"
        else:
            sub = _resource_subdir(name)
            dests[name] = f"resources/{sub}/{name}" if sub else f"resources/{name}"
    # Subtree passthroughs: links like ](adr/0001-x.md) or ](runbooks/y.md)
    for sub in SUBTREES:
        base = SOURCE_DIR / sub
        if base.exists():
            for f in base.rglob("*.md"):
                rel = f.relative_to(SOURCE_DIR).as_posix()
                dests[rel] = rel
    return dests


def _fix_links(content: str, depth: int, allow_dot_prefix: bool = True) -> str:
    """Rewrite ``](doc.md)`` links for a file emitted at *depth* below the
    site docs root. Depth-aware because relative links resolve against the
    file's own directory: a doc in ``resources/`` needs ``../`` to reach
    ``evaluations/``, one in ``adr/sub/`` needs ``../../``.

    ``allow_dot_prefix`` matches ``](./README.md)`` — valid from top-level
    source docs but a *sibling* link inside passthrough subdirs (adr/,
    runbooks/), where it must stay untouched.
    """
    prefix = "../" * depth
    # ``../``-prefixed repo-relative links (used by split docs linking back
    # to a top-level index) are normalized the same way: the source's own
    # relative prefix is discarded and the depth-correct one is emitted.
    for old, dest in _top_level_dests().items():
        content = re.sub(
            rf"\(\s*(?:\.\./)*(?:\./)?{re.escape(old)}"
            rf"(#[^)\s]*)?\s*\)",
            lambda m: f"({prefix}{dest}{m.group(1) or ''})",
            content,
        )
    # Image refs into root asset dirs get the same depth prefix.
    content = _IMG_REF.sub(rf"({prefix}\1)", content)
    return content


def sync_assets() -> int:
    """Mirror non-markdown assets under ``assets/`` and ``thesis/`` so
    rewritten image refs resolve — production gets them via ``COPY docs
    ./docs``; the local tree needs the same layout mirrored at root."""
    copied = 0
    for name in _ASSET_DIRS:
        base = SOURCE_DIR / name
        if not base.exists():
            continue
        for f in base.rglob("*"):
            if f.is_dir() or f.suffix.lower() == ".md":
                continue
            rel = f.relative_to(SOURCE_DIR)
            dest = TARGET_DIR / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, dest)
            copied += 1
    print(f"  +{copied} asset files mirrored (assets/thesis)")
    return copied


def sync_extra_docs() -> int:
    """DOC-EVAL-2-001: publish the REST of docs/ under organized categories.

    The curated mapping above lands only 7 docs; without this the evals,
    ADRs and runbooks were wiped from the Pages build on every sync
    (``shutil.rmtree`` cleared non-mapped dirs). Categories keep the
    sidebar navigable instead of a 70-doc flat dump.
    """
    copied = 0

    def _emit(
        src: Path,
        dest_dir: str,
        dest_name: str,
        top_level: bool = True,
        slug: str | None = None,
    ) -> None:
        nonlocal copied
        d = TARGET_DIR / dest_dir
        d.mkdir(parents=True, exist_ok=True)
        content = _fix_links(
            src.read_text(encoding="utf-8"), len(dest_dir.split("/")), allow_dot_prefix=top_level
        )
        if slug:
            content = _merge_slug(content, slug)
        (d / dest_name).write_text(content, encoding="utf-8")
        copied += 1

    # 1) Evaluations: NN-eval-*.md / NN-*-eval*.md at top level
    for f in sorted(SOURCE_DIR.glob("*.md"), key=lambda p: p.name.lower()):
        if f.name in DOC_MAPPING:
            continue
        if _is_eval_doc(f.name):
            _emit(f, f"evaluations/{_eval_subdir(f.name)}", f.name)

    # 2-3) Subtree passthroughs — keep nested structure so sibling
    # ``./x.md`` links stay valid (adr/, runbooks/, controls/, demo/,
    # evidence/, security/, thesis/).
    for sub in SUBTREES:
        base = SOURCE_DIR / sub
        if not base.exists():
            continue
        for f in sorted(base.rglob("*.md"), key=lambda p: p.name.lower()):
            rel = f.relative_to(base)
            _emit(
                f,
                f"{sub}/{rel.parent}" if str(rel.parent) != "." else sub,
                f.name,
                top_level=False,
                slug=SLUG_OVERRIDES.get(f.relative_to(SOURCE_DIR).as_posix()),
            )

    # 4) Everything else top-level → resources/
    for f in sorted(SOURCE_DIR.glob("*.md"), key=lambda p: p.name.lower()):
        if f.name in DOC_MAPPING:
            continue
        if _is_eval_doc(f.name):
            continue
        sub = _resource_subdir(f.name)
        _emit(f, f"resources/{sub}" if sub else "resources", f.name)

    print(f"  +{copied} extra docs published (evaluations/subtrees/resources)")
    return copied


def sync_docs() -> int:
    """Sync docs to Docusaurus docs directory."""
    if not SOURCE_DIR.exists():
        print(f"ERROR: Source directory not found: {SOURCE_DIR}")
        return 1

    # Clear target (except reports/ which is synced separately)
    if TARGET_DIR.exists():
        for item in TARGET_DIR.iterdir():
            if item.name == "reports":
                continue
            if item.is_dir():
                shutil.rmtree(item)
            else:
                item.unlink()
    else:
        TARGET_DIR.mkdir(parents=True, exist_ok=True)

    copied = 0
    for source_name, (target_path, target_filename, slug) in DOC_MAPPING.items():
        source_file = SOURCE_DIR / source_name
        if not source_file.exists():
            print(f"  SKIP: {source_name} (not found)")
            continue

        if target_filename is None:
            # Direct file in target root
            target_file = TARGET_DIR / target_path
        else:
            target_dir = TARGET_DIR / target_path
            target_dir.mkdir(parents=True, exist_ok=True)
            target_file = target_dir / target_filename

        content = source_file.read_text(encoding="utf-8")
        # Depth = directories between site docs root and the emitted file:
        # intro.md lands at root (0), getting_started/intro.md lands at 1.
        depth = len(target_file.relative_to(TARGET_DIR).parts) - 1
        content = _fix_links(content, depth)
        if slug:
            content = _merge_slug(content, slug)
        target_file.write_text(content, encoding="utf-8")
        try:
            shown = target_file.relative_to(REPO_ROOT)
        except ValueError:
            shown = target_file  # scratch target (tests)
        print(f"  COPIED: {source_name} -> {shown}")
        copied += 1

    # Publish the rest of the corpus (evaluations, ADRs, runbooks, misc).
    sync_extra_docs()
    sync_assets()

    # Create _category_.json for each subdirectory
    categories = {
        "getting_started": ("Getting Started", 1),
        "architecture": ("Architecture", 2),
        "integrations": ("Integrations", 3),
        "operations": ("Operations", 4),
        "testing": ("Testing", 5),
        "project": ("Project Management", 6),
        "GLOSSARY": ("Glossary", 7),
        "evaluations": ("Evaluations", 8),
        "adr": ("ADRs", 9),
        "runbooks": ("Runbooks", 10),
        "resources": ("Resources", 11),
        "controls": ("Controls", 12),
        "demo": ("Demo (TFM)", 13),
        "evidence": ("Evidence", 14),
        "security": ("Security", 15),
        "contributing": ("Contributing", 16),
    }
    import json

    for dirname, (label, position) in categories.items():
        cat_dir = TARGET_DIR / dirname
        if not cat_dir.exists():
            continue
        # Curated sections stay expanded (existing behaviour); the new
        # high-volume categories (evaluations ~30 docs) start collapsed.
        collapsed = dirname in (
            "evaluations", "adr", "runbooks", "resources", "controls", "evidence",
        )
        cat_file = cat_dir / "_category_.json"
        cat_file.write_text(
            json.dumps({"label": label, "position": position, "collapsed": collapsed}),
            encoding="utf-8",
        )

    # Nested categories inside evaluations/ and resources/ — same
    # collapsed-by-default posture as their parents.
    sub_categories = {
        "evaluations/general": ("General & Methodology", 1),
        "evaluations/stack": ("Stack Evaluations", 2),
        "evaluations/standards": ("Standards Mapping (ISO/CIS/NIST/OWASP)", 3),
        "evaluations/closure": ("Zero-Residual Closure", 4),
        "resources/audits": ("Audits & Validations", 1),
        "resources/backlogs": ("Backlogs", 2),
        "resources/governance": ("Governance & Matrices", 3),
    }
    for rel, (label, position) in sub_categories.items():
        cat_dir = TARGET_DIR / rel
        if not cat_dir.exists():
            continue
        (cat_dir / "_category_.json").write_text(
            json.dumps({"label": label, "position": position, "collapsed": True}),
            encoding="utf-8",
        )

    try:
        shown_target = TARGET_DIR.relative_to(REPO_ROOT)
    except ValueError:
        shown_target = TARGET_DIR
    print(f"\nSynced {copied} curated + extra documents to {shown_target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(sync_docs())
