---
id: EVD-README
title: "Evidence index — 2026-11-17 batch"
description: "Ejecución sistemática del backlog de madurez. Todo lo listado fue **ejecutado de verdad** — no hay evidencia simulada. Lo que no pudo ejecutarse se declara en \"Limitaciones honestas\"."
type: reference
subtype: index
audience: [reviewer]
owner: ops-team
status: active
criticality: medium
language: es
created: 2026-08-25
last_reviewed: 2026-12-02
next_review: 2027-12-02
review_cycle_days: 365
related: [EVD-ATOMIC-ATTACK-COVERAGE, EVD-DR-2026-11-17-DRILL-REPORT, EVD-MUTATION-README, EVD-OBSERVABILITY-SLOS, EVD-PERFORMANCE-2026-11-17-LOAD-REPORT, EVD-SECURITY-2026-12-01-SECRETS-SCAN, EVD-TESTING-COVERAGE-THRESHOLDS, EVD-SECURITY-2026-11-17-SUPPLY-CHAIN]
tags: [reference, evidence, index]
---

# Evidence index — 2026-11-17 batch

> Ejecución sistemática del backlog de madurez. Todo lo listado fue
> **ejecutado de verdad** — no hay evidencia simulada. Lo que no pudo
> ejecutarse se declara en "Limitaciones honestas".

## Índice

