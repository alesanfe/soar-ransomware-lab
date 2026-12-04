---
id: EVD-SECURITY-2026-11-17-SUPPLY-CHAIN
title: "Security Evidence — 2026-11-17"
description: "Todas las imágenes del stack pinneadas por sha256 y coincidentes con el"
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
related: [IMG-INV-001, EVD-SECURITY-2026-12-01-SECRETS-SCAN, SEC-WEBHOOK-EVIDENCE-MATRIX, DOC-52-EVAL-API-ASVS, ADR-0016, EVD-README, EVD-ATOMIC-ATTACK-COVERAGE, EVD-DR-2026-11-17-DRILL-REPORT]
tags: [reference, evidence]
---

# Security Evidence — 2026-11-17

## Índice

- [verify-digests — 18/18 imágenes verificadas](#verify-digests--1818-imágenes-verificadas)
- [verify-certs — todos los certificados OK](#verify-certs--todos-los-certificados-ok)
- [scan-secrets — 0 findings (tras fix del scanner)](#scan-secrets--0-findings-tras-fix-del-scanner)
- [test-security — 120/120 PASS (incluido en validation-suites.xml)](#test-security--120120-pass-incluido-en-validation-suitesxml)
- [Hallazgo + fix: scrape de Prometheus roto por default-deny](#hallazgo--fix-scrape-de-prometheus-roto-por-default-deny)

## verify-digests — 18/18 imágenes verificadas

Todas las imágenes del stack pinneadas por sha256 y coincidentes con el
digest remoto: misp-core/modules, mariadb, shuffle-frontend/backend,
orborus (parche local), redis, thehive, tenzir, nginx, elasticsearch,
opensearch(+dashboards), docker-socket-proxy, postgres, grafana, loki,
promtail. `Results: 18 verified, 0 failed`.

## verify-certs — todos los certificados OK

Elasticsearch, Grafana, Keycloak, Loki, MISP, OpenSearch, Prometheus,
Redis, Shuffle backend, TAXII, Tempo, Tenzir, TheHive — verificados
contra la CA interna del lab.

## scan-secrets — 0 findings (tras fix del scanner)

El scanner flaggeaba 6 pseudo-finds que eran indirección `*_FILE` de
Docker secrets (`MYSQL_ROOT_PASSWORD_FILE: /run/secrets/...` etc.) —
el patrón SEGURO, no un leak. Fix aplicado en
`scripts/quality/scan_secrets.py`: se omite el match cuando el nombre
termina en `_FILE` y el valor es una ruta. Resultado tras el fix:
`repo scan: 0 potential secret(s)`.

Nota de higiene: `.env.full` aparece en el historial git — las
credenciales ahí contenidas deben tratarse como expuestas (rotación
pendiente, documentado en risk register).

## test-security — 120/120 PASS (incluido en validation-suites.xml)

## Hallazgo + fix: scrape de Prometheus roto por default-deny

`soar-api` scrape devolvía 401 — `METRICS_SERVICE_TOKEN` estaba en el
scope-map de `auth.py` pero **nunca se cableó al compose**
(`docker-compose.api.yml`). Añadido al environment del servicio,
sincronizado `.env`/`.env.full`/`.env.container` (valor preexistente,
no rotado), rebuild de imagen (las deps nuevas — pyotp/stix2-patterns/
jsonschema — vivían solo en la capa del contenedor anterior).

Resultado: `soar-api` scrape **up**, 43/43 targets UP, auth sigue
enforced (401 sin token verificado).