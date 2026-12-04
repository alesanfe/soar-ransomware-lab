---
id: RB-THEHIVE-DOWN
title: "Runbook: TheHive no responde / API key inválida"
description: "Runbook de TheHive caído o API key inválida: síntomas, diagnóstico de contenedor y recuperación de credenciales."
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
related: [RB-README, RB-ANALYST-APPROVAL, RB-DLQ-BACKLOG, RB-DLQ-DISASTER-RECOVERY, RB-ELASTICSEARCH-ISSUES, RB-MISP-DEGRADED, RB-REDIS-DOWN, RB-RESTORE]
tags: [how-to, runbook, runbooks]
---

# Runbook: TheHive no responde / API key inválida

## Índice

- [Síntomas](#síntomas)
- [Diagnóstico](#diagnóstico)
- [Acción](#acción)
- [Verificación](#verificación)
- [Notas](#notas)

## Síntomas

- `GET /soar/thehive/cases` → `integration_unavailable` (503) o
  `integration_auth_failed` (502).
- Creación de casos falla tras la ingesta de alertas.
- `IntegrationError [TheHiveClient] 401` → la API key caducó.

## Diagnóstico

```bash
docker ps --filter name=soar_thehive
docker logs soar_thehive --tail 50
docker exec soar_api curl -sf http://thehive:9000/api/status
```

`401` específico → la key de `.env.full` ya no vale (reset reciente).

## Acción

```bash
# 1. Restart del servicio
docker restart soar_thehive

# 2. Regenerar la API key tras un reset (documentado en AGENTS.md):
docker exec soar_api python /app/scripts/setup/init_thehive.py
# → escribe la THEHIVE_API_KEY fresca en .env.full

# 3. Recargar config sin restart completo no existe aún → reiniciar API:
docker restart soar_api
```

## Verificación

```bash
docker exec soar_api python -c "from soar_lab.infrastructure.integrations.thehive.client import TheHiveClient; ..."
# o e2e: pytest tests/integration -k thehive (dentro del contenedor)
```

## Notas

- Cassandra/Elasticsearch internos de TheHive tardan 1-3 min en el primer
  arranque — `starting` ≠ `broken`.