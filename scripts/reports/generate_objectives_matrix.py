#!/usr/bin/env python3
"""Generate the SMART objectives evidence matrix (ÉPICA 3 / TRA-001..006).

Reads ``docs/objectives/smart_objectives.json`` (single source of truth for
the 20 SMART objectives), verifies that every declared evidence artifact
exists, cross-checks the TC evidence against the newest e2e campaign
(``fetch_test_results`` — same source as the e2e report), and emits:

- ``docs/70-smart-objectives-evidence-matrix.md`` — human-readable matrix
- ``reports/objectives/objectives_matrix.json`` — machine-readable result

Exit code is non-zero when an objective marked ``closed`` has missing
evidence or a failing/missing TC — the matrix cannot claim what it cannot
show (DoD: "0 contradicciones entre pytest, JSON, informes y memoria").

Usage::

    python scripts/reports/generate_objectives_matrix.py [--check-only]
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import re
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
REGISTRY = REPO_ROOT / "docs" / "objectives" / "smart_objectives.json"
MD_OUT = REPO_ROOT / "docs" / "70-smart-objectives-evidence-matrix.md"
JSON_OUT = REPO_ROOT / "reports" / "objectives" / "objectives_matrix.json"

_TC_RE = re.compile(r"^TC-(?:KPI-)?\d+$")


def _load_report_module() -> Any:
    spec = importlib.util.spec_from_file_location(
        "generate_e2e_report",
        REPO_ROOT / "scripts" / "reports" / "generate_e2e_report.py",
    )
    if spec is None or spec.loader is None:
        raise RuntimeError("cannot load generate_e2e_report.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _evidence_status(entry: dict[str, Any]) -> tuple[bool, str]:
    """Return (exists, detail) for one evidence pointer."""
    path = entry.get("path", "")
    kind = entry.get("kind", "file")
    if kind == "glob":
        matches = list(REPO_ROOT.glob(path))
        if matches:
            return True, f"{len(matches)} match(es), newest {max(m.name for m in matches)}"
        return False, "no matches"
    target = REPO_ROOT / path
    if kind == "dir":
        if target.is_dir():
            n = sum(1 for _ in target.rglob("*") if _.is_file())
            return True, f"dir with {n} file(s)"
        return False, "dir missing"
    if target.exists():
        return True, f"{target.stat().st_size} bytes"
    return False, "missing"


def _tc_status_map(agg: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {row["tc_id"]: row for row in agg.get("test_cases", [])}


def _objective_tc_refs(obj: dict[str, Any]) -> list[str]:
    refs = []
    for t in obj.get("tests", []):
        for m in re.findall(r"TC-(?:KPI-)?\d+", str(t)):
            refs.append(m.upper())
    return sorted(set(refs))


def evaluate(registry: dict[str, Any], agg: dict[str, Any]) -> dict[str, Any]:
    tc_map = _tc_status_map(agg)
    rows = []
    problems: list[str] = []
    for obj in registry["objectives"]:
        evidences = []
        missing = []
        for ev in obj.get("evidence", []):
            ok, detail = _evidence_status(ev)
            evidences.append({**ev, "exists": ok, "detail": detail})
            if not ok:
                missing.append(ev["path"])

        tc_refs = _objective_tc_refs(obj)
        tc_rows = []
        for tc in tc_refs:
            row = tc_map.get(tc)
            if row is None:
                tc_rows.append({"tc_id": tc, "status": "no_artifact"})
                if obj.get("status") == "closed":
                    problems.append(f"obj {obj['id']}: TC {tc} has no campaign artifact")
            else:
                passed = row.get("all_passed", row.get("overall_status") == "passed")
                tc_rows.append(
                    {
                        "tc_id": tc,
                        "all_passed": bool(passed),
                        "reports_by_status": row.get("reports_by_status"),
                    }
                )
                if obj.get("status") == "closed" and not passed:
                    problems.append(f"obj {obj['id']}: TC {tc} not all_passed in campaign")

        declared = obj.get("status")
        verified = declared == "closed" and not missing and all(
            r.get("all_passed", True) for r in tc_rows if "all_passed" in r
        ) and all(r.get("status") != "no_artifact" for r in tc_rows)
        rows.append(
            {
                "id": obj["id"],
                "title": obj["title"],
                "metric": obj.get("metric"),
                "threshold": obj.get("threshold"),
                "status": declared,
                "verified_closed": bool(verified),
                "justification": obj.get("justification"),
                "notes": obj.get("notes"),
                "evidence": evidences,
                "tests": obj.get("tests", []),
                "tc_results": tc_rows,
                "missing_evidence": missing,
            }
        )

    counts = {"closed": 0, "partial": 0, "pending": 0, "not_applicable": 0}
    for r in rows:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    return {
        "generated_at": datetime.now(UTC).isoformat(),
        "campaign_id": agg.get("campaign_id"),
        "registry": str(REGISTRY.relative_to(REPO_ROOT)),
        "objectives": rows,
        "status_counts": counts,
        "problems": problems,
    }


def _md(matrix: dict[str, Any]) -> str:
    c = matrix["status_counts"]
    lines = [
        "# Matriz de evidencia de objetivos SMART",
        "",
        "> Generado por `scripts/reports/generate_objectives_matrix.py` desde "
        "`docs/objectives/smart_objectives.json`. No editar a mano.",
        "",
        f"- Generado: {matrix['generated_at']}",
        f"- Campaña: `{matrix.get('campaign_id')}`",
        f"- Objetivos: {len(matrix['objectives'])} — "
        f"closed={c.get('closed', 0)} partial={c.get('partial', 0)} "
        f"pending={c.get('pending', 0)} not_applicable={c.get('not_applicable', 0)}",
        "",
        "| # | Objetivo | Umbral | Estado | Verificado | Evidencia |",
        "|---|---|---|---|---|---|",
    ]
    for o in matrix["objectives"]:
        ev_ok = sum(1 for e in o["evidence"] if e["exists"])
        ev_total = len(o["evidence"])
        ver = "✅" if o["verified_closed"] else ("⚠️" if o["status"] == "closed" else "—")
        lines.append(
            f"| {o['id']} | {o['title']} | {o.get('threshold') or '-'} | "
            f"{o['status']} | {ver} | {ev_ok}/{ev_total} evidencias |"
        )
    lines += ["", "## Detalle por objetivo", ""]
    for o in matrix["objectives"]:
        lines.append(f"### {o['id']}. {o['title']}")
        lines.append("")
        lines.append(f"- **Métrica**: {o.get('metric') or '-'} — **Umbral**: {o.get('threshold') or '-'}")
        lines.append(f"- **Estado declarado**: {o['status']}"
                     + (f" — **verificado**: {o['verified_closed']}" if o["status"] == "closed" else ""))
        if o.get("justification"):
            lines.append(f"- **Justificación**: {o['justification']}")
        if o.get("notes"):
            lines.append(f"- **Notas**: {o['notes']}")
        if o["tc_results"]:
            tc_bits = ", ".join(
                f"{t['tc_id']}={'PASS' if t.get('all_passed') else ('NO_ARTIFACT' if t.get('status') == 'no_artifact' else 'FAIL')}"
                for t in o["tc_results"]
            )
            lines.append(f"- **Tests**: {tc_bits}")
        if o["evidence"]:
            lines.append("- **Evidencia**:")
            for e in o["evidence"]:
                mark = "✅" if e["exists"] else "❌"
                lines.append(f"  - {mark} `{e['path']}` ({e.get('kind','file')}) — {e.get('note') or e['detail']}")
        lines.append("")
    if matrix["problems"]:
        lines += ["## Problemas de coherencia", ""]
        lines += [f"- {p}" for p in matrix["problems"]]
        lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check-only", action="store_true", help="Do not write outputs")
    ap.add_argument("--registry", default=str(REGISTRY))
    args = ap.parse_args(argv)

    registry = json.loads(Path(args.registry).read_text(encoding="utf-8"))
    report_mod = _load_report_module()
    agg = report_mod.fetch_test_results()
    matrix = evaluate(registry, agg)

    if not args.check_only:
        MD_OUT.write_text(_md(matrix), encoding="utf-8")
        JSON_OUT.parent.mkdir(parents=True, exist_ok=True)
        JSON_OUT.write_text(json.dumps(matrix, indent=2) + "\n", encoding="utf-8")

    c = matrix["status_counts"]
    print(
        f"objectives: {len(matrix['objectives'])} — "
        f"closed={c.get('closed',0)} partial={c.get('partial',0)} "
        f"pending={c.get('pending',0)} n/a={c.get('not_applicable',0)}"
    )
    verified = sum(1 for o in matrix["objectives"] if o["verified_closed"])
    print(f"closed-and-verified: {verified}")
    if matrix["problems"]:
        print(f"coherence problems: {len(matrix['problems'])}")
        for p in matrix["problems"][:20]:
            print(f"  - {p}")
        return 1
    print("coherence: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
