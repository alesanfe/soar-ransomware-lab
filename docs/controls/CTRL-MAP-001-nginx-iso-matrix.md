---
id: CTRL-MAP-001
title: "CTRL-MAP-001 — Matriz control ↔ configuración (edge nginx)"
description: "Matriz de controles nginx mapeados a ISO 27001/27002 y CIS Benchmarks."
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
related: [WEB-HARD-001, SEC-CERT-001, CTR-HARD-001, CTL-README, BCK-001, CHG-WEB-001, IMG-INV-001, LOG-001]
tags: [reference, control, iso27001, cis, nginx, controls]
---

# CTRL-MAP-001 — Matriz control ↔ configuración (edge nginx)

> Trazabilidad de la configuración del edge nginx hacia ISO/IEC 27001:2022
> Annex A y CIS Controls v8. Cada fila enlaza el requisito normativo con
> la directiva concreta de `infra/docker/config/nginx/nginx.conf` y su
> evidencia verificable. Complementa `WEB-HARD-001` (checklist) y
> `docs/59-eval-network-perimeter-800207-cis.md` (perímetro).

## Índice

- [Propósito](#propósito)
- [Matriz de trazabilidad](#matriz-de-trazabilidad)
- [Cobertura y huecos](#cobertura-y-huecos)
- [Verificación](#verificación)
- [Excepciones](#excepciones)
- [Referencias](#referencias)

## Propósito

Demostrar que cada decisión de hardening del edge responde a un
requisito normativo concreto, y identificar qué requisitos quedan
parcialmente cubiertos o fuera del alcance del lab.

## Matriz de trazabilidad

| Requisito | Directiva nginx.conf | Evidencia |
|---|---|---|
| ISO 27001 A.8.20 (seguridad de redes) / CIS 12.1 | `ssl_protocols TLSv1.2 TLSv1.3`, cipher suite AEAD, `ssl_prefer_server_ciphers on` | `openssl s_client` handshake |
| ISO 27001 A.8.24 (uso de criptografía) | TLS terminado en edge; HSTS `max-age=31536000; includeSubDomains` | `curl -sI` cabecera HSTS |
| ISO 27001 A.8.9 (gestión de configuración) | Config versionada en `infra/docker/config/nginx/`, cambio vía `CHG-WEB-001` | git history + checklist |
| ISO 27001 A.8.16 (monitorización) / CIS 8.11 | Access log JSON con `request_id`, `request_time`, `upstream_*` | Loki/Grafana dashboards |
| ISO 27001 A.8.21 (seguridad servicios de red) | `limit_req`/`limit_conn` por zona, `limit_req_status 429` | Test de ráfaga → 429 |
| ISO 27001 A.8.28 (código seguro) / OWASP | CSP `default-src 'self'` en `location = /index.html` | `curl` cabecera CSP |
| CIS 13.4 (inspección de tráfico) | **Excepción deliberada**: sin MITM TLS — cert pinning + mTLS lo romperían; compensado por metadatos (network-watcher, Tenzir, blackbox probes) | `docs/security/`, eval-59 |
| ISO 27001 A.5.15 (control de acceso) | Edge no autentica — delega a oauth2-proxy/Keycloak upstream y JWT de la API | `docs/rbac-matrix.md` |
| ISO 27001 A.8.22 (segmentación) | Publicación loopback-only del edge; upstreams solo alcanzables vía edge o red interna | `docker ps` ports + flow-inventory |
| ISO 27001 A.8.12 (prevención fuga datos) | `client_max_body_size 2m`, `client_body_timeout 10s`, `proxy_read_timeout 60s` | Test payload >2m → 413 |

## Cobertura y huecos

- **Cubiertos**: TLS, cabeceras, rate limiting, logging estructurado,
  timeouts, segmentación de exposición.
- **Parciales**: WAF (no hay inspección de payload — los payloads van
  a la API que valida con Pydantic; compensación documentada en
  `docs/security/`), mTLS edge↔upstream (termina en edge, upstreams en
  HTTP interno — segmento de red confiable por diseño del lab).
- **Fuera de alcance**: protección DDoS volumétrico (single-node lab),
  geo-blocking, Honeypot (cubierto por `victim-ids`/Suricata en otro
  plano).

## Verificación

Re-ejecutar la batería de `WEB-HARD-001 §Verificación` y cruzar cada
resultado con la fila de la matriz. La matriz se revisa cuando cambia
`nginx.conf` (gate `CHG-WEB-001`).

## Excepciones

Las excepciones normativas (p.ej. CIS 13.4 sin inspección TLS) están
justificadas con decisión registrada — ver `docs/security/` y
`docs/59-eval-network-perimeter-800207-cis.md` §"Inspección TLS".

## Referencias

- `docs/controls/WEB-HARD-001-nginx-hardening-standard.md`
- `docs/59-eval-network-perimeter-800207-cis.md`
- `docs/security/asvs-l2-mapping.md`
- `infra/docker/config/nginx/nginx.conf`