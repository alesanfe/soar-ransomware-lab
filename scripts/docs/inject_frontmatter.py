#!/usr/bin/env python3
"""Inject governance front matter into every docs/**/*.md (excl. thesis/).

Schema (DOC-07): id, title, description, type (Diátaxis), subtype,
audience, owner, status, criticality, language, created, last_reviewed,
next_review, review_cycle_days, related, tags.

Idempotent: re-running replaces the governance block but preserves any
pre-existing ``slug:`` key (Docusaurus route pinning) and merges unknown
keys. Created dates come from ``runtime/results/doc_created_dates.json``
(git add-commit history) when available.
"""

from __future__ import annotations

import json
import re
import sys
from datetime import date, timedelta
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
DOCS = REPO / "docs"
DATES_FILE = REPO / "runtime" / "results" / "doc_created_dates.json"
TODAY = date(2026, 12, 2)

CYCLE = {"critical": 90, "high": 180, "medium": 365, "low": 730}

# ---------------------------------------------------------------------------
# Classification. Returns (diataxis_type, subtype, criticality, owner, audience)
# ---------------------------------------------------------------------------


def _stem(path: Path) -> str:
    return path.stem


def classify(rel: str, name: str) -> tuple[str, str, str, str, list[str]]:
    """rel is posix path relative to docs/, e.g. 'runbooks/core/x.md'."""
    low = name.lower()
    parts = rel.split("/")
    top = parts[0] if len(parts) > 1 else ""
    stem = _stem(Path(name))

    # index/catalog landing pages — subtype 'index' exempts stub gate and
    # gives them reference semantics regardless of the subtree they live in
    if name in ("README.md", "index.md") or stem.endswith("-index"):
        _t, _s, _c, owner, aud = _classify_body(rel, name)
        return ("reference", "index", "medium", owner, aud)
    return _classify_body(rel, name)


