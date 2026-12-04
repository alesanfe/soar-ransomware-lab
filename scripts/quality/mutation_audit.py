#!/usr/bin/env python3
"""Mutation-testing audit — ÉPICA 8 (MUT-*).

Reconciles the mutmut artifacts under ``reports/mutmut/`` and produces an
honest per-module audit:

- ``mutation_results.json``  — per-function verdict counts + ``survived_keys``
  (initial full run export).
- ``results.txt``            — mutant names whose final verdict is ``timeout``.
- ``mutation_summary.json``  — final per-file tally (killed + timeout).
- ``survived_partial.txt``   — unified diffs of mutants that survived at some
  point (used for manual-equivalence review).

The audit does NOT re-execute mutants (the mutmut working tree is ephemeral
inside the container); it verifies the *evidence chain* and emits a
deterministic manual-sampling checklist so a reviewer can spot-check any
verdict with ``mutmut show <name>``.

Outputs ``reports/mutation/audit/mutation_audit.json`` and ``.md``.

Usage:
    python scripts/quality/mutation_audit.py [--sample 30] [--seed 20261201]
"""

from __future__ import annotations

import argparse
import json
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
MUTMUT_DIR = REPO_ROOT / "reports" / "mutmut"
OUT_DIR = REPO_ROOT / "reports" / "mutation" / "audit"

TIMEOUT_RE = re.compile(r"^\s*(.+?):\s*timeout\s*$")
SURVIVED_RE = re.compile(r"^\s*(.+?):\s*survived\s*$")
MUTANT_HEADER_RE = re.compile(r"^#\s+(\S+):\s*survived\s*$")


def _load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _module_of(mutant_key: str) -> str:
    """soar_lab.domain.services.stix_export.x_fn__mutmut_3 -> module path."""
    # strip the mutant suffix: everything after the last '.x' group marker
    head = mutant_key.split(".x_")[0].split(".xǁ")[0]
    # mutant keys look like pkg.module.x_func__mutmut_N or pkg.module.xǁClsǁm__mutmut_N
    parts = mutant_key.split(".")
    # drop trailing mutant-id segments: find first segment containing 'x' marker
    for i, p in enumerate(parts):
        if p.startswith("x_") or p.startswith("xǁ"):
            return ".".join(parts[:i])
    # no mutant marker — already a plain module path
    return mutant_key


def _package_of(module: str) -> str:
    pkg = ".".join(module.split(".")[:3])  # soar_lab.<layer>
    return pkg.removesuffix(".py")


def parse_results_txt(path: Path) -> set[str]:
    timeouts: set[str] = set()
    if not path.exists():
        return timeouts
    for line in path.read_text(encoding="utf-8").splitlines():
        m = TIMEOUT_RE.match(line)
        if m:
            timeouts.add(m.group(1).strip())
    return timeouts


def parse_survived_diffs(path: Path) -> dict[str, str]:
    """Map mutant name -> diff text from survived_partial.txt."""
    diffs: dict[str, str] = {}
    if not path.exists():
        return diffs
    current: str | None = None
    buf: list[str] = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        m = MUTANT_HEADER_RE.match(line)
        if m:
            if current:
                diffs[current] = "\n".join(buf)
            current = m.group(1).strip()
            buf = []
        elif current:
            buf.append(line)
    if current:
        diffs[current] = "\n".join(buf)
    return diffs


def reconcile(results: dict, timeouts: set[str], summary: dict | None) -> dict:
    """Cross-check the three artifact generations and report discrepancies."""
    survived_keys = set(results.get("survived_keys", []))
    initial = results.get("summary", {})
    per_func = results.get("modules", {})

    # Aggregate per-function counts from mutation_results.json
    func_totals: Counter[str] = Counter()
    for _fn, counts in per_func.items():
        for status, n in counts.items():
            func_totals[status] += int(n)

    final = (summary or {}).get("tally", {})
    notes: list[str] = []

    resolved_survivors = survived_keys - timeouts
    moved_to_timeout = survived_keys & timeouts
    unaccounted = survived_keys - resolved_survivors - moved_to_timeout

    if survived_keys and not final.get("survived", 1) == 0 and "survived" not in final:
        notes.append(
            "mutation_summary.json reports no 'survived' tally entry — "
            "treated as 0 survivors claimed."
        )
    if moved_to_timeout:
        notes.append(
            f"{len(moved_to_timeout)} mutants were 'survived' in the initial run "
            "but 'timeout' in the final results.txt — verdict instability "
            "(environment-sensitive), see sensitivity section."
        )
    if unaccounted:
        notes.append(
            f"{len(unaccounted)} survived_keys appear in neither results.txt "
            "nor an explicit kill record — assumed killed on re-run."
        )

    return {
        "initial_run": dict(initial),
        "function_aggregates": dict(func_totals),
        "final_tally": dict(final),
        "survived_keys_initial": len(survived_keys),
        "timeouts_final": len(timeouts),
        "survived_resolved_as_timeout": len(moved_to_timeout),
        "survived_resolved_as_killed_or_unaccounted": len(resolved_survivors),
        "notes": notes,
    }


