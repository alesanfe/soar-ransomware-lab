---
id: DEMO-OFFLINE-DEMO
title: "Demo offline — plan B sin stack levantado"
description: "por test\". Mostrar 2–3 carpetas de artefactos"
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
related: [DEMO-README, DEMO-DEMO-SCRIPT, DEMO-PRESENTATION-OUTLINE, DEMO-REHEARSAL-CHECKLIST, DOC-ANNEX-METRICS, DOC-PLAN-MATRIX]
tags: [tutorial, demo]
---

# Demo offline — plan B sin stack levantado

## Índice

- [Kit offline (preparar la víspera)](#kit-offline-preparar-la-víspera)
- [Recorrido offline (~8 min)](#recorrido-offline-8-min)
- [Vídeo de respaldo](#vídeo-de-respaldo)
- [Checklist de copia](#checklist-de-copia)

## Kit offline (preparar la víspera)

| Elemento | Ruta | Para qué |
|---|---|---|
| Informe E2E | `reports/e2e/e2e_report.md` + `.json` | tabla de TCs, KPIs, gráficos |
| Análisis KPI | `reports/experiments/kpi-analysis.md` | distribuciones + IC bootstrap |
| Manifiesto campaña | `reports/validation/campaigns/<run>/campaign_manifest.json` | trazabilidad sha256 |
| Matriz objetivos | `docs/70-smart-objectives-evidence-matrix.md` | 20 objetivos SMART |
| Paquete repro | `reports/repro/soar-tfm-repro-*/` | REPRODUCE.md + dataset + results |
| Figuras tesis | `docs/thesis/figures/*.png` | charts para diapositivas |
| Capturas UI | `reports/validation/results/**/screenshots/` | evidencia visual |
| Dataset | `datasets/soar-ransomware-alerts-v1.jsonl` | replay de alertas |

## Recorrido offline (~8 min)

1. **Arquitectura**: `docs/02-architecture.md` + diagrama.
2. **Resultados**: `e2e_report.md` — "48/48 TCs, aquí está la evidencia
   por test". Mostrar 2–3 carpetas de artefactos
   (`environment.json`, `result.json`, `assertions.json`).
3. **Experimento**: `kpi-analysis.md` — MTTR, IC bootstrap, baseline,
   sensibilidad. Los números son los mismos que en las diapositivas.
4. **Calidad**: `mutation_audit.md` (score por módulo), `docs-lint`,
   coverage.
5. **Reproducibilidad**: `REPRODUCE.md` del paquete — "otra persona puede
   regenerar todo esto con un comando".
6. **Dataset**: `head -3 datasets/soar-ransomware-alerts-v1.jsonl` —
   mostrar una alerta anonimizada real del corpus.

## Vídeo de respaldo

Grabar la demo en vivo completa (ensayo 2) como `demo-backup.mp4`:
- Narrar el guion de `demo-script.md` mientras se ejecuta.
- Si la demo en vivo falla, proyectar el vídeo y seguir con el Q&A.

## Checklist de copia

- [ ] `reports/e2e/e2e_report.{md,json}` + `charts/`
- [ ] `reports/experiments/kpi-analysis.{md,json}`
- [ ] `reports/validation/campaigns/*/campaign_manifest.json`
- [ ] `reports/repro/soar-tfm-repro-*/` completo
- [ ] `docs/thesis/figures/` (todas las PNG)
- [ ] `datasets/` completo
- [ ] `docs/demo/` completo
- [ ] capturas de Grafana TheHive Shuffle API (opcionales, embellecen)