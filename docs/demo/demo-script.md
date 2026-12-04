---
id: DEMO-DEMO-SCRIPT
title: "Guion de demo en vivo — SOAR Ransomware Lab"
description: "Guion cronometrado para la demo en vivo: arranque del stack, simulación de alerta y recorrido del pipeline SOAR."
type: tutorial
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
related: [DEMO-README, DEMO-OFFLINE-DEMO, DEMO-PRESENTATION-OUTLINE, DEMO-REHEARSAL-CHECKLIST]
tags: [tutorial, demo]
---

# Guion de demo en vivo — SOAR Ransomware Lab

## Índice

- [Preparación (T-30 min)](#preparación-t-30-min)
- [Guion paso a paso](#guion-paso-a-paso)
  - [1. Arquitectura (1 min)](#1-arquitectura-1-min)
  - [2. Pipeline en acción (3 min) — LA PIEZA CENTRAL](#2-pipeline-en-acción-3-min--la-pieza-central)
  - [3. Evidencia E2E (2 min)](#3-evidencia-e2e-2-min)
  - [4. KPIs y análisis experimental (2 min)](#4-kpis-y-análisis-experimental-2-min)
  - [5. Resiliencia y observabilidad (1 min)](#5-resiliencia-y-observabilidad-1-min)
  - [6. Reproducibilidad (1 min)](#6-reproducibilidad-1-min)
- [Si algo falla durante la demo](#si-algo-falla-durante-la-demo)

## Preparación (T-30 min)

```bash
make up                 # stack completo (~43 contenedores)
make health             # todos healthy (OpenSearch yellow es normal)
make clean-shuffle clean-thehive   # estado limpio
```

Verificar datos de apoyo:

```bash
python scripts/reports/generate_e2e_report.py   # informe fresco si hace falta
ls reports/e2e/e2e_report.md reports/experiments/kpi-analysis.md
```

## Guion paso a paso

### 1. Arquitectura (1 min)

- Mostrar `docs/02-architecture.md` — diagrama hexagonal + stack.
- Decir: "dominio puro sin dependencias de infraestructura; los
  adaptadores se conectan en `interfaces/api/composition.py`."

### 2. Pipeline en acción (3 min) — LA PIEZA CENTRAL

```bash
make simulate-malicious    # envía alerta maliciosa real al workflow
```

- Mostrar en vivo: logs del workflow en Shuffle UI (`make logs-service
  s=shuffle` o UI :3001), el caso creado en TheHive, la decisión en la API.
- Decir: "cada alerta atraviesa validación → decisión con IoCs MISP +
  Tenzir + red + logs → contención → métricas."

### 3. Evidencia E2E (2 min)

- Abrir `reports/e2e/e2e_report.md` — tabla de TCs de la campaña limpia.
- Mostrar `reports/validation/campaigns/<run_id>/campaign_manifest.json`
  — inventario de artefactos con sha256.
- Decir: "48 casos funcionales + resiliencia + KPI + UI/a11y, cada uno
  con environment.json, result.json, junit — trazabilidad completa."

### 4. KPIs y análisis experimental (2 min)

- `reports/experiments/kpi-analysis.md` — MTTR medio ~68 s vs baseline
  3600 s, IC95% bootstrap, distribución completa, sensibilidad.
- `reports/e2e/kpi-dashboard` en Grafana (:3000) — paneles MTTR,
  percentiles, tasas de éxito.
- Decir: "no reportamos solo la media — distribución, intervalos de
  confianza bootstrap y análisis de sensibilidad."

### 5. Resiliencia y observabilidad (1 min)

- Mencionar TC-18/TC-36: JVM recycling, outages de ES/Loki/Tempo con
  recuperación acotada — evidencia en los TCs.
- Grafana dashboards de SLOs del pipeline.

### 6. Reproducibilidad (1 min)

- `make reproduce-thesis` — la cadena que regenera TODO.
- `reports/repro/soar-tfm-repro-*/REPRODUCE.md` — paquete autónomo.
- Dataset anonimizado `datasets/soar-ransomware-alerts-v1.jsonl`.

## Si algo falla durante la demo

- API caída → `make health`, `make restart` (esperar ~60 s).
- Workflow no dispara → `make init-webhook` + `make clean-shuffle`.
- Cambiar a demo offline (`offline-demo.md`) sin perder el hilo.