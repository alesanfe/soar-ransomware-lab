---
id: DOC-06-PROJECT-MANAGEMENT
title: "Gestión del Proyecto — SOAR Ransomware Lab"
description: "Documentar la gestión del proyecto: objetivos, alcance, plan, requisitos, riesgos, deuda técnica y auditorías."
type: explanation
subtype: project-management
audience: [reviewer, maintainer]
owner: soar-team
status: active
criticality: high
language: es
created: 2026-08-25
last_reviewed: 2026-12-02
next_review: 2027-05-31
review_cycle_days: 180
related: [DOC-OBJECTIVES-SCOPE, DOC-PLAN-MATRIX, DOC-GOVERNANCE, DOC-RISKS-DEBT, DOC-ANNEXES, DOC-01-GETTING-STARTED, DOC-02-ARCHITECTURE, DOC-03-API-AND-INTEGRATIONS]
tags: [explanation, project-management]
---

# Gestión del Proyecto — SOAR Ransomware Lab

## Índice

- [1. Resumen](#1-resumen)
  - [1.1 Objetivo](#11-objetivo)
  - [1.2 Contexto](#12-contexto)
- [2. Alcance](#2-alcance)
  - [2.1 Qué cubre](#21-qué-cubre)
  - [2.2 Límites](#22-límites)
  - [2.3 Dependencias](#23-dependencias)
- [3. Contenido principal](#3-contenido-principal)
- [4. Validación](#4-validación)
  - [4.1 Verificación](#41-verificación)
  - [4.2 Criterios de aceptación](#42-criterios-de-aceptación)
  - [4.3 Evidencias](#43-evidencias)
- [5. Problemas](#5-problemas)
  - [5.1 Limitaciones](#51-limitaciones)
  - [5.2 Riesgos o incidencias](#52-riesgos-o-incidencias)
  - [5.3 Recomendaciones / troubleshooting](#53-recomendaciones--troubleshooting)
    - [Navegación](#navegación)
- [6. Referencias](#6-referencias)

## 1. Resumen

### 1.1 Objetivo

Documentar la gestión del proyecto: objetivos, alcance, plan, requisitos, riesgos, deuda técnica y auditorías.

### 1.2 Contexto

Proyecto académico/profesional para construir un laboratorio SOAR de respuesta ante ransomware.

---

## 2. Alcance

### 2.1 Qué cubre

- Objetivos y alcance del proyecto
- Plan de trabajo y matriz de requisitos
- Riesgos y deuda técnica
- Auditorías y estado de remediación

### 2.2 Límites

- No cubre aspectos técnicos de implementación (ver 02-architecture.md)
- No cubre operaciones (ver 04-operations.md)

### 2.3 Dependencias

- este documento — documentos de gestión

---

## 3. Contenido principal

<!-- split-monolith:v1 -->

> Este documento era un monolito. El contenido se dividió en documentos temáticos — este índice es el mapa de navegación.

| Documento | Contenido |
|---|---|
| [`project/objectives-scope.md`](project/objectives-scope.md) | Objectives & Scope — secciones 3.1, 3.2 |
| [`project/plan-matrix.md`](project/plan-matrix.md) | Work Plan & Requirements Matrix — secciones 3.3, 3.4 |
| [`project/governance.md`](project/governance.md) | Governance, Review Status & Final Audit — secciones 3.5, 3.10, 3.11 |
| [`project/risks-debt.md`](project/risks-debt.md) | Risks, Technical Debt & Inconsistencies — secciones 3.6, 3.7, 3.8, 3.9 |
| [`project/annexes.md`](project/annexes.md) | Project Annexes (State of the Art, Methodology, Results) — secciones 3.12, 3.13, 3.14, 3.15, 3.16 |

## 4. Validación

### 4.1 Verificación

Los objetivos se verifican mediante:

- Ejecución de pruebas automatizadas (`pytest tests/unit/`, `pytest tests/e2e/`)
- Revisión de evidencias en ubicaciones especificadas (`tests/e2e/TC-01/`, `tests/e2e/TC-02/`, `runtime/results/`)
- Validación de métricas contra umbrales definidos mediante `src/soar_lab/domain/services/kpi_analyzer.py`
- Revisión de documentación (`docs/02-architecture.md`, este documento)
- Confirmación de aprobación formal

### 4.2 Criterios de aceptación

Los objetivos se consideran cumplidos cuando:

- Todas las métricas alcanzan los umbrales especificados
- Las evidencias están almacenadas en las ubicaciones correctas
- La documentación está completa y revisada
- Las pruebas pasan sin errores
- Validación formal

### 4.3 Evidencias

Las evidencias de validación incluyen:

- Capturas de pantalla de servicios funcionando
- Logs de ejecución de playbooks y scripts
- Resultados de pruebas automatizadas
- Archivo `runtime/results/kpis.csv` con KPIs
- Documentación técnica completa
- Presentación de defensa TFM
- Documento de aprobación firmado

## 5. Problemas

### 5.1 Limitaciones

- **Dependencia de validación**: Algunos objetivos requieren validación
- **Tiempo de ejecución**: Pruebas E2E pueden requerir tiempo considerable
- **Recursos**: Requiere 8GB RAM mínimo para ejecución completa
- **Muestras inertes**: Limitación en uso de muestras reales de ransomware

### 5.2 Riesgos o incidencias

- **Objetivos no cumplidos**: Umbrales de métricas no alcanzados
- **Evidencias perdidas**: Falta de trazabilidad en almacenamiento
- **Validación rechazada**: Documentación o resultados no aprobados
- **Falta de tiempo**: Objetivos no completados en plazo establecido

### 5.3 Recomendaciones / troubleshooting

**Objetivo no cumplido:**

```bash
# Verificar estado de servicios
docker ps

# Ejecutar pruebas específicas
pytest tests/e2e/ -v

# Revisar logs de ejecución
cat runtime/logs/playbook_execution.log
```

**Evidencias no encontradas:**

```bash
# Verificar estructura de directorios
ls -la tests/
ls -la runtime/results/
ls -la este documento

# Revisar configuración de almacenamiento
cat .env.full | grep ARTIFACTS
```

**Métricas fuera de umbral:**

```bash
# Revisar archivo de KPIs
cat runtime/results/kpis.csv

# Re-ejecutar pruebas para recopilar nuevos datos
pytest tests/e2e/ --generate-kpis
```

**Validación rechazada:**

- Revisar feedback
- Actualizar documentación según comentarios
- Reenviar para validación

---

#### Navegación

- [Instalación y guía rápida](01-getting-started.md)
- [Arquitectura hexagonal, Docker, código, seguridad](02-architecture.md)
- [API REST, endpoints e integraciones](03-api-and-integrations.md)
- [Configuración, infraestructura, backups, troubleshooting](04-operations.md)
- [Estrategia de pruebas y suite](05-testing.md)
- [Glosario central](glossary.md)
- [Índice](index.md)

## 6. Referencias

- **Repositorio del Proyecto**: [alesanfe/soar-ransomware-lab](https://github.com/alesanfe/soar-ransomware-lab.git)
- **Documentación de Shuffle**: <https://shuffler.io/docs>
- **Documentación de TheHive**: <https://docs.strangebee.com/thehive/>
- **Documentación de Cortex**: <https://docs.strangebee.com/cortex/>
- **Documentación de MISP**: <https://www.misp-project.org/documentation/>
- **Documentación de Elasticsearch**: <https://www.elastic.co/guide/en/elasticsearch/reference/current/index.html>
- **Arquitectura y seguridad**: [docs/02-architecture.md](02-architecture.md)
- **Plan del Proyecto**: [sección 3.3 Plan de trabajo](project/plan-matrix.md#plan-de-trabajo)
- **Alcance del Proyecto**: [sección 3.2 Alcance](project/objectives-scope.md#alcance)