---
id: RB-DLQ-DISASTER-RECOVERY
title: "Runbook — DR de la Dead-Letter Queue (IR3)"
description: "`reason=decode_failed` → la entrada es irrecuperable (payload"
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
related: [RB-README, RB-ANALYST-APPROVAL, RB-DLQ-BACKLOG, RB-ELASTICSEARCH-ISSUES, RB-MISP-DEGRADED, RB-REDIS-DOWN, RB-RESTORE, RB-SERVICE-TOKEN-ROTATION]
tags: [how-to, runbook, runbooks]
---

# Runbook — DR de la Dead-Letter Queue (IR3)

## Índice

- [Diagnóstico](#diagnóstico)
- [Auto-redrive (R2)](#auto-redrive-r2)
- [Redrive manual](#redrive-manual)
- [Purga (destructiva — solo tras exportar si se necesita evidencia)](#purga-destructiva--solo-tras-exportar-si-se-necesita-evidencia)
- [Verificación](#verificación)

## Diagnóstico

```bash
# ¿Cuántas entradas hay y de qué tipo?
docker exec soar_api python -c "
from soar_lab.infrastructure.clients import create_redis_client
r = create_redis_client(None); print(r.llen('soar:dlq'))"

# API: listar entradas (token interno requerido)
curl -H "X-Service-Token: $INTERNAL_SERVICE_TOKEN" \
  http://localhost:8000/api/v1/dlq
```

`reason=decode_failed` → la entrada es irrecuperable (payload
malformado); `reason=forward_failed` → reintentable.

## Auto-redrive (R2)

El worker ejecuta `dlq_auto_redrive` periódicamente: reintenta entradas
`forward_failed` con backoff exponencial por antigüedad y un presupuesto
por ciclo. Las que superan `max_attempts` quedan en DLQ — **eso es la
señal de alarma**, no ruido.

## Redrive manual

```bash
curl -X POST -H "X-Service-Token: $INTERNAL_SERVICE_TOKEN" \
  http://localhost:8000/api/v1/dlq/redrive
```

## Purga (destructiva — solo tras exportar si se necesita evidencia)

```bash
curl -X POST -H "X-Service-Token: $INTERNAL_SERVICE_TOKEN" \
  http://localhost:8000/api/v1/dlq/purge
```

## Verificación

El test unitario de round-trip cubre redrive + backoff; el chaos test
cubre Redis caído → 503 tipado en readiness.