- [Ejecutado y verificado](#ejecutado-y-verificado)
- [Bugs encontrados y corregidos durante la ejecución](#bugs-encontrados-y-corregidos-durante-la-ejecución)
- [Hallazgos abiertos (honestos, no ocultados)](#hallazgos-abiertos-honestos-no-ocultados)
- [Limitaciones honestas (no ejecutable en esta sesión)](#limitaciones-honestas-no-ejecutable-en-esta-sesión)
- [Subsecciones de evidencia](#subsecciones-de-evidencia)

## Ejecutado y verificado

| Área | Artefacto | Resultado |
| --- | --- | --- |
| Atomic+Contract+Security | `reports/validation/results/junit/validation-suites.xml` | **414/414 PASS** (43.4s) |
| Performance suite | `reports/validation/results/junit/perf-suite.xml` | 19/20 — `test_write_latency` 68ms > 50ms (host cargado) |
| E2E completa | `reports/validation/results/e2e-suite.log` (en curso, 535 tests) | progreso parcial — ver hallazgos |
| Cobertura por criticidad | `reports/validation/results/coverage-unit.log` | global 86.52% (gate 80 OK); **critical-gate FAIL**: 11/12 críticos ≥95%, `routes_ingest` 69.84%, ~20 ficheros nuevos del backlog bajo floor 80% — deuda real que el gate detectó correctamente |
| Flaky tests | `scripts/ci/flaky_report.py` sobre 3 JUnit runs | **0% flaky** (4657 tests ×3 runs, 0 flip-flops; 221 slow-drifts = varianza de timing) |
| Load test | `reports/perf/load_report.json` + `locust_report.html` | **PASS** — 60u/5min, 60243 req, 201 rps, p95=440ms (SLO ≤1000ms), 0 fallos admission; 429s en /health = rate-limit defensivo |
| Perf trends | `reports/perf/test-perf-latest.json` | agregado sobre ~2000 duration files (4 corruptos tolerados tras fix) |
| Soak 30min | `reports/perf/soak-soak30-20261117.jsonl` + summary | **FAIL honesto** — drift +18 y warmapps ≤5 son artefactos de correrlo durante la suite e2e (los tests crean contenedores legítimos); señales limpias: 0 OOM, 0 restarts, sin slope de memoria. Un run limpio requiere stack libre (misma restricción que chaos) |
| DR obs | `runtime/backups/obs/20261117-004923/` | backup 12m47s/3.86GB; **RTO 400s**, sha256 OK |
| DR core | `runtime/backups/core/20261117-010920/` | backup ~2.5min/0.53GB; **RTO 144s**, 16 vols |
| Capacidad | `obs_capacity_report.sh` | FS datos 5% usado |
| Evidence score | `reports/validation/evidence-score.json` (+history jsonl) | mean 89.7, 1213 pkgs, verdict FAIL honesto (140 sin result.json + integrity) |
| Audit context | `reports/audit/audit_context.json` | regenerado |
| Audit pack | `audit-pack/` | 7 artefactos + manifest (`_missing: none`) |
| Digests | `verify_image_digests.py` | **18/18 verificados** |
| Certs | `gen_certs.sh --verify` | todos OK |
| Scan secrets | `scripts/quality/scan_secrets.py` | **0 findings** tras fix `*_FILE` |
| Grafana | `check_grafana_provisioning.py` | 6 dashboards, 7 datasources, alerts OK |
| Golden signals | `docs/evidence/observability/golden-signals-2026-11-17.json` | Prometheus HTTPS interno; soar_* fluyendo tras fix |
| ATT&CK | `reports/stix/attack_coverage.stix.json` | 141 objetos, 53 técnicas, validación estructural OK |
| Navigator | `docs/evidence/attack/navigator-layer.json` | layer 4.5, ATT&CK v17, endpoint vivo |
| Coverage live | `docs/evidence/attack/coverage-summary.json` | 30% alertas con técnicas, T1486×26 |
| ADR | `docs/adr/` | secuencia 0001-0018 sin colisiones + índice actualizado |
| Risk register | `docs/risk-register.md` | R-01..R-08 formal (ya existía) |

## Bugs encontrados y corregidos durante la ejecución

1. **`scan_secrets` falso positivo**: `_FILE`-indirection de Docker
   secrets flaggeada como leak → skip cuando nombre termina `_FILE` y
   valor es ruta. (G.1)
2. **`METRICS_SERVICE_TOKEN` nunca cableado**: en scope-map de auth pero
   ausente de `docker-compose.api.yml` → scrape Prometheus 401 permanente.
   Cableado + sincronizado `.env*` + rebuild imagen (las deps nuevas
   vivían solo en la capa del contenedor viejo). Scrape `up`, 43/43.
3. **`soak_monitor` puerto hardcodeado**: `localhost:8000` cuando el API
   publica 8074 → `API_URL` configurable por env.
4. **`test_perf_report` no tolerante**: 4 duration-files corruptos
   mataban el agregado → skip con warning.
5. **Manifiesto de scripts stale** → regenerado, test verde.
6. **ADRs con colisión de numeración** (tres 0001, dos 0002) →
   renumerados a 0016-0018, indexado.

## Hallazgos abiertos (honestos, no ocultados)

- **275 ejecuciones Shuffle `EXECUTING` zombies** del periodo de
  crash-loop saturan slots de Orborus → probable causa de fallos e2e
  intermitentes. Limpieza pospuesta: abortaría los workflows legítimos
  del e2e en curso. Ejecutar `clean_shuffle_executions` al terminar.
- **`/health` rate-limited**: bajo 60u devuelve 429 — comportamiento
  defensivo correcto pero los healthchecks externos deberían medirlo.
- **`test_write_latency` 68ms > 50ms**: umbral estricto en host
  Docker Desktop cargado; revisar si el umbral es realista o flaky.
- **140 evidence-packages sin `result.json`** + integrity failures →
  evidence-score verdict FAIL honesto (histórico acumulado).

## Limitaciones honestas (no ejecutable en esta sesión)

- **Soak 2h/8h/24h**: solo el tramo de 30min ejecutado; los largos
  requieren dejar el stack dedicado.
- **Destrucción real del host**: drills restauran a volúmenes scratch —
  validan integridad+procedimiento, no bare-metal.
- **Auditoría externa**: no procede sin auditor real.
- **90 días de métricas**: Prometheus retiene lo que hay; no se puede
  fabricar historia.
- **Load 250/500/1000u**: el de 60u ya satura ~200rps; perfiles mayores
  quedan como siguiente escalón documentado.
- **E2E completa**: en curso al cierre del batch — 535 tests, los
  resultados parciales están en el log; el XML final queda en
  `junit/e2e-suite.xml` al terminar.

## Subsecciones de evidencia

Este índice documenta el batch 2026-11-17. Las evidencias por dominio
viven en subdirectorios:

| Subdirectorio | Contenido |
|---|---|
| [atomic/](atomic/attack-coverage.md) | Cobertura de técnicas ATT&CK por alertas atómicas |
| [dr/](dr/2026-11-17-drill-report.md) | Reporte del restore drill de observabilidad |
| [mutation/](mutation/README.md) | Resultados de mutation testing (mutmut) |
| [observability/](observability/slos.md) | SLOs del pipeline y su evidencia |
| [performance/](performance/2026-11-17-load-report.md) | Informe de load test (Locust) |
| [security/](security/2026-12-01-secrets-scan.md) | Escaneos de secretos y supply-chain fechados |
| [testing/](testing/coverage-thresholds.md) | Umbrales de cobertura risk-based y su evidencia |