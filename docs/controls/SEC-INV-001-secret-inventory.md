---
id: SEC-INV-001
title: "SEC-INV-001 — Inventario de secretos"
description: "Inventario de secretos del sistema y su política de rotación. Principio: **ningún secreto en código ni en imágenes** — `.env.full` gitignored, `*_FILE` mounts, generación reproducible."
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
related: [SEC-CERT-001, IMG-INV-001, BCK-001, CTL-README, CHG-WEB-001, CTR-HARD-001, CTRL-MAP-001, LOG-001]
tags: [reference, control, secrets, security, controls]
---

# SEC-INV-001 — Inventario de secretos

> Inventario de secretos del sistema y su política de rotación.
> Principio: **ningún secreto en código ni en imágenes** — `.env.full`
> gitignored, `*_FILE` mounts, generación reproducible.

## Índice

- [Propósito](#propósito)
- [Riesgo mitigado](#riesgo-mitigado)
- [Alcance](#alcance)
- [Inventario por tipo](#inventario-por-tipo)
- [Política de rotación (ROT-001)](#política-de-rotación-rot-001)
- [Verificación](#verificación)
- [Evidencias](#evidencias)
- [Excepciones](#excepciones)
- [Límites honestos](#límites-honestos)
- [Controles relacionados](#controles-relacionados)
- [Referencias](#referencias)

## Propósito

Tener visibilidad de dónde vive cada secreto, cómo se inyecta en los
servicios y cómo se rota sin downtime.

## Riesgo mitigado

Secretos hardcodeados en código/imágenes, rotación manual propensa a
errores, y ausencia de inventario para auditoría.

## Alcance

Todos los secretos del stack: credenciales de `.env.full`, API keys de
integraciones (TheHive, Cortex, Shuffle), passwords de bases de datos,
keys JWT, y material TLS de la PKI interna.

## Inventario por tipo

| Tipo | Ubicación | Inyección | Rotación |
|---|---|---|---|
| Credenciales base | `.env.full` (gitignored) | `docker-compose` env vars | Editar `.env.full` + recreate |
| Secretos en archivos | `runtime/secrets/*_FILE` | mounts `:ro` + `*_FILE` env | `gen_secret_files.py` + recreate |
| API keys integraciones | `.env.full` / `init_thehive.py` | env vars | Scripts idempotentes |
| JWT signing | `.env.full` (`JWT_SECRET`) | env var | regenerar + recreate API |
| TLS keys | `infra/docker/config/certs/` | mounts `:ro` | `make certs` (ver SEC-CERT-001) |
| DB passwords | `.env.full` → mariadb/opensearch | env vars | recreate del servicio |

## Política de rotación (ROT-001)

- **Trigger**: compromiso sospechado, salida de personal, o 90 días.
- **Procedimiento**: actualizar `.env.full` →
  `python scripts/setup/gen_secret_files.py` →
  `docker compose up -d <servicio>`; API keys de integraciones vía
  `init_thehive.py`/`reset_cortex.py` (idempotentes).
- **TLS**: `make certs` regenera la CA del lab; verificación
  post-rotación con `/api/v1/config/certs` + probes `blackbox-tls`
  (alertas <30d/<7d).

## Verificación

1. `python scripts/quality/scan_secrets.py` → cero secretos en repo.
2. `grep -rn "password\|secret\|token" src/ infra/docker/config/`
   → solo referencias a variables, nunca literales.
3. `docker exec soar_api env | grep -i secret` → valores vía `_FILE`
   o env, no hardcodeados.
4. `.gitignore` cubre `.env.full`, `runtime/secrets/`, `certs/*.key`.

## Evidencias

- `.env.full` (local, no versionado) + `.env.example` (plantilla).
- `runtime/secrets/*_FILE` generados.
- `scripts/setup/gen_secret_files.py` — generación reproducible.
- `scripts/quality/scan_secrets.py` — gate CI anti-secretos.
- `docs/evidence/security/2026-12-01-secrets-scan.md` — escaneo fechado.

## Excepciones

- Secretos de desarrollo/test en `.env.testing` — documentados, no
  producción.
- Los placeholders de token estático (p. ej. el literal baneado por
  `docs_quality.py`) nunca deben aparecer en docs — no usar ejemplos que
  parezcan secretos reales.

## Límites honestos

Los `*_FILE` solo existen donde la imagen upstream lo soporta. Un
backend Vault/SOPS queda preparado por `SecretProvider` (port +
`LocalSecretProvider`) pero **no está desplegado** — la rotación es
manual vía `.env.full` + recreate. No hay gestión centralizada de
secretos (limitación aceptada en lab de un solo operador).

## Controles relacionados

- `SEC-CERT-001` — ciclo de vida de los certificados TLS.
- `IMG-INV-001` — las imágenes no deben contener secretos baked-in.
- `CTR-HARD-001` — hardening que reduce la superficie de secretos.

## Referencias

- `.env.example`, `.env.full` (local), `scripts/setup/gen_secret_files.py`
- `scripts/quality/scan_secrets.py`
- `docs/38-eval-pki-secrets.md`, `docs/58-eval-pki-secrets-80057-owasp.md`
- `docs/security/image-signing.md`