---
id: RB-README
title: "Runbooks operativos"
description: "Índice de runbooks operativos: procedimientos de respuesta ante incidentes y degradaciones."
type: reference
subtype: index
audience: [operator, analyst]
owner: ops-team
status: active
criticality: medium
language: es
created: 2026-11-09
last_reviewed: 2026-12-02
next_review: 2027-12-02
review_cycle_days: 365
related: [RB-CORE-SERVICE-DOWN, DOC-04-OPERATIONS, RB-CORE-TENZIR-BACKPRESSURE, RB-CORE-REDIS-MEMORY-PRESSURE, RB-THEHIVE-DOWN, RB-MISP-DEGRADED, RB-ELASTICSEARCH-ISSUES, RB-REDIS-DOWN]
tags: [reference, index, runbook, runbooks]
---

# Runbooks operativos

> Catálogo de procedimientos de respuesta del SOAR Ransomware Lab.
> Cada runbook es autocontenido: objetivo, precondiciones, diagnóstico,
> procedimiento, validación y rollback. Los runbooks `core/` cubren el
> pipeline de ingesta; el resto cubre servicios, datos y DR.

## Índice

- [Cuándo usar esta sección](#cuándo-usar-esta-sección)
- [Runbooks del pipeline de ingesta (`core/`)](#runbooks-del-pipeline-de-ingesta-core)
- [Runbooks de servicios](#runbooks-de-servicios)
- [Runbooks de datos y colas](#runbooks-de-datos-y-colas)
- [Runbooks de continuidad y seguridad](#runbooks-de-continuidad-y-seguridad)
- [Mantenimiento del catálogo](#mantenimiento-del-catálogo)

## Cuándo usar esta sección

Ante un incidente o degradación, localizar primero el componente afectado
en la tabla siguiente y abrir su runbook. Si el síntoma no coincide con
ninguno, empezar por [core/service-down.md](core/service-down.md)
(diagnóstico genérico dereachability) y escalar según
[04-operations](../04-operations.md).

## Runbooks del pipeline de ingesta (`core/`)

| Runbook | Disparador |
|---|---|
| [core/service-down.md](core/service-down.md) | Servicio core SOAR inalcanzable (blackbox) |
| [core/tenzir-backpressure.md](core/tenzir-backpressure.md) | Ingesta de Tenzir bloqueada / backpressure |
| [core/redis-memory-pressure.md](core/redis-memory-pressure.md) | Redis con presión de memoria / evictions |

## Runbooks de servicios

| Runbook | Disparador |
|---|---|
| [thehive-down.md](thehive-down.md) | TheHive no responde / API key inválida |
| [misp-degraded.md](misp-degraded.md) | MISP devuelve 500 / workers en FATAL |
| [elasticsearch-issues.md](elasticsearch-issues.md) | ES/OpenSearch: estado amarillo, scroll leaks, bulk errors |
| [redis-down.md](redis-down.md) | Redis caído o no alcanzable |
| [sqlite-locked.md](sqlite-locked.md) | SQLite `database is locked` / base corrupta |
| [shuffle-stale.md](shuffle-stale.md) | Ejecuciones stale de Shuffle saturan Orborus |
| [service-token-rotation.md](service-token-rotation.md) | Rotación de service tokens sin downtime |

## Runbooks de datos y colas

| Runbook | Disparador |
|---|---|
| [dlq-backlog.md](dlq-backlog.md) | Acumulación en la dead-letter queue |
| [dlq-disaster-recovery.md](dlq-disaster-recovery.md) | DR completo de la dead-letter queue |
| [restore.md](restore.md) | Backup → restore verificado |

## Runbooks de continuidad y seguridad

| Runbook | Disparador |
|---|---|
| [analyst-approval.md](analyst-approval.md) | Containment con aprobación de analista (F4) |

## Mantenimiento del catálogo

- Todo runbook nuevo se añade a la tabla de su categoría **y** recibe
  `related` recíproco con el componente afectado.
- Los runbooks con `criticality: critical` deben simulacro en cada
  campaña e2e — la fecha de prueba vive en su sección
  *Historial de pruebas*.
- Runbooks obsoletos se marcan `status: deprecated` con sustituto,
  nunca se borran.