#!/usr/bin/env python3
"""CI checks for documentation consistency."""

import json
import logging
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
logger = logging.getLogger(__name__)
errors = []


def err(msg: str):
    logger.error(f"ERROR: {msg}")
    errors.append(msg)


# 1. OpenAPI diff: exported spec must match docs/api/openapi.json
spec_path = ROOT / "docs" / "api" / "openapi.json"
baseline_path = ROOT / "tests" / "baseline" / "openapi.json"
if spec_path.exists() and baseline_path.exists():
    if spec_path.read_text() != baseline_path.read_text():
        err("docs/api/openapi.json and baseline/openapi.json differ")
else:
    err("openapi.json missing in docs/api or tests/baseline")

# 2. Test inventory exists and is parseable
inv = ROOT / "tests" / "baseline" / "tests_inventory.json"
if inv.exists():
    try:
        json.loads(inv.read_text())
    except Exception as e:
        err(f"tests_inventory.json not valid JSON: {e}")
else:
    err("tests/baseline/tests_inventory.json missing")

# 3. Pytest collection smoke test
res = subprocess.run(
    [sys.executable, "-m", "pytest", "--collect-only", "-q"],
    cwd=ROOT,
    capture_output=True,
    text=True,
)
if res.returncode != 0:
    err("pytest --collect-only failed")
elif "tests collected" not in res.stdout:
    err("pytest collection count unexpected; see pytest_collect_latest.txt")

# 4. Banned patterns/outdated references in docs
#    (skip legacy audit files and remediation task list)
legacy_dirs = {ROOT / "docs" / "audit" / "legacy", ROOT / "docs" / "audit" / "legacy" / ""}
remediation_task_list = ROOT / "docs" / "project" / "documentation_remediation_tasks.md"
banned = {
    r"(?<![A-Za-z0-9_])1001 passed(?![A-Za-z0-9_])": "outdated test count '1001 passed'",
    r"(?<![A-Za-z0-9_])SiemToken(?![A-Za-z0-9_])": "static secret placeholder SiemToken",
    r"(?<![A-Za-z0-9_])apps/api/(?!Dockerfile|requirements\.txt)": (
        "legacy apps/api path (use src/soar_lab/interfaces/api/)"
    ),
    r"http://soar\.local:8000": "old proxied URL (use https://soar.local/api)",
    r"https?://soar\.local/shuffle": "Shuffle UI subpath not supported via Nginx",
    r"localhost:8080\b(?!/health)": "old docs-site/API port 8080 (use 8000/8086)",
}
for md in (ROOT / "docs").rglob("*.md"):
    if "legacy" in md.parts or md == remediation_task_list:
        continue
    text = md.read_text(encoding="utf-8", errors="ignore")
    for pat, msg in banned.items():
        if re.search(pat, text):
            err(f"{md.relative_to(ROOT)} contains banned reference: {msg}")

# 5. Mermaid block validation
mermaid_keywords = (
    "flowchart",
    "graph ",
    "graph\t",
    "graph\n",
    "sequenceDiagram",
    "gantt",
    "classDiagram",
    "stateDiagram",
    "stateDiagram-v2",
    "erDiagram",
    "journey",
    "gitGraph",
    "pie",
    "requirementDiagram",
    "C4Context",
    "mindmap",
    "timeline",
    "sankey",
    "xychart-beta",
    "block-beta",
)
mermaid_pat = re.compile(r"```mermaid\s*\n(.*?)\n```", re.DOTALL)
for md in (ROOT / "docs").rglob("*.md"):
    text = md.read_text(encoding="utf-8", errors="ignore")
    for i, m in enumerate(mermaid_pat.finditer(text), 1):
        body = m.group(1).strip()
        if not body:
            err(f"{md.relative_to(ROOT)} has empty Mermaid block #{i}")
            continue
        first_line = body.splitlines()[0].strip()
        # Skip Mermaid YAML frontmatter (--- / title: ... / ---)
        if first_line == "---":
            lines = body.splitlines()
            try:
                closing = lines.index("---", 1)
                first_line = lines[closing + 1].strip() if closing + 1 < len(lines) else ""
            except ValueError:
                pass
        if not first_line:
            continue
        if not any(first_line.startswith(kw) for kw in mermaid_keywords):
            err(
                f"{md.relative_to(ROOT)} Mermaid block #{i}"
                f" starts with unknown directive: {first_line[:40]}"
            )

# ---------------------------------------------------------------------------
# DOC-12: governance gates — front matter, size, stubs, freshness, headings,
# link graph. Schema: docs/contributing/metadata.md.
# ---------------------------------------------------------------------------
import datetime
import json as _json

DOCS_DIR = ROOT / "docs"
FM_RE_GOV = re.compile(r"\A(\ufeff)?---\r?\n(.*?)\r?\n---\r?\n?", re.DOTALL)

VALID = {
    "type": {"tutorial", "how-to", "reference", "explanation"},
    "status": {"draft", "review", "active", "deprecated", "archived"},
    "criticality": {"critical", "high", "medium", "low"},
    "language": {"es", "en"},
}
AUDIENCES = {"student", "contributor", "maintainer", "operator", "analyst",
             "reviewer", "auditor"}
