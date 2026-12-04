---
id: CTR-HARD-001
title: "CTR-HARD-001 — Evidencia de hardening de contenedor (nginx + exporter)"
description: "Evidencia de hardening de contenedores: capabilities, usuarios y superficies reducidas."
type: reference
subtype: control
audience: [reviewer, maintainer]
owner: security-team
status: active
criticality: critical
language: es
created: 2026-08-25
last_reviewed: 2026-12-02
next_review: 2027-03-02
review_cycle_days: 90
related: [IMG-INV-001, SEC-INV-001, WEB-HARD-001, CTL-README, BCK-001, CHG-WEB-001, CTRL-MAP-001, LOG-001]
tags: [reference, control, containers, hardening, controls]
---

# CTR-HARD-001 — Evidencia de hardening de contenedor (nginx + exporter)

> Evidencia de la postura de hardening de contenedores del stack,
> verificada por el gate `tests/architecture/test_compose_hardening.py`
> (**52 checks**). Cada control mapeado a su cobertura y excepciones
> registradas en `security-exceptions.json`.

## Índice

- [Propósito](#propósito)
- [Riesgo mitigado](#riesgo-mitigado)
- [Cobertura post-auditoría](#cobertura-post-auditoría)
- [Verificación](#verificación)
- [Evidencias](#evidencias)
- [Excepciones](#excepciones)
- [Limitaciones](#limitaciones)
- [Controles relacionados](#controles-relacionados)
- [Referencias](#referencias)

## Propósito

Demostrar que los contenedores del stack ejecutan con privilegios
mínimos: sin capabilities, sin root, rootfs de solo lectura donde es
posible, imágenes pineadas y límites de recursos.

## Riesgo mitigado

Escape de contenedor, escalada de privilegios, persistencia vía
filesystem escribible, consumo descontrolado de recursos (DoS interno)
y ejecución de imágenes no verificadas.

## Cobertura post-auditoría

Gate: `tests/architecture/test_compose_hardening.py` — 52 checks.

| Control | Cobertura | Excepciones registradas |
|---|---|---|
| `no-new-privileges` | 100% | — |
| `cap_drop ALL` | ~92% | cadvisor, netns-guardian, docker-socket-proxy, api-egress-guard, victim-ids, shuffle-ingress-guard (`security-exceptions.json`) |
| `read_only rootfs` | ~70% + tmpfs | dbs/JVM stores (RW por diseño) |
| `user` no-root | mayoría | entrypoints su-exec documentados |
| digest pinning | 100% externas (36) | orborus build local |
| límites mem/cpu/pids | 100% | — |
| healthcheck | ~94% | distroless (redis/nginx-exporter, socket-proxy) — señal vía `up{}` |
| secrets `_FILE` | donde upstream lo soporta | `SEC-INV-001` |
| puertos | 100% `127.0.0.1` | — |
| default network | 0 tenants | netns_guardian → `network_mode:none` |

## Verificación

1. `pytest tests/architecture/test_compose_hardening.py` → 52 checks.
2. `docker inspect <ctr> | jq '.[0].HostConfig.SecurityOpt'` →
   `no-new-privileges`.
3. `docker inspect <ctr> | jq '.[0].HostConfig.CapDrop'` → `ALL`.
4. `docker exec <ctr> id` → uid no-root donde aplica.
5. `docker diff <ctr>` tras operación → rootfs sin escrituras no
   declaradas.

## Evidencias

- `infra/docker/compose/*.yml` — `cap_drop`, `security_opt`, `user`,
  `read_only`, `tmpfs`, `pids_limit` por servicio.
- `infra/docker/config/security-exceptions.json` — excepciones con
  motivo y owner.
- `tests/architecture/test_compose_hardening.py` — gate automatizado.
- `docs/evidence/security/` — reportes de escaneos.

## Excepciones

Las excepciones (`cap_drop`, rootfs RW, healthchecks distroless) están
registradas en `security-exceptions.json` con motivo técnico — nunca
implícitas. Servicios que necesitan caps (docker-socket-proxy,
netns-guardian, api-egress-guard) las tienen justificadas por función.

## Limitaciones

- Hardening de contenedor ≠ hardening de imagen: la imagen puede tener
  CVEs — `IMG-INV-001` cubre procedencia, no contenido.
- `read_only rootfs` al ~70% — los stores RW (dbs/JVM) son excepción
  por diseño; tmpfs cubre lo efímero.
- Sin gVisor/Kata — el aislamiento es el de Docker estándar.
- El socket-proxy limita el API de Docker pero sigue siendo superficie
  de confianza — mitigado por `cap_drop` + red segmentada.

## Controles relacionados

- `IMG-INV-001` — inventario de imágenes (digest pinning).
- `SEC-INV-001` — secretos inyectados por `_FILE`.
- `WEB-HARD-001` — hardening del edge que corre en contenedor.

## Referencias

- `infra/docker/compose/docker-compose*.yml`
- `infra/docker/config/security-exceptions.json`
- `tests/architecture/test_compose_hardening.py`
- `docs/45-eval-residual-hardening.md`, `docs/64-eval-residual-hardening-cis-80053.md`