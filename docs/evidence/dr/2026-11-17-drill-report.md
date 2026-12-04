---
id: EVD-DR-2026-11-17-DRILL-REPORT
title: "DR Evidence — Backup/Restore Drills (2026-11-17)"
description: "Evidencia E3: mediciones reales con `time` + logs de script. Todo cronometrado, nada estimado. Stack: Docker Desktop / WSL2."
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
related: [EVD-README, RB-RESTORE, DOC-35-EVAL-BACKUP-DR, DOC-55-EVAL-BACKUP-DR-ISO-22301, EVD-ATOMIC-ATTACK-COVERAGE, EVD-MUTATION-README, EVD-PERFORMANCE-2026-11-17-LOAD-REPORT, EVD-SECURITY-2026-11-17-SUPPLY-CHAIN]
tags: [reference, evidence]
---

# DR Evidence — Backup/Restore Drills (2026-11-17)

> Evidencia E3: mediciones reales con `time` + logs de script.
> Todo cronometrado, nada estimado. Stack: Docker Desktop / WSL2.

## Índice

- [Resumen](#resumen)
- [backup-obs — 2026-11-17T00:49:23](#backup-obs--2026-11-17t004923)
- [drill-obs — 2026-11-17T01:02:14 → RTO 400 s](#drill-obs--2026-11-17t010214--rto-400-s)
- [backup-core — 2026-11-17T01:09:20](#backup-core--2026-11-17t010920)
- [drill-core — 2026-11-17T01:12:41 → RTO 144 s](#drill-core--2026-11-17t011241--rto-144-s)
- [Lo que NO se midió (honestidad)](#lo-que-no-se-midió-honestidad)
- [Capacidad (obs_capacity_report.sh)](#capacidad-obs_capacity_reportsh)

## Resumen

| Métrica | Observability stack | Core stack |
| --- | --- | --- |
| Backup duration | 12m47s | ~2m30s |
| Backup size | 3.86 GB (7 volúmenes) | ~0.53 GB (16 volúmenes) |
| **RTO (restore drill)** | **400 s** | **144 s** |
| Integridad | sha256 verificado | sha256 verificado |
| Markers restaurados | 2078 archivos | 4955 archivos |
| Resultado | rc=0 | rc=0 |

RPO medido = tiempo entre escritura y backup = 0 s (drill usa el
backup recién creado — no mide pérdida de datos, mide recuperabilidad).

## backup-obs — 2026-11-17T00:49:23

```
OK soar_grafana_data    → 1612658B,   77 members
OK soar_grafana_db_data → 14866175B, 1715 members
OK soar_loki_data       → 4707946B,   38 members
OK soar_tempo_data      → 324328B,    57 members
OK soar_prometheus_data → 95124562B,  49 members
OK soar_s3_data         → 1849801143B, 147 members
OK soar_s3_vol2_data    → 1850235913B, 76 members
== backup done (rc=0) ==
real 12m46.939s
```

## drill-obs — 2026-11-17T01:02:14 → RTO 400 s

Restaura a volúmenes scratch `*_drill` (no toca producción):
verificación sha256 del archivo + marker-count por volumen.
7/7 volúmenes restaurados íntegros. `real 7m01s` (incluye
decompresión; el RTO interno del script = 400 s).

## backup-core — 2026-11-17T01:09:20

thehive(29MB) + cortex + shuffle + redis + misp_db(195MB) +
misp_files(82MB) + es(16MB) + opensearch(226MB) + api_data + volúmenes
anónimos. `rc=0`.

## drill-core — 2026-11-17T01:12:41 → RTO 144 s

16 volúmenes restaurados (incl. `tenzir_lib` 715 files,
`opensearch_data` 1306 files con 1301 markers), volúmenes vacíos
preservados como tales. `real 2m27s`.

## Lo que NO se midió (honestidad)

- **Destrucción real del host**: no ejecutada — requeriría sacrificar el
  entorno de desarrollo. El drill restaura a volúmenes scratch, lo que
  valida integridad + procedimiento, no la reconstrucción bare-metal.
- **RPO con pérdida**: el drill usa el backup inmediato; un RPO real se
  mediría provocando pérdida entre el último backup y la restauración.
- Restauración verificada a nivel de ficheros+markers, no de servicio
  funcional end-to-end (los volúmenes `*_drill` no se montan en los
  servicios).

## Capacidad (obs_capacity_report.sh)

```
soar_s3_data 1.884GB · soar_s3_vol2 1.882GB · prometheus 246.9MB
Docker data FS: 5% usado (951 GB libres) — RESULT: OK
```