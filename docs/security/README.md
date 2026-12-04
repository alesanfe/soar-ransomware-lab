---
id: SEC-README
title: "Seguridad — postura y evidencias"
description: "Documentos de seguridad del SOAR Ransomware Lab: mappings a estándares, mecanismos de firma y la evidencia verificable de los controles críticos. Los **controles** (checklists, matrices, procedimientos) viven en `../controls/` — esta…"
type: reference
subtype: index
audience: [maintainer, reviewer]
owner: security-team
status: active
criticality: medium
language: es
created: 2026-08-25
last_reviewed: 2026-12-02
next_review: 2027-12-02
review_cycle_days: 365
related: [CTL-README, SEC-ASVS-L2-MAPPING, SEC-IMAGE-SIGNING, SEC-SSO-OVERLAY, SEC-WEBHOOK-EVIDENCE-MATRIX, DOC-INDEX, WEB-HARD-001, CTRL-MAP-001]
tags: [reference, index, security]
---

# Seguridad — postura y evidencias

> Documentos de seguridad del SOAR Ransomware Lab: mappings a
> estándares, mecanismos de firma y la evidencia verificable de los
> controles críticos. Los **controles** (checklists, matrices,
> procedimientos) viven en [`../controls/`](../controls/README.md) — esta sección
> documenta la **postura** y las **evidencias**.

## Índice

- [Documentos de la sección](#documentos-de-la-sección)
- [Relación con controls/](#relación-con-controls)

## Documentos de la sección

| Documento | Contenido |
|---|---|
| [asvs-l2-mapping.md](asvs-l2-mapping.md) | Mapeo de controles ASVS nivel 2 → implementación → evidencia |
| [image-signing.md](image-signing.md) | Diseño de firma de imágenes (cosign) — estado y preparación |
| [sso-overlay.md](sso-overlay.md) | Overlay SSO: Keycloak + oauth2-proxy en el edge |
| [webhook-evidence-matrix.md](webhook-evidence-matrix.md) | Matriz de evidencia del webhook: HMAC, anti-replay, idempotencia |

## Relación con controls/

| Tema | Control relacionado |
|---|---|
| Hardening edge nginx | `WEB-HARD-001`, `CTRL-MAP-001` |
| Cambio del edge | `CHG-WEB-001` |
| Certificados TLS | `SEC-CERT-001` |
| Inventario de secretos | `SEC-INV-001` |
| Inventario de imágenes | `IMG-INV-001` |
| Hardening de contenedores | `CTR-HARD-001` |
| Matriz de backups | `BCK-001` |
| Estándar de logging | `LOG-001` |

Evaluaciones de seguridad por dominio:
`docs/38-eval-pki-secrets.md`, `docs/46-64` (serie standards-mapping),
`docs/19-threat-model-stride.md`.