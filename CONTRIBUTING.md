# Contributing — Documentación

> Cómo contribuir a la documentación del SOAR Ransomware Lab.

La documentación vive en `docs/` y se publica automáticamente en el
sitio Docusaurus (`apps/docs-site`). Toda contribución debe pasar los
gates de `scripts/ci/docs_quality.py`.

## Reglas rápidas

1. **Un documento = un propósito** — clasifica su tipo Diátaxis
   (`tutorial`, `how-to`, `reference`, `explanation`) en el front
   matter.
2. **Front matter obligatorio** — esquema completo en
   `docs/contributing/metadata.md`.
3. **Formato canónico** — H1 + `## Índice` generado por
   `scripts/docs/normalize_markdown_toc.py`.
4. **Idioma** — español canónico; términos técnicos en su forma
   oficial. Ver `docs/contributing/style-guide.md`.
5. **Tamaño** — objetivo < 700 líneas, máximo duro 1500. Los
   monolitos se dividen por tema, no por longitud arbitraria.
6. **Enlaces** — todo documento no-índice necesita ≥1 enlace entrante
   contextual y ≥1 saliente relevante.

## Flujo

```bash
# 1. Crear el doc desde la plantilla (docs/contributing/templates.md)
# 2. Inyectar/actualizar front matter
python scripts/docs/inject_frontmatter.py
# 3. Regenerar índices TOC
python scripts/docs/normalize_markdown_toc.py
# 4. Validar gates
python scripts/ci/docs_quality.py
# 5. Sincronizar al sitio (opcional en local)
python scripts/ci/sync_docs_to_docusaurus.py
```

## Subdirectorios

| Dir | Contenido |
|---|---|
| `docs/runbooks/` | Procedimientos de incidente (how-to) |
| `docs/controls/` | Controles y evidencias de cumplimiento |
| `docs/adr/` | Decisiones de arquitectura |
| `docs/security/` | Postura de seguridad y mappings |
| `docs/evidence/` | Evidencias de campañas y drills |
| `docs/demo/` | Material de presentación del TFM |
| `docs/contributing/` | Esta gobernanza documental |
| `docs/thesis/` | Tesis académica — **congelada**, no editar |

## Plantillas y guías

- `docs/contributing/templates.md` — plantillas por tipo documental
- `docs/contributing/style-guide.md` — convenciones ES/EN y estilo
- `docs/contributing/metadata.md` — esquema de front matter