def _classify_body(rel: str, name: str) -> tuple[str, str, str, str, list[str]]:
    low = name.lower()
    parts = rel.split("/")
    top = parts[0] if len(parts) > 1 else ""

    # --- subtrees ---------------------------------------------------------
    if top == "adr":
        return ("explanation", "adr", "high", "soar-team", ["maintainer", "reviewer"])
    if top == "runbooks":
        return ("how-to", "runbook", "critical", "ops-team", ["operator", "analyst"])
    if top == "controls":
        # change procedures are how-to; the rest are reference controls
        dtype = "how-to" if ("procedure" in low or "chg-" in low) else "reference"
        if re.search(r"bck|backup|log-0|chg-web", low):
            return (dtype, "control", "critical", "ops-team",
                    ["reviewer", "maintainer"])
        return (dtype, "control", "critical", "security-team",
                ["reviewer", "maintainer"])
    if top == "demo":
        if "checklist" in low or "outline" in low:
            return ("how-to", "demo", "medium", "soar-team", ["maintainer", "reviewer"])
        return ("tutorial", "demo", "medium", "soar-team", ["maintainer", "reviewer"])
    if top == "evidence":
        return ("reference", "evidence", "low", "ops-team", ["reviewer"])
    if top == "security":
        if "mapping" in low or "matrix" in low:
            return ("reference", "security", "critical", "security-team", ["reviewer", "maintainer"])
        return ("explanation", "security", "critical", "security-team", ["maintainer", "reviewer"])
    if top == "reports":
        return ("reference", "report-catalog", "low", "soar-team", ["reviewer"])
    if top == "contributing":
        return ("how-to", "governance", "medium", "soar-team", ["contributor", "maintainer"])

    # --- top-level --------------------------------------------------------
    if name in ("index.md", "README.md"):
        return ("explanation", "index", "medium", "soar-team", ["contributor", "maintainer"])
    if low == "glossary.md":
        return ("reference", "glossary", "medium", "soar-team", ["contributor", "maintainer"])
    if low == "references.md":
        return ("reference", "references", "medium", "soar-team", ["contributor", "maintainer"])
    if low in ("adapter-inventory.md", "rbac-matrix.md", "risk-register.md",
               "09-traceability-matrix.md", "scripts-manifest.md"):
        return ("reference", "catalog", "medium", "soar-team", ["maintainer", "reviewer"])

    # numbered main docs
    if low.startswith("01-"):
        return ("tutorial", "getting-started", "high", "soar-team", ["maintainer", "reviewer"])
    if low.startswith("02-"):
        return ("explanation", "architecture", "high", "soar-team", ["maintainer", "reviewer"])
    if low.startswith("03-"):
        return ("reference", "api", "high", "soar-team", ["maintainer", "analyst"])
    if low.startswith("04-"):
        return ("how-to", "operations", "critical", "ops-team", ["operator", "maintainer"])
    if low.startswith("05-"):
        return ("explanation", "testing", "high", "soar-team", ["maintainer", "reviewer"])
    if low.startswith("06-"):
        return ("explanation", "project-management", "high", "soar-team", ["reviewer", "maintainer"])
    if low.startswith("08-"):
        return ("reference", "execution-profiles", "medium", "soar-team", ["maintainer"])

    # evaluations / assessments (point-in-time findings)
    if re.match(r"^\d+-.*eval", low) or "evaluation" in low or "scorecard" in low \
            or "audit" in low or "validation" in low or "framework" in low:
        return ("explanation", "evaluation", "medium", "eval-team", ["reviewer", "maintainer"])

    # threat model / runbook collections / baselines
    if "threat-model" in low or "stride" in low:
        return ("explanation", "threat-model", "high", "security-team", ["maintainer", "reviewer"])
    if "runbook" in low:
        return ("how-to", "runbook", "critical", "ops-team", ["operator", "analyst"])
    if "baseline" in low or "perf" in low:
        return ("reference", "baseline", "low", "ops-team", ["maintainer"])

    # backlogs / reports (living plans vs dated reports)
    if "backlog" in low:
        return ("explanation", "backlog", "medium", "soar-team", ["maintainer", "reviewer"])
    if "report" in low or "matrix" in low or "objectives" in low:
        return ("reference", "report", "low", "soar-team", ["reviewer"])

    return ("explanation", "general", "medium", "soar-team", ["maintainer", "reviewer"])


# Hand-written descriptions for docs whose body is tables/lists only
# (the auto-extractor finds no prose paragraph).
DESCRIPTION_OVERRIDES = {
    "68-eval-ci-ids-sigma-zero-residual.md":
        "Evaluación zero-residual del pipeline CI, detección de intrusos (Sigma) y cobertura de reglas.",
    "references.md":
        "Bibliografía y referencias externas del proyecto: estándares, documentos y recursos citados.",
    "SCRIPTS-MANIFEST.md":
        "Inventario canónico de scripts del repositorio: ubicación, propósito y punto de entrada.",
    "adr/0000-index.md":
        "Índice de decisiones de arquitectura (ADR) del SOAR Ransomware Lab.",
    "controls/CHG-WEB-001-nginx-change-procedure.md":
        "Procedimiento de cambio controlado para la configuración del edge nginx.",
    "controls/CTR-HARD-001-container-hardening-evidence.md":
        "Evidencia de hardening de contenedores: capabilities, usuarios y superficies reducidas.",
    "controls/CTRL-MAP-001-nginx-iso-matrix.md":
        "Matriz de controles nginx mapeados a ISO 27001/27002 y CIS Benchmarks.",
    "controls/IMG-INV-001-image-inventory.md":
        "Inventario de imágenes Docker utilizadas por el stack y su estado de hardening.",
    "controls/LOG-001-logging-standard.md":
        "Estándar de logging del proyecto: formato, niveles, retención y pipelines de ingesta.",
    "controls/SEC-CERT-001-certificate-lifecycle.md":
        "Ciclo de vida de certificados TLS de la PKI interna: emisión, renovación y revocación.",
    "controls/WEB-HARD-001-nginx-hardening-standard.md":
        "Checklist obligatorio de hardening para server/location nuevos en el edge nginx.",
    "reports/index.md":
        "Índice de reportes generados por las campañas de validación y calidad.",
    "runbooks/README.md":
        "Índice de runbooks operativos: procedimientos de respuesta ante incidentes y degradaciones.",
    "security/asvs-l2-mapping.md":
        "Mapeo de controles ASVS nivel 2 del proyecto: requisito → implementación → evidencia.",
    "security/webhook-evidence-matrix.md":
        "Matriz de evidencia de seguridad del webhook de Shuffle: autenticación, replay y validación.",
    "evidence/testing/coverage-thresholds.md":
        "Umbrales de cobertura de tests y evidencia de su cumplimiento por módulo.",
}

