---
id: DOC-67-EVAL-PKI-CRL-RENEWAL-ZERO-RESIDUAL
title: "67 — Evaluación: PKI a residual cero (CRL + auto-renewal + edad de secretos)"
description: "**Fecha**: 2026-11-13 · **Alcance**: eliminación de los tres residuales PKI documentados: sin CRL/revocación, sin auto-renovación de leafs y sin alerta de edad de secretos. **Veredicto**: residuales eliminados — ciclo de renovación…"
type: explanation
subtype: evaluation
audience: [reviewer, maintainer]
owner: eval-team
status: active
criticality: medium
language: es
created: 2026-08-25
last_reviewed: 2026-12-02
next_review: 2027-12-02
review_cycle_days: 365
related: [DOC-INDEX, DOC-65-EVAL-BACKUP-DR-ZERO-RESIDUAL, DOC-66-EVAL-PERIMETER-EGRESS-ZERO-RESIDUAL, DOC-38-EVAL-PKI-SECRETS, DOC-45-EVAL-RESIDUAL-HARDENING, DOC-58-EVAL-PKI-SECRETS-80057-OWASP, DOC-64-EVAL-RESIDUAL-HARDENING-CIS-80053, DOC-68-EVAL-CI-IDS-SIGMA-ZERO-RESIDUAL]
tags: [explanation, evaluation]
---

# 67 — Evaluación: PKI a residual cero (CRL + auto-renewal + edad de secretos)

> **Fecha**: 2026-11-13 · **Alcance**: eliminación de los tres residuales
> PKI documentados: sin CRL/revocación, sin auto-renovación de leafs y
> sin alerta de edad de secretos. **Veredicto**: residuales eliminados —
> ciclo de renovación verificado end-to-end en vivo.

## Índice

- [1. Resumen](#1-resumen)
- [2. Controles implementados](#2-controles-implementados)
- [3. Postura de seguridad del renewer](#3-postura-de-seguridad-del-renewer)
- [4. Defectos encontrados en vivo](#4-defectos-encontrados-en-vivo)
- [5. Gates (8 nuevos en `test_pki_secrets.py` → 26 total)](#5-gates-8-nuevos-en-test_pki_secretspy--26-total)
- [6. Residuales](#6-residuales)

## 1. Resumen

La CA del lab emitía leafs de 365 días sin capacidad de revocación ni
renovación automática: expirado el cert, el servicio moría hasta
intervención manual, y una clave comprometida no tenía vía de revocación.
Tampoco existía telemetría de edad de secretos tras una rotación.

Solución desplegada: servicio **`cert-renewer`** (mismo patrón que
backup-agent) + base de datos CA (`ca-db/`) + `crl.pem` + script de
revocación + estado de rotación consumido por alerta Loki.

## 2. Controles implementados

| ID | Control | Implementación | Evidencia live |
|----|---------|----------------|----------------|
| PKI-ZERO-001 | **Auto-renewal** | `cert-renewer` (alpine+openssl+curl): loop diario — si un leaf queda `< RENEW_BEFORE_DAYS` (30d), lo re-emite bajo la CA preservando SANs, reemplazo atómico (`*.crt.new`→`mv`), luego `POST /containers/<svc>/restart` vía docker-socket-proxy | `RENEWING taxii → CERT_RENEWED → RESTARTED soar_taxii` — nuevo serial verificado vs CA |
| PKI-ZERO-002 | **CRL** | `ca-db/` (index.txt+crlnumber+serial+ca.cnf) + `crl.pem` en el dir compartido de certs (disponible en cada contenedor bajo `/opt/certs/crl.pem`); refresco automático a medio TTL; leafs nuevos llevan `crlDistributionPoints` | `crl.pem` emitida por la CA lab, `Next Update +30d` |
| PKI-ZERO-003 | **Revocación** | `scripts/maintenance/revoke_cert.sh <cert> [reason]` — `openssl ca -revoke` + regen de `crl.pem` | script gateado |
| PKI-ZERO-004 | **Secret-age alerting** | `rotate_secrets.py` escribe `runtime/secrets/rotation_state.json` (solo `OK` refresca edad); renewer emite `SECRET_AGE_ALERT <var> age=Nd` pasados `SECRET_MAX_AGE_DAYS` (90d) → promtail → Loki → regla `soar_secret_age_exceeded` (1h for) | regla cargada en grafana alerting |
| PKI-ZERO-005 | **Guarda anti-corrupción** | el leaf re-emitido debe llevar el MISMO set SAN que el original — un `san_config` malformado nunca reemplaza un cert bueno | gate en `renew_leaf` |

## 3. Postura de seguridad del renewer

El CA-operator es el único contenedor que toca `ca.key` — montado `:ro`
(gate `test_ca_key_never_mounted_into_containers` limita la excepción a
este servicio). Resto de postura idéntica a backup-agent:
`cap_drop:[ALL]`, `no-new-privileges`, rootfs `read_only`, `tmpfs /tmp`,
restart por proxy (POST whitelisted — **sin socket crudo**), healthcheck
sobre `/state/agent.state`, dependabot cubierto.

## 4. Defectos encontrados en vivo

| Defecto | Fix |
|---------|-----|
| EKU/KU extraídos del cert vienen en forma larga ("TLS Web Server Authentication") — inválida en openssl conf | valores server fijados (CERT_MAP es solo leafs server) |
| `substr` off-by-one en `IP Address:` comía el "1" de `127.0.0.1` | offset corregido a 12 + guarda SAN-mismatch añadida |
| `taxii.crt` quedó con SAN `27.0.0.1` tras la primera corrida con bug | re-emitido con SANs correctos, `openssl verify` OK |
| `cert_renewer_state` rompía la cobertura total de backups | declarado EXEMPT (markers efímeros regenerables) |
| dependabot sin cobertura del nuevo dir | entrada añadida |

## 5. Gates (8 nuevos en `test_pki_secrets.py` → 26 total)

renewer declarado+endurecido (proxy, no sock crudo) · cubre los 15
server leafs · re-emite+reinicia · emite SECRET_AGE_ALERT · path CRL en
gen_certs+renewer · revoke real · rotation_state solo-OK · regla de
alerta existe. Regresión: **406/406**.

## 6. Residuales

**Ninguno.** CRL con revocación real, auto-renewal verificado E2E
(renovación real + restart del dueño), telemetría de edad con alerta en
canal existente. Los leafs renuevan a <30d de expiración; los secretos
alertan a >90d.