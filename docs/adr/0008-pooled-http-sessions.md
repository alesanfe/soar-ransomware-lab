---
id: ADR-0008
title: "ADR-0008: Sesiones HTTP pooled con lifecycle explícito"
description: "`AioHTTPClient` y `make_shuffle_forward` creaban una `aiohttp.ClientSession`"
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
related: [ADR-0000, ADR-0001, ADR-0002, ADR-0003, ADR-0004, ADR-0005, ADR-0006, ADR-0007]
tags: [explanation, adr]
---

# ADR-0008: Sesiones HTTP pooled con lifecycle explícito

## Índice

- [Contexto](#contexto)
- [Decisión](#decisión)
- [Consecuencias](#consecuencias)

## Contexto

`AioHTTPClient` y `make_shuffle_forward` creaban una `aiohttp.ClientSession`
por operación: sin pooling (handshake TCP+TLS por request) y sin camino
de cierre — conexiones huérfanas hasta GC.

## Decisión

- `AioHTTPClient` pool por modo `verify_ssl` con `close()` invocado en el
  shutdown hook de la app.
- `make_shuffle_forward` reutiliza una sesión (inyectable vía `session=`)
  y expone `forward.aclose()` que la app cierra en shutdown
  (`state.admission_forward`).
- Timeouts con semántica explícita (BUG-128): `None`→default,
  `<=0`→desactivado (`ClientTimeout(total=None)`), `>0`→ese valor — el
  truthiness de `0` ya no coacciona al default.

## Consecuencias

- Pooling real (keep-alive) y cero sesiones zombie tras shutdown.
- Contrato de lifecycle: todo objeto que crea una sesión la cierra o
  expone quién la cierra.