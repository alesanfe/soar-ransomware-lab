---
id: DOC-C-STYLE-GUIDE
title: "Guía editorial y política lingüística ES/EN"
description: "forma oficial: `workflow`, `runbook`, `endpoint`, `container`,"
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
related: [DOC-GLOSSARY, DOC-C-METADATA, DOC-C-README, DOC-C-TEMPLATES, DOC-13-DEFECT-DRIVEN-TESTING]
tags: [how-to, governance, contributing]
---

# Guía editorial y política lingüística ES/EN

## Índice

- [Idioma canónico](#idioma-canónico)
- [Tono y persona](#tono-y-persona)
- [Estructura del documento](#estructura-del-documento)
- [Convenciones de formato](#convenciones-de-formato)
- [Terminología](#terminología)
- [Fechas, números y unidades](#fechas-números-y-unidades)
- [Prohibiciones](#prohibiciones)

## Idioma canónico

- **Español** es el idioma canónico de la prosa del corpus.
- **Términos técnicos y nombres propios** se conservan en inglés o en su
  forma oficial: `workflow`, `runbook`, `endpoint`, `container`,
  `TheHive`, `Shuffle`, `OpenSearch`, `FastAPI`, `ADR`, `SLO`, `MTTR`.
- **No traducir** identificadores de código, rutas, comandos, nombres de
  API, variables de entorno ni IDs documentales (`DOC-*`, `ADR-*`,
  `RB-*`, `CTL-*`).
- **Un documento = un idioma.** Evitar párrafos alternados ES/EN. Si se
  necesita una traducción, se crea un documento independiente con
  `language: en` y relación explícita en `related`.
- **Excepción declarada**: los ADR, runbooks de seguridad, manifiestos
  técnicos y payloads de evidencia pueden escribirse directamente en
  inglés cuando su audiencia principal es internacional o su contenido
  es contractual/técnico. Deben declararse `language: en` en el front
  matter — el gate de `docs_quality.py` verifica que el idioma
  declarado coincide con la prosa.
- **Títulos, navegación e índices** en español (los documentos
  `language: en` conservan su idioma de forma consistente en todo el
  documento, incluido su TOC interno).
- **Mensajes de error y logs** citados literalmente en su idioma
  original (normalmente inglés).
- **Acrónimos**: expandir en su primera aparición (`MTTR — Mean Time To
  Respond`) y listar en [glossary.md](../glossary.md) si son del dominio.

## Tono y persona

- Tercera persona impersonal o segunda persona para instrucciones
  ("ejecutar", "compruebe", "debe"). Nunca "nosotros" salvo contexto
  de equipo explícito.
- Preciso y verificable: cada afirmación técnica debe poder comprobarse
  contra el sistema o el código.
- Sin hype ni adjetivos vacíos ("robusto", "simple", "poderoso").
- Las limitaciones se declaran explícitamente — la honestidad técnica
  es parte del estilo del proyecto.

## Estructura del documento

- Todo documento comienza con front matter (ver
  [metadata.md](metadata.md)) seguido de `# Título` único (H1).
- `## Índice` canónico tras el H1 — se regenera con
  `scripts/docs/normalize_markdown_toc.py` (no editar a mano).
- Jerarquía máxima preferente `###`; `####` solo para subdivisión real
  en documentos extensos.
- Una idea por sección; encabezados descriptivos (no "Introducción",
  "Detalles" o repeticiones del título).
- Procedimientos: pasos numerados con resultado esperado y validación.
- Tablas solo para información genuinamente tabular.

## Convenciones de formato

- Fechas en ISO 8601: `YYYY-MM-DD`.
- Comandos, rutas, flags y valores entre backticks: `` `make backup` ``,
  `` `docs/runbooks/` ``.
- Una instrucción principal por paso numerado.
- Bloques de código con lenguaje declarado (`bash`, `yaml`, `json`).
- Advertencias: `> **WARNING:**` — notas: `> **NOTE:**`.
- Enlaces internos a documentos: `[texto](../ruta/archivo.md)` —
  el sync los reescribe para el sitio.
- Imágenes: `![alt descriptivo](../assets/...)`.

## Terminología

- Un mismo concepto = un mismo término en todo el corpus. Si un
  documento usa "caso" y otro "incidente" para lo mismo, unificar.
- El [glosario](../glossary.md) es la referencia de acrónimos; para
  términos nuevos del dominio, añadir entrada allí.
- "runbook" y "control" son sustantivos del modelo de gobernanza —
  usarlos como tales, no como sinónimos genéricos de "documento".

## Fechas, números y unidades

- Fechas `YYYY-MM-DD`; horas con zona si aplica (`2026-12-01T15:19Z`).
- Números con separador de miles cuando aporten legibilidad (`6 720`,
  `1 215`); porcentajes con un decimal salvo datos exactos.
- Unidades SI: `s`, `ms`, `MB`, `GB`; bins (`MiB`) cuando el sistema
  los use.

## Prohibiciones

- No "simplemente", "obviamente", "fácil", "básicamente".
- No afirmar resultados sin evidencia enlazada o reproducible.
- No copiar salida de comandos sin indicar el entorno.
- No dejar TODO/FIXME/TBD en documentación publicada.
- No usar jerga no definida ni anglicismos cuando existe equivalente
  español asentado ("ejecución", no "run"; "registro", no "logging" en
  prosa — aunque `logging` como nombre de módulo se conserva).