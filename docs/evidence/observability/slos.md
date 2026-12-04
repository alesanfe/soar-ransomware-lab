---
id: EVD-OBSERVABILITY-SLOS
title: "SLO definitions + estado medido (F.2)"
description: "Definiciones de SLO del stack de observabilidad y estado medido de cada uno (disponibilidad, latencia, frescura)."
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
related: [EVD-README, DOC-CONVENTIONS-BACKLOG, DOC-PLAYBOOK-FORENSICS, DOC-RISKS-DEBT, RB-ELASTICSEARCH-ISSUES]
tags: [reference, evidence]
---

# SLO definitions + estado medido (F.2)

## Índice

- [Definiciones](#definiciones)
- [Estado medido 2026-11-17](#estado-medido-2026-11-17)
- [Retención histórica — verificada](#retención-histórica--verificada)

## Definiciones

| SLO | Target | Medición |
| --- | --- | --- |
| **Availability** (API responde, Prometheus `up`) | 99.5% | scrape 15s, target `soar-api` |
| **Decision pipeline** (alert → workflow FINISHED) | 99% | `completion_rate = FINISHED/submitted` (soak_monitor) |
| **Webhook processing** (POST /api/v1/alerts aceptado, excl. rechazos controlados 429/503) | 99% | load_report failure_ratio ≤ 1% |

## Estado medido 2026-11-17

| Señal | Valor real | Fuente |
| --- | --- | --- |
| Targets Prometheus UP | 43/43 (tras fix scrape soar-api) | `api/v1/targets` |
| Admission p95 bajo 60u | **350 ms** (SLO interno ≤1000ms) | `load_report.json` |
| Admission failure ratio | **0.0%** (58146 reqs, 0 fallos) | `load_report.json` |
| `/health` bajo 60u | 429 rate-limited — defensivo, documentado | `locust_run_stats.csv` |
| Queue depth / DLQ | 0 / 0 | golden-signals json + soak |
| Workflow EXECUTING | 275 zombies del crash-loop — contaminan la métrica completion hasta `clean_shuffle_executions` | soak jsonl |
| soak completion_rate | pendiente — el monitor lo calcula al cierre | `soak-*.summary.json` |

## Retención histórica — verificada

`soar_prometheus` arranca con
`--storage.tsdb.retention.time=7d --storage.tsdb.retention.size=2GB`
(verificado por inspect). **La retención de métricas es 7 días** — el
objetivo 30-90d no se cumple hoy; queda como gap documentado, no
maquillado. El histórico de *rendimiento de tests* sí existe:
~2000 ficheros `test-durations-*` desde 2026-11-07 (10 días
acumulados).