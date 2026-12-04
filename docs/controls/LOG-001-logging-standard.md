---
id: LOG-001
title: "LOG-001 — Estándar de logging (edge)"
description: "Estándar de logging del proyecto: formato, niveles, retención y pipelines de ingesta."
type: reference
subtype: control
audience: [reviewer, maintainer]
owner: ops-team
status: active
criticality: critical
language: es
created: 2026-08-25
last_reviewed: 2026-12-02
next_review: 2027-03-02
review_cycle_days: 90
related: [WEB-HARD-001, CTR-HARD-001, CTL-README, BCK-001, CHG-WEB-001, CTRL-MAP-001, IMG-INV-001, SEC-CERT-001]
tags: [reference, control, logging, observability, controls]
---

# LOG-001 — Estándar de logging (edge)

> Estándar de logging del edge nginx y su ingesta en la plataforma de
> observabilidad. Todo acceso al edge debe ser JSON estructurado con
> `request_id` para correlación edge↔app.

## Índice

- [Propósito](#propósito)
- [Riesgo mitigado](#riesgo-mitigado)
- [Formato](#formato)
- [Retención](#retención)
- [Integridad](#integridad)
- [Acceso](#acceso)
- [Borrado](#borrado)
- [Verificación](#verificación)
- [Excepciones](#excepciones)
- [Controles relacionados](#controles-relacionados)
- [Referencias](#referencias)

## Propósito

Garantizar logs de acceso estructurados, correlacionables y con
retención definida — base de la auditoría y la detección.

## Riesgo mitigado

Pérdida de evidencia de acceso, imposible correlación edge↔aplicación,
logs no estructurados no consultables, y retención ilimitada que infla
almacenamiento.

## Formato

- Access logs nginx en JSON (`log_format json escape=json`) en edge y
  `shuffle-backend-tls`.
- Campos obligatorios: `time`, `remote_addr`, `request`, `status`,
  `bytes_sent`, `request_time`, `upstream_*_time`, `request_id`,
  `xff`, `ua`.
- `request_id` = `$request_id` de nginx, propagado a upstreams vía
  `proxy_set_header X-Request-ID` — correlación edge↔app.
- Errores de upstream y timeouts quedan en `error_log ... warn`.

## Retención

- Driver `json-file`: `max-size 10m`, `max-file 3` por contenedor
  (≈30 MB/servicio).
- Loki: retención según `loki-config.yml`; Promtail redacta secretos
  antes de ingestar (pipeline `replace`).
- Logs de aplicación estructurados vía `StructuredLogger` (JSON).

## Integridad

- Logs inmutables en contenedor (rootfs RO — solo stdout/symlinks).
- Healthchecks y `/nginx-status` con `access_log off` para reducir
  ruido (excepción justificada: endpoint de sondeo).
- Los logs no son editables por el contenedor (sin volumen RW de logs).

## Acceso

- Solo lectura vía `docker logs` (host) y Grafana/Loki (UI) — sin API
  pública de logs.
- RBAC: acceso a dashboards de logs vía SSO/roles existentes.

## Borrado

- Rotación automática por driver `json-file` (max-size/max-file).
- `make clean` limpia artefactos locales de logs.
- Retención Loki definida en su config — los logs expiran por
  período, no por borrado manual.

## Verificación

1. `docker logs soar_nginx --tail 5` → líneas JSON con `request_id`.
2. `curl -s https://soar.local/ | grep request_id` en el access log →
   correlación presente.
3. Loki: query `{job="nginx"}` en Grafana → logs JSON parseables.
4. `docker inspect soar_nginx | grep -A3 LogConfig` → max-size/max-file.

## Excepciones

- `access_log off` en healthchecks y endpoints de sondeo — justificado
  para reducir ruido; registrado aquí.
- Endpoints de alta frecuencia pueden tener sampling en Loki si la
  retención lo requiere (config, no código).

## Controles relacionados

- `WEB-HARD-001` — el edge que emite estos logs.
- `CTR-HARD-001` — rootfs RO que hace los logs inmutables.
- `SEC-INV-001` — Promtail redacta secretos antes de ingestar.

## Referencias

- `infra/docker/config/nginx/nginx.conf` (`log_format json`).
- `infra/docker/config/loki/` — config de retención y pipelines.
- `docs/33-eval-observability.md`, `docs/53-eval-observability-otel-sre.md`.