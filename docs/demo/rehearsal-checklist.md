---
id: DEMO-REHEARSAL-CHECKLIST
title: "Checklist de ensayos — defensa TFM"
description: "reportada 900–7200 s; limitación declarada."
type: how-to
subtype: demo
audience: [maintainer, reviewer]
owner: soar-team
status: active
criticality: medium
language: es
created: 2026-08-25
last_reviewed: 2026-12-02
next_review: 2027-12-02
review_cycle_days: 365
related: [DEMO-README, DEMO-DEMO-SCRIPT, DEMO-OFFLINE-DEMO, DEMO-PRESENTATION-OUTLINE, DOC-REPRO-TFM]
tags: [how-to, demo]
---

# Checklist de ensayos — defensa TFM

## Índice

- [Ensayo 1 — técnico (verificar que todo funciona)](#ensayo-1--técnico-verificar-que-todo-funciona)
- [Ensayo 2 — con tiempo (15–20 min exactos)](#ensayo-2--con-tiempo-1520-min-exactos)
- [Ensayo 3 — plan B](#ensayo-3--plan-b)
- [Estado](#estado)
- [Material pendiente antes del primer ensayo](#material-pendiente-antes-del-primer-ensayo)

## Ensayo 1 — técnico (verificar que todo funciona)

- [ ] `make up` desde stack parado → healthy en <10 min
- [ ] `make simulate-malicious` → caso visible en TheHive <60 s
- [ ] `make simulate-benign` → decisión `observe`/benign correcta
- [ ] e2e_report.md abre y muestra campaña limpia
- [ ] kpi-analysis.md abre con números finales
- [ ] Grafana :3000 dashboards cargan (admin/pass de `.env.full`)
- [ ] Shuffle UI :3001 workflow visible y ejecución FINISHED
- [ ] TheHive UI :9000 caso con tasks completadas
- [ ] Web-management :8080 panel SOAR
- [ ] Docs-site :8081 (si aplica)
- [ ] `make reproduce-thesis` entendido (no ejecutarlo entero — 10 h)

## Ensayo 2 — con tiempo (15–20 min exactos)

- [ ] Presentación completa cronometrada ≤20 min
- [ ] Demo en vivo dentro del guion ≤10 min
- [ ] Transiciones diapositiva↔demo fluidas
- [ ] Números citados coinciden con los artefactos finales
- [ ] Grabar vídeo de respaldo completo

## Ensayo 3 — plan B

- [ ] Demo offline completa sin Docker (kit de `offline-demo.md`)
- [ ] Vídeo de respaldo reproducible en el equipo de la sala
- [ ] Responder 3 preguntas difíciles sin consultar notas:
  - "¿Por qué 3600 s de baseline?" → convención del informe; sensibilidad
    reportada 900–7200 s; limitación declarada.
  - "¿Y si el mutante timeout es falso positivo?" → killed-only 72.2%
    reportado; muestreo manual de equivalentes documentado.
  - "¿Datos reales?" → limitación honesta: simulado; dataset anonimizado
    publicable; trabajo futuro validación externa.

## Estado

| Ensayo | Fecha | Duración | Resultado | Notas |
|---|---|---|---|---|
| 1 | — | — | pendiente | |
| 2 | — | — | pendiente | |
| 3 | — | — | pendiente | |

## Material pendiente antes del primer ensayo

- [ ] Deck final exportado (pptx/pdf) desde `presentation-outline.md`
- [ ] Figuras seleccionadas copiadas a la carpeta del deck
- [ ] Kit offline copiado a USB
- [ ] Vídeo de respaldo (tras ensayo 2)
- [ ] Números finales de la campaña limpia insertados en el esquema