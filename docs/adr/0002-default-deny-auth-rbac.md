---
id: ADR-0002
title: "ADR-0002: Autenticación default-deny + RBAC por rutas"
description: "Las rutas dependían de `Depends(require_api_auth)` por endpoint — una ruta"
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
related: [ADR-0000, ADR-0001, ADR-0003, ADR-0004, ADR-0005, ADR-0006, ADR-0007, ADR-0008]
tags: [explanation, adr]
---

# ADR-0002: Autenticación default-deny + RBAC por rutas

## Índice

- [Contexto](#contexto)
- [Decisión](#decisión)
- [Consecuencias](#consecuencias)

## Contexto

Las rutas dependían de `Depends(require_api_auth)` por endpoint — una ruta
nueva que olvidara el `Depends` quedaba pública por omisión. Los roles
existían en el modelo pero `can_access_endpoint` nunca se llamaba.

## Decisión

`DefaultDenyAuthMiddleware` protege **toda** ruta HTTP fuera de la
whitelist pública (`/`, `/health*`, `/metrics`, `/docs`, `/redoc`,
`/openapi.json`, `/auth/*`, `/static*`, `/favicon*`). El JWT lleva claim
`role`; `require_api_auth` además aplica `can_access_endpoint` sobre la
superficie real (admin→`/backup`,`/tests/run`,`/api/v1/audit`;
operator→`/api/v1/contain`,`/api/v1/queue/*`; analyst→`POST
/api/v1/alerts`,`/api/v1/cache/ioc`; viewer→solo lectura). Cada decisión
allow/deny/401 se audita vía `_audit_access` expuesta en
`GET /api/v1/audit` (admin-only). Token principal cacheado en
`request.state` para no auditar dos veces por request.

## Consecuencias

- Una ruta futura sin `Depends` sigue protegida — el riesgo residual es
  que un endpoint quede clasificado en un tier equivocado del mapa RBAC
  (mitigado por tests de matriz rol×ruta).
- JWTs emitidos antes del claim `role` se tratan como `admin`
  (retrocompatibilidad documentada).