CYCLE = {"critical": 90, "high": 180, "medium": 365, "low": 730}
REQUIRED_FM = ["id", "title", "description", "type", "subtype", "audience",
               "owner", "status", "criticality", "language", "created",
               "last_reviewed", "next_review", "review_cycle_days"]
# subtypes that legitimately stay tiny (indexes, catalogs, glosaries…)
STUB_OK_SUBTYPES = {"index", "glossary", "catalog", "report-catalog",
                    "references", "governance"}
SIZE_HARD, SIZE_REVIEW, SIZE_WARN = 1500, 1000, 700


def _parse_fm(text: str) -> dict | None:
    m = FM_RE_GOV.match(text)
    if not m:
        return None
    fm: dict = {}
    for line in m.group(2).splitlines():
        if ":" in line and not line.startswith((" ", "-", "#")):
            k, _, v = line.partition(":")
            fm[k.strip()] = v.strip().strip('"')
    return fm


def _yaml_list(v: str) -> list[str]:
    v = v.strip()
    if v.startswith("[") and v.endswith("]"):
        return [x.strip().strip('"') for x in v[1:-1].split(",") if x.strip()]
    return [v] if v else []


def _md_files() -> list[Path]:
    return [f for f in DOCS_DIR.rglob("*.md") if "thesis" not in f.parts]


_all_ids: dict[str, str] = {}
_rel_of = {}

for md in _md_files():
    rel = md.relative_to(DOCS_DIR).as_posix()
    _rel_of[md] = rel
    text = md.read_text(encoding="utf-8", errors="ignore")
    fm = _parse_fm(text)
    if fm is None:
        err(f"{rel}: missing YAML front matter")
        continue
    for key in REQUIRED_FM:
        if key not in fm or not fm[key]:
            err(f"{rel}: missing required front-matter field '{key}'")
    doc_id = fm.get("id", "")
    if doc_id:
        if doc_id in _all_ids:
            err(f"{rel}: duplicate id '{doc_id}' (also { _all_ids[doc_id] })")
        _all_ids[doc_id] = rel
    for field, allowed in VALID.items():
        val = fm.get(field, "")
        if val and val not in allowed:
            err(f"{rel}: invalid {field} '{val}' (allowed: {sorted(allowed)})")
    aud = _yaml_list(fm.get("audience", ""))
    bad_aud = [a for a in aud if a not in AUDIENCES]
    if bad_aud:
        err(f"{rel}: invalid audience {bad_aud}")
    crit = fm.get("criticality", "")
    try:
        cycle = int(fm.get("review_cycle_days", "0"))
    except ValueError:
        cycle = 0
        err(f"{rel}: review_cycle_days not an integer")
    if crit in CYCLE and cycle and cycle != CYCLE[crit]:
        err(f"{rel}: review_cycle_days={cycle} inconsistent with "
            f"criticality '{crit}' (expected {CYCLE[crit]})")
    # freshness
    try:
        last = datetime.date.fromisoformat(fm.get("last_reviewed", ""))
        nxt = datetime.date.fromisoformat(fm.get("next_review", ""))
        created = datetime.date.fromisoformat(fm.get("created", ""))
    except ValueError:
        err(f"{rel}: invalid ISO date in front matter")
        last = nxt = created = None
    if last and nxt:
        expected = last + datetime.timedelta(days=cycle or 0)
        if abs((nxt - expected).days) > 2:
            err(f"{rel}: next_review {nxt} != last_reviewed+cycle {expected}")
    today = datetime.date.today()
    if nxt and nxt < today:
        msg = (f"{rel}: document overdue for review (next_review {nxt}, "
               f"criticality {crit})")
        if crit == "critical":
            err(msg)
        else:
            logger.warning("DOCS-WARN: %s", msg)
    # size + stub
    body_lines = len(text.splitlines())
    if body_lines > SIZE_HARD:
        err(f"{rel}: {body_lines} lines exceeds hard limit {SIZE_HARD}")
    elif body_lines > SIZE_REVIEW:
        logger.warning("DOCS-WARN: %s has %d lines (> %d review threshold)",
                       rel, body_lines, SIZE_REVIEW)
    subtype = fm.get("subtype", "")
    # significant lines = non-empty, not front matter, not TOC bullets
    sig = 0
    in_fm_done = False
    for ln in text.splitlines():
        s = ln.strip()
        if not in_fm_done:
            if s == "---":
                in_fm_done = True
            continue
        if s and not s.startswith(("- [", "## Índice")) and not s.startswith("- "):
            sig += 1
    if sig < 25 and subtype not in STUB_OK_SUBTYPES:
        err(f"{rel}: stub document ({sig} significant lines, "
            f"subtype '{subtype}')")
    # heading level jumps (## -> #### skipping ###), skipping code fences
    prev_level = 0
    in_fence = False
    for ln in text.splitlines():
        s = ln.strip()
        if s.startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        hm = re.match(r"^(#{1,6})\s", ln)
        if hm:
            lvl = len(hm.group(1))
            if prev_level and lvl > prev_level + 1:
                logger.warning("DOCS-WARN: %s heading jump H%d->H%d", rel,
                               prev_level, lvl)
            prev_level = lvl
    # related ids exist
    for rid in _yaml_list(fm.get("related", "")):
        if rid and rid not in _all_ids and not rid.startswith("http"):
            # related may reference ids added later in the loop — defer
            pass

