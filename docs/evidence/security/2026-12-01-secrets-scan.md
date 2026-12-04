---
id: EVD-SECURITY-2026-12-01-SECRETS-SCAN
title: "Security Evidence — 2026-12-01"
description: "Escaneo completo (`repo` + `logs` + `images`) ejecutado el 2026-12-01"
type: reference
subtype: evidence
audience: [reviewer]
owner: ops-team
status: active
criticality: low
language: es
created: 2026-08-25
last_reviewed: 2026-12-02
next_review: 2028-12-01
review_cycle_days: 730
related: [EVD-README, EVD-SECURITY-2026-11-17-SUPPLY-CHAIN, SEC-WEBHOOK-EVIDENCE-MATRIX, DOC-52-EVAL-API-ASVS, ADR-0016, EVD-ATOMIC-ATTACK-COVERAGE, EVD-DR-2026-11-17-DRILL-REPORT, EVD-MUTATION-README]
tags: [reference, evidence]
---

# Security Evidence — 2026-12-01

## Índice

- [scan-secrets — estado tras campaña E2E](#scan-secrets--estado-tras-campaña-e2e)
  - [repo — 0 findings](#repo--0-findings)
  - [images — 0 findings](#images--0-findings)
  - [logs — 3 findings en `soar_misp` (riesgo aceptado, lab-only)](#logs--3-findings-en-soar_misp-riesgo-aceptado-lab-only)
- [pip-audit — 0 vulnerabilidades](#pip-audit--0-vulnerabilidades)
- [Pendiente](#pendiente)

## scan-secrets — estado tras campaña E2E

Escaneo completo (`repo` + `logs` + `images`) ejecutado el 2026-12-01
durante la validación final de la campaña `e2e-20261130-164929-4184cb67`.

### repo — 0 findings

Tras eliminar el artefacto renderizado `es_index_script.py` (fichero no
trackeado generado por un workflow que incrustaba `SECRETS_SERVICE_TOKEN`
de `.env.full`), el escaneo del árbol trackeado reporta
`repo scan: 0 potential secret(s)`.

### images — 0 findings

`images scan: 0 leaked value(s) across 9 images` — ninguna imagen
`soar*`/`shuffle*` local contiene valores secretos en capas ENV.

### logs — 3 findings en `soar_misp` (riesgo aceptado, lab-only)

El contenedor `soar_misp` emite a stdout valores sensibles durante su
bootstrap (entrypoint de MISP "enforcing config" + cambio de password de
admin):

- `REDIS_PASSWORD` (`.env.full:114`) — repetido en
  `session.save_path`/`redis_password` en cada arranque.
- `MISP_ADMIN_PASSWORD` (`.env.full:128`) — logueado por el script de
  bootstrap (`... setting admin password to '...'`).

**Evaluación de riesgo:**

- Los valores son credenciales **de laboratorio** definidas en
  `.env.full` (gitignored) y `.env.container`; nunca se han commiteado.
- MISP, Redis y el resto de servicios viven en la red interna de Docker
  Compose — no hay exposición a redes externas.
- El leak es un artefacto del entrypoint upstream de MISP (imagen
  `coolacid/misp-docker`), que loguea su configuración efectiva; no es
  un defecto del código del laboratorio.
- Los logs de contenedor no se persisten fuera del host de desarrollo;
  Promtail/Loki no indexa stdout de `soar_misp` con retención larga.

**Decisión:** riesgo **aceptado** para el laboratorio. Rotar las
credenciales ahora invalidaría la configuración en vivo del stack a
mitad de campaña E2E sin beneficio real (secretos ya confinados al
entorno local). La remediación correcta es upstream (suprimir el echo en
el entrypoint de MISP) o un pipeline de redacción en Promtail si el stack
se expone fuera del laboratorio — queda registrado como limitación
conocida en el risk register.

**Acción derivada:** los hallazgos quedan registrados aquí como evidencia
de que el escaneo se ejecutó y fue analizado; `scan_secrets.py` sigue
reportando los 3 findings de logs mientras el contenedor `soar_misp`
mantenga su comportamiento actual — es un positivo conocido, no un
regresión.

## pip-audit — 0 vulnerabilidades

- `reports/security/pip-audit-lock.json`: 57 dependencias del lock,
  0 vulnerabilidades.
- `reports/security/pip-audit-env.json`: 161 dependencias del entorno
  runtime (generado <24h, montado en `soar_api`), 0 vulnerabilidades.

## Pendiente

- Trivy (imágenes): escaneo bloqueado por auth de Docker Hub en el host
  (`unauthorized` incluso para `hello-world`). Los informes Trivy
  existentes son de 2026-11-07/09 (`reports/trivy-*.json`) — stale.
  Re-ejecutar `make` target de imagen-escan cuando Docker Hub vuelva a
  estar accesible; mientras tanto, `sbom-environment.json` (721
  componentes CycloneDX) cubre el inventario de paquetes Python.