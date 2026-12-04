---
id: RB-ELASTICSEARCH-ISSUES
title: "Runbook: Elasticsearch — estado amarillo, scroll leaks, bulk errors"
description: "Runbook de Elasticsearch: diagnóstico de estado yellow, scroll leaks y bulk errors con comandos de verificación."
type: how-to
subtype: runbook
audience: [operator, analyst]
owner: ops-team
status: active
criticality: critical
language: es
created: 2026-11-09
last_reviewed: 2026-12-02
next_review: 2027-03-02
review_cycle_days: 90
related: [RB-README, RB-ANALYST-APPROVAL, RB-DLQ-BACKLOG, RB-DLQ-DISASTER-RECOVERY, RB-MISP-DEGRADED, RB-REDIS-DOWN, RB-RESTORE, RB-SERVICE-TOKEN-ROTATION]
tags: [how-to, runbook, runbooks]
---

# Runbook: Elasticsearch — estado amarillo, scroll leaks, bulk errors

## Índice

- [Síntomas](#síntomas)
- [Diagnóstico](#diagnóstico)
- [Acción](#acción)
- [Verificación](#verificación)

## Síntomas

- `GET _cluster/health` → `yellow` (es **normal** en single-node: no hay
  réplicas a asignar — no es un fallo).
- `too_many_scrolls` / `SearchContextMissingException` crecientes.
- `execute_bulk` → `IntegrationError … bulk partial failure`.

## Diagnóstico

```bash
docker exec soar_api curl -s http://elasticsearch:9200/_cluster/health?pretty
# Contextos scroll abiertos (deberían tender a 0):
docker exec soar_api curl -s http://elasticsearch:9200/_nodes/stats/indices/search | grep -i scroll
```

## Acción

- **Amarillo single-node**: nada — es el estado esperado. Si se quiere
  verde, bajar `number_of_replicas` a 0 en el índice.
- **Scroll contexts acumulados**: el generador libera en `finally` desde
  BUG-117; si aún quedan abiertos (worker matado a medio scroll):
  ```bash
  docker exec soar_api curl -X DELETE http://elasticsearch:9200/_search/scroll/_all
  ```
- **Bulk partial failure (BUG-137)**: el error ya llega como excepción con
  los `_id`+`error.type` — revisar el mensaje para ver si es
  `mapper_parsing_exception` (doc mal formado) o `version_conflict`
  (ídem concurrente — benigno si es el mismo doc).

## Verificación

```bash
docker exec soar_api curl -s http://elasticsearch:9200/_cat/indices?v
docker exec soar_api curl -s "http://elasticsearch:9200/soar-alerts/_count"
```