# ---------------------------------------------------------------------------
# ID scheme — stable, unique, prefixed by domain
# ---------------------------------------------------------------------------


def make_id(rel: str, name: str) -> str:
    parts = rel.split("/")
    top = parts[0] if len(parts) > 1 else ""
    stem = Path(name).stem.upper().replace("_", "-")
    # nested dirs (e.g. evidence/mutation/README.md, runbooks/core/x.md)
    # fold intermediate dirs into the id to keep it unique
    nested = "-".join(p.upper().replace("_", "-") for p in parts[1:-1])
    if top == "adr":
        m = re.match(r"^(\d{4})-", name)
        return f"ADR-{m.group(1)}" if m else f"ADR-{stem}"
    if top == "controls":
        m = re.match(r"^([A-Z]+(?:-[A-Z]+)?-\d+)", name)
        return m.group(1) if m else f"CTL-{stem}"
    if top == "runbooks":
        return f"RB-{nested + '-' if nested else ''}{stem}"
    if top in ("demo", "evidence", "security", "contributing"):
        prefix = {"demo": "DEMO", "evidence": "EVD", "security": "SEC",
                  "contributing": "DOC-C"}[top]
        return f"{prefix}-{nested + '-' if nested else ''}{stem}"
    if top == "reports":
        return f"RPT-{nested + '-' if nested else ''}{stem}"
    return f"DOC-{stem}"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

FM_RE = re.compile(r"\A(\ufeff)?---\r?\n(.*?)\r?\n---\r?\n?", re.DOTALL)


def split_front_matter(text: str) -> tuple[str, dict[str, str], str]:
    """Return (bom, existing_kv, body). Only simple key: value lines parsed."""
    bom = ""
    m = FM_RE.match(text)
    if not m:
        return bom, {}, text
    bom = m.group(1) or ""
    kv: dict[str, str] = {}
    for line in m.group(2).splitlines():
        if ":" in line and not line.startswith((" ", "-", "#")):
            k, _, v = line.partition(":")
            kv[k.strip()] = v.strip()
    return bom, kv, text[m.end():]


def extract_title(body: str) -> str:
    for line in body.splitlines():
        s = line.strip()
        if s.startswith("# "):
            return s[2:].strip()
        if s and not s.startswith((">", "#", "-", "*", "```", "|")):
            # first real paragraph before H1? keep scanning for H1 instead
            continue
    return "Untitled"


