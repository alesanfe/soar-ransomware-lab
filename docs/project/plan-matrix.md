---
id: DOC-PLAN-MATRIX
title: "Reevaluar prioridades"
description: "El objetivo de este documento es planificar las semanas y los hitos clave para el desarrollo del laboratorio SOAR,"
type: reference
subtype: report
audience: [reviewer]
owner: soar-team
status: active
criticality: low
language: es
created: 2026-08-25
last_reviewed: 2026-12-02
next_review: 2028-12-01
review_cycle_days: 730
related: [DOC-02-ARCHITECTURE, DOC-OBJECTIVES-SCOPE, DOC-RISKS-DEBT, DOC-06-PROJECT-MANAGEMENT, DOC-GOVERNANCE, DOC-ANNEXES, DOC-09-TRACEABILITY-MATRIX, DOC-70-SMART-OBJECTIVES-EVIDENCE-MATRIX]
tags: [reference, report, project]
---

## Índice

- [Plan de trabajo](#plan-de-trabajo)
  - [1. Resumen](#1-resumen)
  - [Objetivo](#objetivo)
  - [Contexto](#contexto)
  - [2. Alcance](#2-alcance)
  - [Qué cubre](#qué-cubre)
  - [Límites](#límites)
  - [Dependencias](#dependencias)
  - [3. Contenido principal](#3-contenido-principal)
  - [Estrategia de planificación](#estrategia-de-planificación)
  - [Ruta Crítica](#ruta-crítica)
  - [Fases del Proyecto](#fases-del-proyecto)
  - [Fases y cronograma](#fases-y-cronograma)
  - [Flujo Cronológico](#flujo-cronológico)
  - [Dependencias entre Fases](#dependencias-entre-fases)
  - [Recursos y asignación](#recursos-y-asignación)
  - [Plan por semanas](#plan-por-semanas)
  - [Diagrama Gantt por semanas](#diagrama-gantt-por-semanas)
  - [Plan por tareas de la EDT](#plan-por-tareas-de-la-edt)
  - [Diagrama Gantt por tareas EDT](#diagrama-gantt-por-tareas-edt)
  - [Gestión de riesgos](#gestión-de-riesgos)
  - [Identificación de Riesgos](#identificación-de-riesgos)
  - [Estrategias de Mitigación](#estrategias-de-mitigación)
  - [Seguimiento y control](#seguimiento-y-control)
  - [Métricas de Seguimiento](#métricas-de-seguimiento)
  - [Revisión y Ajuste](#revisión-y-ajuste)
  - [4. Validación](#4-validación)
  - [Verificación](#verificación)
  - [Criterios de aceptación](#criterios-de-aceptación)
  - [Evidencias](#evidencias)
  - [5. Problemas](#5-problemas)
  - [Limitaciones](#limitaciones)
  - [Riesgos o incidencias](#riesgos-o-incidencias)
  - [Recomendaciones / troubleshooting](#recomendaciones--troubleshooting)
  - [6. Referencias](#6-referencias)
- [Matriz de requisitos](#matriz-de-requisitos)
  - [Propósito](#propósito)
  - [Leyenda](#leyenda)
  - [Matriz](#matriz)
  - [Resumen de estados](#resumen-de-estados)
  - [Limitaciones principales](#limitaciones-principales)
  - [Referencias](#referencias)

## Plan de trabajo

### 1. Resumen

### Objetivo

El objetivo de este documento es planificar las semanas y los hitos clave para el desarrollo del laboratorio SOAR,
incluyendo entorno, integraciones, playbook, pruebas e informe. La ruta crítica es: docker → servicios → conexiones →
playbook → pruebas → informe.

### Contexto

El proyecto se desarrolla en 18 semanas, desde la definición de alcance y objetivos hasta el informe y cierre. Cada fase
tiene objetivos específicos con entregables e evidencias definidas, alineados con la EDT y los 20 objetivos SMART del
proyecto.

### 2. Alcance

### Qué cubre

Este documento cubre:

- Planificación por semanas con fases y hitos
- Planificación por tareas de la EDT
- Ruta crítica del proyecto
- Diagramas Gantt por semanas y por tareas EDT
- Entregables y evidencias por fase

### Límites

Este documento no cubre:

- Detalles técnicos de implementación (ver docs/02-architecture.md)
- Estrategias de seguridad (ver docs/02-architecture.md)
- Objetivos SMART (ver este documento)
- Alcance del proyecto (ver este documento)
- Gestión de riesgos (ver este documento)

### Dependencias

Este documento depende de:

- Alcance del proyecto (este documento)
- Objetivos SMART (este documento)
- Gestión de riesgos (este documento)
- Arquitectura del sistema (docs/02-architecture.md)

### 3. Contenido principal

### Estrategia de planificación

### Ruta Crítica

La ruta crítica del proyecto es:

1. **Docker**: Configuración de Docker Compose (`infra/docker/compose/docker-compose.yml`,
 `infra/docker/compose/docker-compose.core.yml`, `infra/docker/compose/docker-compose.misp.yml`,
 `infra/docker/compose/docker-compose.opensearch.yml`, `infra/docker/compose/docker-compose.api.yml`,
 `infra/docker/compose/logging/docker-compose.logging.yml`)
2. **Servicios**: Inicialización de TheHive, Cortex, Shuffle, MISP, Elasticsearch, PostgreSQL, Redis, MariaDB
3. **Conexiones**: Webhook, esquema de alerta (`src/soar_lab/config/schemas/__init__.py`) y SIEM simulado (
 `src/soar_lab/simulator/simulate_alerts.py`)
4. **Playbook**: Flujo E2E con contención simulada en Shuffle
5. **Pruebas**: Ejecución de casos (`tests/e2e/TC-01/test_malicious.py`, `tests/e2e/TC-02/`) y cálculo de
 KPIs (`src/soar_lab/domain/services/kpi_analyzer.py`)
6. **Informe**: Documentación técnica (`docs/04-operations.md`,
 `docs/04-operations.md`) y cierre

### Fases del Proyecto

- **Fase 1: Investigación** (3 semanas): Revisión de la literatura, requisitos, selección del stack tecnológico ✅ Finalizada
- **Fase 2: Diseño** (3 semanas): Arquitectura hexagonal, topología Docker, contratos de integración, modelo de scoring ✅ Finalizada
- **Fase 3: Desarrollo** (6 semanas): Playbook E2E, integraciones, simulador SIEM, API FastAPI, stack de monitoreo ✅ Finalizada
- **Fase 4: Validación** (6 semanas): Suite de pruebas, campaña E2E completa, análisis estadístico, mutation testing, documentación 🔄 En cierre (remediación documental completada; pendientes: defensa TFM y aprobación formal)

### Fases y cronograma

### Flujo Cronológico

El proyecto sigue un flujo secuencial de 18 semanas, donde cada fase depende de la anterior. Las tareas críticas están
marcadas en los diagramas Gantt como `:crit` para identificar la ruta crítica.

### Dependencias entre Fases

- Fase 2 depende de Fase 1 (investigación y requisitos definidos)
- Fase 3 depende de Fase 2 (arquitectura y diseño completados)
- Fase 4 depende de Fase 3 (playbook y aplicaciones desplegadas)

### Recursos y asignación

### Plan por semanas

| Semana | Fase / Hito | Objetivo principal | Entregables / Evidencias | Hitos de Validación Intermedia |
| --------- | ------------------------- | ------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------ | -------------------------------------------------------------------- |
| S1-S3 | Fase 1: Investigación | Revisión de literatura, requisitos, selección del stack (sin objetivos SMART específicos) | Documento de requisitos, selección tecnológica | Validación: requisitos aprobados (Semana 3) |
| S4-S6 | Fase 2: Diseño | Arquitectura hexagonal, topología Docker, contratos, modelo de scoring (sin objetivos SMART específicos) | Diseño de arquitectura, contratos de integración | Validación: diseño aprobado (Semana 6) |
| S7-S12 | Fase 3: Desarrollo | Laboratorio, playbook E2E, integraciones, API, CLI, docs-site, web-management (Objetivos 1, 2, 5, 6, 7, 8, 17, 18, 19, 20) | infra/docker/compose/, Makefile, src/soar_lab/, apps/docs-site/, apps/web-management/ | Validación: playbook ejecuta, apps desplegadas (Semana 12) |
| S13-S18 | Fase 4: Validación | Métricas MTTR, pruebas, KPIs, documentación, defensa (Objetivos 3, 4, 9, 10, 11, 12, 13, 14, 15, 16) | tests/, reports/e2e/, docs/thesis/, este documento | Validación: pruebas pasan, KPIs cumplen umbrales, documentación aprobada (Semana 18) |

### Diagrama Gantt por semanas

```mermaid
gantt
title Roadmap por Semanas
dateFormat YYYY-MM-DD
axisFormat %V
section Fases
Fase 1 Investigacion :active, f1, 2026-04-27, 3w
Fase 2 Diseno :crit, f2, after f1, 3w
Fase 3 Desarrollo :crit, f3, after f2, 6w
Fase 4 Validacion :crit, f4, after f3, 6w
```

### Plan por tareas de la EDT

| Tarea EDT | Descripción | Entregables |
| ------------------- | ------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------- |
| 2.1 Plan/roadmap | Crear roadmap visual (Gantt), definir ruta crítica y dependencias | este documento, diagrama Gantt |
| 2.2 Riesgos | Identificar riesgos y mitigaciones | este documento |
| 3.x Arquitectura | Diseñar arquitectura single-host y flujo del playbook | docs/02-architecture.md |
| 4.x Entorno | Configurar Docker Compose, seguridad básica | infra/docker/compose/docker-compose.yml, .env.full |
| 5.x Integraciones | Conectar TheHive, Cortex, Shuffle y SIEM simulado | este documento, src/soar_lab/simulator/simulate_alerts.py |
| 6.x Playbook | Construir flujo E2E con decisiones y contención simulada | docs/04-operations.md |
| 7.x Pruebas | Ejecutar pruebas E2E y calcular KPIs | tests/e2e/*, runtime/results/kpis.csv |
| 8.x Documentación | Redactar informe técnico, manual y cierre | docs/04-operations.md, docs/04-operations.md, este documento |

### Diagrama Gantt por tareas EDT

```mermaid
gantt
title Roadmap por Tareas EDT
dateFormat YYYY-MM-DD
axisFormat %V
section EDT
2.1 Plan roadmap :active, t1, 2025-01-01, 1w
2.2 Riesgos :t2, 2025-01-01, 1w
3.x Arquitectura :crit, t3, 2025-01-08, 1w
4.x Entorno :crit, t4, 2025-01-08, 2w
5.x Integraciones :crit, t5, 2025-01-22, 2w
6.x Playbook :crit, t6, 2025-02-05, 2w
7.x Pruebas :crit, t7, 2025-02-19, 3w
8.x Documentacion :crit, t8, 2025-03-12, 4w
```

### Gestión de riesgos

### Identificación de Riesgos

Los riesgos del proyecto se detallan en este documento. Los riesgos principales incluyen:

- Dependencia de servicios externos (TheHive, Cortex, Shuffle)
- Limitaciones de recursos (8GB RAM mínimo)
- Complejidad de integración entre componentes
- Tiempo de ejecución de pruebas E2E

### Estrategias de Mitigación

- **Backup de configuración**: Mantener copias de configuración en `runtime/backups/`
- **Monitoreo continuo**: Verificar estado de servicios regularmente
- **Documentación detallada**: Facilitar troubleshooting y recuperación
- **Pruebas incrementales**: Validar componentes individualmente antes de integración

### Seguimiento y control

### Métricas de Seguimiento

- **Progreso por fase**: Porcentaje de tareas completadas por semana
- **Hitos alcanzados**: Verificación de entregables principales
- **Desviaciones**: Comparación entre planificado y real
- **KPIs del proyecto**: Tiempo de ejecución, cobertura de pruebas, etc.

### Revisión y Ajuste

- Revisiones semanales del progreso
- Ajustes al plan según desviaciones identificadas
- Comunicación sobre bloqueos y riesgos

### 4. Validación

### Verificación

El plan se verifica mediante:

- Revisión de entregables por semana (este documento, este documento)
- Validación de dependencias entre fases (Makefile targets: `up`, `down`, `test`)
- Confirmación de ruta crítica (diagramas Gantt en este documento)
- Verificación de alineación con EDT (tareas EDT 2.x - 8.x)
- Validación del roadmap mediante revisión manual del diagrama Gantt

### Criterios de aceptación

El plan se considera válido cuando:

- Todas las semanas tienen objetivos y entregables definidos
- La ruta crítica está identificada correctamente
- Las dependencias entre fases son lógicas y alcanzables
- Los diagramas Gantt reflejan la planificación
- El plan está alineado con los objetivos SMART

### Evidencias

Las evidencias de validación incluyen:

- Documento de plan aprobado
- Diagramas Gantt generados
- Checklist de entregables por semana
- Registro de revisiones y aprobaciones

### 5. Problemas

### Limitaciones

- **Plazo fijo**: 7 semanas para completar el proyecto
- **Dependencia secuencial**: Cada fase depende de la anterior
- **Recursos limitados**: Requiere 8GB RAM mínimo y tiempo completo

### Riesgos o incidencias

- **Retrasos en fases críticas**: Cualquier retraso en ruta crítica afecta el proyecto completo
- **Problemas técnicos**: Errores en configuración Docker o servicios
- **Cambios en alcance**: Modificaciones no planificadas pueden afectar el cronograma
- **Falta de tiempo**: Insuficiente tiempo para completar todas las fases

### Recomendaciones / troubleshooting

**Retraso en fase crítica:**

```bash
# Reevaluar prioridades
# Fase S2 (Docker + Seguridad) es crítica
# Priorizar configuración mínima funcional
# Dejar mejoras de seguridad para fases posteriores
```

**Problemas técnicos:**

```bash
# Verificar documentación oficial de componentes
# Revisar logs de Docker
docker logs soar_thehive
docker logs soar_cortex
docker logs soar_shuffle_backend

# Consultar docs/02-architecture.md para troubleshooting
```

**Cambios en alcance:**

- Evaluar impacto en cronograma
- Actualizar plan y comunicar cambios
- Revisar objetivos SMART si es necesario

**Falta de tiempo:**

- Priorizar ruta crítica sobre mejoras opcionales
- Reducir alcance de documentación no crítica
- Enfocarse en entregables principales

### 6. Referencias

- **Repositorio del Proyecto**: [alesanfe/soar-ransomware-lab](https://github.com/alesanfe/soar-ransomware-lab.git)
- **Documentación de Shuffle**: <https://shuffler.io/docs>
- **Documentación de TheHive**: <https://docs.strangebee.com/thehive/>
- **Documentación de Cortex**: <https://docs.strangebee.com/cortex/>
- **Documentación de MISP**: <https://www.misp-project.org/documentation/>
- **Documentación de Elasticsearch**: <https://www.elastic.co/guide/en/elasticsearch/reference/current/index.html>
- **Documentación de Arquitectura**: [docs/02-architecture.md](../02-architecture.md)
- **Documentación de Seguridad**: [docs/02-architecture.md](../02-architecture.md)
- **Objetivos SMART**: [este documento](objectives-scope.md#objetivos-del-proyecto)
- **Alcance del Proyecto**: [este documento](objectives-scope.md#alcance)
- **Gestión de Riesgos**: [este documento](risks-debt.md#riesgos)

---

## Matriz de requisitos

### Propósito

Documento generado en la **FASE 50** del proyecto para registrar el estado de los requisitos principales del SOAR Ransomware Lab tras la auditoría DevOps/QA.

### Leyenda

- **PASS**: Cumple con el requisito sin observaciones.
- **FIXED**: Cumple después de correcciones realizadas.
- **PARTIAL**: Cumple parcialmente; existen limitaciones documentadas.
- **BLOCKED**: Requiere acción del usuario o condiciones externas.
- **FAIL**: No cumple; debe abordarse.

### Matriz

### Resumen de estados

- **PASS / FIXED**: 18
- **PARTIAL**: 1
- **BLOCKED**: 1

### Limitaciones principales

- **R4**: Historial de Git con `.env.full`. Mitigación: no publicar el repo sin purgar; rotar secretos.
- **R18**: Validación de `docker compose config` depende de disponibilidad de `.env.full` y de Docker.

### Referencias

- `.gitignore`
- este documento
- `docs/04-operations.md`
- `docs/05-testing.md`