---
id: ADR-0018
title: "ADR-0018: Ops-console capability map (C4-lite)"
description: "The web-management UI grew from a status dashboard into an operations"
type: explanation
subtype: adr
audience: [maintainer, reviewer]
owner: soar-team
status: active
criticality: high
language: en
created: 2026-08-25
last_reviewed: 2026-12-02
next_review: 2027-05-31
review_cycle_days: 180
related: [ADR-0000, ADR-0001, ADR-0002, ADR-0003, ADR-0004, ADR-0005, ADR-0006, ADR-0007]
tags: [explanation, adr]
---

# ADR-0018: Ops-console capability map (C4-lite)

## Índice

- [Context](#context)
- [Containers (C4 Level 2)](#containers-c4-level-2)
- [Capability → endpoint map (verified live)](#capability--endpoint-map-verified-live)

## Context
The web-management UI grew from a status dashboard into an operations
console. This ADR records the container-level architecture (C4 L2) so
the capability map is auditable.

## Containers (C4 Level 2)
```
[Operator browser]
      │ HTTPS :8069 (loopback) — CSP script-src 'self', RBAC UI-hiding
      ▼
[web-management (nginx :8080, uid 101, capless)]
      │ proxy /api/* + /api/ws/* → soar_api:8000
      ▼
[soar_api (FastAPI)] ──► [Redis]  queue, DLQ, job persistence, audit chain
      │                [Elasticsearch soar-alerts] search/timeline/aggs
      │                [docker socket proxy] service detail/logs/restart
      │                [Loki] frontend telemetry
      ▼
[TestJobEngine (asyncio)] ──► pytest subprocesses, junit artifacts
```

## Capability → endpoint map (verified live)
| Capability | Endpoint | Role gate |
|---|---|---|
| Job enqueue/cancel/retry/rerun | POST /api/v1/tests/jobs* | operator+ |
| Job export JUnit/JSON/HTML | GET /jobs/{id}/export,junit | any auth |
| Trend + coverage/regression alerts | GET /tests/trends,/tests/alerts | any auth |
| DLQ list/redrive/purge/group | GET/POST/DELETE /api/v1/queue/dlq* | operator+ |
| DLQ forward/import/schedule/diagnose | POST forward,import,redrive-later + GET diagnose | operator+ |
| Service detail/logs/restart | GET/POST /api/v1/services* | detail=auth, restart=admin |
| Alert search/timeline/compare/aggs | GET /api/v1/alerts/*, /decisions/compare | any auth |
| Audit trail | GET /api/v1/audit | admin |
| Permissions matrix | GET /api/v1/auth/permissions-matrix | any auth |