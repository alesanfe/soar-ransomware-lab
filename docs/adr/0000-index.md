---
id: ADR-0000
title: "Architecture Decision Records"
description: "Índice de decisiones de arquitectura (ADR) del SOAR Ransomware Lab."
type: reference
subtype: index
audience: [maintainer, reviewer]
owner: soar-team
status: active
criticality: medium
language: es
created: 2026-11-09
last_reviewed: 2026-12-02
next_review: 2027-12-02
review_cycle_days: 365
related: [ADR-0001, ADR-0002, ADR-0003, ADR-0004, ADR-0005, ADR-0006, ADR-0007, ADR-0008]
tags: [reference, index, adr]
---

# Architecture Decision Records

> Registro de decisiones de arquitectura del SOAR Ransomware Lab.
> Formato: `ADR-NNNN — Título` con contexto, opciones, decisión y
> consecuencias. Los ADR sustituidos se conservan con estado
> `deprecated` — nunca se borran.

## Índice

- [Estado de los ADR](#estado-de-los-adr)
- [Cuándo crear un ADR](#cuándo-crear-un-adr)
- [ADRs vigentes](#adrs-vigentes)

## Estado de los ADR

| ADR | Decisión | Estado |
|---|---|---|
| ADR-0001 | Composition root único | aceptado |
| ADR-0002 | Autenticación default-deny + RBAC por rutas | aceptado |
| ADR-0003 | Idempotencia atómica SET NX + fingerprint | aceptado |
| ADR-0004 | Rate limiter con backend intercambiable | aceptado |
| ADR-0005 | Verificación TLS ON por defecto | aceptado |
| ADR-0006 | SQLite WAL + busy_timeout + FK + índices | aceptado |
| ADR-0007 | Fail-open limiters / fail-closed auth | aceptado |
| ADR-0008 | Sesiones HTTP pooled con lifecycle | aceptado |
| ADR-0009 | Stack HTTP único (requests) + registro adaptadores | aceptado |
| ADR-0010 | TheHive 3.5.2 legacy — riesgo aceptado | aceptado (acotado) |
| ADR-0011 | TAXII-lite — superficie read-only mínima | aceptado |
| ADR-0012 | OpenSearch/ES single-node — limitación aceptada | aceptado |
| ADR-0013 | Uvicorn multi-worker opt-in con Redis | aceptado |
| ADR-0014 | Endurecimiento stack observabilidad | aceptado |
| ADR-0015 | Bootstrap layer as composition root | aceptado |
| ADR-0016 | Webhook security & reliability (backlog 9.5) | aceptado |
| ADR-0017 | Persistent asynchronous Test Job Engine | aceptado |
| ADR-0018 | Ops-console capability map (C4-lite) | aceptado |

## Cuándo crear un ADR

Crear un ADR cuando una decisión:

- sea difícil de revertir o afecte a varios componentes;
- resuelva un trade-off entre alternativas reales;
- establezca una convención que otros seguirán (patrón, librería,
  protocolo).

**No** crear ADR para: cambios triviales, bugfixes, o decisiones ya
cubiertas por un ADR vigente (referenciar el existente en `related`).

## ADRs vigentes

- [ADR-0001 — Composition root único](0001-single-composition-root.md)
- [ADR-0002 — Autenticación default-deny + RBAC por rutas](0002-default-deny-auth-rbac.md)
- [ADR-0003 — Idempotencia atómica SET NX + fingerprint de contenido](0003-atomic-idempotency-fingerprint.md)
- [ADR-0004 — Rate limiter con backend intercambiable](0004-rate-limit-pluggable-backend.md)
- [ADR-0005 — Verificación TLS ON por defecto](0005-tls-verify-on-by-default.md)
- [ADR-0006 — SQLite con WAL + busy_timeout + FK + índices](0006-sqlite-wal-busy-timeout.md)
- [ADR-0007 — Fail-open para limiters, fail-closed para auth](0007-fail-open-limiter-fail-closed-auth.md)
- [ADR-0008 — Sesiones HTTP pooled con lifecycle explícito](0008-pooled-http-sessions.md)
- [ADR-0009 — Stack HTTP único (requests) y registro declarativo](0009-mono-stack-http-registry.md)
- [ADR-0010 — TheHive 3.5.2 legacy — riesgo aceptado y acotado](0010-thehive-legacy.md)
- [ADR-0011 — TAXII-lite — superficie read-only mínima](0011-taxii-lite-scope.md)
- [ADR-0012 — OpenSearch/Elasticsearch single-node](0012-single-node-opensearch.md)
- [ADR-0013 — Uvicorn multi-worker opt-in](0013-uvicorn-workers.md)
- [ADR-0014 — Endurecimiento del stack de observabilidad](0014-observability-stack-hardening.md)
- [ADR-0015 — Bootstrap layer as composition root](0015-bootstrap-composition-root.md)
- [ADR-0016 — Webhook security & reliability decisions](0016-webhook-security-backlog.md)
- [ADR-0017 — Persistent asynchronous Test Job Engine](0017-test-job-engine.md)
- [ADR-0018 — Ops-console capability map (C4-lite)](0018-operations-console-architecture.md)