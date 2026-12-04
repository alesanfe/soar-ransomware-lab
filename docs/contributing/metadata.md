---
id: DOC-C-METADATA
title: "Esquema de metadatos documentales"
description: "Todo documento de `docs/**/*.md` (excluyendo `docs/thesis/`, congelado"
type: how-to
subtype: governance
audience: [contributor, maintainer]
owner: soar-team
status: active
criticality: medium
language: es
created: 2026-08-25
last_reviewed: 2026-12-02
next_review: 2027-12-02
review_cycle_days: 365
related: [DOC-C-README, DOC-C-STYLE-GUIDE, DOC-C-TEMPLATES, BCK-001, WEB-HARD-001, RB-RESTORE, DOC-04-OPERATIONS, DEMO-PRESENTATION-OUTLINE]
tags: [how-to, governance, contributing]
---

# Esquema de metadatos documentales

## Índice

- [Campos obligatorios](#campos-obligatorios)
- [Valores permitidos](#valores-permitidos)
- [Criticidad y ciclos de revisión](#criticidad-y-ciclos-de-revisión)
- [Reglas de validación](#reglas-de-validación)
- [Ejemplo completo](#ejemplo-completo)

## Campos obligatorios

Todo documento de `docs/**/*.md` (excluyendo `docs/thesis/`, congelado
editorialmente) debe abrir con un bloque YAML front matter:

| Campo | Tipo | Descripción |
|---|---|---|
| `id` | string | Identificador estable y único en todo el corpus |
| `title` | string | Título legible (coincide con el H1) |
| `description` | string | Resumen de una línea para índices y SEO |
| `type` | enum | Tipo Diátaxis: `tutorial`, `how-to`, `reference`, `explanation` |
| `subtype` | enum | Subtipo funcional: `runbook`, `control`, `policy`, `adr`, `evaluation`, `report`, `catalog`, `glossary`, `architecture`, `api`, `testing`, `operations`, `demo`, `security`, `evidence`, `index`, `governance`, `general`… |
| `audience` | list | Audiencias objetivo (ver valores permitidos) |
| `owner` | string | Rol responsable del mantenimiento |
| `status` | enum | Estado documental |
| `criticality` | enum | Criticidad → determina el ciclo de revisión |
| `language` | enum | `es` o `en` |
| `created` | date | Fecha de creación (ISO 8601) |
| `last_reviewed` | date | Última revisión de contenido |
| `next_review` | date | Fecha límite de la próxima revisión |
| `review_cycle_days` | int | Días del ciclo (debe coincidir con `criticality`) |
| `related` | list | IDs de documentos relacionados (`DOC-*`, `ADR-*`, `RB-*`, `CTL-*`…) |
| `tags` | list | Etiquetas de descubribilidad |
| `slug` | string | **Opcional** — solo los publica el sync de Docusaurus |

## Valores permitidos

- **`type`** (Diátaxis): `tutorial` (aprender guiado), `how-to`
  (completar tarea), `reference` (consultar hechos), `explanation`
  (comprender conceptos).
- **`audience`**: `student`, `contributor`, `maintainer`, `operator`,
  `analyst`, `reviewer`, `auditor`.
- **`status`**: `draft` (no es referencia estable), `review` (en
  revisión), `active` (vigente), `deprecated` (sustituido — debe
  indicar reemplazo), `archived` (conservado, fuera de navegación
  principal).
- **`criticality`**: `critical`, `high`, `medium`, `low`.
- **`language`**: `es` (español, idioma canónico del corpus), `en`
  (inglés, solo documentos que lo justifiquen — ver guía editorial).

## Criticidad y ciclos de revisión

| Criticidad | `review_cycle_days` | Cuándo bloquear |
|---|---|---|
| `critical` | 90 | Al vencer `next_review` |
| `high` | 180 | 30 días después de vencer |
| `medium` | 365 | Solo advertencia |
| `low` | 730 | Solo advertencia |

`review_cycle_days` debe ser coherente con `criticality`; el gate
`docs_quality.py` lo verifica.

## Reglas de validación

1. `id` único en todo `docs/` (los IDs de `controls/` conservan su
   código original: `BCK-001`, `WEB-HARD-001`…).
2. `next_review = last_reviewed + review_cycle_days` (±1 día).
3. `status: active` exige `owner` y fechas vigentes.
4. `status: deprecated` exige mención del sustituto en el cuerpo.
5. `language: en` solo si el documento es bilingüe justificado o
   documento técnico en inglés — la prosa canónica es español.
6. Los `related` deben apuntar a IDs existentes.

## Ejemplo completo

```yaml
---
id: RB-RESTORE
title: "Runbook — Backup → restore verificado"
description: "Procedimiento de backup, validación y restauración del estado de la API."
type: how-to
subtype: runbook
audience: [operator, analyst]
owner: ops-team
status: active
criticality: critical
language: es
created: 2026-11-09
last_reviewed: 2026-12-02
next_review: 2027-03-02
review_cycle_days: 90
related: [BCK-001, DOC-04-OPERATIONS]
tags: [how-to, runbook, backup]
---
```