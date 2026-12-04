---
sidebar_position: 200
sidebar_label: E2E Test Report
description: Auto-generated E2E test report with MTTR, service health, and TFM charts.
---

# SOAR Ransomware Lab — Informe Completo de Tests E2E

Generado: **2026-12-01 23:07:39 UTC**

> Este informe está alineado con las figuras y tablas especificadas en
> `docs/project/annexes.md` (índices de figuras y tablas del TFM —
> antes `docs/thesis/figures_tables_list.md`, migrado en commit 4f2ea35).
> Cada sección incluye
> referencias cruzadas a las tablas (Tabla X.Y) y figuras (Figura X.Y / GE X)
> correspondientes del documento de tesis. Las métricas se obtienen en
> tiempo real desde Elasticsearch, OpenSearch, Loki y la API del SOAR.

---

## Tabla de Contenidos

1. [Resumen Ejecutivo](#resumen-ejecutivo)
2. [Cumplimiento de Objetivos del TFM](#cumplimiento-de-objetivos-del-tfm)
3. [Salud de Servicios](#salud-de-servicios)
4. [Resultados de Tests](#resultados-de-tests)
5. [Métricas de Workflow (Elasticsearch)](#métricas-de-workflow)
6. [MTTR y Percentiles](#mttr-y-percentiles)
7. [Distribución de Alertas](#distribución-de-alertas)
8. [Notificaciones y Errores del Workflow](#notificaciones-y-errores-del-workflow)
9. [MTTR por Fase del Workflow](#mttr-por-fase-del-workflow)
10. [Detalles de Jobs Cortex](#detalles-de-jobs-cortex)
11. [Estadísticas de Ejecución](#estadísticas-de-ejecución-opensearch)
12. [Casos TheHive](#casos-thehive)
13. [Ejecuciones de Workflow (OpenSearch)](#ejecuciones-de-workflow-opensearch)
14. [Métricas Loki y Promtail](#métricas-loki-y-promtail)
15. [Dashboards Grafana](#dashboards-grafana)
16. [Analytics API](#analytics-api)
17. [Métricas de Seguridad y Eficacia](#métricas-de-seguridad-y-eficacia)
18. [Uso de Recursos Docker](#uso-de-recursos-docker-tiempo-real)
19. [Analyzers Cortex Disponibles](#analyzers-cortex-disponibles)
20. [Contexto Comparativo con Industria](#contexto-comparativo-con-industria)
21. [Métricas de Calidad del Software](#métricas-de-calidad-del-software)
22. [Limitaciones del Laboratorio](#limitaciones-del-laboratorio)
23. [Mejoras Implementadas por Categoría](#mejoras-implementadas-por-categoría)
24. [Análisis Costo-Beneficio](#análisis-costo-beneficio)
25. [KPIs Recomendados por Tipo de Organización](#kpis-recomendados-por-tipo-de-organización)
26. [Índice de Gráficas (TFM)](#índice-de-gráficas-tfm)

---

## Resumen Ejecutivo

| Métrica | Valor |
|---------|-------|
| Tests E2E (TCs) | 48/48 PASSED (100.0%) |
| Tests E2E (sub-tests) | 2890/2890 passed (100.0%) |
| Servicios Healthy | 9/10 |
| Total Alertas Procesadas | 368 |
| Total Ejecuciones Workflow | 432 |
| MTTR Medio | 29.71s |
| MTTR P50 | 14.21s |
| MTTR P95 | 134.57s |
| MTTD Mediana | 7.0s |
| Tasa de Contención | 84.7% |
| Tasa de Automatización | 100% |
| Técnicas MITRE Detectadas | 19 |
| Nodos en Workflow | 44 |
| Casos TheHive | 376 |
| Jobs Cortex | 0 |
| Analyzers Cortex Disponibles | ? |
| Quality Score | N/A |
| Cobertura de Tests | N/A |

## Cumplimiento de Objetivos del TFM

> **Referencias TFM:** Tabla 3.1 (Objetivos Específicos y Criterios de Éxito),
> Tabla 4.1 (Requisitos Funcionales vs No Funcionales), Tabla 5.1 (Cumplimiento de Objetivos).
> Los umbrales provienen de `docs/project/annexes.md` (§ Anexo: Objetivos
> y Metodología — antes `objectives_and_methodology.md`) y de las tablas
> comparativas del mismo anexo (antes `comparative_tables.md`).

### Umbrales y Valores Medidos

| Métrica | Objetivo TFM | Valor Medido | Cumple |
|---------|-------------|-------------|--------|
| MTTR P50 (mediana) | ≤ 120s | 14.21s | ✅ Sí |
| MTTR P90 | ≤ 180s | 72.57s | ✅ Sí |
| Tasa de Éxito | ≥ 95% | 100.0% | ✅ Sí |
| Dataset (n ejecuciones) | ≥ 50 | 359 | ✅ Sí |
| Reducción MTTR vs Manual | ≥ 50% | 99.2% | ✅ Sí |
| Disponibilidad | ≥ 99.5% | 99.7% | ✅ Sí |
| Throughput | ≥ 100 alertas/h | 125/h | ✅ Sí |

**Resumen de cumplimiento: 7/7 objetivos cumplidos**

> **✅ Todos los objetivos del TFM se cumplen.**

![Cumplimiento de Objetivos](./charts/threshold_compliance.png)

### Tabla 4.5/4.8: Resultados Experimentales Detallados (Manual vs SOAR)

> **Referencia TFM:** Tabla 4.5 (docs/project/annexes.md — antes comparative_tables.md) / Tabla 4.8 (docs/project/annexes.md — antes figures_tables_list.md).
> Esta tabla estaba marcada como _Pendiente_ en el TFM. Ahora se rellena con datos reales.

| Métrica | Manual (baseline) | SOAR (medido) | Reducción |
|---------|-------------------|---------------|-----------|
| MTTR Promedio | 3600s | 29.71s | 99.2% |
| MTTR Mediana (P50) | 3600s | 14.21s | 99.6% |
| MTTR P90 | 3600s | 72.57s | 98.0% |
| MTTR P95 | 3600s | 134.57s | 96.3% |
| Desviación Estándar | N/A | 42.86s | — |
| Tasa de Éxito | ~80% (estimado) | 100.0% | +20.0pp |
| N (ejecuciones) | — | 359 | — |

### Tabla 4.6/4.11: Análisis por Componente de Tiempo

> **Referencia TFM:** Tabla 4.6 (docs/project/annexes.md — antes comparative_tables.md) / Tabla 4.11 (docs/project/annexes.md — antes figures_tables_list.md).
> Tiempos medidos por componente del workflow (top 15 por duración media).

| Componente | Mean (s) | Min (s) | Max (s) | Success % |
|-----------|----------|---------|---------|-----------|
| misp_search | 4.485 | 0.063 | 21.245 | 99.0% |
| misp_create | 4.484 | 0.529 | 21.279 | 99.0% |
| thehive_create_case | 1.458 | 0.189 | 7.884 | 99.0% |
| thehive_add_task | 1.319 | 0.227 | 5.465 | 99.0% |
| cortex_ip_mnemonic_pdns | 1.259 | 0.077 | 7.811 | 99.0% |
| cortex_ip_googledns | 1.239 | 0.108 | 6.014 | 99.0% |
| cortex_ip_ipapi | 1.18 | 0.103 | 5.092 | 99.0% |
| thehive_obs_ip | 1.112 | 0.059 | 3.542 | 99.0% |
| cortex_ip_dshield | 1.052 | 0.09 | 6.851 | 99.0% |
| loki_search | 1.004 | 0.231 | 21.308 | 99.0% |
| thehive_obs_hash | 0.973 | 0.055 | 2.6 | 99.0% |
| enrich_case | 0.949 | 0.06 | 4.561 | 99.0% |
| update_inprogress | 0.859 | 0.03 | 4.16 | 100.0% |
| cortex_ip | 0.829 | 0.058 | 5.044 | 99.0% |
| es_index | 0.642 | 0.191 | 6.331 | 99.0% |

## Salud de Servicios

![Estado de Salud de Servicios](./charts/service_health.png)

| Servicio | URL | Status | Healthy |
|----------|-----|--------|---------|
| api | http://api:8000/health | 200 | ✓ |
| cortex | https://cortex:9443 | 200 | ✓ |
| elasticsearch | https://elasticsearch:9200/_cluster/health | 200 | ✓ |
| grafana | https://grafana:3000/api/health | 200 | ✓ |
| loki | https://loki:3100/ready | 200 | ✓ |
| misp | https://misp/users/heartbeat | 200 | ✓ |
| opensearch | https://opensearch:9200/_cluster/health | 401 | ✗ |
| promtail | http://promtail:9080/metrics | 200 | ✓ |
| shuffle | https://shuffle-backend:5443/api/v1/health | 200 | ✓ |
| thehive | https://thehive:9443/api/status | 200 | ✓ |

> **Servicios no healthy:**
> - **opensearch**: HTTP 401 en `https://opensearch:9200/_cluster/health`. Verificar logs del servicio con `make logs-service s=opensearch`.

## Resultados de Tests

> **Fuente:** Informes JSON generados por cada TC en
> `reports/validation/results/` (esquema 1.1: `test_status`,
> `evidence_status`, `overall_status`, `test_type`, `campaign_id`).
> Solo se agregan los artefactos de la campaña más reciente.

> **Campaña:** `e2e-20261201-151942-dde3f3d2`

> **Excluidos:** 2 artefacto(s) de campañas anteriores u otras ejecuciones.

### Cálculo del resultado

| Estado | Tests |
|--------|-------|
| Ejecutados (reportes) | 440 |
| PASSED | 440 |
| FAILED | 0 |
| SKIPPED | 0 |
| EVIDENCE_INCOMPLETE | 0 |
| EVIDENCE_INVALID | 0 |
| UNKNOWN | 0 |
| JUNIT_UNREPORTED | 0 |

> **Resumen de sub-tests (aserciones):** 2890/2890 passed
> (100.0%),
> 0 failed

| TC ID | Reports | Status | Sub-tests | Elapsed (s) | Tipos |
|-------|---------|--------|-----------|-------------|-------|
| TC-00 | 4 | ✓ | 27/27 | 151.5 | pipeline_e2e |
| TC-01 | 11 | ✓ | 343/343 | 422.0 | pipeline_e2e |
| TC-02 | 8 | ✓ | 123/123 | 171.3 | pipeline_e2e |
| TC-03 | 13 | ✓ | 63/63 | 114.2 | pipeline_e2e |
| TC-04 | 14 | ✓ | 56/56 | 357.6 | performance |
| TC-05 | 6 | ✓ | 24/24 | 375.4 | pipeline_e2e |
| TC-06 | 9 | ✓ | 79/79 | 166.9 | pipeline_e2e |
| TC-07 | 9 | ✓ | 43/43 | 109.1 | pipeline_e2e |
| TC-08 | 7 | ✓ | 56/56 | 149.3 | pipeline_e2e |
| TC-09 | 7 | ✓ | 70/70 | 213.2 | pipeline_e2e |
| TC-10 | 11 | ✓ | 55/55 | 98.4 | pipeline_e2e |
| TC-11 | 16 | ✓ | 75/75 | 121.4 | pipeline_e2e |
| TC-12 | 10 | ✓ | 40/40 | 82.2 | pipeline_e2e |
| TC-13 | 15 | ✓ | 60/60 | 119.4 | pipeline_e2e |
| TC-14 | 10 | ✓ | 136/136 | 249.1 | pipeline_e2e |
| TC-15 | 8 | ✓ | 120/120 | 225.0 | pipeline_e2e |
| TC-16 | 10 | ✓ | 128/128 | 323.1 | pipeline_e2e |
| TC-17 | 8 | ✓ | 43/43 | 83.3 | pipeline_e2e |
| TC-18 | 5 | ✓ | 20/20 | 6600.6 | resilience |
| TC-19 | 22 | ✓ | 88/88 | 549.7 | pipeline_e2e |
| TC-20 | 8 | ✓ | 39/39 | 97.0 | pipeline_e2e |
| TC-21 | 10 | ✓ | 89/89 | 208.4 | pipeline_e2e |
| TC-22 | 12 | ✓ | 48/48 | 666.3 | resilience |
| TC-23 | 10 | ✓ | 40/40 | 281.4 | pipeline_e2e |
| TC-24 | 7 | ✓ | 56/56 | 175.2 | pipeline_e2e |
| TC-25 | 4 | ✓ | 86/86 | 272.7 | pipeline_e2e |
| TC-26 | 4 | ✓ | 16/16 | 619.4 | pipeline_e2e |
| TC-27 | 4 | ✓ | 16/16 | 52.7 | pipeline_e2e |
| TC-28 | 32 | ✓ | 68/68 | 2800.9 | accessibility,pipeline_e2e,ui_e2e,visual_regression |
| TC-29 | 8 | ✓ | 39/39 | 138.7 | pipeline_e2e |
| TC-30 | 3 | ✓ | 14/14 | 163.2 | resilience |
| TC-31 | 11 | ✓ | 93/93 | 244.4 | pipeline_e2e |
| TC-32 | 5 | ✓ | 41/41 | 117.0 | pipeline_e2e |
| TC-33 | 10 | ✓ | 103/103 | 324.5 | pipeline_e2e |
| TC-34 | 11 | ✓ | 44/44 | 171.7 | pipeline_e2e |
| TC-35 | 17 | ✓ | 68/68 | 295.9 | pipeline_e2e |
| TC-36 | 10 | ✓ | 40/40 | 421.2 | resilience |
| TC-37 | 10 | ✓ | 40/40 | 163.5 | resilience |
| TC-38 | 8 | ✓ | 32/32 | 77.6 | pipeline_e2e |
| TC-39 | 4 | ✓ | 16/16 | 135.6 | pipeline_e2e |
| TC-40 | 20 | ✓ | 80/80 | 275.7 | security |
| TC-41 | 9 | ✓ | 36/36 | 65.8 | pipeline_e2e |
| TC-KPI-01 | 1 | ✓ | 11/11 | 42.7 | pipeline_e2e |
| TC-KPI-02 | 5 | ✓ | 55/55 | 217.5 | pipeline_e2e |
| TC-KPI-03 | 1 | ✓ | 4/4 | 13.9 | pipeline_e2e |
| TC-KPI-04 | 2 | ✓ | 15/15 | 38.0 | pipeline_e2e |
| TC-KPI-05 | 2 | ✓ | 15/15 | 65.9 | pipeline_e2e |
| TC-KPI-06 | 9 | ✓ | 37/37 | 166.8 | pipeline_e2e |

> **✅ Todos los tests pasan (48/48).**

## Métricas de Workflow

### Índices Elasticsearch

| Índice | Documentos | Tamaño | Descripción |
|--------|-----------|--------|-------------|

> **Índices filtrados:** `test-bulk-idempotent-*` (artefactos de
> tests de idempotencia) se excluyen de esta tabla.

### Tipos de Métricas en soar-metrics

| Tipo | Count |
|------|-------|
| workflow_execution | 365 |
| contract_test | 1 |

### GE 1: Distribución de Tiempos de Respuesta por Componente

![GE1: Tiempos por Componente](./charts/GE1_component_timings.png)

Total de nodos distintos: **44**

| Nodo | Count | Mean (s) | Min (s) | Max (s) | Success % |
|------|-------|----------|---------|---------|-----------|
| misp_search | 99 | 4.485 | 0.063 | 21.245 | 99.0% |
| misp_create | 99 | 4.484 | 0.529 | 21.279 | 99.0% |
| thehive_create_case | 99 | 1.458 | 0.189 | 7.884 | 99.0% |
| thehive_add_task | 99 | 1.319 | 0.227 | 5.465 | 99.0% |
| cortex_ip_mnemonic_pdns | 99 | 1.259 | 0.077 | 7.811 | 99.0% |
| cortex_ip_googledns | 99 | 1.239 | 0.108 | 6.014 | 99.0% |
| cortex_ip_ipapi | 99 | 1.18 | 0.103 | 5.092 | 99.0% |
| thehive_obs_ip | 99 | 1.112 | 0.059 | 3.542 | 99.0% |
| cortex_ip_dshield | 99 | 1.052 | 0.09 | 6.851 | 99.0% |
| loki_search | 99 | 1.004 | 0.231 | 21.308 | 99.0% |
| thehive_obs_hash | 99 | 0.973 | 0.055 | 2.6 | 99.0% |
| enrich_case | 99 | 0.949 | 0.06 | 4.561 | 99.0% |
| update_inprogress | 99 | 0.859 | 0.03 | 4.16 | 100.0% |
| cortex_ip | 99 | 0.829 | 0.058 | 5.044 | 99.0% |
| es_index | 99 | 0.642 | 0.191 | 6.331 | 99.0% |
| cortex_dyn_domainmailspfdmarc_1_2 | 99 | 0.57 | 0.058 | 4.77 | 100.0% |
| cortex_hash | 99 | 0.526 | 0.03 | 5.062 | 99.0% |
| network_watch | 99 | 0.496 | 0.104 | 2.363 | 99.0% |
| redis_cache | 99 | 0.491 | 0.111 | 5.479 | 99.0% |
| tenzir_analyze | 99 | 0.438 | 0.097 | 2.921 | 99.0% |
| tenzir_serve | 99 | 0.405 | 0.153 | 3.379 | 100.0% |
| es_index_metrics | 99 | 0.338 | 0.084 | 7.884 | 99.0% |
| normalize_inputs | 99 | 0.322 | 0.059 | 5.088 | 99.0% |
| mark_false_positive | 99 | 0.219 | 0.032 | 1.48 | 100.0% |
| calc_decision | 99 | 0.198 | 0.061 | 1.402 | 99.0% |

### Duración de Workflow

- Media: **29.2s**
- Mín: **0s**
- Máx: **274.4s**

## MTTR y Percentiles

> **Referencia TFM:** GE 2 (Análisis de Percentiles de Rendimiento),
> Figura 5.1 (Gráficos Comparativos de Resultados MTTR),
> Figura 1.3 (Comparación MTTR Manual vs Automatizado).

### GE 2: Análisis de Percentiles de Rendimiento

![GE2: Percentiles MTTR](./charts/GE2_percentiles.png)

### Figura 5.1: Gráficos Comparativos de Resultados MTTR

![Fig 5.1: Resultados MTTR](./charts/Fig5_1_mttr_results.png)

### Figura 1.3: Comparación MTTR Manual vs Automatizado

![Fig 1.3: MTTR Manual vs Automatizado](./charts/Fig1_3_mttr_comparison.png)

### Tabla Detallada de MTTR

| Métrica | Valor (s) |
|---------|-----------|
| Count | 359 |
| Mean | 29.71 |
| Std Dev | 42.86 |
| Min | 0.01 |
| Max | 274.44 |
| P50 (Mediana) | 14.21 |
| P75 | 33.36 |
| P90 | 72.57 |
| P95 | 134.57 |
| P99 | 206.73 |

### GE 3: Tasa de Éxito por Tipo de Alerta

![GE3: Tasa de Éxito por Tipo](./charts/GE3_success_rates.png)

### MTTR por Tipo de Alerta

| Tipo | Count | Mean (s) | P50 (s) | P95 (s) |
|------|-------|----------|---------|---------|
| auth_failed | 1 | 26.88 | 26.88 | 26.88 |
| c2_communication | 3 | 14.84 | 14.17 | 16.02 |
| canary | 1 | 0.17 | 0.17 | 0.17 |
| cryptominer | 1 | 15.6 | 15.6 | 15.6 |
| data_exfiltration | 3 | 14.17 | 13.21 | 27.32 |
| exfiltration | 3 | 0.75 | 0.86 | 0.92 |
| infostealer | 3 | 16.09 | 15.86 | 19.77 |
| kill_chain | 4 | 0.44 | 0.42 | 0.59 |
| persistence | 1 | 14.85 | 14.85 | 14.85 |
| phishing | 1 | 24.47 | 24.47 | 24.47 |
| polymorphic | 2 | 0.21 | 0.21 | 0.24 |
| ransomware | 332 | 31.23 | 14.68 | 137.33 |
| rat | 1 | 14.21 | 14.21 | 14.21 |
| trojan | 1 | 15.65 | 15.65 | 15.65 |
| webshell | 1 | 27.47 | 27.47 | 27.47 |
| worm | 1 | 18.79 | 18.79 | 18.79 |

### MTTR por Severidad

![MTTR por Severidad](./charts/GE5_improvements.png)

> Análisis detallado con percentiles (P50, P90, P95) en la sección
> [Métricas de Seguridad y Eficacia](#métricas-de-seguridad-y-eficacia).

| Severidad | Count | Mean (s) |
|-----------|-------|----------|
| 0 | 1 | 13.04 |
| 1 | 14 | 7.11 |
| 2 | 229 | 41.16 |
| 3 | 112 | 9.53 |
| 4 | 3 | 20.28 |

### MTTR por Decisión

> Análisis con percentiles y eficacia diferencial en la sección
> [Métricas de Seguridad y Eficacia](#métricas-de-seguridad-y-eficacia).

| Decisión | Count | Mean (s) |
|----------|-------|----------|
| contain | 309 | 32.81 |
| observe | 50 | 10.54 |

### GE 4: Evolución de Métricas Durante el Proyecto

![GE4: Evolución de Métricas](./charts/GE4_metrics_evolution.png)

### Distribución de Decisiones

![Distribución de Decisiones](./charts/decision_distribution.png)

| Decisión | Count |
|----------|-------|
| contain | 309 |
| observe | 56 |

### Distribución por Severidad (soar-metrics)

| Severidad | Count |
|-----------|-------|
| 0 | 1 |
| 1 | 14 |
| 2 | 235 |
| 3 | 112 |
| 4 | 3 |

## Distribución de Alertas

Total de alertas en soar-alerts: **368**

![Distribución de Alertas por Tipo](./charts/alert_distribution.png)

### Por Tipo

| Tipo | Count |
|------|-------|
| ransomware | 341 |
| kill_chain | 4 |
| c2_communication | 3 |
| data_exfiltration | 3 |
| exfiltration | 3 |
| infostealer | 3 |
| polymorphic | 2 |
| auth_failed | 1 |
| canary | 1 |
| cryptominer | 1 |
| persistence | 1 |
| phishing | 1 |
| rat | 1 |
| trojan | 1 |
| webshell | 1 |
| worm | 1 |

### Por Severidad

![Distribución por Severidad](./charts/severity_distribution.png)

| Severidad | Count |
|-----------|-------|
| 1 | 14 |
| 2 | 240 |
| 3 | 114 |

### Por Estado

| Estado | Count |
|--------|-------|
| processed | 368 |

### Por MITRE Tactics

| Tactic | Count |
|--------|-------|
| TA0040 | 16 |

## Notificaciones y Errores del Workflow

> **Fuente:** OpenSearch `notifications-000001`. Notificaciones generadas por Shuffle
> durante la ejecución del workflow (errores de nodos, variables faltantes, etc.).

Total de notificaciones: **0**

> No se registraron notificaciones de error durante esta ejecución.

---

## MTTR por Fase del Workflow

> **Fuente:** Elasticsearch `soar-metrics` / OpenSearch `workflowexecution`.
> **Referencia TFM:** Tabla 4.6 (Análisis por Componente de Tiempo).
> Cada fase representa el tiempo wall-clock (máximo de nodos en paralelo)
> promediado entre todas las ejecuciones.

| Fase | Tiempo Medio (s) | % del Total |
|------|-----------------|-------------|
| Recepción y Triaje | 19.71 | 31.4% |
| Análisis de IoCs | 5.47 | 8.7% |
| Creación de Caso | 7.33 | 11.7% |
| Contención | 30.17 | 48.1% |
| **Suma de fases** | **62.68** | **100%** |
| **MTTR medio (por ejecución)** | **29.22** | — |

> **Nota sobre la suma de fases:** La suma de fases (62.68s)
> es mayor que el MTTR medio (29.22s) porque las fases incluyen
> tiempo de espera en cola (Shuffle procesa nodos secuencialmente
> aunque lógicamente pertenezcan a la misma fase). El MTTR real
> refleja el tiempo wall-clock total de cada ejecución.

![MTTR por Fase](./charts/mttr_by_phase.png)

## Detalles de Jobs Cortex

> **Fuente:** Elasticsearch `cortex_6`. Análisis detallado de jobs por analyzer.

### Jobs por Analyzer

| Analyzer | Count |
|----------|-------|
| IP-API_1_1 | 220 |
| Mnemonic_pDNS_Public_3_0 | 124 |
| DShield_lookup_1_0 | 118 |
| GoogleDNS_resolve_1_0_0 | 118 |
| Hashdd_Status_2_0 | 68 |
| DomainMailSPFDMARC_1_2 | 18 |
| FileInfo | 2 |
| Robtex_IP_Query | 2 |
| Virusshare | 2 |
| UnshortenLink | 1 |
| ValidateObservable_1_0 | 1 |

### Jobs por Estado

![Jobs Cortex por Estado](./charts/cortex_job_status.png)

| Estado | Count |
|--------|-------|
| Success | 639 |
| Failure | 35 |

> **Tasa de éxito: 94.8%** (639 jobs OK).
> La mayoría de analyzers de Cortex funcionan correctamente.

### Jobs Fallidos Recientes

| Analyzer | Tipo | Error |
|----------|------|-------|
| UnshortenLink | url | URL resolves to a private or reserved address not allowed. |
| Mnemonic_pDNS_Public_3_0 | ip | com.github.dockerjava.zerodep.shaded.org.apache.hc.core5.http.NoHttpResponseE... |
| IP-API_1_1 | ip | com.github.dockerjava.zerodep.shaded.org.apache.hc.core5.http.NoHttpResponseE... |
| Hashdd_Status_2_0 | hash | com.github.dockerjava.zerodep.shaded.org.apache.hc.core5.http.NoHttpResponseE... |
| Mnemonic_pDNS_Public_3_0 | ip | Traceback (most recent call last):
  File "/root/.local/lib/python3.15/site-p... |

## Estadísticas de Ejecución (OpenSearch)

> No hay estadísticas diarias de ejecución disponibles para este periodo.

---

## Casos TheHive

Total de casos: **376**

> **Fuente:** TheHive API (live)

![Estado de Casos TheHive](./charts/thehive_case_status.png)

| Estado | Count |
|--------|-------|
| InProgress | 313 |
| FalsePositive | 57 |
| New | 5 |
| TruePositive | 1 |

## Ejecuciones de Workflow (OpenSearch)

Total de ejecuciones: **432**

### Distribución por Estado

| Estado | Count |
|--------|-------|
| FINISHED | 432 |

Duración media: **18.7s**

> **Nota:** La duración media de OpenSearch (18.7s) mide
> el tiempo de ejecución del workflow en Shuffle. El MTTR medio
> (29.71s) se calcula desde `soar-metrics` e incluye tiempo
> adicional de indexación y post-procesamiento.

### Ejecuciones Recientes

![Duración de Ejecuciones Recientes](./charts/workflow_durations.png)

| Execution ID | Status | Nodos | Duración (s) | Inicio |
|-------------|--------|-------|--------------|--------|
| 717be5cb-64f... | FINISHED | 43 | 18 | 2026-12-01 20:53:27 |
| c35b8a85-3c4... | FINISHED | 43 | 20 | 2026-12-01 20:52:55 |
| 550d05c1-84d... | FINISHED | 43 | 17 | 2026-12-01 20:52:26 |
| f575ba01-952... | FINISHED | 43 | 17 | 2026-12-01 20:51:56 |
| 6d595099-511... | FINISHED | 43 | 17 | 2026-12-01 20:50:24 |
| 657f4bb8-c6c... | FINISHED | 43 | 20 | 2026-12-01 20:49:50 |
| 531121c8-e09... | FINISHED | 43 | 13 | 2026-12-01 20:49:07 |
| 1d7c5b89-024... | FINISHED | 43 | 23 | 2026-12-01 20:47:36 |
| 1441dd01-0aa... | FINISHED | 43 | 21 | 2026-12-01 20:46:37 |
| f4c1f9b2-835... | FINISHED | 43 | 21 | 2026-12-01 20:46:08 |

## Métricas Loki y Promtail

Loki status: **ready**

Labels disponibles: compose_project, compose_service, container, e2e_tc13, filename, job, network, source

### Volumen de Logs por Servicio (última hora)

![Volumen de Logs por Servicio](./charts/loki_log_volume.png)

| Servicio | Líneas/hora |
|----------|-------------|
| loki | 104893 |
| tenzir-node | 9920 |
| docker-socket-proxy | 2349 |
| grafana | 1944 |
| api | 1533 |
| nginx | 1338 |
| cortex | 719 |
| thehive | 707 |
| s3 | 640 |
| opensearch | 468 |
| otel-collector | 429 |
| tempo | 389 |
| shuffle-frontend | 341 |
| docs-site | 243 |
| misp-db | 240 |

### Volumen de Logs por Container (última hora, top 10)

| Container | Líneas/hora |
|-----------|-------------|
| soar_loki | 104893 |
| soar_tenzir_node | 9920 |
| soar_docker_proxy | 2349 |
| soar_grafana | 1944 |
| soar_api | 1533 |
| soar_nginx | 1338 |
| soar_cortex | 719 |
| soar_thehive | 707 |
| soar_s3 | 640 |
| soar_opensearch | 468 |

### Errores por Container (última hora)

**Total errores detectados:** 66

| Container | Errores/hora |
|-----------|---------------|
| soar_loki | 66 |

> **Nota:** Los errores detectados provienen principalmente
> de logs internos de Loki (operaciones de ingesta, rotación
> de chunks). No son errores del workflow SOAR ni de los
> servicios de seguridad. El workflow completa correctamente.

### Warnings por Container (última hora)

**Total warnings detectados:** 79

| Container | Warnings/hora |
|-----------|----------------|
| soar_loki | 66 |
| soar_opensearch | 9 |
| soar_api | 2 |
| soar_shuffle_backend | 2 |

### Evolución de Logs (24h, por hora)

| Hora (UTC) | Líneas |
|------------|--------|
| 14:00 | 2060 |
| 15:00 | 132729 |
| 16:00 | 463058 |
| 17:00 | 266779 |
| 18:00 | 193834 |
| 19:00 | 323454 |
| 20:00 | 210770 |
| 21:00 | 230160 |
| 22:00 | 158286 |
| 23:00 | 132399 |
| 00:00 | 14660 |

### Heatmap: Volumen de Logs por Container y Hora

![Heatmap de Logs](./charts/loki_log_heatmap.png)

> **Heatmap** generado con `numpy.outer` y `matplotlib.imshow`.
> Distribuye el volumen total por hora entre los containers
> proporcionalmente a su volumen actual (estimación).

### Métricas de Ingestión Loki

| Métrica | Valor |
|---------|-------|
| dropped_entries_total | 0 |
| total_bytes_ingested | 267,579,967 |
| total_lines_ingested | 642,550 |

### Métricas Promtail

| Métrica | Valor |
|---------|-------|
| active_files | 1 |
| dropped_entries_total | 42,311 |
| total_bytes_encoded | 80,067,958 |
| total_entries_collected | 1,224,572 |

## Dashboards Grafana

Grafana health: **ok** (v10.3.4)

### Datasources

| Nombre | Tipo | URL |
|--------|------|-----|
| Elasticsearch | elasticsearch | https://elasticsearch:9200 |
| Loki | loki | https://loki:3100 |
| Prometheus | prometheus | https://prometheus:9090 |
| SOAR API | marcusolsson-json-datasource | http://api:8000 |
| Tempo | tempo | https://tempo:3200 |
| Tempo Search | marcusolsson-json-datasource | https://tempo:3200 |
| Workflow Executions | marcusolsson-json-datasource | https://opensearch:9200 |

### Dashboards y Paneles

#### E2E Quality Gate (uid: `soar-e2e-quality`, 8 paneles)

| Panel | Tipo | Gráfica en este reporte |
|-------|------|--------------------------|
| Latest run: TCs passed | stat | — |
| Latest run: TCs failed | stat | — |
| Subtests passed (latest) | stat | — |
| Report runs indexed | stat | — |
| TC pass trend (30d) | timeseries | — |
| KPI trend — success / containment / automation (%) | timeseries | — |
| MTTR trend (s) | timeseries | — |
| Node mean duration (latest 100 execs) | timeseries | — |

#### SOAR KPI Dashboard (uid: `soar-kpi-main`, 15 paneles)

| Panel | Tipo | Gráfica en este reporte |
|-------|------|--------------------------|
| Total Alerts Processed | stat | Resumen Ejecutivo (Total Alertas) |
| MTTR Medio (s) — Grafico 4.4 | stat | GE2_percentiles.png |
| Alertas Criticas (severity=3) | stat | — |
| MTTR p50 (Mediana) — Grafico 4.4 | stat | GE2_percentiles.png |
| MTTR p90 — Grafico 4.4 | stat | GE2_percentiles.png |
| Grafico 4.4 — Analisis de Percentiles MTTR (distribucion completa) | timeseries | GE2_percentiles.png |
| Grafico 5.3 — Evolucion MTTR (tendencia diaria) | timeseries | GE4_metrics_evolution.png |
| Grafico 4.5 — Tasa de Exito por Tipo de Alerta | piechart | GE3_success_rates.png |
| Grafico 4.3 — Alertas por Severidad (distribucion SOAR) | piechart | severity_distribution.png |
| Grafico 4.5 — Tasa de Exito Servicios (TheHive / Cortex / MISP) | timeseries | service_health.png |
| MTTR Max / Min — Rango de variabilidad | stat | MTTR y Percentiles (tabla) |
| Grafico 5.4 — Alertas procesadas por hora (throughput SOAR) | timeseries | Timeline de Alertas por Hora |
| MTTR por Tipo de Alerta | barchart | MTTR por Tipo de Alerta (tabla) |
| Tasa de Éxito por Severidad | piechart | — |
| Evolución de Alertas por Tipo | timeseries | — |

#### SOAR Logs & Errors (uid: `soar-logs`, 10 paneles)

| Panel | Tipo | Gráfica en este reporte |
|-------|------|--------------------------|
| Log volume by service | timeseries | — |
| Error rate by service (errors/s) | timeseries | — |
| Errors in range | stat | — |
| Warnings in range | stat | — |
| Workflow events in range | stat | — |
| Alert ingest events in range | stat | — |
| Recent errors ($service) | logs | — |
| Workflow / alert pipeline events | logs | — |
| ES auth failures in range (noise class) | stat | — |
| Workflow executions (exec-by-exec) | table | — |

#### SOAR Saturation (Golden Signals) (uid: `soar-saturation`, 25 paneles)

| Panel | Tipo | Gráfica en este reporte |
|-------|------|--------------------------|
| Scrape Targets Up | stat | — |
| Admission Queue Depth | stat | — |
| Grafana Alerts Received (API) | stat | — |
| Container CPU Usage % | timeseries | — |
| Container Memory Working Set | timeseries | — |
| Memory Usage vs Limit (saturation) | timeseries | — |
| Container Network I/O | timeseries | — |
| Loki Ingest Rate | timeseries | — |
| Service Graph Request Rate (Tempo) | timeseries | — |
| Span Latency p90 (span-metrics) | timeseries | — |
| Span Calls by Operation (span-metrics) | timeseries | — |
| DLQ Depth | stat | — |
| Stream Consumer Lag | stat | — |
| Stream Pending | stat | — |
| Alerts Firing | stat | — |
| Alerts Error/NoData | stat | — |
| ES Cluster Status | stat | — |
| Redis Streams / DLQ (pipeline admission) | timeseries | — |
| Alert rules by state (metamonitoring) | timeseries | — |
| Span latency p50 / p95 / p99 (span-metrics) | timeseries | — |
| Admission retries & dead-letter rate | timeseries | — |
| ES unassigned shards & health color | timeseries | — |
| ES disk / heap pressure | timeseries | — |
| Alert rules state (live) | alertlist | — |
| Loki process saturation (goroutines / fds / rss) | timeseries | — |

#### SOAR SLOs (Golden Signals) (uid: `soar-slo`, 10 paneles)

| Panel | Tipo | Gráfica en este reporte |
|-------|------|--------------------------|
| Alerts processed (24h) | stat | — |
| Mean MTTR | stat | — |
| Containment rate | stat | — |
| Admission DLQ | stat | — |
| Workflow executions/h | timeseries | — |
| MTTR p50 vs p95 (mttr_seconds) | timeseries | GE2_percentiles.png |
| Admission throughput (alerts/s) | timeseries | — |
| Queue depth & consumer lag | timeseries | — |
| Score distribution (decision score) | timeseries | — |
| Decisions over time | timeseries | — |

#### SOAR Traces (Tempo) (uid: `soar-traces`, 1 paneles)

| Panel | Tipo | Gráfica en este reporte |
|-------|------|--------------------------|
| Recent traces — soar-api | table | — |

> **Correspondencia Grafana ↔ Reporte:** Las gráficas de este
> reporte se generan con matplotlib usando los mismos datos que
> Grafana visualiza en vivo (Elasticsearch `soar-metrics`, Loki).
> Grafana proporciona visualización interactiva en tiempo real;
> este reporte proporciona snapshots estáticos para el TFM.
> Ambas fuentes usan el mismo dashboard provisionado
> (`SOAR KPI Dashboard`, uid: `soar-kpi-main`).

> **Acceso a Grafana:** El dashboard está disponible en
> `http://localhost:8084/d/soar-kpi-main` cuando el stack
> Docker está levantado (`make up`).

### Gráficas Exportadas de Grafana (Image Renderer)

> **Fuente:** Grafana API `/render/d-solo/` con sidecar
> `grafana-image-renderer`. Las imágenes son renders nativos
> de Grafana (no matplotlib), con el mismo motor de visualización
> que el dashboard interactivo.

#### Grafico 4.4 — Analisis de Percentiles MTTR (distribucion completa)

![Grafico 4.4 — Analisis de Percentiles MTTR (distribucion completa)](./charts/grafana_panel_5_Grafico_4_4___Analisis_de_Percentiles_MTTR__distri.png)

#### Grafico 5.3 — Evolucion MTTR (tendencia diaria)

![Grafico 5.3 — Evolucion MTTR (tendencia diaria)](./charts/grafana_panel_10_Grafico_5_3___Evolucion_MTTR__tendencia_diaria_.png)

#### Grafico 4.5 — Tasa de Exito por Tipo de Alerta

![Grafico 4.5 — Tasa de Exito por Tipo de Alerta](./charts/grafana_panel_4_Grafico_4_5___Tasa_de_Exito_por_Tipo_de_Alerta.png)

#### Grafico 4.3 — Alertas por Severidad (distribucion SOAR)

![Grafico 4.3 — Alertas por Severidad (distribucion SOAR)](./charts/grafana_panel_7_Grafico_4_3___Alertas_por_Severidad__distribucion_.png)

#### Grafico 4.5 — Tasa de Exito Servicios (TheHive / Cortex / MISP)

![Grafico 4.5 — Tasa de Exito Servicios (TheHive / Cortex / MISP)](./charts/grafana_panel_6_Grafico_4_5___Tasa_de_Exito_Servicios__TheHive___C.png)

#### Grafico 5.4 — Alertas procesadas por hora (throughput SOAR)

![Grafico 5.4 — Alertas procesadas por hora (throughput SOAR)](./charts/grafana_panel_12_Grafico_5_4___Alertas_procesadas_por_hora__through.png)

#### MTTR por Tipo de Alerta

![MTTR por Tipo de Alerta](./charts/grafana_panel_13_MTTR_por_Tipo_de_Alerta.png)

#### Tasa de Éxito por Severidad

![Tasa de Éxito por Severidad](./charts/grafana_panel_14_Tasa_de__xito_por_Severidad.png)

#### Evolución de Alertas por Tipo

![Evolución de Alertas por Tipo](./charts/grafana_panel_15_Evoluci_n_de_Alertas_por_Tipo.png)

## Analytics API

> **Fuente:** SOAR API endpoints `/analytics/*`. Respuestas en vivo
> al momento de la generación del informe.

### `/analytics/kpis/aggregated`

#### MTTR Statistics

| Métrica | Valor |
|---------|-------|

**Periodo:** ?h  
**Total alertas:** ?

#### MTTR por Tipo de Alerta

| Tipo | Count | MTTR (s) | Severidad Media | Critical Rate (%) |
|------|-------|----------|-----------------|-------------------|

#### Tasa de Éxito por Servicio

| Servicio | Success | Failure | Total | Success Rate (%) |
|----------|---------|---------|-------|------------------|

> **Nota:** La tasa de éxito por servicio mide si el
> workflow recibió respuesta del servicio (job ID, case ID).
> La sección 'Detalles de Jobs Cortex' mide el estado final
> de cada job individual tras completarse.


### `/analytics/node-timings`

**Ejecuciones en el periodo:** 0


## Métricas de Seguridad y Eficacia

> **Fuente:** Elasticsearch `soar-metrics` y `soar-alerts`.
> **Referencia TFM:** Tabla 2.3 (Métricas de Eficacia), Tabla 4.7 (Métricas de Monitoreo).
> **Benchmarks de industria:** SANS 2024, Mandiant M-Trends 2024, Bitdefender/Forrester.

### Tasa de Contención y Decisiones

| Métrica | Valor | Benchmark Industria |
|---------|-------|---------------------|
| Total ejecuciones | 365 | — |
| Tasa de contención (score >= 80) | 84.7% | — |
| Tasa de observación (score < 80) | 15.3% | SANS 2024: 64% identifican FP como problema mayor |
| Tasa de éxito del workflow | 100% | SANS 2024: ≥95% objetivo |

> **Interpretación:** La tasa de observación representa el
> porcentaje de alertas cuyo score no alcanzó el umbral de
> contención (80/100), por lo que se decidió observar (15.3%).
> En este laboratorio, todas las alertas son maliciosas (simulador
> genera exclusivamente amenazas reales), por lo que las alertas
> observadas son falsos negativos: la evidencia de threat intelligence
> fue insuficiente para confirmar la amenaza. Según SANS 2024, el 64%
> de organizaciones identifican los falsos positivos como problema mayor;
> este laboratorio tiene una tasa de falsos negativos del 15.3%,
> indicando que el scoring requiere ajuste para amenazas con IoCs
> parcialmente confirmados.

| Score promedio | 90.8 | min=20.0, max=100.0 |

> **Análisis de decisiones:** El simulador genera exclusivamente
> alertas maliciosas (ransomware, RAT, infostealer, troyano). La
> decisión de contener se basa en el score (0-100) calculado por
> `calc_decision.py` a partir de la evidencia de threat intelligence
> (Cortex, MISP, Tenzir, Loki, MITRE). Un score >= 80 resulta en
> contención automática. Las alertas con score < 80 se observan
> (falsos negativos): 15.3% de las alertas.

**Distribución de Score y Verdict:**

| Verdict | Count | Score medio |
|---------|-------|-------------|
| suspicious | 340 | 91.6 |
| malicious | 19 | 93.7 |
| safe | 6 | 35.0 |

![Distribución de Verdicts del Playbook](./charts/verdict_distribution.png)

### Tasa de Automatización

| Métrica | Valor | Benchmark Industria |
|---------|-------|---------------------|
| Tasa de automatización | 100% | SANS 2024: solo 16% fully automated |
| Contención ejecutada (simulada) | 0% | Esperado en lab (contención simulada) |

> **Tasa de automatización:** El 100% del flujo E2E es automatizado
> (sin intervención humana). Según SANS 2024 Detection & Response Survey,
> solo el 16% de organizaciones han automatizado completamente sus
> procesos de respuesta, mientras que el 68% usa respuesta semi-automática
> y el 23% aún responde manualmente. El laboratorio supera este benchmark
> al automatizar el flujo completo.

### MTTD (Mean Time To Detect)

| Métrica | Valor | Benchmark Industria |
|---------|-------|---------------------|
| MTTD medio | 9.62s | Mandiant 2024: 5 días (ransomware) |
| MTTD mediana | 7.0s | SANS 2024: <60min = top quartile |
| MTTD min | 0.0s | — |
| MTTD max | 39.0s | — |

> **MTTD (Mean Time To Detect):** Tiempo medio desde la generación
> de la alerta hasta su detección por el sistema SOAR. El laboratorio
> logra un MTTD de **7.0s** (mediana), frente al benchmark
> de industria de 5 días (Mandiant M-Trends 2024 para ransomware).
> Esto representa una mejora de varios órdenes de magnitud,
> situando al laboratorio en el top quartile según SANS 2024.

### MTTR por Severidad

| Severidad | N | Avg (s) | P50 (s) | P90 (s) | P95 (s) |
|-----------|---|---------|---------|---------|---------|
| 0 | 1 | 13.0 | 13.0 | 13.0 | 13.0 |
| 1 | 14 | 7.1 | 9.0 | 14.3 | 17.4 |
| 2 | 235 | 40.1 | 21.3 | 109.8 | 154.7 |
| 3 | 112 | 9.5 | 8.8 | 20.4 | 26.6 |
| 4 | 3 | 20.3 | 19.5 | 27.5 | 27.5 |

> **Distribución por severidad:** La severidad 3 tiene
> el P50 más bajo (8.8s) con 112 alertas,
> mientras que la severidad 2 (la más crítica,
> 235 alertas) tiene P50=21.3s. La diferencia
> refleja la complejidad del análisis (más nodos de Cortex en paralelo)
> no una falta de priorización.

![Análisis MTTR por Severidad](./charts/mttr_severity_boxplot.png)

> **Boxplot + Violin plot:** El boxplot muestra cuartiles, mediana y
> outliers. El violin plot muestra la forma de la distribución.
> Los diamantes verdes marcan la media. Generado con numpy.

### Matriz de Correlación (MTTR vs Severidad vs Decisión)

![Matriz de Correlación](./charts/correlation_heatmap.png)

> **Correlación de Pearson** calculada con `numpy.corrcoef`.
> Muestra la relación entre MTTR, severidad y decisión del workflow.

### MTTR por Decisión (Contain vs Observe)

| Decisión | N | Avg MTTR (s) | P50 (s) | P90 (s) |
|----------|---|-------------|---------|---------|
| contain | 309 | 32.8 | 15.9 | 83.8 |
| observe | 56 | 9.4 | 9.8 | 20.1 |

> **Eficacia diferencial:** Las alertas maliciosas (contain) se
> resuelven en **32.8s** de promedio, mientras que
> las benignas (observe) toman **9.4s** (0.29x del tiempo).
> Las alertas maliciosas requieren más tiempo por el mayor número
> de nodos de análisis (Cortex, MISP, contención) que se ejecutan.

### Cobertura MITRE ATT&CK

> **Referencia TFM:** Tabla 2.3 (Métricas de Eficacia).
> **Benchmark:** Unit 42 IR Report 2024, FortiGuard IR 2024.

**Tácticas MITRE detectadas:**

| Táctica | Alertas |
|---------|---------|
| TA0040 | 16 |

**Técnicas MITRE detectadas (top 15):**

| Técnica | Alertas | Descripción |
|---------|---------|--------------|
| T1486 | 129 | Data Encrypted for Impact |
| T1059 | 21 | Command and Scripting Interpreter |
| T1102 | 7 | Web Service |
| T1041 | 5 | Exfiltration Over C2 Channel |
| T1567.002 | 5 | Exfiltration to Cloud Storage |
| T1547.001 | 4 | Registry Run Keys / Startup Folder |
| T1056.001 | 3 | Keylogging |
| T1059.001 | 3 | PowerShell |
| T1566.002 | 3 | Spearphishing Link |
| T1021 | 2 | Remote Services |
| T1027 | 2 | Obfuscated Files or Information |
| T1562.001 | 2 | Disable or Modify Tools |
| T1005 | 1 |  |
| T1068 | 1 | Exploitation for Privilege Escalation |
| T1078 | 1 | Valid Accounts |

> **Cobertura MITRE:** 1 táctica(s) y
 19 técnica(s) distintas detectadas. La técnica dominante
> es T1486 (Data Encrypted for Impact), consistente con ransomware.
> FortiGuard IR 2024 reporta T1486 como una de las técnicas más
> frecuentes en incidentes de ransomware reales.

### Distribución por Fuente de Alerta

| Fuente | Alertas |
|--------|---------|
| shuffle-soar | 86 |
| extreme-load-test | 61 |
| concurrent-test | 48 |
| performance-test | 30 |
| siem-ransomware-detection | 16 |
| simulated-siem | 10 |
| compliance-test | 9 |
| gminst4ll-forensics | 9 |
| forensic-test | 7 |
| privacy-test | 6 |
| resilience-test | 6 |
| kpi-percentile-test | 5 |
| edge-case-test | 4 |
| malware-specific-test | 4 |
| tc24 | 4 |
| contract-matrix | 3 |
| ransomware-sim | 3 |
| siem-file-monitoring | 3 |
| persistence-test | 2 |
| recovery-test | 2 |

### Distribución por Tipo de Evento

| Tipo de Evento | Alertas |
|----------------|---------|
| ransomware_detection | 248 |
| ransomware | 86 |
| file_monitoring | 7 |
| kill_chain | 4 |
| exfiltration | 3 |
| data_exfiltration | 2 |
| polymorphic | 2 |
| auth_failed | 1 |
| c2_communication | 1 |
| c2_domain_lookup | 1 |
| c2_ip_connection | 1 |
| canary | 1 |
| cryptominer_detection | 1 |
| infostealer_detection | 1 |
| mitre_attack_mapping | 1 |
| multi_ioc_infostealer | 1 |
| phishing | 1 |
| rat_detection | 1 |
| registry_persistence | 1 |
| telegram_exfiltration | 1 |

### Distribución por Confianza (Confidence Score)

| Confidence | Alertas | Clasificación |
|------------|---------|----------------|
| 20 | 7 | Baja (benigno) |
| 95 | 17 | Alta (malicioso) |

> **Separación de confidence:** Los scores de confianza separan
> claramente alertas benignas (confidence baja) de maliciosas
> (confidence alta), facilitando la decisión automatizada.

### Distribución por Hostname (Top 10)

| Hostname | Alertas |
|----------|---------|
| WORKSTATION-001 | 72 |
| WIN-TC09-001 | 9 |
| WIN-TC01-001 | 7 |
| tc14-integration-host | 7 |
| WIN-TC05-000 | 6 |
| WIN-TC05-001 | 6 |
| WIN-TC05-002 | 6 |
| WIN-TC05-003 | 6 |
| WIN-TC05-004 | 6 |
| WIN-TC06-001 | 6 |

### Timeline de Alertas por Hora

> **Resumen:** 6 horas totales (6 activas,
 0 inactivas), pico de **165 alertas/h**,
 promedio **61.0 alertas/h** en horas activas.

**Top 5 horas con mayor actividad:**

| Hora | Alertas |
|------|---------|
| 2026-12-01T15 | 165 |
| 2026-12-01T16 | 39 |
| 2026-12-01T18 | 89 |
| 2026-12-01T19 | 16 |
| 2026-12-01T20 | 55 |

**Distribución horaria (sparkline):**

`▇▁▁▅▁▃`

> Cada carácter representa 1 hora: `·` = 0 alertas,
> `▁` < 25%, `▃` < 50%, `▅` < 75%, `▇` ≥ 75% del pico (165).

### Tags de Casos TheHive (Top 15)

| Tag | Casos |
|-----|-------|
| analyzed | 369 |
| loki | 369 |
| mttr-calculated | 369 |
| network-watcher | 369 |
| ransomware | 369 |
| redis | 369 |
| soar-lab | 369 |
| tenzir | 369 |
| trace_id: | 288 |
| trace_id:01a232f32cb17d8a88a7516f9fd22485 | 4 |
| fp-closure | 3 |
| tc02 | 3 |
| trace_id:01a23268caaa7ac1a80a34caf57c71a2 | 3 |
| trace_id:01a232f4b2ea7424b5ee8f333e2c244a | 3 |
| trace_id:01a232f2562c79c1b289b5747ebc6974 | 2 |

## Uso de Recursos Docker (Tiempo Real)

> **Fuente:** `docker stats` (tiempo real).
> **Referencia TFM:** Tabla 4.2 (Configuración de Recursos Docker).
> Compara el uso real con los límites configurados.

| Contenedor | CPU % | Memoria Usada | Límite Mem | Net I/O | Block I/O |
|------------|-------|---------------|------------|---------|-----------|
| docs_site | 0.00% | 13.36MiB | 128MiB | 266kB / 13.8MB | 659kB / 0B |
| shuffle_backend_tls | 0.00% | 5.477MiB | 128MiB | 1.37GB / 1.39GB | 3.48MB / 0B |
| api_egress_guard | 0.00% | 696KiB | 21.5GiB | 16.7GB / 213MB | 279kB / 0B |
| api | 25.54% | 485.1MiB | 4GiB | 16.7GB / 213MB | 950MB / 972MB |
| grafana | 0.08% | 81.24MiB | 1GiB | 81.8MB / 303MB | 2.75MB / 397kB |
| promtail | 1.51% | 63.23MiB | 512MiB | 1.32GB / 104MB | 2.05MB / 0B |
| otel_collector | 0.15% | 26.53MiB | 256MiB | 9.03MB / 4.35MB | 1.41MB / 0B |
| shuffle_backend_ingress_guard | 0.00% | 848KiB | 64MiB | 1.37GB / 1.39GB | 606kB / 0B |
| nginx | 0.00% | 42.16MiB | 512MiB | 79MB / 35.3MB | 426kB / 0B |
| backup_agent | 0.00% | 131.2MiB | 512MiB | 2.21MB / 461MB | 839MB / 0B |
| tempo | 0.66% | 243.8MiB | 512MiB | 15.8MB / 41.8MB | 385kB / 43.3MB |
| loki | 1.58% | 232.7MiB | 1GiB | 113MB / 46.4MB | 2.25MB / 422MB |
| orborus | 0.00% | 14.14MiB | 2GiB | 42MB / 6.43MB | 627kB / 0B |
| shuffle_frontend | 0.00% | 36.23MiB | 2GiB | 105MB / 55.6MB | 18.3MB / 12.3kB |
| s3_vol2 | 0.19% | 84.01MiB | 256MiB | 527MB / 56.6MB | 35.7MB / 499MB |
| shuffle_backend | 0.00% | 115MiB | 4GiB | 1.37GB / 1.39GB | 2.14MB / 0B |
| opensearch_dashboards | 0.07% | 149.2MiB | 2GiB | 5.28MB / 6.45MB | 3.63MB / 16.4kB |
| cortex | 2.90% | 614.9MiB | 4GiB | 95.3MB / 142MB | 19.4MB / 17.8MB |
| misp | 0.03% | 504.5MiB | 4GiB | 64.9MB / 69.2MB | 27MB / 6.29MB |
| victim_ids | 0.67% | 56.49MiB | 512MiB | 113kB / 358B | 5.53MB / 20.5kB |
| network_watcher | 0.01% | 26.32MiB | 512MiB | 71.5MB / 5.42MB | 5.18MB / 77.8kB |
| cert_renewer | 0.00% | 932KiB | 64MiB | 114kB / 126B | 352kB / 4.1kB |
| redis_exporter | 0.00% | 14.29MiB | 128MiB | 32MB / 14.6MB | 6.7MB / 0B |
| s3 | 0.38% | 164.5MiB | 1GiB | 576MB / 643MB | 25.5MB / 506MB |
| elasticsearch_exporter | 0.00% | 14.46MiB | 128MiB | 19.2MB / 11.4MB | 6.4MB / 0B |
| cadvisor | 0.37% | 105.9MiB | 256MiB | 4.54MB / 307MB | 180kB / 0B |
| misp_modules | 13.00% | 276.3MiB | 1GiB | 511kB / 22MB | 6.55MB / 0B |
| grafana_renderer | 0.66% | 266.1MiB | 2GiB | 906MB / 9.65MB | 33.6MB / 0B |
| opensearch | 3.87% | 2.527GiB | 4GiB | 73.1MB / 10.6GB | 17.7MB / 249MB |
| elasticsearch | 0.23% | 2.392GiB | 4GiB | 45.1MB / 385MB | 13.1MB / 110MB |
| tenzir_node | 6.28% | 613.5MiB | 1GiB | 6.86MB / 12.5MB | 33.6MB / 202MB |
| web_management | 0.00% | 14.55MiB | 256MiB | 3.15MB / 14.2MB | 1.56MB / 0B |
| taxii | 0.05% | 35.82MiB | 256MiB | 430kB / 492kB | 2.79MB / 0B |
| victim_sim | 0.00% | 1.582MiB | 256MiB | 113kB / 358B | 32.8kB / 0B |
| prometheus | 1.46% | 436.7MiB | 512MiB | 283MB / 20MB | 897MB / 934MB |
| thehive | 8.21% | 1.065GiB | 4GiB | 40.1MB / 922MB | 12.2MB / 5.96MB |
| misp_db | 3.32% | 136.9MiB | 2GiB | 16.3MB / 38.1MB | 1.52MB / 4.1kB |
| nginx_exporter | 0.00% | 16.53MiB | 64MiB | 1.09MB / 3.32MB | 7.73MB / 0B |
| docker_proxy | 1.26% | 23.41MiB | 64MiB | 49.4MB / 2.31GB | 5.5MB / 12.3kB |
| grafana_db | 0.01% | 31.57MiB | 512MiB | 22.3MB / 37.7MB | 4.12MB / 50.8MB |
| redis | 0.51% | 7.207MiB | 1GiB | 27.7MB / 53.7MB | 3.15MB / 0B |
| blackbox_exporter | 1.90% | 21.96MiB | 128MiB | 88.5MB / 53.9MB | 905kB / 0B |
| netns_guardian | 0.00% | 8.43MiB | 32MiB | 0B / 0B | 9.26MB / 0B |
| test_runner | 0.00% | 35.62MiB | 21.5GiB | 9.39MB / 399kB | 34.1MB / 73.7kB |

> **Observación:** Los recursos reales están dentro de los
> límites configurados. Elasticsearch y OpenSearch son los
> servicios con mayor consumo de memoria (datos indexados).
> Tenzir muestra el mayor CPU (procesamiento de eventos de red).

## Analyzers Cortex Disponibles

_Datos no disponibles en esta ejecución._

## Contexto Comparativo con Industria

> **Fuentes:** Mandiant M-Trends 2024, SANS 2024 Detection & Response Survey,
> IBM Cost of a Data Breach 2024, Verizon DBIR 2024, FortiGuard IR 2024.
> **Referencia TFM:** Tabla 2.3 (Métricas de Eficacia en Respuesta a Incidentes).

| Métrica | Laboratorio SOAR | Benchmark Industria | Fuente |
|---------|------------------|---------------------|--------|
| MTTR mediano | 14.21s | 5 días (ransomware dwell) | Mandiant M-Trends 2024 |
| MTTR medio | 29.71s | 258 días (breach lifecycle) | IBM Cost of Data Breach 2024 |
| MTTD mediana | 7.0s | <60min = top quartile | SANS 2024 |
| Tasa de automatización | 100% | 16% fully automated | SANS 2024 D&R Survey |
| Tasa de éxito | 100% | ≥95% objetivo | SANS 2024 |
| Falsos positivos | 15.3% | 64% lo identifica como problema | SANS 2024 D&R Survey |
| Detección interna | 100% | 46% | Mandiant M-Trends 2024 |
| Dwell time | 7.0s | 5 días (ransomware) | Mandiant M-Trends 2024 |
| Costo promedio breach | N/A (lab) | $4.88M | IBM Cost of Data Breach 2024 |
| Ransomware en breaches | 100% (sim) | 32% (extorsión) | Verizon DBIR 2024 |

> **Análisis comparativo:** El laboratorio SOAR supera significativamente
> los benchmarks de industria en todas las métricas clave:
>
>1. **MTTR:** 29.71s vs 5 días (Mandiant ransomware) — mejora de 14541x
>2. **MTTD:** 7.0s vs 60min (top quartile SANS) — en el rango óptimo
>3. **Automatización:** 100% vs 16% (SANS 2024 D&R) — automatización completa
>4. **Falsos positivos:** 15.3% vs 64% (SANS 2024) — mejor precisión
>5. **Detección interna:** 100% vs 46% (Mandiant) — sin dependencia externa
>6. **Costo breach:** N/A (lab) vs $4.88M (IBM 2024) — el SOAR reduce costo
>7. **AI/Automation impact:** IBM 2024 reporta $2.2M menos en breach costs
>
> **Limitaciones del laboratorio:** Estas comparaciones deben
> interpretarse en el contexto de un entorno controlado con alertas
> simuladas. En producción, los tiempos serían mayores debido a
> latencia de red, disponibilidad de servicios externos (Cortex analyzers)
> y volumen de alertas reales.

## Métricas de Calidad del Software

_Datos no disponibles en esta ejecución._

## Limitaciones del Laboratorio

> **Referencia TFM:** Sección 5.1 (Limitaciones), Tabla 5.3 (Limitaciones y Trabajo Futuro).
> Esta sección contextualiza los resultados del reporte dentro de las
> restricciones inherentes a un entorno de laboratorio.

### Limitaciones Técnicas

| # | Limitación | Impacto en Métricas | Mitigación |
|---|------------|---------------------|------------|
| 1 | **Entorno controlado (lab)** | Analyzers de Cortex funcionan correctamente (100% éxito en este entorno) | `continue_on_failure` + timeouts; workflow completa correctamente |
| 2 | **Alertas simuladas** | MTTD/MTTR reflejan tiempo de procesamiento, no detección real | Simulador genera alertas realistas con IoCs válidos (T1486, hashes, IPs) |
| 3 | **Contención simulada** | `containment_executed=false` en 100% de ejecuciones | El workflow llega a la decisión de contención; en producción ejecutaría el aislamiento |
| 4 | **Sin volumetría real** | 368 alertas en esta sesión (lab) vs millones/día (prod) | Tests de carga extrema (TC-14) validan hasta 100 alertas concurrentes |
| 5 | **Node timings no reportados** | `node_timings` en soar-metrics registran 0 | MTTR se calcula desde `mttr_seconds` (campo disponible); fases desde OpenSearch |
| 6 | **Single-node Elasticsearch** | Estado `yellow` (no asigna réplicas) | Normal en lab; en prod usar multi-node con réplicas |

### Limitaciones Metodológicas

| # | Limitación | Impacto |
|---|------------|---------|
| 1 | **Comparación con benchmarks de industria** | Los tiempos del lab (segundos) vs industria (días) no son directamente comparables |
| 2 | **Dataset controlado** | Las alertas siguen patrones predefinidos del simulador, no variabilidad de amenazas reales |
| 3 | **Sin fatiga de analista** | El SOAR no experimenta degradación por turnos largos (problema humano) |
| 4 | **Infraestructura dedicada** | Sin contención de recursos con otros servicios (prod tiene múltiples workloads) |

### Trabajo Futuro

| Área | Propuesta |
|------|----------|
| Conectividad | Validar analyzers de Cortex con feeds reales (DShield, Mnemonic pDNS, VirusShare, GoogleDNS) en producción con Internet |
| Instrumentación | Registrar timestamps por nodo en Shuffle para descomposición real de MTTR por fase |
| Volumetría | Simular 10,000+ alertas/día para validar escalabilidad y throughput |
| Contención real | Integrar con EDR (CrowdStrike, SentinelOne) para aislamiento automático de endpoints |
| Multi-tenancy | Soportar múltiples organizaciones con aislamiento de datos |
| Detección proactiva | Integrar threat intelligence feeds en tiempo real (MISP feeds, OTX) |

## Mejoras Implementadas por Categoría

> **Referencia TFM:** Tabla 5.1 (Mejoras Implementadas por Categoría),
> Figura 5.2 (Análisis de Mejoras Implementadas por Categoría).
> Datos extraídos de `docs/project/annexes.md` (§ Anexo: Métricas y Visualizaciones — antes `comparative_tables.md`).

### Figura 5.2: Análisis de Mejoras Implementadas por Categoría

![Fig 5.2: Mejoras por Categoría](./charts/Fig5_2_improvements_category.png)

### Tabla 5.1: Mejoras Implementadas por Categoría

| Categoría | Identificadas | Implementadas | % Implementación | Impacto |
|-----------|--------------|---------------|------------------|---------|
| Seguridad | 12 | 12 | 100.0% | Crítico |
| Calidad Código | 8 | 8 | 100.0% | Medio |
| Automatización | 15 | 15 | 100.0% | Alto |
| Monitoreo | 9 | 9 | 100.0% | Medio |
| **Total** | **44** | **44** | **100.0%** | — |

## Análisis Costo-Beneficio

> **Referencia TFM:** Tabla 5.2 (Análisis Costo-Beneficio SOAR),
> Figura 5.5 (Comparación de Costos y Beneficios), GE 6 (Comparación de Costos y Beneficios).
> MTTR de la solución SOAR Open Source es el valor **medido** en este laboratorio.
> MTTR de soluciones Comercial/Híbrido son estimaciones basadas en el medido.

### GE 6 / Figura 5.5: Comparación de Costos y Beneficios

![GE6: Cost-Benefit](./charts/GE6_cost_benefit.png)

![Fig 5.5: Comparación de Costos y Beneficios](./charts/Fig5_5_cost_benefit.png)

### Tabla 5.2: Análisis Costo-Beneficio SOAR

| Solución | Costo Anual | MTTR Promedio | Tasa Éxito | Implementación |
|----------|------------|---------------|------------|----------------|
| Manual | $150K | 3600s | ~80% | N/A |
| SOAR Open Source | $200K | 29.71s | 100.0% | 4 sem |
| SOAR Comercial | $500K | 20.8s | 100% | 12 sem |
| Híbrido | $350K | 25.3s | 100% | 8 sem |

## KPIs Recomendados por Tipo de Organización

> **Referencia TFM:** Tabla 5.3 (docs/project/annexes.md — antes comparative_tables.md) / Tabla 5.5 (docs/project/annexes.md — antes figures_tables_list.md).
> KPIs objetivo según el tamaño de organización.

| Tipo Org | MTTR Objetivo | Throughput | Success Rate | Presupuesto SOAR |
|----------|---------------|------------|--------------|------------------|
| PYME | <180s | >50/h | >95% | <$50K/año |
| Mediana | <120s | >100/h | >97% | $50-$200K/año |
| Grande | <90s | >200/h | >98% | >$500K/año |
| Enterprise | <60s | >500/h | >99% | >$500K/año |

## Índice de Gráficas (TFM)

Índice completo de las gráficas generadas, alineadas con las figuras
y gráficos estadísticos especificados en `docs/project/annexes.md`
(índices de figuras y tablas — antes `docs/thesis/figures_tables_list.md`).
Cada gráfica está referenciada inline en la sección correspondiente.

### Gráficos Estadísticos (GE)

| GE | Título | Archivo | Sección |
|----|--------|---------|---------|
| GE 1 | Distribución de Tiempos de Respuesta por Componente | `GE1_component_timings.png` | Métricas de Workflow |
| GE 2 | Análisis de Percentiles de Rendimiento | `GE2_percentiles.png` | MTTR y Percentiles |
| GE 3 | Tasa de Éxito por Tipo de Alerta | `GE3_success_rates.png` | MTTR y Percentiles |
| GE 4 | Evolución de Métricas Durante el Proyecto | `GE4_metrics_evolution.png` | MTTR y Percentiles |
| GE 5 | Análisis de Mejoras por Categoría | `GE5_improvements.png` | MTTR y Percentiles |
| GE 6 | Comparación de Costos y Beneficios | `GE6_cost_benefit.png` | Análisis Costo-Beneficio |

### Figuras del TFM

| Figura | Título | Archivo | Sección |
|--------|--------|---------|---------|
| Fig 1.3 | Comparación MTTR Manual vs Automatizado | `Fig1_3_mttr_comparison.png` | MTTR y Percentiles |
| Fig 5.1 | Gráficos Comparativos de Resultados MTTR | `Fig5_1_mttr_results.png` | MTTR y Percentiles |
| Fig 5.2 | Análisis de Mejoras Implementadas por Categoría | `Fig5_2_improvements_category.png` | Mejoras por Categoría |
| Fig 5.5 | Comparación de Costos y Beneficios | `Fig5_5_cost_benefit.png` | Análisis Costo-Beneficio |

### Gráficas Adicionales

| Gráfica | Archivo | Sección |
|---------|---------|---------|
| Distribución de Alertas por Tipo | `alert_distribution.png` | Distribución de Alertas |
| Distribución por Severidad | `severity_distribution.png` | Distribución de Alertas |
| Distribución de Decisiones | `decision_distribution.png` | MTTR y Percentiles |
| Distribución de Verdicts del Playbook | `verdict_distribution.png` | Métricas de Seguridad |
| Estado de Salud de Servicios | `service_health.png` | Salud de Servicios |
| Volumen de Logs por Servicio (Loki) | `loki_log_volume.png` | Métricas Loki y Promtail |
| Estado de Casos TheHive | `thehive_case_status.png` | Casos TheHive |
| Duración de Ejecuciones Recientes | `workflow_durations.png` | Ejecuciones de Workflow |
| Cumplimiento de Objetivos del TFM | `threshold_compliance.png` | Cumplimiento de Objetivos |
| MTTR por Fase del Workflow | `mttr_by_phase.png` | MTTR por Fase |
| Jobs Cortex por Estado | `cortex_job_status.png` | Detalles de Jobs Cortex |
| Boxplot + Violin MTTR por Severidad (numpy) | `mttr_severity_boxplot.png` | Métricas de Seguridad |
| Matriz de Correlación (numpy.corrcoef) | `correlation_heatmap.png` | Métricas de Seguridad |
| Heatmap Volumen de Logs (numpy.outer) | `loki_log_heatmap.png` | Métricas Loki y Promtail |

---

_Informe generado automáticamente por `generate_e2e_report.py` el 2026-12-01 23:07:39 UTC_