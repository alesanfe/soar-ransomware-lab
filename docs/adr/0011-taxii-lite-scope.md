---
id: ADR-0011
title: "ADR-0011: TAXII-lite — superficie read-only mínima sobre STIX"
description: "NIST SP 800-150 (cyber threat information sharing) nombra STIX/TAXII como"
type: explanation
subtype: adr
audience: [maintainer, reviewer]
owner: soar-team
status: active
criticality: high
language: es
created: 2026-11-09
last_reviewed: 2026-12-02
next_review: 2027-05-31
review_cycle_days: 180
related: [ADR-0000, ADR-0001, ADR-0002, ADR-0003, ADR-0004, ADR-0005, ADR-0006, ADR-0007]
tags: [explanation, adr]
---

# ADR-0011: TAXII-lite — superficie read-only mínima sobre STIX

## Índice

- [Contexto](#contexto)
- [Decisión](#decisión)
- [Enmienda (T1.7) — colección escribible `lab-intel`](#enmienda-t17--colección-escribible-lab-intel)
- [Consecuencias](#consecuencias)
- [Alternativas descartadas](#alternativas-descartadas)

## Contexto

NIST SP 800-150 (cyber threat information sharing) nombra STIX/TAXII como
la pareja de intercambio de referencia. El lab ya exportaba STIX 2.1
(`/api/v1/stix/bundle`) pero carecía de la superficie TAXII que permite a
un consumidor estándar (MISP TAXII pull, cabby, taxii2-client) descubrir y
descargar los objetos.

Un servidor TAXII 2.1 completo exige: colecciones con ACL, recurso
`manifest`, recurso `status` (ingestas asíncronas), `versions` por objeto,
paginación por envelopes con cursores, y media-type negotiation estricta.

## Decisión

Implementar **TAXII-lite**: la porción read-only del protocolo que un
cliente TAXII 2.1 puede consumir sin adaptación:

- `GET /api/v1/taxii2/` — discovery (`api_roots`, `default`).
- `GET /api/v1/taxii2/api/` — API root (`versions: [taxii-2.1]`).
- `GET /api/v1/taxii2/api/collections/` + `/{id}/` — colección única
  `lab-alerts` (uuid5 determinista, `can_read`, `!can_write`).
- `GET .../{id}/objects/` — envelope STIX servido con
  `application/taxii+json;version=2.1`, flag `more` computado por
  sonda exacta (`limit+1`), filtro `match[type]`.
- `GET .../{id}/manifest/` — recurso manifest (spec lo exige en
  colecciones read): entradas `{id, date_added, version, media_type}`
  derivadas de `created`/`modified` de cada objeto.
- Paginación por envelopes (T1.4): `limit` bound + cursor opaco `next`
  (offset codificado) + filtro `match[added_after]` por `created`.

Todo el contenido proviene de `StixExportUseCase` — una sola fuente de
objetos STIX, cero duplicación de lógica.

## Enmienda (T1.7) — colección escribible `lab-intel`

- `POST /api/v1/taxii2/api/collections/{id}/objects/` — acepta el
  envelope `{objects: [...]}` en la colección `lab-intel`
  (`can_read`/`can_write`), persistida en Redis. Validación por objeto:
  `type` + `id` con forma `<type>--<uuid>`; los inválidos cuentan como
  `failures`, nunca se descartan en silencio.
- `GET /api/v1/taxii2/api/status/{status_id}/` — recurso `status`
  (spec lo exige en colecciones `can_write`): `complete` + contadores
  + `successes`/`failures`, retenido 24 h.
- `lab-alerts` sigue siendo read-only por diseño: POST → `403` según
  spec (`PermissionError` en el use case → `HTTPException(403)`).
- Sigue **sin** `versions` por objeto — los objetos son inmutables por
  id (uuid5 determinista) en el corpus RO; en el writable cada `id` es
  la primera versión recibida (no hay historial, honesto).

## Consecuencias

- Clientes TAXII pueden hacer discovery + pull **y push** de
  indicadores — NIST 800-150 bidireccional a nivel lite.
- **No hay** `versions` ni ingestas asíncronas — el write path es
  síncrono (`status: complete` inmediato), lo que el recurso `status`
  reporta honestamente.

## Alternativas descartadas

- **medallion/taxii2server completo**: añade un servidor WSGI externo,
  backend Mongo, y ACLs propias — sobreingeniería para un corpus que ya
  vive en el repositorio SQLite del lab.
- **Solo STIX file-export** (status quo): no satisface el patrón pull de
  NIST 800-150 ni cierra el gap del scorecard de integraciones.