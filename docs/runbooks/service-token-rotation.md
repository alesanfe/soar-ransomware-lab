---
id: RB-SERVICE-TOKEN-ROTATION
title: "Runbook — Rotación de service tokens sin downtime (S2)"
description: "`python scripts/setup/generate_secrets.py` o `openssl rand -hex 32`."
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

# Runbook — Rotación de service tokens sin downtime (S2)

## Índice

- [Procedimiento](#procedimiento)
- [Mismo procedimiento para el webhook token](#mismo-procedimiento-para-el-webhook-token)
- [Verificación](#verificación)

## Procedimiento

1. **Generar el secreto nuevo**:
   `python scripts/setup/generate_secrets.py` o `openssl rand -hex 32`.
2. **Copiar el valor actual al slot PREV** en `.env.full`:
   `INTERNAL_SERVICE_TOKEN_PREV=<valor-viejo>`
3. **Poner el nuevo valor** en `INTERNAL_SERVICE_TOKEN`.
4. **Redesplegar**: `make restart` (o recrear `soar_api`).
   - Los callers con el secreto viejo siguen autenticando (gracia) —
     cada uso queda auditado como `rotation-grace` y logueado WARNING.
5. **Migrar callers**: actualizar workflows Shuffle / clientes con el
   token nuevo. Vigilar que los logs dejen de emitir
   `rotation grace in use`.
6. **Limpiar el slot**: borrar `*_PREV` y redesplegar — el secreto
   viejo muere (`401`).

## Mismo procedimiento para el webhook token

`SHUFFLE_WEBHOOK_TOKEN` / `SHUFFLE_WEBHOOK_TOKEN_PREV` — ojo: el token
está embebido en las definiciones de workflow; tras rotar hay que
reinyectar el webhook con `make init-webhook` antes de limpiar el PREV.

## Verificación

`tests/unit/api/test_contain_enforce.py` cubre: PREV aceptado con
flag `rotation-grace`, PREV rechazado cuando el slot está vacío.