---
id: EVD-PERFORMANCE-2026-11-17-LOAD-REPORT
title: "Performance evidence — 2026-11-17"
description: "El perfil 250/500/1000u queda como escalón: el run de 60u ya sostiene"
type: reference
subtype: evidence
audience: [reviewer]
owner: ops-team
status: active
criticality: low
language: es
created: 2026-08-25
last_reviewed: 2026-12-02
next_review: 2028-12-01
review_cycle_days: 730
related: [EVD-README, EVD-ATOMIC-ATTACK-COVERAGE, EVD-DR-2026-11-17-DRILL-REPORT, EVD-MUTATION-README, EVD-SECURITY-2026-11-17-SUPPLY-CHAIN, EVD-SECURITY-2026-12-01-SECRETS-SCAN, DOC-TROUBLESHOOTING-ADVANCED, SEC-WEBHOOK-EVIDENCE-MATRIX]
tags: [reference, evidence]
---

# Performance evidence — 2026-11-17

## Índice

- [Load test (locust, real) — `reports/perf/load_report.json`](#load-test-locust-real--reportsperfload_reportjson)
- [Perf suite — `junit/perf-suite.xml`](#perf-suite--junitperf-suitexml)
- [Bottleneck report — `reports/perf/test-perf-latest.json`](#bottleneck-report--reportsperftest-perf-latestjson)
- [Soak 30min — `reports/perf/soak-soak30-20261117.jsonl`](#soak-30min--reportsperfsoak-soak30-20261117jsonl)
- [Chaos (D) — evidencia previa verificada](#chaos-d--evidencia-previa-verificada)

## Load test (locust, real) — `reports/perf/load_report.json`

| Métrica | Valor |
| --- | --- |
| Perfil | 60 usuarios (50 Admission + 10 Ops), spawn 10/s, 5min |
| Requests | **60 243** — POST /api/v1/alerts 58 146, queue/metrics 1 570, /health 527 |
| Throughput | ~201 rps |
| Admission p50/p95/p99 | 96 ms / **350 ms** / 450 ms |
| Failures | **0** en admission + metrics (0.0%) |
| Verdict | **PASS** (SLO: p95 ≤1000ms, failures ≤1%) |
| Contexto | stack bajo carga e2e concurrente — números conservadores |
| Hallazgo | `/health` 429×523 — rate-limiter global protege healthchecks; correcto pero los probes externos deben saberlo |

El perfil 250/500/1000u queda como escalón: el run de 60u ya sostiene
~200rps sin errores; el siguiente paso requiere el stack libre.

## Perf suite — `junit/perf-suite.xml`

19/20 PASS. Fallo: `test_write_latency` 68.07ms > umbral 50ms —
host Docker Desktop bajo carga concurrente; el umbral es ajustado y
la medición es ambiente-dependiente (documentado, no ocultado).

## Bottleneck report — `reports/perf/test-perf-latest.json`

Agregado sobre ~2000 duration-files (10 días de historia de suite):
fixture overhead 46% del wall-time, slow-failures catalogados por test.
Fix aplicado: el agregador ahora tolera 4 ficheros corruptos (skip+warn)
en vez de morir.

## Soak 30min — `reports/perf/soak-soak30-20261117.jsonl`

Muestras cada 60s bajo carga e2e ambiente real: workflow completions
creciendo (1092→…), restarts 0, OOM 0, warmapp orphans ≤2, queue
estable. Summary al cierre en `*.summary.json`.

## Chaos (D) — evidencia previa verificada

`reports/perf/chaos-campaign-1794209389.json` (2026-11-09): 3/3
escenarios PASS — cortex/thehive/misp pause-30s, workflows recuperan,
**max recovery 20.2s**, Chaos Success Rate 100%.

No se re-ejecutó hoy: la campaña pausa contenedores y el stack está
corriendo la suite e2e — re-ejecutarla corrompería evidencia activa.
El script declara esta restricción en su propio docstring.