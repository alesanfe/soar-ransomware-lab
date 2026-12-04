---
id: DEMO-PRESENTATION-OUTLINE
title: "Esquema de presentación — SOAR Ransomware Lab (TFM)"
description: "Esquema de la presentación del TFM: estructura de slides, capturas necesarias y mensajes clave del laboratorio."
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
related: [DEMO-README, DEMO-DEMO-SCRIPT, DEMO-OFFLINE-DEMO, DEMO-REHEARSAL-CHECKLIST, DOC-C-METADATA, DOC-REPRO-TFM]
tags: [how-to, demo]
---

# Esquema de presentación — SOAR Ransomware Lab (TFM)

## Índice

- [1. Portada](#1-portada)
- [2. Problema y motivación](#2-problema-y-motivación)
- [3. Arquitectura del sistema](#3-arquitectura-del-sistema)
- [4. Pipeline de respuesta (flujo de una alerta)](#4-pipeline-de-respuesta-flujo-de-una-alerta)
- [5. Metodología experimental](#5-metodología-experimental)
- [6. Resultados — efectividad](#6-resultados--efectividad)
- [7. Resultados — robustez y calidad](#7-resultados--robustez-y-calidad)
- [8. Reproducibilidad](#8-reproducibilidad)
- [9. Limitaciones (sección honesta — clave para defensa)](#9-limitaciones-sección-honesta--clave-para-defensa)
- [10. Conclusiones y trabajo futuro](#10-conclusiones-y-trabajo-futuro)
- [11. Cierre / preguntas](#11-cierre--preguntas)

## 1. Portada

- Título: Laboratorio SOAR para respuesta ante ransomware
- Autor, programa, tutor, fecha.
- Logo/diagrama hexagonal de la arquitectura (generar con Graphviz o
  captura de `docs/02-architecture.md`).

## 2. Problema y motivación

- Ransomware: MTTR manual típico horas; cada minuto cuenta.
- Pregunta de investigación: ¿cuánto puede reducir el MTTR un pipeline
  SOAR orchestrado con Shuffle + Cortex + TheHive + MISP?
- Contribución: laboratorio reproducible + evidencia experimental
  cuantificada (no solo funcional).

## 3. Arquitectura del sistema

- Diagrama hexagonal: `src/soar_lab/` (domain/application/infrastructure/
  interfaces) + stack Docker Compose.
- Servicios: TheHive 5, Cortex, Shuffle (+Orborus parcheado), MISP,
  Elasticsearch, OpenSearch, Grafana/Loki/Promtail/Tempo, Redis,
  simulador de alertas.
- Diagrama real: capturar de `docs/02-architecture.md` o diagrama de
  despliegue.

## 4. Pipeline de respuesta (flujo de una alerta)

- Secuencia: alerta SIEM → validación/idempotencia → decisión
  (MISP IoC + Tenzir + red + Loki) → caso TheHive → Cortex analyzers →
  contención → métricas `soar-metrics`.
- Figura: diagrama de secuencia o captura del workflow Shuffle.
- Mencionar D2 gate (alertas rechazadas no indexan métricas).

## 5. Metodología experimental

- Suite E2E: TC-00..TC-42 funcionales + TC-KPI-01..06 + resiliencia +
  visual/a11y/UI.
- Taxonomía de evidencia: test_status / evidence_status / overall_status
  por perfil (pipeline_e2e, resilience, performance, ui_e2e...).
- Campaña limpia: run_id único, artefactos JSON por test, junit.
- Aleatoriedad controlada: pytest-randomly + semilla registrada en
  `environment.json`; flake-hunt para detectar inestabilidad.

## 6. Resultados — efectividad

- Tabla TC: `[N]/[N]` tests E2E en verde (campaña limpia).
- MTTR: media `[~68 s]` vs baseline manual `[3600 s]` → `[~98%]`
  mejora, speedup `[~53×]` (IC95% bootstrap).
- Distribución completa: p50 `[27 s]`, p90 `[174 s]`, p99 `[580 s]` —
  la cola larga existe y se documenta honestamente.
- Gráficos: `docs/thesis/figures/Fig5_1_mttr_results.png`,
  `Fig1_3_mttr_comparison.png`, `GE2_percentiles.png`.

## 7. Resultados — robustez y calidad

- Resiliencia: TC-18 (JVM recycling), TC-36 (outages observabilidad),
  TC-42 — bounded failure + recovery.
- Mutation testing: 6518 mutantes, score detected 100%, killed-only
  72.2% — citar ambas con explicación (timeouts = detección; muestreo
  manual de equivalentes).
- Seguridad: 0 incidentes; scan-secrets limpio; trivy/SBOM en CI.
- Performance: admission path ~20–35 POST/s, P95 < 100 ms (docs/20).

## 8. Reproducibilidad

- `make reproduce-thesis`: cadena completa prereqs→tests→informes→paquete.
- Locks pineados (requirements-*.lock, imágenes @sha256).
- Paquete `reports/repro/soar-tfm-repro-<fecha>/`: REPRODUCE.md,
  dataset anonimizado, results/, pins/, SHA256SUMS.
- Dataset público: 100 alertas deterministas (seed publicada).

## 9. Limitaciones (sección honesta — clave para defensa)

- Laboratorio simulado: datos sintéticos, no incidente real.
- Baseline manual asumido (3600 s), no medido en organización real —
  se reporta sensibilidad {900..7200 s}.
- Timeout-rate de mutación 27.9% — depende de carga de la máquina.
- Single-node ES/OpenSearch: yellow state esperado.
- Cobertura E2E de rutas no críticas menor que la de dominio.

## 10. Conclusiones y trabajo futuro

- Conclusión: pipeline SOAR reduce MTTR ~98% vs baseline manual en el
  laboratorio, con evidencia reproducible y auditada.
- Futuro: validación con datos reales anonimizados de un SOC, comparación
  contra SOAR comerciales, chaos engineering continuo, multi-tenant.

## 11. Cierre / preguntas

- Resumen una frase + invitación a preguntas.
- Anexo: trazabilidad objectives-matrix (20 objetivos), campaign manifest.