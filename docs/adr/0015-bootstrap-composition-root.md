---
id: ADR-0015
title: "ADR-0015: Bootstrap layer as composition root"
description: "The composition root lived inside the interface ring"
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

# ADR-0015: Bootstrap layer as composition root

## Índice

- [Context](#context)
- [Decision](#decision)
- [Consequences](#consequences)
- [Alternatives rejected](#alternatives-rejected)

## Context

The composition root lived inside the interface ring
(`interfaces/api/composition.py`, `interfaces/api/lifecycle.py`). That
placement worked but had two costs:

1. The interface ring accumulated *two* responsibilities — request
   handling (routes) AND application assembly (wiring adapters to
   ports) — making it harder to keep routes thin.
2. Application code exploited the ambiguity: `auth_service.py` lazily
   imported `soar_lab.infrastructure.*` inside methods because there
   was no clearly-privileged place where adapters are constructed.

## Decision

Create `src/soar_lab/bootstrap/` as the outermost ring — the single
place allowed to import concrete adapters, use cases and interface
assembly together:

```
bootstrap/
├── composition.py   — CompositionRoot + create_app factory
├── lifecycle.py     — startup/shutdown hooks (workers, GC, KPI alerts)
└── factories.py     — request-scoped use-case factories
```

- Old locations re-export the public surface (`interfaces/api/
  composition.py`, `interfaces/api/lifecycle.py` are shims).
- `interfaces/api/__init__.py` resolves `create_app` lazily —
  `bootstrap.composition` imports `interfaces.api.main`, so an eager
  import would deadlock on a partially-initialized module.
- The architecture gate forbids `application → bootstrap` imports, so
  use cases can never reach back into the wiring.

## Consequences

- `application/` contains zero `soar_lab.infrastructure` references —
  verified by `test_application_does_not_import_outer_layers`.
- Auth dependencies (UserDirectory, RSAKeyManager, SyncGrantStore,
  password verifier) are constructed exactly once, at boot, and
  injected as ports — no lazy construction, no hidden fallbacks.
- Routes resolve request-scoped use cases through
  `app.state.use_case_factories` — they consume interfaces only.

## Alternatives rejected

- **Keep composition inside `interfaces/api/`**: perpetuates the
  ambiguity that produced the auth_service lazy imports.
- **`main.py` as the composition root**: `main.py` is the FastAPI
  assembly module — mixing object-graph wiring with route/middleware
  registration would recreate the two-responsibility problem.
- **DI framework (injector/dependency-injector)**: adds a dependency
  and indirection for a graph that fits in one class; explicit
  constructor wiring stays debuggable.