---
id: DOC-C-README
title: "Contribución a la documentación"
description: "Esta sección define cómo se escribe, clasifica, revisa y publica la"
type: reference
subtype: index
audience: [contributor, maintainer]
owner: soar-team
status: active
criticality: medium
language: es
created: 2026-08-25
last_reviewed: 2026-12-02
next_review: 2027-12-02
review_cycle_days: 365
related: [DOC-C-STYLE-GUIDE, DOC-C-TEMPLATES, DOC-C-METADATA, DOC-INDEX, DOC-43-EVAL-DOCS-PRODUCT, DOC-62-EVAL-DOCS-PRODUCT-ISO9001-DEVOPS, DOC-README, CTL-README]
tags: [how-to, governance, reference, index, contributing]
---

# Contribución a la documentación

## Índice

- [Propósito](#propósito)
- [Antes de escribir](#antes-de-escribir)
- [Documentos de esta sección](#documentos-de-esta-sección)
- [Flujo de contribución](#flujo-de-contribución)
- [Gates automáticos](#gates-automáticos)

## Propósito

Esta sección define cómo se escribe, clasifica, revisa y publica la
documentación del SOAR Ransomware Lab. Todo documento del corpus
(`docs/**/*.md`) sigue el mismo contrato de metadatos y pasa los mismos
gates de CI.

## Antes de escribir

1. Identifica el **tipo Diátaxis** del documento: `tutorial`, `how-to`,
   `reference` o `explanation` (ver [guía editorial](style-guide.md)).
2. Elige la **plantilla** adecuada en [templates.md](templates.md).
3. Completa el **front matter** obligatorio — esquema en
   [metadata.md](metadata.md).
4. Ejecuta los gates locales antes de abrir el cambio.

## Documentos de esta sección

| Documento | Contenido |
|---|---|
| [Guía editorial y política ES/EN](style-guide.md) | Tono, idioma, convenciones, terminología |
| [Esquema de metadatos](metadata.md) | Front matter obligatorio, estados, ciclos de revisión |
| [Plantillas documentales](templates.md) | Plantillas por tipo: tutorial, how-to, runbook, control, ADR… |

## Flujo de contribución

1. **Crear** el documento desde la plantilla correspondiente en
   `docs/` (o el subdirectorio temático: `runbooks/`, `controls/`,
   `adr/`, `security/`, `evidence/`, `demo/`).
2. **Clasificar**: `type` + `subtype` en el front matter.
3. **Enlazar**: añade al menos un enlace entrante contextual desde el
   documento relacionado y enlaces salientes relevantes.
4. **Validar**: `python scripts/ci/docs_quality.py` y
   `python scripts/docs/normalize_markdown_toc.py`.
5. **Publicar**: el sync a Docusaurus es automático —
   `python scripts/ci/sync_docs_to_docusaurus.py`.

## Gates automáticos

`docs_quality.py` valida en CI: front matter completo y válido, IDs
únicos, tamaño máximo (1500 líneas), ausencia de stubs injustificados,
fecha de revisión vigente, clasificación Diátaxis reconocida, idioma
permitido y cero enlaces rotos. Los fallos bloquean el merge.