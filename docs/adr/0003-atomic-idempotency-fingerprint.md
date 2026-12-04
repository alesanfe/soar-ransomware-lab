---
id: ADR-0003
title: "ADR-0003: Idempotencia atómica SET NX + fingerprint de contenido"
description: "Sin `Idempotency-Key` explícita, el fallback era un `alert_id` aleatorio —"
type: explanation
subtype: adr
audience: [maintainer, reviewer]
owner: soar-team
status: active
criticality: high
language: es
created: 2026-11-09
last_reviewed: 2026-12-02
next_review: 2027-05-31
review_cycle_days: 180
related: [ADR-0000, ADR-0001, ADR-0002, ADR-0004, ADR-0005, ADR-0006, ADR-0007, ADR-0008]
tags: [explanation, adr]
---

# ADR-0003: Idempotencia atómica SET NX + fingerprint de contenido

## Índice

- [Contexto](#contexto)
- [Decisión](#decisión)
- [Consecuencias](#consecuencias)

## Contexto

Sin `Idempotency-Key` explícita, el fallback era un `alert_id` aleatorio —
dos alertas idénticas reenviadas jamás dedupeaban, y un retry de Shuffle
podía disparar el workflow dos veces.

## Decisión

- `AlertAdmissionUseCase.admit()` calcula `fingerprint =
  SHA-256(contenido canónico JSON menos ids volátiles)` cuando no hay key
  explícita — idénticas colapsan, distintas jamás.
- La clave se reclama atómicamente con `SET key val NX` (`try_bind_key`);
  el registro de admission guarda estado `pending|queued|forwarded|dead`.
- `X-Idempotency-Key` se propaga al webhook de Shuffle con la key
  efectiva, estampada también en el body para trazabilidad.
- Concurrencia: dos admits simultáneos de la misma alerta → uno gana NX,
  el otro recibe la admission existente (no duplica).

## Consecuencias

- Dedupe correcto bajo retries y bajo fan-in concurrente.
- Un cambio semántico mínimo en cualquier campo altera el fingerprint —
  intencional: solo **idénticas** dedupean.