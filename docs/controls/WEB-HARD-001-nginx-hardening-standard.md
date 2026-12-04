---
id: WEB-HARD-001
title: "WEB-HARD-001 — Estándar de hardening del edge nginx"
description: "Checklist obligatorio de hardening para server/location nuevos en el edge nginx."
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
related: [CTRL-MAP-001, CHG-WEB-001, SEC-CERT-001, CTR-HARD-001, CTL-README, BCK-001, IMG-INV-001, LOG-001]
tags: [reference, control, nginx, hardening, controls]
---

# WEB-HARD-001 — Estándar de hardening del edge nginx

> Checklist obligatorio: **todo `server` o `location` nuevo en
> `infra/docker/config/nginx/nginx.conf` (o `shuffle-backend-tls.conf`)
> debe cumplir esta lista antes de mergear.** La configuración actual
> (`nginx:1.27-alpine`, 405 líneas) es la referencia de implementación.

## Índice

- [Propósito](#propósito)
- [Riesgo mitigado](#riesgo-mitigado)
- [Alcance](#alcance)
- [Activos afectados](#activos-afectados)
- [Implementación](#implementación)
- [Checklist obligatorio](#checklist-obligatorio)
- [Evidencias](#evidencias)
- [Verificación](#verificación)
- [Pruebas negativas](#pruebas-negativas)
- [Excepciones](#excepciones)
- [Limitaciones](#limitaciones)
- [Frecuencia de revisión](#frecuencia-de-revisión)
- [Controles relacionados](#controles-relacionados)
- [Runbooks relacionados](#runbooks-relacionados)
- [Referencias](#referencias)

## Propósito

Definir el estándar mínimo de hardening del único punto de entrada TLS
del sistema (edge nginx en `:443`) para que ningún `server`/`location`
nuevo reduzca la postura de seguridad existente.

## Riesgo mitigado

Exposición de servicios internos, downgrade TLS, clickjacking,
MIME-sniffing, falta de rate limiting, fuga de información por banners
y cabeceras, y ausencia de política de contenido (CSP).

## Alcance

- `infra/docker/config/nginx/nginx.conf` (edge `soar.local:443`)
- `infra/docker/config/nginx/shuffle-backend-tls.conf`
- `infra/docker/config/shuffle-frontend/nginx.conf.tmpl`

No cubre hardening de contenedores (`CTR-HARD-001`) ni certificados
(`SEC-CERT-001`).

## Activos afectados

Edge nginx (`nginx` service), todos los upstreams publicados a través
del edge (web-management, docs-site, API, Shuffle UI, Grafana,
TheHive…), y los clientes que acceden vía `https://soar.local`.

## Implementación

El estándar está implementado en la configuración viva. Referencias de
líneas en `nginx.conf` (405 líneas, build 2026-12):

- `server_tokens off` (L14) — oculta versión de nginx.
- TLS 1.2/1.3 only, cipher suite ECDHE/DHE-AEAD, `ssl_session_tickets
  off`, HSTS `max-age=31536000; includeSubDomains` (L143-150).
- Redirect 80→443 permanente (L127-128).
- Cabeceras de seguridad globales `add_header ... always` (L85-93):
  X-Frame-Options, X-Content-Type-Options, Referrer-Policy,
  Permissions-Policy, COOP, CORP.
- Rate limiting por zona (L61-67): `edge_api` 30r/s,
  `edge_auth` 10r/m, `edge_hook` 20r/s, `limit_conn` 50, status 429.
- Límites de cuerpo/timeout (L72-76): `client_max_body_size 2m`,
  `client_body_timeout 10s`.
- CSP estricta `default-src 'self'` en `location = /index.html`
  (L174) y cabeceras por-location que sobreescriben las globales.
- `proxy_set_header X-Request-ID $request_id` (L105) — correlación
  edge↔app para trazabilidad.
- `proxy_hide_header Server` (L107).

## Checklist obligatorio

Todo `server`/`location` nuevo debe verificar:

- [ ] `listen 443 ssl` con certificado de `SEC-CERT-001` (nunca HTTP
      plano salvo redirect).
- [ ] TLS ≥1.2, sin `ssl_session_tickets on`, cipher suite AEAD.
- [ ] HSTS y cabeceras de seguridad `always` (o `add_header` propios
      justificados).
- [ ] `location` sensible con `limit_req`/`limit_conn` de la zona
      adecuada (`edge_api`, `edge_auth`, `edge_hook`).
- [ ] `client_max_body_size` adecuado al endpoint (defecto 2m).
- [ ] `access_log` JSON en formato del estándar `LOG-001`; silenciar
      solo healthchecks (`access_log off` justificado).
- [ ] `proxy_set_header X-Request-ID` propagado.
- [ ] Sin `server_tokens on`, sin `autoindex`, sin `alias` sin
      trailing-slash controlado.
- [ ] WebSocket/upgrade solo donde proceda (`map $http_upgrade`).

## Evidencias

- `infra/docker/config/nginx/nginx.conf` — configuración viva.
- `infra/docker/config/nginx/shuffle-backend-tls.conf` — variante TLS
  del backend Shuffle.
- Tests de arquitectura: `tests/architecture/test_frontend_stack.py`,
  `test_docs_product.py` (gates de rutas/nginx en campaña e2e).
- `make health` — healthchecks TLS del edge.

## Verificación

1. `nginx -t` dentro del contenedor (o `docker exec soar_nginx
   nginx -t`) — sintaxis válida.
2. `curl -sI https://soar.local/ | grep -iE 'strict-transport|x-frame|
   content-security'` — cabeceras presentes.
3. `openssl s_client -connect soar.local:443 -tls1_1` → debe fallar
   (solo TLS≥1.2).
4. Rate limit: ráfaga >30r/s a `/api/` → `429`.
5. `docker logs soar_nginx` — access log JSON con `request_id`.

## Pruebas negativas

- Intentar `http://soar.local/api/...` → redirect 301 a HTTPS.
- `curl -k https://soar.local:443 --tls-max 1.1` → handshake rechazado.
- Payload >2m a endpoint sin override → `413`.

## Excepciones

Registradas en `infra/docker/config/security-exceptions.json` cuando
apliquen (ver `CTR-HARD-001`). Excepción = entrada con motivo, owner y
fecha de expiración — nunca implícita.

## Limitaciones

- Hardening a nivel de configuración; la superficie de red la cubre
  `docs/39-eval-network-perimeter-800207-cis.md` y `CTRL-MAP-001`.
- El edge es single-node; HA/active-passive queda fuera del alcance
  del lab.
- Inspección TLS (MITM) deliberadamente ausente — ver decisión en
  `docs/security/` y eval-59.

## Frecuencia de revisión

Cada 90 días (`criticality: critical`) o tras cualquier cambio de
`nginx.conf` — el cambio sigue `CHG-WEB-001`.

## Controles relacionados

- `CTRL-MAP-001` — matriz de este hardening contra ISO/CIS.
- `CHG-WEB-001` — procedimiento de cambio del edge.
- `SEC-CERT-001` — certificados que usa el edge.
- `CTR-HARD-001` — hardening a nivel contenedor.
- `LOG-001` — formato de logs que el edge emite.

## Runbooks relacionados

- `docs/runbooks/shuffle-stale.md` — si el edge/backend Shuffle
  presenta comportamiento anómalo.
- `docs/20-observability-runbooks.md` — diagnóstico de probes TLS.

## Referencias

- `infra/docker/config/nginx/nginx.conf`
- `docs/59-eval-network-perimeter-800207-cis.md`
- `docs/security/asvs-l2-mapping.md`
- OWASP Secure Headers Project; CIS Benchmark nginx.