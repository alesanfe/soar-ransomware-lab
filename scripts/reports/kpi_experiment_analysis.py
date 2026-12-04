#!/usr/bin/env python3
"""KPI experiment analysis — ÉPICA 5 (EXP-*).

Fetches ``soar-metrics`` documents from Elasticsearch (or a JSON dump via
``--input-json``), then produces a rigorous experimental report:

- full distributions (moments, quantiles, IQR fences, histogram)
- percentile-bootstrap confidence intervals (fixed seed -> reproducible)
- manual-baseline comparison (MTTR vs assumed manual response time)
- sensitivity analysis (trimmed samples, severity/type slices, added latency)

Outputs ``reports/experiments/kpi-analysis.json`` and ``.md``.

Usage (inside soar_api container):
    python /app/scripts/reports/kpi_experiment_analysis.py
    python /app/scripts/reports/kpi_experiment_analysis.py --input-json dump.json
    python /app/scripts/reports/kpi_experiment_analysis.py --n-boot 20000 --seed 7
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(REPO_ROOT / "src"))

from soar_lab.domain import experimental_stats as es  # noqa: E402

METRICS_INDEX = "soar-metrics"
DEFAULT_OUT_DIR = REPO_ROOT / "reports" / "experiments"
MANUAL_BASELINE_S = 3600.0  # 1 h — same convention as generate_e2e_report.py
BASELINE_GRID_S = [900.0, 1800.0, 3600.0, 5400.0, 7200.0]
LATENCY_GRID_S = [0.0, 1.0, 5.0, 10.0, 30.0]
SEED = 20261201
N_BOOT = 10000
ALPHA = 0.05

SOURCE_FIELDS = [
    "alert_id",
    "alert_type",
    "severity",
    "decision",
    "verdict",
    "success",
    "containment_executed",
    "mttr_seconds",
    "reception_time_s",
    "analysis_time_s",
    "case_creation_time_s",
    "containment_time_s",
    "@timestamp",
]


def _es_auth() -> tuple[str, str]:
    return (
        os.environ.get("ELASTIC_USERNAME", "elastic"),
        os.environ.get("ELASTIC_PASSWORD", ""),
    )


def _es_base() -> str:
    for var in ("ELASTICSEARCH_URL", "ES_URL"):
        if os.environ.get(var):
            return os.environ[var].rstrip("/")
    return "https://elasticsearch:9200"


def fetch_metrics_docs(input_json: str | None = None, max_docs: int = 50000) -> list[dict]:
    """Return list of _source docs from soar-metrics (or a JSON dump)."""
    if input_json:
        data = json.loads(Path(input_json).read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return data.get("docs", data.get("hits", {}).get("hits", []))
        return list(data)

    import requests
    import urllib3

    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
    base, auth = _es_base(), _es_auth()
    docs: list[dict] = []
    search_after = None
    while len(docs) < max_docs:
        body: dict[str, Any] = {
            "size": 1000,
            "query": {"match_all": {}},
            "sort": [{"@timestamp": "asc"}, {"_id": "asc"}],
            "_source": SOURCE_FIELDS,
            "track_total_hits": True,
        }
        if search_after is not None:
            body["search_after"] = search_after
        r = requests.post(
            f"{base}/{METRICS_INDEX}/_search",
            auth=auth,
            verify=False,
            timeout=60,
            json=body,
        )
        r.raise_for_status()
        payload = r.json()
        hits = payload.get("hits", {}).get("hits", [])
        if not hits:
            break
        docs.extend(h.get("_source", {}) for h in hits)
        if len(hits) < 1000:
            break
        last = hits[-1]
        search_after = last.get("sort")
        if search_after is None:
            break
    return docs


def _values(docs: list[dict], field: str) -> list[float]:
    return [d.get(field) for d in docs if d.get(field) is not None]


def _numeric_analysis(
    docs: list[dict], field: str, n_boot: int, seed: int, alpha: float = ALPHA
) -> dict[str, Any]:
    values = es.clean_values(_values(docs, field))
    return {
        "field": field,
        "distribution": es.full_distribution(values),
        "ci_mean": es.bootstrap_ci(values, "mean", n_boot=n_boot, alpha=alpha, seed=seed),
        "ci_median": es.bootstrap_ci(values, "median", n_boot=n_boot, alpha=alpha, seed=seed),
        "ci_p90": es.bootstrap_ci(values, "p90", n_boot=n_boot, alpha=alpha, seed=seed),
    }


def _proportion_ci(
    docs: list[dict], predicate, n_boot: int, seed: int, alpha: float = ALPHA
) -> dict[str, Any]:
    """Bootstrap CI for a proportion (0/1 outcome) — EXP methodology."""
    flags = [1.0 if predicate(d) else 0.0 for d in docs]
    if not flags:
        return {"estimate": None, "ci_low": None, "ci_high": None, "n": 0}
    ci = es.bootstrap_statistic(
        flags,
        lambda s: sum(s) / len(s),
        n_boot=n_boot,
        alpha=alpha,
        seed=seed,
    )
    ci["n"] = len(flags)
    return ci


def _group_docs(docs: list[dict], field: str) -> dict[str, list[dict]]:
    groups: dict[str, list[dict]] = defaultdict(list)
    for d in docs:
        key = str(d.get(field, "unknown"))
        groups[key].append(d)
    return dict(sorted(groups.items()))


def analyze(
    docs: list[dict],
    n_boot: int = N_BOOT,
    seed: int = SEED,
    alpha: float = ALPHA,
) -> dict[str, Any]:
    """Run the full experimental analysis over fetched docs."""
    mttr_docs = [d for d in docs if es.clean_values([d.get("mttr_seconds")])]
    result: dict[str, Any] = {
        "meta": {
            "index": METRICS_INDEX,
            "total_docs": len(docs),
            "docs_with_mttr": len(mttr_docs),
            "generated_by": "scripts/reports/kpi_experiment_analysis.py",
            "seed": seed,
            "n_boot": n_boot,
            "alpha": alpha,
            "ci_method": "percentile bootstrap",
            "manual_baseline_s": MANUAL_BASELINE_S,
        },
        "mttr_overall": _numeric_analysis(mttr_docs, "mttr_seconds", n_boot, seed, alpha),
        "phases": {
            f: _numeric_analysis(mttr_docs, f, n_boot, seed, alpha)
            for f in (
                "reception_time_s",
                "analysis_time_s",
                "case_creation_time_s",
                "containment_time_s",
            )
        },
        "by_severity": {},
        "by_alert_type": {},
        "by_decision": {},
        "by_verdict": {},
        "success_rates": {},
        "baseline_comparison": {},
        "sensitivity": {},
    }

    for dim, key in (
        ("by_severity", "severity"),
        ("by_alert_type", "alert_type"),
        ("by_decision", "decision"),
        ("by_verdict", "verdict"),
    ):
        for gname, gdocs in _group_docs(mttr_docs, key).items():
            result[dim][gname] = _numeric_analysis(gdocs, "mttr_seconds", n_boot, seed, alpha)

    # Success-rate analysis: containment_executed and pipeline success flags.
    for gname, gdocs in _group_docs(docs, "severity").items():
        result["success_rates"][f"severity={gname}"] = {
            "containment_rate": _proportion_ci(
                gdocs,
                lambda d: bool(d.get("containment_executed")),
                n_boot,
                seed,
                alpha,
            ),
            "success_rate": _proportion_ci(
                gdocs, lambda d: d.get("success") is True, n_boot, seed, alpha
            ),
            "n": len(gdocs),
        }
    result["success_rates"]["overall"] = {
        "containment_rate": _proportion_ci(
            docs, lambda d: bool(d.get("containment_executed")), n_boot, seed, alpha
        ),
        "success_rate": _proportion_ci(docs, lambda d: d.get("success") is True, n_boot, seed, alpha),
        "n": len(docs),
    }

    # ---- Baseline manual comparison (EXP: baseline manual) -------------
    mttr_values = es.clean_values(_values(mttr_docs, "mttr_seconds"))
    result["baseline_comparison"]["primary"] = es.improvement_vs_baseline(
        mttr_values, MANUAL_BASELINE_S, n_boot=n_boot, alpha=alpha, seed=seed
    )
    result["baseline_comparison"]["baseline_grid"] = {
        str(int(b)): es.improvement_vs_baseline(
            mttr_values, b, n_boot=n_boot, alpha=alpha, seed=seed
        )
        for b in BASELINE_GRID_S
    }

    # ---- Sensitivity analysis (EXP: sensibilidad) ----------------------
    sens: dict[str, Any] = {}
    if mttr_values:
        dist = es.full_distribution(mttr_values)
        p99 = dist.get("p99") or max(mttr_values)
        trimmed = [v for v in mttr_values if v <= p99]
        sens["trimmed_at_p99"] = {
            "dropped": len(mttr_values) - len(trimmed),
            "mttr": _numeric_analysis(
                [{"mttr_seconds": v} for v in trimmed], "mttr_seconds", n_boot, seed, alpha
            )["distribution"],
        }
        # What-if: extra fixed latency injected into every MTTR sample.
        for extra in LATENCY_GRID_S[1:]:
            shifted = [v + extra for v in mttr_values]
            sens[f"added_latency_{int(extra)}s"] = es.improvement_vs_baseline(
                shifted, MANUAL_BASELINE_S, n_boot=n_boot, alpha=alpha, seed=seed
            )
        # Severity-conditioned sensitivity: improvement per severity slice.
        for sev in sorted({str(d.get("severity")) for d in mttr_docs}):
            svals = es.clean_values(
                _values([d for d in mttr_docs if str(d.get("severity")) == sev], "mttr_seconds")
            )
            sens[f"severity_{sev}"] = es.improvement_vs_baseline(
                svals, MANUAL_BASELINE_S, n_boot=n_boot, alpha=alpha, seed=seed
            )
    result["sensitivity"] = sens
    return result


def render_markdown(result: dict[str, Any]) -> str:
    """Render the analysis as a thesis-ready Markdown report."""
    meta = result["meta"]
    mttr = result["mttr_overall"]
    dist = mttr["distribution"]
    ci_mean = mttr["ci_mean"]
    base = result["baseline_comparison"]["primary"]

    lines = [
        "# Análisis experimental de KPIs (ÉPICA 5 / EXP)",
        "",
        "## Metodología",
        "",
        f"- Fuente: índice `{meta['index']}` — {meta['total_docs']} documentos, "
        f"{meta['docs_with_mttr']} con MTTR computable.",
        f"- IC: bootstrap percentil, B={meta['n_boot']}, α={meta['alpha']}, "
        f"semilla={meta['seed']} (determinista).",
        "- Estimadores: media, mediana y p90 con IC del 95%.",
        f"- Baseline manual asumido: {meta['manual_baseline_s']:.0f} s "
        "(convención del informe E2E).",
        "- Distribución: momentos + cuantiles + cercos de Tukey + histograma.",
        "",
        "## MTTR global",
        "",
        "| n | media | σ | p50 | p90 | p95 | p99 | máx | CV |",
        "|---|---|---|---|---|---|---|---|---|",
        f"| {dist['n']} | {dist['mean']:.2f} | {dist['std'] or 0:.2f} | "
        f"{dist['median'] or 0:.2f} | {dist['p90'] or 0:.2f} | "
        f"{dist['p95'] or 0:.2f} | {dist['p99'] or 0:.2f} | "
        f"{dist['max'] or 0:.2f} | {dist['cv'] or 0:.3f} |",
        "",
        f"IC95% media: [{ci_mean['ci_low']:.2f}, {ci_mean['ci_high']:.2f}] s "
        f"(estimación {ci_mean['estimate']:.2f} s)",
        "",
    ]

    if base.get("improvement") is not None:
        lines += [
            "## Comparación con baseline manual",
            "",
            f"- MTTR automático medio: **{base['auto_mean']:.2f} s** vs baseline "
            f"manual {base['baseline_seconds']:.0f} s.",
            f"- Mejora relativa: **{base['improvement'] * 100:.1f}%** "
            f"(IC95% [{(base['improvement_ci_low'] or 0) * 100:.1f}%, "
            f"{(base['improvement_ci_high'] or 0) * 100:.1f}%]); "
            f"speedup ≈ {base['speedup_x']:.1f}×.",
            "",
            "| Baseline (s) | Mejora | IC95% mejora | Speedup |",
            "|---|---|---|---|",
        ]
        for b, imp in result["baseline_comparison"]["baseline_grid"].items():
            if imp.get("improvement") is not None:
                lines.append(
                    f"| {b} | {imp['improvement'] * 100:.1f}% | "
                    f"[{(imp['improvement_ci_low'] or 0) * 100:.1f}%, "
                    f"{(imp['improvement_ci_high'] or 0) * 100:.1f}%] | "
                    f"{imp['speedup_x']:.1f}× |"
                )
        lines.append("")

    if result["by_severity"]:
        lines += [
            "## MTTR por severidad",
            "",
            "| Severidad | n | media | p50 | p90 | IC95% media |",
            "|---|---|---|---|---|---|",
        ]
        for sev, a in result["by_severity"].items():
            d, c = a["distribution"], a["ci_mean"]
            lines.append(
                f"| {sev} | {d['n']} | {d['mean'] or 0:.2f} | "
                f"{d['median'] or 0:.2f} | {d['p90'] or 0:.2f} | "
                f"[{c['ci_low']:.2f}, {c['ci_high']:.2f}] |"
            )
        lines.append("")

    lines += [
        "## Sensibilidad",
        "",
        "- Recorte en p99: "
        + (
            f"-{result['sensitivity'].get('trimmed_at_p99', {}).get('dropped', 0)} "
            "observaciones extremas excluidas."
            if "trimmed_at_p99" in result["sensitivity"]
            else "sin datos."
        ),
        "- Latencia adicional inyectada (peor caso): ver `kpi-analysis.json` "
        "sección `sensitivity.added_latency_*`.",
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-json", help="JSON dump de docs soar-metrics (offline)")
    parser.add_argument("--out-dir", default=str(DEFAULT_OUT_DIR))
    parser.add_argument("--n-boot", type=int, default=N_BOOT)
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument("--alpha", type=float, default=ALPHA)
    parser.add_argument("--max-docs", type=int, default=50000)
    args = parser.parse_args()

    docs = fetch_metrics_docs(args.input_json, args.max_docs)
    if not docs:
        print("[kpi-analysis] WARN: no docs fetched — empty report", file=sys.stderr)
    result = analyze(docs, n_boot=args.n_boot, seed=args.seed, alpha=args.alpha)

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / "kpi-analysis.json"
    md_path = out_dir / "kpi-analysis.md"
    json_path.write_text(
        json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    md_path.write_text(render_markdown(result), encoding="utf-8")
    print(f"[kpi-analysis] {len(docs)} docs -> {json_path}")
    print(f"[kpi-analysis] report -> {md_path}")


if __name__ == "__main__":
    main()
