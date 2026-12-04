---
id: SEC-CERT-001
title: "SEC-CERT-001 — Ciclo de vida de certificados"
description: "Ciclo de vida de certificados TLS de la PKI interna: emisión, renovación y revocación."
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
related: [WEB-HARD-001, SEC-INV-001, IMG-INV-001, CTL-README, BCK-001, CHG-WEB-001, CTR-HARD-001, CTRL-MAP-001]
tags: [reference, control, pki, tls, certificates, controls]
---

# SEC-CERT-001 — Ciclo de vida de certificados

> Gestión de la PKI interna del lab: CA propia en
> `infra/docker/config/certs/` generada por `scripts/setup/gen_certs.sh`
> (`make certs`). Todos los servicios TLS usan certs de esta CA.

## Índice

- [Propósito](#propósito)
- [Riesgo mitigado](#riesgo-mitigado)
- [Alcance](#alcance)
- [Emisión](#emisión)
- [Renovación](#renovación)
- [Revocación](#revocación)
- [Responsables](#responsables)
- [Validación post-renovación](#validación-post-renovación)
- [Evidencias](#evidencias)
- [Excepciones](#excepciones)
- [Limitaciones](#limitaciones)
- [Controles relacionados](#controles-relacionados)
- [Referencias](#referencias)

## Propósito

Mantener la PKI interna del lab operativa, con certs vigentes,
SANs correctos y verificación automatizada de expiración.

## Riesgo mitigado

Servicios TLS inaccesibles por cert expirado, handshake failures por
SAN incorrecto, y ausencia de visibilidad sobre la expiración.

## Alcance

Todos los certificados de `infra/docker/config/certs/` y los servidos
por los servicios TLS del stack (edge nginx, MISP, TheHive, Grafana,
Keycloak, oauth2-proxy, Cortex…). La CA del lab es interna — no hay PKI
externa.

## Emisión

- CA interna del lab: `infra/docker/config/certs/` generada por
  `scripts/setup/gen_certs.sh` (`make certs`).
- Cada servicio recibe cert + key con SANs funcionales (ej.
  `soar.local`/`localhost` para el edge, `grafana`, `thehive`, …).
- El bundle `ca-bundle.crt` incluye CAs públicas + la CA del lab para
  verificación externa.
- En Windows, Schannel puede reportar
  `CERT_TRUST_REVOCATION_STATUS_UNKNOWN` con CAs internas offline —
  benigno; verificar con OpenSSL o desde dentro del contenedor.

## Renovación

- Re-emisión manual vía `make certs`; los servicios TLS se recrean
  para montar el cert nuevo (mounts `:ro` en compose).
- Monitorización continua: `GET /api/v1/config/certs` expone
  `days_left` + severity (30/15/7 días) por cert montado en el API.
- Prometheus: `probe_ssl_earliest_cert_expiry{nginx:443}` + alertas
  `obs_cert_expiry_*` ya provisionadas en Grafana.
- Hay un servicio `cert-renewer` en el stack para automatización
  parcial.

## Revocación

- CA interna sin OCSP/CRL distribuido: la revocación efectiva es
  **rotación** — se regenera el cert y se recrean los servicios que lo
  montan. Documentado como limitación aceptada (lab, sin PKI externa).

## Responsables

- Emisión/rotación: operador del lab (`make certs`).
- Verificación post-renovación: `make health` + `/api/v1/config/certs`
  + probes TLS de Prometheus.
- Alertas de expiración: dashboards Grafana `obs_cert_expiry_*`.

## Validación post-renovación

1. `openssl x509 -in <cert> -noout -dates -subject -ext subjectAltName`
2. `curl --cacert ca.crt https://soar.local/` → handshake OK.
3. Prometheus targets `blackbox-tls` → `probe_success == 1` para todos
   los targets.

## Evidencias

- `infra/docker/config/certs/` — CA + certs emitidos.
- `GET /api/v1/config/certs` — estado de expiración en vivo.
- Dashboards Grafana de expiración de certs.
- `docs/evidence/security/` — evidencia de escaneos y validaciones.

## Excepciones

- Servicios internos en HTTP plano dentro de la red Docker (el TLS
  termina en el edge) — diseño deliberado del segmento interno.
- `CERT_TRUST_REVOCATION_STATUS_UNKNOWN` en Windows/Schannel — benigno
  con CA interna offline.

## Limitaciones

- Sin OCSP/CRL — la revocación es solo por rotación.
- La CA del lab es autofirmada — los clientes deben confiar en
  `ca-bundle.crt`; no apta para producción externa.
- Renovación no 100% automática — depende de `make certs` + recreate.

## Controles relacionados

- `WEB-HARD-001` — el edge que termina TLS.
- `SEC-INV-001` — las keys de los certs se gestionan como secretos.
- `IMG-INV-001` — las imágenes que sirven TLS.

## Referencias

- `scripts/setup/gen_certs.sh` (`make certs`)
- `infra/docker/config/certs/`
- `docs/38-eval-pki-secrets.md`, `docs/58-eval-pki-secrets-80057-owasp.md`
- `docs/67-eval-pki-crl-renewal-zero-residual.md`