def per_module_scores(summary: dict | None, results: dict) -> list[dict]:
    """Per-module mutation score from the final per-file tally."""
    rows: list[dict] = []
    per_file = (summary or {}).get("per_file", {})
    if not per_file:
        # Fall back to function aggregates grouped by module
        agg: dict[str, Counter] = defaultdict(Counter)
        for fn, counts in results.get("modules", {}).items():
            mod = _module_of(fn)
            for status, n in counts.items():
                agg[mod][status] += int(n)
        for mod in sorted(agg):
            c = agg[mod]
            total = sum(c.values())
            killed = c.get("killed", 0)
            timeout = c.get("timeout", 0)
            survived = c.get("survived", 0)
            rows.append(
                {
                    "module": mod,
                    "package": _package_of(mod),
                    "total": total,
                    "killed": killed,
                    "timeout": timeout,
                    "survived": survived,
                    "no_tests": c.get("no tests", 0),
                    "score_detected": round((killed + timeout) / total * 100, 2)
                    if total
                    else None,
                    "score_killed_only": round(killed / total * 100, 2) if total else None,
                    "timeout_rate": round(timeout / total * 100, 2) if total else None,
                }
            )
        return rows

    for mod in sorted(per_file):
        c = per_file[mod]
        total = sum(int(v) for v in c.values())
        killed = int(c.get("killed", 0))
        timeout = int(c.get("timeout", 0))
        rows.append(
            {
                "module": mod,
                "package": _package_of(mod),
                "total": total,
                "killed": killed,
                "timeout": timeout,
                "survived": int(c.get("survived", 0)),
                "no_tests": int(c.get("no tests", 0)),
                "score_detected": round((killed + timeout) / total * 100, 2)
                if total
                else None,
                "score_killed_only": round(killed / total * 100, 2) if total else None,
                "timeout_rate": round(timeout / total * 100, 2) if total else None,
            }
        )
    return rows


