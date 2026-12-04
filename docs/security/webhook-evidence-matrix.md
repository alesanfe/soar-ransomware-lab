---
id: SEC-WEBHOOK-EVIDENCE-MATRIX
title: "Webhook security — evidence matrix (backlog 9.5)"
description: "Matriz de evidencia de seguridad del webhook de Shuffle: autenticación, replay y validación."
type: reference
subtype: security
audience: [reviewer, maintainer]
owner: security-team
status: active
criticality: critical
language: es
created: 2026-11-12
last_reviewed: 2026-12-02
next_review: 2027-03-02
review_cycle_days: 90
related: [ADR-0016, DOC-16-FORMAL-AUDIT-ISO25040, SEC-README, SEC-ASVS-L2-MAPPING, SEC-IMAGE-SIGNING, SEC-SSO-OVERLAY, ADR-0003, SEC-INV-001]
tags: [reference, security, webhook, shuffle, evidence]
---

# Webhook security — evidence matrix (backlog 9.5)

> Matriz de evidencia del endpoint de webhook que recibe alertas del
> simulador/SIEM y las enruta al workflow de Shuffle. Las decisiones
> de diseño están en `docs/adr/0016-webhook-security-backlog.md`;
> aquí se documenta la **evidencia verificable** de cada control.

## Índice

- [Propósito](#propósito)
- [Matriz de evidencia](#matriz-de-evidencia)
- [Controles implementados](#controles-implementados)
- [Verificación](#verificación)
- [Limitaciones honestas](#limitaciones-honestas)
- [Referencias](#referencias)

## Propósito

Demostrar que el webhook de ingesta de alertas está protegido contra
suplantación, replay y procesamiento duplicado — el punto de entrada
de todo el pipeline SOAR.

## Matriz de evidencia

| Control | Implementación | Evidencia |
|---|---|---|
| Firma HMAC | `webhook_signing.py` — firma del payload con secret compartido | `src/soar_lab/security/webhook_signing.py`, tests `test_webhook_*` |
| Anti-replay | timestamp + nonce en la firma; ventana de validez | tests de firma expirada/reutilizada |
| Delivery vs processing | `CONTRACT-004` — el webhook confirma recepción, el procesamiento es asíncrono vía admission queue | `docs/adr/0016`, tests de cola |
| Idempotencia | fingerprint de contenido (ADR-0003) — SET NX atómico | `test_atomic_idempotency` |
| Least-privilege | service tokens por rol (AUTH-001/002) | `docs/rbac-matrix.md` |
| Rate limiting | `edge_hook` zone 20r/s en nginx + limiter app | `nginx.conf` L63, tests rate-limit |
| Validación de payload | Pydantic models estrictos en `routes_ingest` | `src/soar_lab/interfaces/api/routes_ingest.py` |
| Sanitización | `PayloadSanitizer` antes de persistir | `src/soar_lab/security/sanitization.py` |

## Controles implementados

- **HMAC-001**: firma simétrica del body — el receptor verifica antes
  de aceptar; secreto en `.env.full`/`runtime/secrets` (ver
  `SEC-INV-001`).
- **CONTRACT-001**: contrato de severidad canónico (0..4 + nombres) —
  tabla única `domain/severity.py`.
- **CONTRACT-004**: separación delivery/processing — el webhook
  devuelve 202 y encola; el worker procesa. Evita timeouts y
  reprocesamiento en reintentos.
- **ADMISSION-001B**: atomicidad por compensación (no Outbox) —
  decisión registrada en ADR-0016 D5.
- **DOS-003 / WORKER-003**: tabla fail-safe vs fail-open explícita.

## Verificación

1. `pytest tests/unit/security/ tests/integration/test_contract_compliance.py`
   → firma, replay, idempotencia.
2. `curl -X POST https://soar.local/api/ingest/webhook` sin firma →
   `401/403`.
3. `curl` con firma válida pero timestamp viejo → rechazado.
4. Misma alerta dos veces → un solo caso/procesamiento (fingerprint).
5. `make simulate-malicious` → alerta llega firmada y se procesa.

## Limitaciones honestas

- El secreto HMAC es simétrico y único — no hay rotación automática
  (procedimiento manual en `SEC-INV-001` §ROT-001).
- El webhook confía en la red interna para el transporte; la firma
  cubre integridad/autenticidad del payload, no confidencialidad
  (eso lo da TLS del edge — ver `WEB-HARD-001`).
- No hay mTLS webhook↔Shuffle — la autenticación es por firma + token.

## Referencias

- `docs/adr/0016-webhook-security-backlog.md` — decisiones D1-D6.
- `src/soar_lab/security/webhook_signing.py`
- `src/soar_lab/interfaces/api/routes_ingest.py`
- `docs/security/sso-overlay.md`, `docs/rbac-matrix.md`
- `docs/16-formal-audit-iso25040.md`