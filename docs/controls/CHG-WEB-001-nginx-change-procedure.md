---
id: CHG-WEB-001
title: "CHG-WEB-001 — Procedimiento de cambio del edge"
description: "Procedimiento de cambio controlado para la configuración del edge nginx."
type: how-to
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
related: [WEB-HARD-001, CTRL-MAP-001, SEC-CERT-001, CTL-README, BCK-001, CTR-HARD-001, IMG-INV-001, LOG-001]
tags: [how-to, control, nginx, change-management, controls]
---

# CHG-WEB-001 — Procedimiento de cambio del edge

> Todo cambio en la configuración del edge nginx
> (`infra/docker/config/nginx/*.conf`, `nginx.conf.tmpl`) sigue este
> procedimiento. El edge es el único punto de entrada TLS — un cambio
> erróneo deja el sistema inaccesible o expone servicios internos.

## Índice

- [Propósito](#propósito)
- [Clasificación del cambio](#clasificación-del-cambio)
- [Precondiciones](#precondiciones)
- [Procedimiento](#procedimiento)
- [Validación](#validación)
- [Rollback](#rollback)
- [Evidencias a conservar](#evidencias-a-conservar)
- [Excepciones](#excepciones)
- [Controles relacionados](#controles-relacionados)
- [Referencias](#referencias)

## Propósito

Garantizar que los cambios del edge sean revisables, reversibles y no
reduzcan el hardening establecido en `WEB-HARD-001`.

## Clasificación del cambio

| Tipo | Ejemplo | Revisión requerida |
|---|---|---|
| Trivial | fix de typo en comentario | Self + `nginx -t` |
| Estándar | nuevo `location` con upstream existente | Checklist `WEB-HARD-001` completo |
| Sensible | nuevo `server`, TLS, rate-limit, auth | Revisión de `security-team` + PR explícito |
| Emergencia | hotfix en producción | Post-cambio obligatorio + ADR si persiste |

## Precondiciones

- [ ] Backup de la config actual: `cp -r infra/docker/config/nginx
      runtime/backups/nginx-$(date +%Y%m%d-%H%M)/`
- [ ] `git status` limpio o cambios identificados (no pisar trabajo ajeno).
- [ ] Checklist `WEB-HARD-001` impreso/referenciado para `location` nuevos.
- [ ] Ventana de cambio acordada si afecta disponibilidad.

## Procedimiento

1. **Editar** el `.conf`/`.tmpl` correspondiente en
   `infra/docker/config/nginx/`.
2. **Validar sintaxis** antes de aplicar:
   `docker exec soar_nginx nginx -t` tras copiar, o
   `docker run --rm -v $(pwd)/infra/docker/config/nginx/nginx.conf:/etc/nginx/nginx.conf:ro nginx:1.27-alpine nginx -t`.
3. **Revisar contra checklist** `WEB-HARD-001` si hay `server`/`location`
   nuevos (TLS, headers, rate-limit, body-size, request-id, logs).
4. **Aplicar**: `docker exec soar_nginx nginx -s reload` (zero-downtime)
   o `make restart` del servicio edge si el reload no aplica.
5. **Verificar** con la batería de `WEB-HARD-001 §Verificación`.
6. **Commit** con mensaje que referencie el motivo del cambio.

## Validación

- `nginx -t` → `syntax is ok` / `test is successful`.
- `curl -sI https://soar.local/` → 200/301 + cabeceras de seguridad.
- `curl -s http://soar.local/` → 301 a HTTPS.
- Smoke de upstreams afectados (docs-site, webmgmt, API).
- `docker logs soar_nginx --tail 50` → sin `emerg`/`alert`.

## Rollback

1. Restaurar el `.conf` desde el backup del paso de precondiciones.
2. `nginx -t` → reload.
3. Si el contenedor quedó roto: `docker compose up -d --force-recreate
   nginx` con la config anterior (bind-mount).
4. Verificar con la misma batería de validación.

## Evidencias a conservar

- Diff del cambio (git).
- Salida de `nginx -t` y de la batería de verificación.
- Si es cambio sensible: nota en el PR describiendo clasificación y
  checklist aplicado.

## Excepciones

- Cambios de emergencia pueden omitir la ventana de cambio, **nunca**
  el `nginx -t` ni el rollback preparado.
- Excepciones al checklist `WEB-HARD-001` requieren entrada en
  `security-exceptions.json` con motivo y expiración.

## Controles relacionados

- `WEB-HARD-001` — estándar que todo cambio debe cumplir.
- `CTRL-MAP-001` — matriz normativa que el cambio puede afectar.
- `SEC-CERT-001` — si el cambio toca TLS/certificados.

## Referencias

- `infra/docker/config/nginx/nginx.conf`
- `docs/controls/WEB-HARD-001-nginx-hardening-standard.md`
- `docs/runbooks/shuffle-stale.md` (runbook relacionado del edge)