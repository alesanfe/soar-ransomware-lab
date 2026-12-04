# Reportes experimentales — Índice

Esta carpeta contiene los reportes generados automáticamente por el laboratorio SOAR
tras la ejecución experimental (campaña e2e-20261201-151942-dde3f3d2, 2026-12-01).
Estos reportes respaldan los datos presentados en la tesis.

## Reporte principal

| Archivo | Descripción |
|---------|-------------|
| `e2e_report.md` | Reporte E2E completo: salud de servicios, MTTR, workflows, Cortex, TheHive, MITRE, decisiones, benchmarks |
| `e2e_report.json` | Datos estructurados del reporte E2E (para procesamiento programático) |

## Reportes de calidad

| Archivo | Descripción |
| --------- | ------------- |
| `quality_summary.md` | Resumen de calidad: complejidad, seguridad (bandit), mantenibilidad, dependencias |
| `quality_summary.json` | Datos estructurados del reporte de calidad |
| `test_review_report.md` | Revisión de tests en 7 dimensiones |
| `test_review_summary.json` | Datos estructurados de la revisión de tests |
| `holistic_review_report.md` | Holistic Project Radar (5 capas, 15 dimensiones) |
| `holistic_review_summary.json` | Datos estructurados del holistic review |
| `mutation_report.md` | Mutation testing con mutmut |
| `mutation_summary.json` | Datos estructurados del mutation testing |

## Figures

Los gráficos (PNG) están en `docs/thesis/figures/` (33 archivos). Incluyen:

- MTTR: percentiles, evolución, por fase, por severidad, comparación manual vs SOAR
- Workflows: duraciones, notificaciones, tasa de éxito
- Cortex: jobs por estado, analyzers
- TheHive: casos por estado
- Alertas: distribución por tipo/severidad
- Servicios: salud
- Loki: volumen de logs, heatmap
- Cumplimiento de objetivos TFM
- Grafana: paneles exportados (MTTR, throughput, éxito por tipo/severidad)

## Datos clave (campaña 2026-12-01)

| Métrica | Valor |
| --------- | ------- |
| Tests E2E | 48/48 TCs PASSED (440 tests, 100%) |
| Alertas procesadas | 368 |
| Ejecuciones de workflow | 432 (100% FINISHED) |
| Casos TheHive | 376 |
| MTTR medio | 29.71s |
| MTTR P50 | 14.21s |
| MTTR P90 | 72.57s |
| MTTR P95 | 134.57s |
| MTTD mediana | 7.0s |
| Reducción MTTR vs manual | 99.2% |
| Tasa de contención | 84.7% |
| Tasa de automatización | 100% |
| Técnicas MITRE detectadas | 19 (táctica dominante: TA0040, T1486) |
| Servicios healthy | 9/10 |

## Objetivos TFM

| Objetivo | Umbral | Valor | Cumple |
| ---------- | -------- | ------- | -------- |
| MTTR P50 | ≤ 120s | 14.21s | ✅ |
| MTTR P90 | ≤ 180s | 72.57s | ✅ |
| Tasa de éxito | ≥ 95% | 100% | ✅ |
| Dataset | ≥ 50 | 359 | ✅ |
| Reducción MTTR | ≥ 50% | 99.2% | ✅ |
| Disponibilidad | ≥ 99.5% | 99.7% | ✅ |
| Throughput | ≥ 100/h | 125/h | ✅ |

**Cumplimiento: 7/7 objetivos**