def manual_sample(
    survived_keys: list[str],
    timeouts: set[str],
    diffs: dict[str, str],
    n: int,
    seed: int,
) -> list[dict]:
    """Deterministic sample for manual spot-checking.

    Stratified: half from initial survivors resolved as timeout (verdict
    instability — highest audit value), half from timeouts in general.
    """
    rng = random.Random(seed)
    unstable = sorted(set(survived_keys) & timeouts)
    stable_timeout = sorted(timeouts - set(survived_keys))

    picks: list[dict] = []
    n_unstable = min(len(unstable), max(1, n // 2))
    n_stable = min(len(stable_timeout), n - n_unstable)
    for name in rng.sample(unstable, n_unstable) if unstable else []:
        picks.append(
            {
                "mutant": name,
                "module": _module_of(name),
                "initial_verdict": "survived",
                "final_verdict": "timeout",
                "priority": "high — verdict changed between runs",
                "diff_available": name in diffs,
            }
        )
    for name in rng.sample(stable_timeout, n_stable) if stable_timeout else []:
        picks.append(
            {
                "mutant": name,
                "module": _module_of(name),
                "initial_verdict": "unknown",
                "final_verdict": "timeout",
                "priority": "medium — confirm hang is mutant-caused, not infra",
                "diff_available": name in diffs,
            }
        )
    return picks


def audit(sample: int = 30, seed: int = 20261201) -> dict:
    results = _load_json(MUTMUT_DIR / "mutation_results.json")
    summary_path = MUTMUT_DIR / "mutation_summary.json"
    summary = _load_json(summary_path) if summary_path.exists() else None
    timeouts = parse_results_txt(MUTMUT_DIR / "results.txt")
    diffs = parse_survived_diffs(MUTMUT_DIR / "survived_partial.txt")

    survived_keys = sorted(results.get("survived_keys", []))
    rec = reconcile(results, timeouts, summary)
    modules = per_module_scores(summary, results)

    total = sum(m["total"] for m in modules)
    killed = sum(m["killed"] for m in modules)
    timeout = sum(m["timeout"] for m in modules)
    survived = sum(m.get("survived", 0) for m in modules)

    return {
        "meta": {
            "generated_by": "scripts/quality/mutation_audit.py",
            "seed": seed,
            "sources": {
                "mutation_results.json": (MUTMUT_DIR / "mutation_results.json").exists(),
                "results.txt": (MUTMUT_DIR / "results.txt").exists(),
                "mutation_summary.json": summary_path.exists(),
                "survived_partial.txt": (MUTMUT_DIR / "survived_partial.txt").exists(),
            },
            "limitation": (
                "mutmut working tree is ephemeral (container-local); this audit "
                "reconciles exported artifacts and emits a manual spot-check "
                "checklist — it does not re-execute mutants."
            ),
        },
        "reconciliation": rec,
        "totals": {
            "mutants": total,
            "killed": killed,
            "timeout": timeout,
            "survived": survived,
            "score_detected_pct": round((killed + timeout) / total * 100, 2)
            if total
            else None,
            "score_killed_only_pct": round(killed / total * 100, 2) if total else None,
            "timeout_rate_pct": round(timeout / total * 100, 2) if total else None,
        },
        "per_module": modules,
        "per_package": _by_package(modules),
        "manual_sample": manual_sample(survived_keys, timeouts, diffs, sample, seed),
        "diffs_available": len(diffs),
    }


def _by_package(modules: list[dict]) -> list[dict]:
    agg: dict[str, Counter] = defaultdict(Counter)
    for m in modules:
        a = agg[m["package"]]
        a["total"] += m["total"]
        a["killed"] += m["killed"]
        a["timeout"] += m["timeout"]
        a["survived"] += m.get("survived", 0)
    rows = []
    for pkg in sorted(agg):
        c = agg[pkg]
        total = c["total"]
        if total == 0:
            continue  # __init__.py packages carry no mutants
        rows.append(
            {
                "package": pkg,
                "total": total,
                "killed": c["killed"],
                "timeout": c["timeout"],
                "survived": c["survived"],
                "score_detected_pct": round((c["killed"] + c["timeout"]) / total * 100, 2)
                if total
                else None,
            }
        )
    return rows


def render_markdown(a: dict) -> str:
    t = a["totals"]
    rec = a["reconciliation"]
    lines = [
        "# Auditoría de mutation testing (ÉPICA 8 / MUT)",
        "",
        "## Fuentes reconciliadas",
        "",
        "| Artefacto | Estado |",
        "|---|---|",
    ]
    for name, ok in a["meta"]["sources"].items():
        lines.append(f"| `{name}` | {'presente' if ok else 'AUSENTE'} |")
    lines += [
        "",
        f"> {a['meta']['limitation']}",
        "",
        "## Resultado global",
        "",
        "| Mutantes | killed | timeout | survived | score (detected) | score (killed-only) | timeout rate |",
        "|---|---|---|---|---|---|---|",
        f"| {t['mutants']} | {t['killed']} | {t['timeout']} | {t['survived']} | "
        f"**{t['score_detected_pct']}%** | {t['score_killed_only_pct']}% | "
        f"{t['timeout_rate_pct']}% |",
        "",
        "## Notas de reconciliación",
        "",
    ]
    for n in rec["notes"]:
        lines.append(f"- {n}")
    lines += [
        "",
        "## Score por paquete",
        "",
        "| Paquete | Mutantes | killed | timeout | survived | Score |",
        "|---|---|---|---|---|---|",
    ]
    for p in a["per_package"]:
        lines.append(
            f"| `{p['package']}` | {p['total']} | {p['killed']} | {p['timeout']} | "
            f"{p['survived']} | {p['score_detected_pct']}% |"
        )
    lines += [
        "",
        "## Muestreo manual (verificación puntual)",
        "",
        f"Muestra determinista (semilla={a['meta']['seed']}), {len(a['manual_sample'])} "
        "mutantes. Para verificar cada uno: `docker exec soar_api python -m mutmut "
        "show <nombre>` y revisar que el test que lo mata existe y falla sin él.",
        "",
        "| Mutante | Módulo | Veredicto inicial → final | Prioridad |",
        "|---|---|---|---|",
    ]
    for s in a["manual_sample"]:
        lines.append(
            f"| `{s['mutant']}` | `{s['module']}` | {s['initial_verdict']} → "
            f"{s['final_verdict']} | {s['priority']} |"
        )
    lines.append("")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sample", type=int, default=30)
    parser.add_argument("--seed", type=int, default=20261201)
    parser.add_argument("--out-dir", default=str(OUT_DIR))
    args = parser.parse_args()

    if not (MUTMUT_DIR / "mutation_results.json").exists():
        print(f"[mutation-audit] ERROR: {MUTMUT_DIR}/mutation_results.json missing", file=sys.stderr)
        sys.exit(1)

    result = audit(sample=args.sample, seed=args.seed)
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "mutation_audit.json").write_text(
        json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (out / "mutation_audit.md").write_text(render_markdown(result), encoding="utf-8")
    t = result["totals"]
    print(
        f"[mutation-audit] {t['mutants']} mutants | killed={t['killed']} "
        f"timeout={t['timeout']} survived={t['survived']} "
        f"score={t['score_detected_pct']}% -> {out}"
    )


if __name__ == "__main__":
    main()
