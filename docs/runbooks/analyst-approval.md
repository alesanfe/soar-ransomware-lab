---
id: RB-ANALYST-APPROVAL
title: "Runbook — Analyst-in-the-loop para containment (F4)"
description: "`GET /api/v1/contain/approvals` (auth requerida) → tickets con la"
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
related: [RB-README, RB-DLQ-BACKLOG, RB-DLQ-DISASTER-RECOVERY, RB-ELASTICSEARCH-ISSUES, RB-MISP-DEGRADED, RB-REDIS-DOWN, RB-RESTORE, RB-SERVICE-TOKEN-ROTATION]
tags: [how-to, runbook, runbooks]
---

# Runbook — Analyst-in-the-loop para containment (F4)

## Índice

- [Flujo](#flujo)
- [Semántica](#semántica)
- [Verificación](#verificación)

## Flujo

1. **Listar pendientes**:
   `GET /api/v1/contain/approvals` (auth requerida) → tickets con la
   petición original (alert_id, case_id, hostname, mode).
2. **Aprobar**:
   `POST /api/v1/contain/{approval_id}/approve?decided_by=analyst`
   → ejecuta la petición registrada (simulated o enforce) y devuelve
   el `ContainmentResponse` normal.
3. **Rechazar**:
   `POST /api/v1/contain/{approval_id}/reject?decided_by=analyst`.

## Semántica

- Los tickets caducan a los `3600s` (default) → `expired`, sin efecto.
- Backlog acotado a 500 pendientes — un workflow en bucle no agota
  memoria (`429` cuando está lleno).
- Aprobar/rechazar dos veces → `404` (decisión única, no idempotente
  por diseño: una decisión humana no se reemplaza en silencio).
- Con `SOAR_CONTAIN_REQUIRE_APPROVAL` off (default) el endpoint actúa
  directamente — comportamiento previo intacto.

## Verificación

`tests/unit/application/test_containment_approval.py` (7 tests).