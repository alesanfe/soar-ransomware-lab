---
id: IMG-INV-001
title: "IMG-INV-001 — Inventario de imágenes (supply chain)"
description: "Inventario de imágenes Docker utilizadas por el stack y su estado de hardening."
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
related: [CTR-HARD-001, SEC-CERT-001, CTL-README, BCK-001, CHG-WEB-001, CTRL-MAP-001, LOG-001, SEC-INV-001]
tags: [reference, control, supply-chain, docker, controls]
---

# IMG-INV-001 — Inventario de imágenes (supply chain)

> Inventario canónico de imágenes del stack. Estado verificado en la
> campaña 2026-12-01: **26 imágenes declaradas en compose, ~36 refs
> externas con digest pinning**. Las imágenes `soar-*` son builds
> locales del repo; las externas se pinean por `@sha256:` en los
> compose files.

## Índice

- [Propósito](#propósito)
- [Riesgo mitigado](#riesgo-mitigado)
- [Clasificación](#clasificación)
- [Imágenes externas (digest-pinned)](#imágenes-externas-digest-pinned)
- [Imágenes locales del proyecto](#imágenes-locales-del-proyecto)
- [Verificación](#verificación)
- [Excepciones](#excepciones)
- [Limitaciones](#limitaciones)
- [Controles relacionados](#controles-relacionados)
- [Referencias](#referencias)

## Propósito

Tener un inventario verificable de qué imágenes ejecuta el sistema, de
dónde vienen y cómo se garantiza su integridad (digest pinning, builds
locales reproducibles).

## Riesgo mitigado

Supply-chain: sustitución de imágenes upstream, ejecución de tags
flotantes (`latest`), builds no reproducibles, y deriva de versiones no
documentadas.

## Clasificación

| Clase | Política |
|---|---|
| Externa pineada | `image: repo/name:tag@sha256:…` — digest inmutable |
| Build local `soar-*` | Dockerfile del repo, versión `1.0.0`/`3.2.0-1` |
| Base de datos embebida | TheHive 5.7.8-1 (BerkeleyJE+Lucene, sin ES externo) |

## Imágenes externas (digest-pinned)

| Imagen | Tag | Digest |
|---|---|---|
| `nginx` | 1.27-alpine | `sha256:65645c7b…` |
| `nginx/nginx-prometheus-exporter` | 1.4.2 | `sha256:6edfb73a…` |
| `redis` | 7-alpine | `sha256:8da19c73…` |
| `oliver006/redis_exporter` | v1.66.0 | `sha256:d98e6db8…` |
| `opensearchproject/opensearch` | 2.10.0 | `sha256:c8f3ebd2…` |
| `opensearchproject/opensearch-dashboards` | 2.10.0 | `sha256:485a0019…` |
| `docker.elastic.co/elasticsearch/elasticsearch` | 7.10.2 | `sha256:d528cec8…` |
| `ghcr.io/misp/misp-docker/misp-core` | v2.5.44 | `sha256:0eaa4e42…` |
| `ghcr.io/misp/misp-docker/misp-modules` | v3.0.9 | `sha256:99572d20…` |
| `mariadb` | 10.11 | `sha256:d769e379…` |
| `tenzir/tenzir` | v6.8.1 | `sha256:552be0c8…` |
| `jasonish/suricata` | 7.0.17 | `sha256:6f915ca6…` |
| `strangebee/thehive` | 5.7.8-1 | `sha256:0f0a3066…` |
| `ghcr.io/shuffle/shuffle-backend` | 2.2.1 | `sha256:0cc1775e…` |
| `ghcr.io/shuffle/shuffle-frontend` | 2.2.1 | `sha256:0561dd42…` |
| `ghcr.io/shuffle/shuffle-orborus` | 2.2.1-patched | build local |
| `quay.io/keycloak/keycloak` | 26.0 | `sha256:09a381c7…` |
| `quay.io/oauth2-proxy/oauth2-proxy` | v7.7.1 | `sha256:f6a4aa83…` |
| `docker.elastic.co/beats` (filebeat/metricbeat) | según compose | digest en compose |
| `nicolaka/netshoot` | v0.14 | `sha256:7f08c4af…` |
| `tecnativa/docker-socket-proxy` | v0.4.1 | `sha256:3400c429…` |
| `python` | 3.11-slim | `sha256:07d48240…` |

> Lista completa y canónica: `grep -rh "image:" infra/docker/compose/*.yml`.
> El digest completo (no truncado) vive en los compose files — esta tabla
> es el índice legible.

## Imágenes locales del proyecto

| Imagen | Build | Propósito |
|---|---|---|
| `soar-api` | `apps/api/Dockerfile` | API FastAPI hexagonal |
| `soar-backup-agent` | `infra/docker/` | backups tar+sha256 |
| `soar-cert-renewer` | `infra/docker/` | renovación de certs |
| `soar-cortex` | `infra/docker/cortex*` | Cortex con analyzers parcheados |
| `soar-network-watcher` | `infra/docker/` | GET-only `/api/connections` |
| `soar-docs-site` | `apps/docs-site/Dockerfile` | Docusaurus estático |
| `soar-web-management` | `apps/web-management` | consola de operación |
| `soar-*-exporter` | según servicio | exporters Prometheus |

## Verificación

1. `grep -rh "image:" infra/docker/compose/*.yml | grep -v sha256`
   → solo builds locales y `${VAR}` sin default externo.
2. `scripts/ci/pin_image_digests.py` — gate que exige digest en refs
   externas.
3. `docker images --digests` en el host — comparar con compose.
4. `docker scout`/`trivy` sobre imágenes críticas (opcional, on-demand).

## Excepciones

- `ghcr.io/shuffle/shuffle-orborus:2.2.1-patched` — tag de build local
  (parche del proyecto); excepción registrada hasta que se publique con
  digest propio.
- Imágenes `soar-*` no llevan digest (son builds del propio repo).

## Limitaciones

- Pinning por digest garantiza integridad de la imagen, no ausencia de
  vulnerabilidades — el escaneo de secretos es `scan_secrets.py`, la
  evaluación SLSA/SSDF en `docs/51-eval-supply-chain-slsa-ssdf.md`.
- No hay firma de imágenes (cosign) — limitación aceptada en lab;
  `docs/security/image-signing.md` documenta el diseño preparado.
- La actualización de digests es manual vía `pin_image_digests.py`.

## Controles relacionados

- `CTR-HARD-001` — hardening de contenedores (capabilities, rootfs).
- `SEC-CERT-001` — certificados TLS de la PKI interna.
- `SEC-INV-001` — inventario de secretos.

## Referencias

- `infra/docker/compose/*.yml`
- `scripts/ci/pin_image_digests.py`
- `docs/51-eval-supply-chain-slsa-ssdf.md`
- `docs/security/image-signing.md`