def extract_description(body: str) -> str:
    """First blockquote (joined wrapped lines) or first prose paragraph."""
    in_toc = False
    in_fence = False
    quote_lines: list[str] = []
    collecting_quote = False

    def flush_quote() -> str:
        if not quote_lines:
            return ""
        txt = re.sub(r"\s+", " ", " ".join(quote_lines)).strip()
        txt = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", txt)
        return _truncate(txt, 240)

    def _prose(s: str) -> str:
        txt = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s)
        return _truncate(re.sub(r"\s+", " ", txt).strip(), 240)

    for line in body.splitlines():
        s = line.strip()
        if s.startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if re.match(r"^##\s+Índice", s, re.I):
            in_toc = True
            continue
        if in_toc:
            if s.startswith("## "):
                in_toc = False
            elif s.startswith(("- [", "  - [")) or not s:
                continue
        if s.startswith("> ") or (collecting_quote and s.startswith(">")):
            collecting_quote = True
            quote_lines.append(re.sub(r"^>\s?", "", s))
            continue
        if collecting_quote:
            out = flush_quote()
            if out:
                return out
            quote_lines, collecting_quote = [], False
        if (not in_toc and s and not s.startswith(("#", "-", "*", "```", "|", ">", "!"))
                and not re.match(r"^\d+\.\s", s)):
            return _prose(s)
    return flush_quote()


def _truncate(txt: str, limit: int) -> str:
    if len(txt) <= limit:
        return txt
    cut = txt[:limit].rsplit(" ", 1)[0]
    return cut.rstrip(" ,;:—-") + "…"


def yaml_list(items: list[str]) -> str:
    return "[" + ", ".join(items) + "]"


def main() -> int:
    created_dates: dict[str, str] = {}
    if DATES_FILE.exists():
        created_dates = json.loads(DATES_FILE.read_text(encoding="utf-8"))

    files = sorted(
        f for f in DOCS.rglob("*.md") if "thesis" not in f.parts
    )
    ids: dict[str, str] = {}
    changed = 0
    skipped = 0

    for f in files:
        rel = f.relative_to(DOCS).as_posix()
        raw = f.read_text(encoding="utf-8")
        bom, existing, body = split_front_matter(raw)

        dtype, subtype, crit, owner, audience = classify(rel, f.name)
        doc_id = make_id(rel, f.name)
        if doc_id in ids:
            print(f"ID COLLISION: {doc_id} ({rel} vs {ids[doc_id]})")
            return 1
        ids[doc_id] = rel

        title = extract_title(body) or f.stem.replace("-", " ").title()
        desc = DESCRIPTION_OVERRIDES.get(rel) or extract_description(body)

        # created: git add-commit date, fallback campaign baseline
        git_key = f"docs/{rel}"
        created = created_dates.get(git_key) or "2026-08-25"
        cycle = CYCLE[crit]
        reviewed = TODAY.isoformat()
        next_review = (TODAY + timedelta(days=cycle)).isoformat()

        # preserve slug (Docusaurus) and hand-curated related/tags
        slug = existing.get("slug")
        related = existing.get("related", "[]")
        tags = existing.get("tags")

        fm_lines = [
            "---",
            f"id: {doc_id}",
            f"title: {json.dumps(title, ensure_ascii=False)}",
        ]
        if desc:
            fm_lines.append(f"description: {json.dumps(desc, ensure_ascii=False)}")
        fm_lines += [
            f"type: {dtype}",
            f"subtype: {subtype}",
            f"audience: {yaml_list(audience)}",
            f"owner: {owner}",
            "status: active",
            f"criticality: {crit}",
            "language: es",
            f"created: {created}",
            f"last_reviewed: {reviewed}",
            f"next_review: {next_review}",
            f"review_cycle_days: {cycle}",
            f"related: {related if related.startswith('[') else '[]'}",
            f"tags: {tags if tags else f'[{dtype}, {subtype}]'}",
        ]
        if slug:
            fm_lines.append(f"slug: {slug}")
        fm_lines.append("---")
        fm = "\n".join(fm_lines) + "\n\n"

        new_text = bom + fm + body.lstrip("\n")
        if new_text != raw:
            f.write_text(new_text, encoding="utf-8")
            changed += 1
        else:
            skipped += 1

    print(f"front matter: {changed} updated, {skipped} unchanged, {len(files)} total")
    return 0


if __name__ == "__main__":
    sys.exit(main())
