---
id: RB-CORE-REDIS-MEMORY-PRESSURE
title: "Runbook: Redis memory pressure / evictions"
description: "Redis es la cola de admisión SOAR (`alert stream` + worker leases)."
type: how-to
subtype: runbook
audience: [operator, analyst]
owner: ops-team
status: active
criticality: critical
language: es
created: 2026-11-12
last_reviewed: 2026-12-02
next_review: 2027-03-02
review_cycle_days: 90
related: [RB-README, RB-CORE-SERVICE-DOWN, RB-CORE-TENZIR-BACKPRESSURE, DOC-25-EVAL-CORE-STACK, ADR-0013, RB-REDIS-DOWN]
tags: [how-to, runbook, runbooks]
---

# Runbook: Redis memory pressure / evictions

## Índice

- [Contexto](#contexto)
- [Diagnóstico](#diagnóstico)
- [Acción](#acción)

## Contexto

Redis es la cola de admisión SOAR (`alert stream` + worker leases).
`maxmemory=768mb` con política `noeviction`: al llenarse, los productores
reciben OOM (fail-closed, visible) en lugar de pérdida silenciosa.

## Diagnóstico

```bash
docker exec soar_redis redis-cli -a "$REDIS_PASSWORD" --no-auth-warning \
    info memory | grep -E 'used_memory_human|maxmemory|evicted'
# Series vivas:
docker exec soar_redis redis-cli -a "$REDIS_PASSWORD" --no-auth-warning \
    xlen soar:alerts
# Exportador:
docker run --rm --network soar_net curlimages/curl:8.10.1 -s \
    http://redis-exporter:9121/metrics | grep redis_memory_
```

## Acción

- **Crecimiento legítimo** (rafaga de alertas): esperar a que el worker
  drene; si persiste, subir `REDIS_MAXMEMORY` en `.env` y recrear redis.
- **Fuga**: identificar keys grandes con `redis-cli --bigkeys` y streams
  sin consumidor (`xinfo groups`).
- **Evictions activas**: la política no debería evictar (noeviction);
  si `evicted_keys` sube, alguien cambió la política — revisar
  entrypoint en `docker-compose.hardened.yml`.