# second pass for `related` (all ids now known)
for md in _md_files():
    rel = md.relative_to(DOCS_DIR).as_posix()
    fm = _parse_fm(md.read_text(encoding="utf-8", errors="ignore"))
    if not fm:
        continue
    for rid in _yaml_list(fm.get("related", "")):
        if rid and rid not in _all_ids:
            err(f"{rel}: related id '{rid}' does not exist")

# language consistency: declared `language` must match prose language.
# Conservative heuristic — only flags strong mismatches (>=4x margin and
# >=30 hits) so identifier/table-heavy docs don't false-positive.
_ES_W = (r"\b(el|la|los|las|de|del|en|que|para|con|por|una|un|es|son|se|su|"
         r"sus|como|más|pero|este|esta|estos|estas|cuando|donde|cómo|qué|"
         r"ya|muy|todo|toda|todos|todas|entre|sobre|desde|hasta|según|"
         r"mediante|durante|tras|antes|después|también|así|aún|solo|sólo|"
         r"cada|otro|otra|mismo|misma|debe|deben|puede|pueden|tiene|"
         r"tienen|hacer|ejecutar|comprobar|verificar|documento|sección|"
         r"figura|tabla|ejemplo|nota|importante|atención|advertencia)\b")
_EN_W = (r"\b(the|and|for|with|from|that|this|these|those|are|is|was|were|"
         r"be|been|have|has|had|not|but|all|can|will|would|should|could|"
         r"may|might|must|shall|each|other|same|than|then|them|they|their|"
         r"there|here|when|where|which|while|into|onto|upon|over|under|"
         r"between|through|during|before|after|also|only|very|just|about|"
         r"such|both|more|most|some|any|no|yes|if|or|as|at|by|in|of|to|on|"
         r"it|its|we|our|you|your|he|she|his|her)\b")
_ES_RE, _EN_RE = re.compile(_ES_W, re.I), re.compile(_EN_W, re.I)
_FENCE_RE = re.compile(r"```.*?```", re.DOTALL)
_CODE_RE = re.compile(r"`[^`]*`")
_LINK_RE = re.compile(r"\[([^\]]*)\]\([^)]*\)")


def _prose_language(text: str) -> str:
    """Return 'es', 'en' or 'unclear' for markdown body text."""
    m = FM_RE_GOV.match(text)
    body = text[m.end():] if m else text
    body = _FENCE_RE.sub(" ", body)
    body = _CODE_RE.sub(" ", body)
    body = _LINK_RE.sub(r"\1", body)
    es = len(_ES_RE.findall(body)) + 2 * len(
        re.findall(r"[áéíóúñ¿¡]", body.lower()))
    en = len(_EN_RE.findall(body))
    if en >= 30 and en >= 4 * max(es, 1):
        return "en"
    if es >= 30 and es >= 4 * max(en, 1):
        return "es"
    return "unclear"


for md in _md_files():
    rel = md.relative_to(DOCS_DIR).as_posix()
    fm = _parse_fm(md.read_text(encoding="utf-8", errors="ignore"))
    if not fm:
        continue
    declared = fm.get("language", "")
    detected = _prose_language(md.read_text(encoding="utf-8",
                                          errors="ignore"))
    if declared in ("es", "en") and detected != "unclear" \
            and detected != declared:
        err(f"{rel}: language '{declared}' but prose detected as "
            f"'{detected}' (ES/EN policy — see contributing/style-guide)")

# orphan detection: docs with zero inbound references. A doc counts as
# linked when its filename OR its front-matter id appears in another doc.
_all_text = ""
for md in _md_files():
    _all_text += md.read_text(encoding="utf-8", errors="ignore") + "\n"
_orphans = []
for md in _md_files():
    rel = md.relative_to(DOCS_DIR).as_posix()
    stem = Path(rel).stem
    if stem in ("index", "README"):
        continue
    fname = Path(rel).name
    fm = _parse_fm(md.read_text(encoding="utf-8", errors="ignore")) or {}
    doc_id = fm.get("id", "")
    hits = len(re.findall(re.escape(fname), _all_text))
    id_hits = (len(re.findall(rf"\b{re.escape(doc_id)}\b", _all_text))
               if doc_id else 0)
    if hits + id_hits <= 1:  # only self-reference at most
        _orphans.append(rel)
if _orphans:
    logger.warning("DOCS-WARN: %d docs with no inbound links: %s",
                   len(_orphans), ", ".join(_orphans[:20]))

if errors:
    print(f"\n{len(errors)} documentation check(s) failed")
    sys.exit(1)
print("Documentation quality checks passed")
