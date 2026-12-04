---
id: DOC-OBJECTIVES-SCOPE
title: "1. Documentar el cambio de alcance propuesto"
description: "Este documento presenta los objetivos SMART del proyecto y su relación con la Estructura de Desglose del Trabajo (EDT),"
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
related: [DOC-ANNEXES, DOC-02-ARCHITECTURE, DOC-PLAN-MATRIX, DOC-RISKS-DEBT, DOC-04-OPERATIONS, DOC-06-PROJECT-MANAGEMENT, DOC-GOVERNANCE, DOC-INDEX]
tags: [reference, report, project]
---

## Índice

- [Objetivos del proyecto](#objetivos-del-proyecto)
  - [Objetivos principales](#objetivos-principales)
  - [Ubicación de Evidencias](#ubicación-de-evidencias)
  - [Relación con EDT y Repositorio](#relación-con-edt-y-repositorio)
  - [Objetivos específicos](#objetivos-específicos)
  - [Flujo de Cumplimiento de Objetivos](#flujo-de-cumplimiento-de-objetivos)
  - [Métricas de éxito](#métricas-de-éxito)
    - [Tabla de Objetivos SMART y Ubicación de Evidencias](#tabla-de-objetivos-smart-y-ubicación-de-evidencias)
  - [Cronograma](#cronograma)
  - [Diagrama de Gantt del Cronograma de Objetivos](#diagrama-de-gantt-del-cronograma-de-objetivos)
  - [Fases del Proyecto](#fases-del-proyecto)
  - [Hitos](#hitos)
  - [Matriz de Trazabilidad: Objetivos vs Entregables](#matriz-de-trazabilidad-objetivos-vs-entregables)
  - [Hitos Principales](#hitos-principales)
- [Alcance](#alcance)
  - [1. Resumen](#1-resumen)
  - [Objetivo](#objetivo)
  - [Contexto](#contexto)
  - [2. Alcance](#2-alcance)
  - [Qué cubre](#qué-cubre)
  - [Límites](#límites)
  - [Dependencias](#dependencias)
  - [3. Contenido principal](#3-contenido-principal)
  - [Definición del alcance](#definición-del-alcance)
  - [Supuestos](#supuestos)
  - [Componentes Incluidos](#componentes-incluidos)
  - [Componentes Excluidos](#componentes-excluidos)
  - [Justificación del Alcance](#justificación-del-alcance)
  - [Objetivos del proyecto](#objetivos-del-proyecto-1)
  - [Flujo del Playbook](#flujo-del-playbook)
  - [Consideraciones Éticas](#consideraciones-éticas)
  - [Entregables](#entregables)
  - [Matriz de Alcance](#matriz-de-alcance)
  - [Diagrama del Flujo del Playbook](#diagrama-del-flujo-del-playbook)
  - [Arquitectura del Laboratorio](#arquitectura-del-laboratorio)
  - [Infraestructura Recomendada](#infraestructura-recomendada)
  - [Métricas de Éxito](#métricas-de-éxito-1)
  - [Matriz de Trazabilidad: Componentes vs Objetivos SMART](#matriz-de-trazabilidad-componentes-vs-objetivos-smart)
  - [Criterios de exclusión](#criterios-de-exclusión)
  - [Componentes No Incluidos](#componentes-no-incluidos)
  - [Restricciones y suposiciones](#restricciones-y-suposiciones)
  - [Restricciones](#restricciones)
  - [Suposiciones](#suposiciones)
  - [4. Validación](#4-validación)
    - [Verificación](#verificación)
  - [Criterios de aceptación](#criterios-de-aceptación)
  - [Evidencias](#evidencias)
  - [5. Problemas](#5-problemas)
    - [Limitaciones](#limitaciones)
  - [Riesgos o incidencias](#riesgos-o-incidencias)
  - [Recomendaciones / troubleshooting](#recomendaciones--troubleshooting)
  - [Procedimientos Específicos de Gestión de Cambios de Alcance](#procedimientos-específicos-de-gestión-de-cambios-de-alcance)
  - [Checklist de Validación de Alcance Antes de Desarrollo](#checklist-de-validación-de-alcance-antes-de-desarrollo)
  - [6. Referencias](#6-referencias)

## Objetivos del proyecto

Este documento presenta los objetivos SMART del proyecto y su relación con la Estructura de Desglose del Trabajo (EDT),
indicando dónde se almacenarán las pruebas y evidencias en el repositorio para garantizar la trazabilidad y validación
académica.

El proyecto se basa en la EDT definida y el contexto del laboratorio SOAR para respuesta ante incidentes de ransomware.
Cada objetivo está alineado con las tareas del EDT y vinculado con la estructura del repositorio, asegurando
trazabilidad y organización académica rigurosa. Las evidencias se almacenarán en ubicaciones específicas del repositorio
para facilitar su validación.

Este documento cubre:

- 20 objetivos SMART definidos para el proyecto
- Métricas y umbrales para cada objetivo
- Métodos de medida y ubicación de evidencias
- Relación entre objetivos y EDT
- Estructura del repositorio para almacenamiento de evidencias

Este documento no cubre:

- Detalles técnicos de implementación (ver docs/02-architecture.md)
- Estrategias de seguridad (ver docs/02-architecture.md)
- Planificación detallada del proyecto (ver este documento)
- Alcance del proyecto (ver este documento)

Este documento depende de:

- EDT definida (este documento)
- Alcance del proyecto (este documento)
- Documentación de arquitectura (docs/02-architecture.md)
- Estrategia de pruebas (docs/05-testing.md)

### Objetivos principales

### Ubicación de Evidencias

Las evidencias se almacenarán en:

- **Pruebas Unitarias y E2E**: `tests/unit/` (pruebas unitarias), `tests/e2e/TC-01/test_malicious.py` (escenario
 malicioso), `tests/e2e/TC-02/` (escenario benigno)
- **Resultados y Métricas**: `runtime/results/kpis.csv` (archivo CSV con KPIs calculados)
- **Documentación Técnica y Validación**: `docs/04-operations.md` (playbook E2E),
 `docs/05-testing.md` (estrategia de pruebas)
- **Logs del Flujo**: `runtime/logs/playbook_execution.log` (logs de ejecución del playbook)

### Relación con EDT y Repositorio

Cada objetivo corresponde a tareas específicas del EDT:

- **Infraestructura (EDT 4.x)**: Objetivos 1, 8, 13, 14.
- **Playbook y scripts (EDT 5.x, 6.x)**: Objetivos 2, 5, 6.
- **Pruebas y métricas (EDT 7.x)**: Objetivos 3, 9, 10, 15, 16, 17, 18, 19.
- **Documentación y cierre (EDT 8.x)**: Objetivos 4, 11, 12, 20.

La estructura del repositorio soporta esta organización, con carpetas dedicadas para pruebas (`tests/`), resultados (
`runtime/results/`), documentación (`docs/`) y scripts (`scripts/`), garantizando la trazabilidad necesaria para un
TFM académico riguroso.

**Estructura del repositorio:**

- `tests/unit/` - pruebas unitarias de componentes individuales (conteo dinámico: `pytest --collect-only -q tests/unit/ | find /c /v ""` en Windows o `| wc -l` en Linux/macOS)
- `tests/e2e/TC-01/test_malicious.py` - Test E2E escenario malicioso
- `tests/e2e/TC-02/` - Test E2E escenario benigno
- `tests/e2e/TC-03/` - Test E2E casos extremos
- `runtime/results/kpis.csv` - Archivo CSV con KPIs calculados por `src/soar_lab/domain/services/kpi_analyzer.py`
- `src/soar_lab/simulator/simulate_alerts.py` - Módulo para enviar alertas simuladas
- `src/soar_lab/application/use_cases/backup_service.py` - Servicio de backup/restore
- `infra/docker/compose/docker-compose.yml` - Compose principal
- `infra/docker/compose/docker-compose.core.yml` - Compose servicios core
- `infra/docker/compose/docker-compose.misp.yml` - Compose MISP
- `infra/docker/compose/docker-compose.api.yml` - Compose API y docs
- `infra/docker/compose/logging/docker-compose.logging.yml` - Compose stack de logging
- `Makefile` - Automatización de despliegue y gestión

### Objetivos específicos

### Flujo de Cumplimiento de Objetivos

1. **Fase de Infraestructura**: Implementación del laboratorio, API, CLI y automatización (Objetivos 1, 8, 13, 14)
2. **Fase de Desarrollo**: Playbook E2E, integración SIEM y contención simulada (Objetivos 2, 5, 6)
3. **Fase de Validación**: Métricas MTTR, pruebas especializadas y KPIs (Objetivos 3, 9, 10, 15, 16, 17, 18, 19)
4. **Fase de Cierre**: Documentación técnica, analytics, preparación defensa y evidencia de aprobación (Objetivos 4, 11,
 12, 20)

### Métricas de éxito

#### Tabla de Objetivos SMART y Ubicación de Evidencias

| Nº | Objetivo | Descripción | Métrica | Umbral | Método de Medida | Evidencia |
| ---- | -------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------- | ------------------------------------ | ------------------------------------------------------------------------------ | --------------------------------------------------------------------------------------------------------------------------- |
| 1 | Implementación del Laboratorio | Desplegar entorno reproducible con TheHive, Cortex y Shuffle mediante Docker Compose (`infra/docker/compose/docker-compose.yml`, `infra/docker/compose/docker-compose.core.yml`). | Servicios activos | 100% contenedores funcionando | Verificación con `docker ps` y `make up` | Implementado |
| 2 | Desarrollo del Playbook E2E | Crear flujo automatizado desde alerta hasta contención simulada en Shuffle (`docs/04-operations.md`). | Ejecución completa | 2 escenarios (malicioso y benigno) | Logs del SOAR y casos en TheHive | Implementado |
| 3 | Validación de Métricas MTTR | Medir tiempo de respuesta desde alerta hasta contención mediante timestamps en logs. | Percentiles p50 y p90 | p50 ≤ 120 s; p90 ≤ 180 s | Timestamps y cálculo estadístico con `src/soar_lab/domain/services/kpi_analyzer.py` | Implementado |
| 4 | Documentación Técnica | Generar documentación completa (arquitectura, configuración, resultados, API, docs-site, CLI, analytics). | Documento final | 100% apartados completados | Checklist y revisión | En progreso |
| 5 | Integración SIEM Simulada | Configurar SIEM simulado para generar alertas mediante `src/soar_lab/simulator/simulate_alerts.py`. | Alertas procesadas | 100% sin errores | Logs en Shuffle y casos en TheHive | Simulado |
| 6 | Contención Simulada | Implementar contención simulada en el playbook E2E (`docs/04-operations.md`). | Acciones ejecutadas | 100% completadas | Logs del servicio y confirmación en flujo | Simulado |
| 7 | Seguridad del Entorno | Garantizar uso exclusivo de muestras inertes, gestión de certificados SSL (`scripts/setup/gen_certs.sh`) y validación de esquemas (`src/soar_lab/config/schemas/__init__.py`). | Incidentes | 0 incidentes | Revisión del contenido y validación | Parcial |
| 8 | Automatización Integral | Implementar despliegue con Makefiles, Docker Compose, CI/CD (`.github/workflows/`), testing automatizado (`tests/`, `scripts/maintenance/`), backup/restore (`src/soar_lab/application/use_cases/backup_service.py`). | Despliegue automático | 100% servicios levantados | Ejecución de scripts y verificación | Parcial |
| 9 | Pruebas Atómicas | Ejecutar pruebas atómicas de componentes individuales (`tests/atomic/`: alertas, IoCs, KPIs, esquemas, secrets). | Casos probados | 90% pruebas pasan | `pytest tests/atomic/ -v` | Parcial |
| 10 | Pruebas de Integración | Ejecutar pruebas de integración entre TheHive, Cortex, Shuffle, API y otros componentes (`tests/integration/`). | Casos probados | 85% pruebas pasan | `pytest tests/integration/ -v` | Parcial |
| 11 | Pruebas de Seguridad | Ejecutar pruebas de seguridad para validar autenticación, autorización, validación de entrada y controles de acceso (`tests/security/`). | Casos probados | 100% pruebas pasan | `pytest tests/security/ -v` | Parcial |
| 12 | Pruebas de Rendimiento | Ejecutar pruebas de rendimiento para validar tiempos de respuesta de API, analyzers y componentes críticos (`tests/performance/`). | Tiempos de respuesta | ≤ umbrales definidos | `pytest tests/performance/ -v` | Parcial |
| 13 | Pruebas de Producción | Ejecutar smoke tests para validación rápida de despliegues en producción (`tests/e2e/`). | Casos probados | 100% pruebas pasan | `pytest tests/e2e/ -v` | Parcial |
| 14 | KPIs y Análisis | Calcular KPIs, analytics de TFM (`docs/thesis/`) y métricas de servicios (`src/soar_lab/application/use_cases/analytics_service.py`). | KPIs calculados | Informe con gráficos | Análisis estadístico y visualización | Implementado |
| 15 | Preparación Defensa TFM | Crear presentación, resumen ejecutivo y analytics para evidencia académica (`docs/thesis/`). | Presentación lista | 100% diapositivas completadas | Validación y ensayo | Pendiente |
| 16 | Evidencia de Aprobación | Obtener validación formal del alcance y objetivos. | Archivo firmado | Documento archivado | Confirmación por correo y almacenamiento | Pendiente |
| 17 | API del Laboratorio | Implementar y desplegar la API REST del laboratorio con FastAPI para gestión de servicios, health checks, métricas, tests y backups (`src/soar_lab/interfaces/api/`). | Endpoints funcionales | Cobertura ≥ 80% | Tests de integración, `/docs` | Implementado |
| 18 | CLI del Laboratorio | Implementar CLI para gestión del laboratorio con comandos para alertas, configuración, validación y operaciones comunes (`src/soar_lab/interfaces/api/cli.py`). | Comandos funcionales | 100% comandos ejecutan | Tests unitarios, `--help` | Implementado |
| 19 | Sitio de Documentación | Desplegar sitio de documentación Docusaurus con documentación completa del laboratorio, getting started y guías de uso (`apps/docs-site/`). | Sitio funcional | 100% páginas renderizan | Tests de navegador, revisión enlaces | Implementado |
| 20 | Interfaz Web de Gestión | Desplegar interfaz web de gestión para monitoreo del laboratorio, visualización de servicios y operaciones básicas (`apps/web-management/`). | UI funcional | Dashboard muestra estado real | Tests de navegador, pruebas manuales | Implementado |

### Cronograma

### Diagrama de Gantt del Cronograma de Objetivos

> **Nota:** Esta es la estimación inicial del cronograma (borrador de planificación). El cronograma canónico y actualizado con fechas reales de ejecución está en la [sección 3.13 Anexo: Objetivos y Metodología](annexes.md#anexo-objetivos-y-metodología) (Figura 2, abril-agosto 2026).

```mermaid
gantt
 title Cronograma de Objetivos SMART - SOAR Ransomware Lab (estimación inicial)
 dateFormat YYYY-MM-DD
 section Fase 1 Infraestructura
 Objetivo 1 Laboratorio desplegado :active, obj1, 2025-05-01, 14d
 Objetivo 8 Automatizacion configurada :obj8, after obj1, 7d
 Objetivo 17 API del Laboratorio :obj17, after obj8, 7d
 Objetivo 18 CLI del Laboratorio :obj18, after obj17, 5d
 section Fase 2 Desarrollo
 Objetivo 2 Playbook E2E :obj2, 2025-05-15, 21d
 Objetivo 5 Integracion SIEM :obj5, after obj2, 7d
 Objetivo 6 Contencion simulada :obj6, after obj5, 7d
 Objetivo 19 Sitio de Documentacion :obj19, after obj6, 7d
 Objetivo 20 Interfaz Web de Gestion :obj20, after obj19, 7d
 section Fase 3 Validacion
 Objetivo 3 Metricas MTTR :obj3, 2025-06-05, 14d
 Objetivo 9 Pruebas Atomicas :obj9, after obj3, 5d
 Objetivo 10 Pruebas de Integracion :obj10, after obj9, 7d
 Objetivo 11 Pruebas de Seguridad :obj11, after obj10, 5d
 Objetivo 12 Pruebas de Rendimiento :obj12, after obj11, 5d
 Objetivo 13 Pruebas de Produccion :obj13, after obj12, 3d
 Objetivo 14 KPIs y Analisis :obj14, after obj13, 7d
 section Fase 4 Cierre
 Objetivo 4 Documentacion tecnica :obj4, 2025-06-26, 7d
 Objetivo 15 Preparacion defensa TFM :obj15, after obj4, 7d
 Objetivo 16 Evidencia aprobacion :obj16, after obj15, 7d
```

### Fases del Proyecto

| Fase | Duración | Objetivos | Entregables |
| ----------------------------- | ----------- | -------------------------- | -------------------------------------------------------------------- |
| **Fase 1: Investigación** | 3 semanas | — | Revisión de literatura, requisitos, selección del stack |
| **Fase 2: Diseño** | 3 semanas | — | Arquitectura hexagonal, topología Docker, contratos, modelo de scoring |
| **Fase 3: Desarrollo** | 6 semanas | 1, 2, 5, 6, 7, 8, 17, 18, 19, 20 | Laboratorio, playbook E2E, integraciones, API, CLI, docs-site, web-management |
| **Fase 4: Validación** | 6 semanas | 3, 4, 9, 10, 11, 12, 13, 14, 15, 16 | Métricas MTTR, pruebas, KPIs, documentación, defensa TFM |

### Hitos

### Matriz de Trazabilidad: Objetivos vs Entregables

| Objetivo | Entregable Principal | Entregable Secundario | Ubicación en Repositorio | EDT Relacionada | Estado |
| ---------- | ------------------------------------- | -------------------------------------- | ----------------------------------------------------------------------------- | ----------------- | ----------- |
| 1 | Laboratorio SOAR desplegado | Capturas de servicios | `docs/04-operations.md` | EDT 4.1 | Implementado |
| 2 | Playbook E2E implementado | Logs de ejecución | `tests/e2e/TC-01/test_malicious.py`, `tests/e2e/TC-02/` | EDT 5.1 | Implementado |
| 3 | Métricas MTTR validadas | Archivo KPIs | `runtime/results/kpis.csv` | EDT 7.1 | Implementado |
| 4 | Documentación técnica completa | Revisión | `docs/02-architecture.md`, `docs/03-api-and-integrations.md`, `apps/docs-site/` | EDT 8.1 | En progreso |
| 5 | Integración SIEM simulada | Script de alertas | `src/soar_lab/simulator/simulate_alerts.py` | EDT 5.2 | Simulado |
| 6 | Scripts de contención | Logs de ejecución | `docs/04-operations.md` | EDT 6.1 | Simulado |
| 7 | Seguridad validada | Documento de seguridad, certificados | `docs/02-architecture.md`, `infra/docker/config/nginx/ssl/` | EDT 4.2 | Parcial |
| 8 | Automatización integral configurada | Scripts CI/CD, backup | `Makefile`, `.github/workflows/`, `scripts/`, `infra/docker/` | EDT 4.3 | Parcial |
| 9 | Pruebas atómicas completadas | Informe de pruebas | `tests/atomic/`, `reports/test_results/atomic_tests.json` | EDT 7.2 | Parcial |
| 10 | Pruebas de integración completadas | Informe de pruebas | `tests/integration/`, `reports/test_results/integration_tests.json` | EDT 7.2 | Parcial |
| 11 | Pruebas de seguridad completadas | Informe de pruebas | `tests/security/`, `reports/test_results/security_tests.json` | EDT 7.2 | Parcial |
| 12 | Pruebas de rendimiento completadas | Informe de pruebas | `tests/performance/`, `reports/test_results/performance_tests.json` | EDT 7.2 | Parcial |
| 13 | Pruebas de producción completadas | Informe de pruebas | `tests/e2e/`, `runtime/results/smoke_tests.json` | EDT 7.2 | Parcial |
| 14 | KPIs calculados y analizados | Gráficos y análisis | `runtime/results/kpis.csv`, `docs/thesis/`, `src/soar_lab/application/use_cases/analytics_service.py` | EDT 7.3 | Implementado |
| 15 | Presentación TFM preparada | Diapositivas, analytics | este documento, `runtime/data/` | EDT 8.2 | Pendiente |
| 16 | Evidencia de aprobación | Documento firmado | este documento (scope.md, objectives.md, plan.md) | EDT 8.3 | Pendiente |
| 17 | API del Laboratorio desplegada | API funcional | `src/soar_lab/interfaces/api/`, `docs/03-api-and-integrations.md` | EDT 4.1 | Implementado |
| 18 | CLI del Laboratorio implementada | CLI funcional | `src/soar_lab/interfaces/api/cli.py`, `docs/04-operations.md` | EDT 4.1 | Implementado |
| 19 | Sitio de Documentación desplegado | Sitio funcional | `apps/docs-site/`, capturas de pantalla | EDT 8.1 | Implementado |
| 20 | Interfaz Web de Gestión desplegada | UI funcional | `apps/web-management/`, capturas de pantalla | EDT 4.1 | Implementado |

**Leyenda de EDT:**

- EDT 4.x: Infraestructura y automatización
- EDT 5.x: Desarrollo de playbook e integraciones
- EDT 6.x: Scripts de contención y respuesta
- EDT 7.x: Pruebas, validación y métricas
- EDT 8.x: Documentación y cierre del proyecto

### Hitos Principales

- **Hito 1**: Diseño aprobado, arquitectura y contratos definidos (Semana 6)
- **Hito 2**: Laboratorio SOAR desplegado, playbook E2E, API, CLI, docs-site y web-management funcionales (Semana 12)
- **Hito 3**: Métricas MTTR validadas, pruebas especializadas completadas y KPIs calculados (Semana 15)
- **Hito 4**: Documentación completa, analytics de TFM y aprobación formal (Semana 18)

## Alcance

### 1. Resumen

### Objetivo

Este documento define el alcance del Trabajo Fin de Máster (TFM), estableciendo los objetivos y límites del proyecto
para garantizar su viabilidad y cumplimiento académico.

### Contexto

El objetivo principal de este TFM es diseñar, implementar y evaluar un laboratorio SOAR mínimo viable (MVP) para la
respuesta ante incidentes de ransomware. Este laboratorio ejecutará un playbook automatizado de extremo a extremo (E2E)
que cubra el flujo completo: Webhook → Validación → Caso en TheHive → Adjuntar IoCs → Analyzers en Cortex → Decisión →
Contención Simulada → Notificación.

Este alcance busca que el proyecto sea:

- **Realista**: Adaptado a un TFM unipersonal sin dependencias externas complejas
- **Reproducible**: Basado en entornos Docker y scripts documentados
- **Seguro**: Sin uso de malware real ni riesgos para sistemas productivos
- **Académicamente Riguroso**: Cumplimiento de objetivos medibles y evidencias verificables

Para considerar el entregable completado, el laboratorio debe permitir la ejecución correcta del playbook en dos
escenarios (malicioso y benigno), cumplir los umbrales de tiempo p50 ≤ 120 s y p90 ≤ 180 s, y generar evidencias
completas (logs, capturas y métricas).

### 2. Alcance

### Qué cubre

Este documento cubre:

- Componentes incluidos en el proyecto
- Componentes excluidos del proyecto
- Justificación del alcance (viabilidad técnica y académica)
- Criterios de aceptación funcionales y académicos
- Matriz de alcance
- Arquitectura del laboratorio
- Infraestructura recomendada
- Métricas de éxito
- Limitaciones y restricciones
- Consideraciones éticas

### Límites

Este documento no cubre:

- Detalles técnicos de implementación (ver docs/02-architecture.md)
- Estrategias de seguridad (ver docs/02-architecture.md)
- Planificación detallada del proyecto (ver este documento)
- Gestión de riesgos (ver este documento)
- Detalle del playbook E2E (ver docs/04-operations.md)

### Dependencias

Este documento depende de:

- Objetivos SMART del proyecto (este documento)
- Plan del proyecto (este documento)
- Gestión de riesgos (este documento)
- Documentación de arquitectura (docs/02-architecture.md)

### 3. Contenido principal

### Definición del alcance

### Supuestos

- Las credenciales y certificados se generan con `make generate-secrets` y no se versionan en texto plano.
- Los puertos y hosts se definen en `.env.full`; la tabla canónica es `docs/04-operations.md`.
- Las pruebas E2E requieren el stack Docker completo; el resto de pruebas pueden ejecutarse con `pytest --collect-only`.
- La contención de endpoints es simulada; no se despliegan agentes EDR ni acciones destructivas reales.

### Componentes Incluidos

- **Playbook E2E Único**: Flujo completo con decisiones automatizadas basadas en score/verdict en Shuffle
- **Integraciones Simuladas**: SIEM simulado para generación de alertas (
 `src/soar_lab/simulator/simulate_alerts.py`) y scripts para contención simulada
- **API del Laboratorio**: API REST FastAPI para gestión de servicios, health checks, métricas, tests y backups (
 `src/soar_lab/interfaces/api/`, `apps/api/Dockerfile`)
- **CLI del Laboratorio**: CLI para gestión del laboratorio con comandos para alertas, configuración, validación y
 operaciones (`src/soar_lab/interfaces/api/cli.py`)
- **Sitio de Documentación**: Sitio de documentación Docusaurus con getting started y guías de uso (`apps/docs-site/`)
- **Interfaz Web de Gestión**: Interfaz web para monitoreo del laboratorio, visualización de servicios y operaciones
 básicas (`apps/web-management/`)
- **Métricas de Rendimiento (MTTR-demo)**: Cálculo de p50 ≤ 120 s y p90 ≤ 180 s desde alerta hasta contención mediante
 `src/soar_lab/domain/services/kpi_analyzer.py` → `runtime/results/kpis.csv`
- **Analytics de TFM**: Módulos para generación de datos estructurados, visualización de resultados y evidencia
 académica (`src/soar_lab/application/use_cases/analytics_service.py`)
- **Testing Especializado**: Pruebas unitarias (conteo dinámico vía `pytest --collect-only -q tests/unit/ | find /c /v ""` / `| wc -l`), atómicas, integración, seguridad, rendimiento y E2E (
 `tests/unit/`, `tests/atomic/`, `tests/integration/`, `tests/security/`, `tests/performance/`, `tests/e2e/`)
- **Automatización Integral**: CI/CD, testing automatizado, backup/restore (`src/soar_lab/application/use_cases/backup_service.py`,
 `src/soar_lab/infrastructure/tar_backup_driver.py`)
- **Seguridad Avanzada**: Validación de esquemas (`src/soar_lab/config/schemas/__init__.py`,
 `src/soar_lab/validation/validators.py`)
- **Entorno Reproducible**: Arquitectura Docker Compose con TheHive, Cortex, Shuffle SOAR, MISP, Elasticsearch,
 Redis, MariaDB, Nginx, Grafana, Loki, Promtail (`infra/docker/compose/`)
- **Documentación Completa**: Diseño del laboratorio, configuración, flujo del playbook, resultados, KPIs, API, CLI y
 analytics (`docs/`, `docs/03-api-and-integrations.md`, `apps/docs-site/`)
- **Validación Académica**: Cumplimiento de objetivos SMART con evidencias verificables (este documento,
 `tests/`)

### Componentes Excluidos

- **Integraciones Comerciales Reales**: SIEM, EDR, Firewall comerciales
- **Alta Disponibilidad (HA)**: Entornos multi-host complejos o clustering
- **Malware Funcional**: Solo muestras inertes para simulación segura
- **Múltiples Playbooks E2E**: Enfoque en un único playbook E2E completo
- **Producción**: No se recomienda para entornos productivos sin hardening adicional

### Justificación del Alcance

**Viabilidad Técnica:**

- Reducir el tiempo de respuesta ante incidentes mediante automatización demostrable
- Evitar riesgos asociados al uso de malware real en entorno académico
- Facilitar la reproducibilidad para otros profesionales y entornos educativos
- Cumplir con objetivos medibles y realistas en un marco temporal limitado

**Viabilidad Académica:**

- Profundización en conceptos fundamentales de SOAR
- Validación experimental de hipótesis de investigación
- Generación de conocimiento aplicado y transferible
- Cumplimiento de plazos académicos establecidos

### Objetivos del proyecto

### Flujo del Playbook

El flujo del playbook sigue este recorrido:

1. Webhook recibe alerta del SIEM simulado
2. Validación y normalización de la alerta
3. Creación de caso en TheHive
4. Adjuntar IoCs al caso
5. Ejecutar analyzers en Cortex
6. Decisión basada en score/verdict
7. Contención simulada o marca como benigno
8. Actualizar caso y notificar

### Consideraciones Éticas

Este proyecto cumple con las siguientes consideraciones éticas:

- Uso exclusivo de muestras inertes para simulación
- No exposición de datos reales o sensibles
- Cumplimiento de buenas prácticas de seguridad
- Contribución al conocimiento académico en ciberseguridad

### Entregables

### Matriz de Alcance

| Categoría | Incluido | Excluido | Justificación |
| --------------------- | ------------------------------------------------------------------------- | -------------------------- | ------------------------------------ |
| **Playbooks** | 1 flujo E2E completo | Múltiples playbooks E2E | Enfoque en profundidad vs amplitud |
| **Integraciones** | SIEM simulado, contención simulada, API, CLI, docs-site, web-management | APIs comerciales reales | Viabilidad técnica y económica |
| **Seguridad** | Muestras inertes, certificados SSL, validación de esquemas | Malware funcional | Seguridad del entorno académico |
| **Infraestructura** | Single-host con Docker Compose, Nginx, CI/CD, backup/restore | Alta disponibilidad (HA) | Simplicidad y reproducibilidad |
| **Documentación** | Completa y académica (API, CLI, analytics, docs-site) | Superficial o incompleta | Rigor académico requerido |
| **Validación** | Pruebas atómicas, integración, seguridad, rendimiento, producción | Pruebas limitadas | Evidencia verificable necesaria |
| **Automatización** | CI/CD, testing automatizado, backup/restore | Automatización manual | Eficiencia y calidad |
| **Analytics** | Módulos para evidencia académica y visualización | Análisis superficial | Rigor académico requerido |

### Diagrama del Flujo del Playbook

Este diagrama ilustra el recorrido completo de una alerta desde su recepción hasta la contención y notificación. Cada
paso refleja la lógica del playbook y las decisiones basadas en análisis automatizados.

```mermaid
flowchart TD
 A[Webhook: alerta recibida] --> B[Validación and normalización]
 B --> C[Crear caso en TheHive]
 C --> D[Añadir IoCs]
 D --> E[Ejecutar analyzers en Cortex]
 E --> F{Score ≥ 80 or verdict malicioso?}
 F -->|Sí| G[Contención simulada]
 F -->|No| H[Marcar como benigno]
 G --> I[Actualizar caso and notificar]
 H --> I[Actualizar caso and notificar]
```

### Arquitectura del Laboratorio

La arquitectura propuesta se basa en un único host con contenedores Docker para simplificar la implementación y
garantizar la reproducibilidad. Incluye herramientas clave como TheHive, Cortex y Shuffle, además de servicios de
soporte, API, CLI, sitio de documentación e interfaz web de gestión.

```mermaid
graph LR
 subgraph "Host Único"
 TheHive --> Cortex
 Cortex --> Shuffle
 Shuffle --> OpenSearch
 Shuffle --> Redis
 API --> TheHive
 API --> Cortex
 API --> Shuffle
 API --> MISP
 API --> Elasticsearch
 Nginx --> API
 Nginx --> Docs_Site
 Nginx --> Web_Management
 Grafana --> Loki
 Promtail --> Loki
 end
 SIEM_Simulado --> Shuffle
 Shuffle --> Scripts_Contención
 CLI --> API
```

### Infraestructura Recomendada

La infraestructura se diseña para ser segura y fácil de desplegar, evitando complejidad innecesaria y asegurando
compatibilidad con entornos académicos.

| Componente | Descripción | Requisitos Mínimos | Referencias |
| ------------------ | --------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------- | ----------------------------------------------------------------------- |
| **VM Windows** | Simulación de endpoint víctima, agente EDR | 4GB RAM, 50GB SSD | Playbook E2E de contención: `docs/04-operations.md` |
| **VM Linux** | Host principal con Docker, herramientas, CI/CD | 8GB RAM, 50GB SSD | `Makefile`, `infra/docker/compose/`, `.github/workflows/` |
| **Contenedores** | TheHive, Cortex, Shuffle, MISP, Elasticsearch, PostgreSQL, Redis, MariaDB, Nginx, Grafana, Loki, Promtail, docs-site, web-management | Docker Engine 20.10+ | `infra/docker/compose/docker-compose*.yml` |

### Métricas de Éxito

**Métricas Cuantitativas:**

- **Tiempo de Respuesta**: p50 ≤ 120s, p90 ≤ 180s (calculado por `src/soar_lab/domain/services/kpi_analyzer.py` desde
 timestamps en
 `runtime/logs/playbook_execution.log`)
- **Tasa de Éxito**: 100% de ejecuciones completas (pytest tests/e2e/ -v)
- **Disponibilidad**: ≥ 99% durante pruebas (docker compose ps para verificar healthy status)

### Matriz de Trazabilidad: Componentes vs Objetivos SMART

| Componente | Objetivo SMART 1 | Objetivo SMART 2 | Objetivo SMART 3 | Objetivo SMART 4 | Objetivo SMART 5 | Objetivo SMART 6 | Objetivo SMART 7 | Objetivo SMART 8 | Objetivo SMART 9 | Objetivo SMART 10 | Objetivo SMART 11 | Objetivo SMART 12 |
| ------------------------ | ------------------ | ------------------ | ------------------ | ------------------ | ------------------ | ------------------ | ------------------ | ------------------ | ------------------ | ------------------- | ------------------- | ------------------- |
| **Playbook E2E** | - | ✓ | ✓ | ✓ | - | ✓ | - | - | ✓ | ✓ | ✓ | - |
| **TheHive** | ✓ | ✓ | - | ✓ | - | - | - | - | - | - | - | - |
| **Cortex** | ✓ | ✓ | - | - | - | - | - | - | - | - | - | - |
| **Shuffle** | ✓ | ✓ | ✓ | - | ✓ | - | - | - | - | - | - | - |
| **SIEM Simulado** | - | ✓ | ✓ | - | ✓ | - | - | - | - | - | - | - |
| **Scripts Contención** | - | ✓ | - | - | - | ✓ | - | - | - | - | - | - |
| **Docker Compose** | ✓ | - | - | - | - | - | - | ✓ | - | - | - | - |
| **Documentación** | - | - | - | ✓ | - | - | - | - | - | ✓ | ✓ | ✓ |
| **Pruebas E2E** | - | - | ✓ | - | - | - | - | - | ✓ | ✓ | - | - |
| **KPIs** | - | - | ✓ | - | - | - | - | - | - | ✓ | - | - |
| **Muestras Inertes** | - | - | - | - | - | - | ✓ | - | - | - | - | - |
| **Makefile** | - | - | - | - | - | - | - | ✓ | - | - | - | - |

**Leyenda:**

- ✓ = Componente contribuye directamente al objetivo
- (vacío) = Componente no contribuye al objetivo

**Objetivos SMART Resumidos:**

- 1: Implementación del Laboratorio
- 2: Desarrollo del Playbook E2E
- 3: Validación de Métricas MTTR
- 4: Documentación Técnica
- 5: Integración SIEM Simulada
- 6: Contención Simulada
- 7: Seguridad del Entorno
- 8: Automatización Opcional
- 9: Pruebas Funcionales
- 10: KPIs y Análisis
- 11: Preparación Defensa TFM
- 12: Evidencia de Aprobación
- **Cobertura Documental**: 100% de secciones completadas

**Métricas Cualitativas:**

- **Reproducibilidad**: Entorno desplegable en ≤ 30 minutos
- **Seguridad**: Sin incidentes de seguridad durante pruebas
- **Usabilidad**: Documentación clara y procedimientos validados
- **Aprendizaje**: Lecciones aprendidas documentadas y aplicables

### Criterios de exclusión

### Componentes No Incluidos

- **Integraciones Comerciales Reales**: SIEM, EDR, Firewall comerciales
  - Justificación: Viabilidad técnica y económica para un TFM unipersonal

- **Alta Disponibilidad (HA)**: Entornos multi-host complejos o clustering
  - Justificación: Simplicidad y reproducibilidad del entorno académico

- **Malware Funcional**: Solo muestras inertes para simulación segura
  - Justificación: Seguridad del entorno académico y consideraciones éticas

- **Escenarios Avanzados**: Múltiples playbooks o automatizaciones adicionales
  - Justificación: Enfoque en profundidad vs amplitud

- **Producción**: No se recomienda para entornos productivos sin hardening adicional
  - Justificación: El laboratorio es un entorno de prueba y validación académica

### Restricciones y suposiciones

### Restricciones

- **Plazo**: 7 semanas para completar el proyecto
- **Recursos**: Mínimo 8GB RAM para ejecución completa
- **Entorno**: Windows + Docker Desktop (Hyper-V)
- **Personal**: Unipersonal sin equipo de desarrollo
- **Seguridad**: Uso exclusivo de muestras inertes

### Suposiciones

- **Disponibilidad de servicios**: TheHive, Cortex y Shuffle están disponibles y funcionando
- **Conectividad**: Acceso a Internet para descarga de imágenes Docker
- **API keys**: Se pueden obtener y configurar las API keys necesarias
- **Documentación**: La documentación oficial de las herramientas está disponible y es precisa

### 4. Validación

#### Verificación

El alcance se verifica mediante:

- Revisión de componentes incluidos y excluidos (matriz de alcance en este documento)
- Validación de viabilidad técnica y académica (`docker compose ps`, `pytest tests/e2e/`)
- Confirmación de criterios de aceptación (`src/soar_lab/domain/services/kpi_analyzer.py` → `runtime/results/kpis.csv`)
- Verificación de métricas de éxito
- Revisión de consideraciones éticas

### Criterios de aceptación

**Criterios Funcionales:**

- El playbook debe ejecutarse completamente en escenarios maliciosos y benignos
- Los umbrales de tiempo (p50 ≤ 120s, p90 ≤ 180s) deben cumplirse consistentemente
- Todas las integraciones deben funcionar sin errores críticos
- La documentación debe ser completa y verificable

**Criterios Académicos:**

- Los objetivos SMART deben ser medibles y alcanzables
- Las evidencias deben estar almacenadas y referenciadas correctamente
- La metodología debe ser rigurosa y reproducible
- Las conclusiones deben basarse en datos y análisis objetivos

### Evidencias

Las evidencias de validación incluyen:

- Documento de alcance aprobado (este documento)
- Matriz de alcance con justificaciones (sección 3.1)
- Diagramas de arquitectura y flujo (diagramas Mermaid en este documento)
- Tabla de infraestructura recomendada (sección 3.2)
- Métricas de éxito definidas (sección 3.2, validadas por `src/soar_lab/domain/services/kpi_analyzer.py`)
- Consideraciones éticas documentadas (sección 3.4)

### 5. Problemas

#### Limitaciones

**Limitaciones Técnicas:**

- Dependencia de APIs externas (VirusTotal, URLHaus)
- Limitaciones de recursos en entorno de desarrollo
- Simulación vs escenarios reales de producción

**Restricciones Académicas:**

- Plazo limitado para desarrollo y validación
- Recursos disponibles para un único desarrollador
- Alcance definido para TFM unipersonal

### Riesgos o incidencias

- **Deriva de alcance**: Añadir componentes no planificados.
- **Complejidad excesiva**: Añadir múltiples playbooks o integraciones.
- **Incumplimiento de umbrales**: MTTR fuera de objetivos.
- **Falta de reproducibilidad**: Entorno difícil de desplegar.
- **Deuda de documentación y configuración**: Fragmentación de Compose, duplicación de puertos/URLs o referencias legacy (`<SIEM_TOKEN>` placeholders, `<OLD_PATH>`) pueden desincronizar los documentos. Mitigación: `make generate-secrets`, validador `scripts/ci/docs_quality.py`.

### Recomendaciones / troubleshooting

### Procedimientos Específicos de Gestión de Cambios de Alcance

**Proceso de Solicitud de Cambio de Alcance:**

```bash
# 1. Documentar el cambio de alcance propuesto
# Crear archivo: alcance_<fecha>_<id>.md
# Incluir: descripción, justificación, impacto en objetivos, impacto en cronograma, riesgos adicionales

# 2. Evaluar impacto en objetivos SMART
# Revisar: este documento
# Determinar: qué objetivos se afectan, si se necesitan nuevos objetivos

# 3. Evaluar impacto en cronograma
# Revisar: este documento
# Determinar: desviación en semanas, nuevos hitos necesarios

# 4. Evaluar viabilidad técnica y académica
# Verificar: recursos disponibles, plazos académicos, complejidad añadida

# 5. Aprobar cambio
# Si es menor: Aprobación del estudiante
# Si es mayor: Aprobación requerida

# 6. Implementar cambio
# Actualizar: este documento, docs/02-architecture.md, docs/04-operations.md
# Ejecutar: pruebas de regresión
# Documentar: evidencias del cambio
```

**Tipos de Cambios de Alcance:**

- **Menor**: Cambios que no afectan objetivos principales ni cronograma (ej: ajuste de configuración, corrección de
 documentación)
- **Moderado**: Cambios que afectan objetivos secundarios o añaden 1-2 semanas al cronograma (ej: adición de un analyzer
 adicional)
- **Mayor**: Cambios que afectan objetivos principales o añaden >2 semanas al cronograma (ej: adición de nuevo playbook,
 cambio de tecnología)

**Criterios de Aprobación:**

- **Cambios menores**: Aprobados automáticamente si no afectan objetivos SMART
- **Cambios moderados**: Requieren evaluación de impacto y aprobación del estudiante
- **Cambios mayores**: Requieren aprobación y actualización de objetivos SMART

**Documentación de Cambios de Alcance:**

```markdown
# Solicitud de Cambio de Alcance - SC-001

**Fecha**: 2025-05-15
**Solicitante**: Estudiante
**Tipo**: Menor/Moderado/Mayor

**Descripción del cambio:**
[Descripción detallada del cambio de alcance propuesto]

**Justificación:**
[Razón para el cambio de alcance]

**Impacto en objetivos SMART:**
- Objetivos afectados: [Lista]
- Nuevos objetivos requeridos: [Lista]

**Impacto en cronograma:**
- Fases afectadas: [Lista]
- Desviación en semanas: [Número]
- Nuevos hitos: [Lista]

**Riesgos adicionales:**
- [Riesgo 1]
- [Riesgo 2]

**Viabilidad técnica**: [Sí/No]
**Viabilidad académica**: [Sí/No]

**Aprobación:**
- Estudiante: [Firma/Fecha]
- Validación: [Firma/Fecha]

**Estado**: [Pendiente/Aprobado/Rechazado/Implementado]
```

**Seguimiento de Cambios de Alcance:**

- Mantener registro en este documento
- Actualizar este documento con cambios aprobados
- Comunicar cambios inmediatamente
- Actualizar matriz de trazabilidad componentes vs objetivos SMART

### Checklist de Validación de Alcance Antes de Desarrollo

**Pre-Desarrollo - Checklist Inicial:**

- [ ] Alcance definido y aprobado en este documento
- [ ] Objetivos SMART definidos en este documento
- [ ] Plan del proyecto definido en este documento
- [ ] Matriz de riesgos definida en este documento
- [ ] Matriz de trazabilidad componentes vs objetivos SMART completada
- [ ] Infraestructura recomendada verificada (VM Windows, VM Linux)
- [ ] Recursos mínimos disponibles (8GB RAM, 50GB SSD)
- [ ] Consideraciones éticas documentadas
- [ ] Criterios de exclusión justificados
- [ ] Métricas de éxito definidas (p50 ≤ 120s, p90 ≤ 180s)

**Pre-Desarrollo - Validación de Componentes:**

- [ ] TheHive: versión y configuración definidas
- [ ] Cortex: versión y analyzers definidos
- [ ] Shuffle: versión y workflow definido
- [ ] SIEM Simulado: script de generación de alertas definido
- [ ] Scripts Contención: scripts de aislamiento definidos
- [ ] Docker Compose: archivos compose definidos
- [ ] Documentación: estructura y contenido planificados

**Pre-Desarrollo - Validación de Viabilidad:**

- [ ] Viabilidad técnica: recursos suficientes para todos los componentes
- [ ] Viabilidad académica: objetivos medibles y alcanzables en 7 semanas
- [ ] Viabilidad ética: uso exclusivo de muestras inertes
- [ ] Viabilidad de reproducibilidad: entorno desplegable en ≤ 30 minutos
- [ ] Viabilidad de validación: pruebas E2E definidas y ejecutables

**Deriva de alcance:**

```bash
# Revisar este documento antes de añadir componentes
# Validar contra matriz de alcance
# Consultar si es necesario
```

**Complejidad excesiva:**

```bash
# Priorizar profundidad vs amplitud
# Mantener único playbook E2E
# Usar integraciones simuladas vs reales
```

**Incumplimiento de umbrales:**

```bash
# Revisar runtime/results/kpis.csv
# Analizar cuellos de botella en logs
# Optimizar analyzers activos
```

**Falta de reproducibilidad:**

```bash
# Verificar archivos docker-compose*.yml
# Validar .env.full
# Ejecutar make up en entorno limpio
```

### 6. Referencias

- **Repositorio del Proyecto**: [alesanfe/soar-ransomware-lab](https://github.com/alesanfe/soar-ransomware-lab.git)
- **Documentación de Shuffle**: <https://shuffler.io/docs>
- **Documentación de TheHive**: <https://docs.strangebee.com/thehive/>
- **Documentación de Cortex**: <https://docs.strangebee.com/cortex/>
- **Documentación de MISP**: <https://www.misp-project.org/documentation/>
- **Documentación de Elasticsearch**: <https://www.elastic.co/guide/en/elasticsearch/reference/current/index.html>
- **Documentación de Arquitectura**: [docs/02-architecture.md](../02-architecture.md)
- **Objetivos SMART**: [este documento](#objetivos-del-proyecto)
- **Plan del Proyecto**: [este documento](plan-matrix.md#plan-de-trabajo)
- **Gestión de Riesgos**: [este documento](risks-debt.md#riesgos)
- **Playbook E2E**: [docs/04-operations.md](../04-operations.md)

---