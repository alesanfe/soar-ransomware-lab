---
id: CTL-README
title: "Controles y evidencias de cumplimiento"
description: "Catálogo de controles del SOAR Ransomware Lab. Cada control documenta propósito, riesgo mitigado, implementación, evidencias, verificación, excepciones y ciclo de revisión. Los runbooks operativos están en `../runbooks/`; la postura de…"
type: reference
subtype: index
audience: [reviewer, maintainer]
owner: security-team
status: active
criticality: medium
language: es
created: 2026-08-25
last_reviewed: 2026-12-02
next_review: 2027-12-02
review_cycle_days: 365
related: [RB-README, SEC-README, WEB-HARD-001, CTR-HARD-001, IMG-INV-001, SEC-INV-001, SEC-CERT-001, BCK-001]
tags: [reference, index, controls]
---

# Controles y evidencias de cumplimiento

> Catálogo de controles del SOAR Ransomware Lab. Cada control documenta
> propósito, riesgo mitigado, implementación, evidencias, verificación,
> excepciones y ciclo de revisión. Los runbooks operativos están en
> [`../runbooks/`](../runbooks/README.md); la postura de seguridad en
> [`../security/`](../security/README.md).

## Índice

- [Controles de hardening](#controles-de-hardening)
- [Controles de secretos y PKI](#controles-de-secretos-y-pki)
- [Controles de datos y operación](#controles-de-datos-y-operación)
- [Controles de cambio y logging](#controles-de-cambio-y-logging)
- [Matrices de cumplimiento](#matrices-de-cumplimiento)
- [Mantenimiento del catálogo](#mantenimiento-del-catálogo)

## Controles de hardening

| Control | Ámbito | Verificación |
|---|---|---|
| [WEB-HARD-001](WEB-HARD-001-nginx-hardening-standard.md) | Estándar de hardening del edge nginx | `nginx -t` + batería de cabeceras/TLS |
| [CTR-HARD-001](CTR-HARD-001-container-hardening-evidence.md) | Hardening de contenedores (caps, rootfs, user) | `test_compose_hardening.py` — 52 checks |
| [IMG-INV-001](IMG-INV-001-image-inventory.md) | Inventario de imágenes y supply chain | `pin_image_digests.py` |

## Controles de secretos y PKI

| Control | Ámbito | Verificación |
|---|---|---|
| [SEC-INV-001](SEC-INV-001-secret-inventory.md) | Inventario y rotación de secretos | `scan_secrets.py` + revisión trimestral |
| [SEC-CERT-001](SEC-CERT-001-certificate-lifecycle.md) | Ciclo de vida de certificados TLS | `/api/v1/config/certs` + probes blackbox |

## Controles de datos y operación

| Control | Ámbito | Verificación |
|---|---|---|
| [BCK-001](BCK-001-backup-matrix.md) | Matriz de backups y restauración | `/backup/validate` + `make drill-obs` |

## Controles de cambio y logging

| Control | Ámbito | Verificación |
|---|---|---|
| [CHG-WEB-001](CHG-WEB-001-nginx-change-procedure.md) | Procedimiento de cambio del edge | `nginx -t` + checklist WEB-HARD-001 |
| [LOG-001](LOG-001-logging-standard.md) | Estándar de logging del edge | access log JSON + Loki |

## Matrices de cumplimiento

| Documento | Marco |
|---|---|
| [CTRL-MAP-001](CTRL-MAP-001-nginx-iso-matrix.md) | ISO 27001 Annex A + CIS Controls v8 (edge nginx) |

## Mantenimiento del catálogo

- Todo control tiene `criticality` + `review_cycle_days` en su front
  matter; los `critical` se revisan cada 90 días.
- Un control sin evidencia verificable no está implementado — la
  sección *Evidencias* es obligatoria.
- Excepciones requieren entrada en `security-exceptions.json` con
  motivo, owner y expiración.