---
id: DOC-02-ARCHITECTURE
title: "Arquitectura — SOAR Ransomware Lab"
description: "Describir la arquitectura del sistema, componentes y principios de diseño del SOAR Ransomware Lab."
type: explanation
subtype: architecture
audience: [maintainer, reviewer]
owner: soar-team
status: active
criticality: high
language: es
created: 2026-08-25
last_reviewed: 2026-12-02
next_review: 2027-05-31
review_cycle_days: 180
related: [DOC-SYSTEM-OVERVIEW, DOC-COMPONENTS, DOC-CODE-STRUCTURE, DOC-DOCKER-ARCHITECTURE, DOC-HEXAGONAL, DOC-SEARCH-ENGINES, DOC-SECURITY-ARCHITECTURE, DOC-VERSION-MATRIX]
tags: [explanation, architecture]
---

# Arquitectura — SOAR Ransomware Lab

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

Describir la arquitectura del sistema, componentes y principios de diseño del SOAR Ransomware Lab.

### 1.2 Contexto

Plataforma de orquestación de seguridad integral para respuesta ante incidentes de ransomware. Integra Shuffle, TheHive, Cortex y MISP en un entorno Docker Compose unificado.

---

## 2. Alcance

### 2.1 Qué cubre

- Arquitectura de alto nivel del sistema
- Componentes principales y sus interacciones
- Arquitectura de código (hexagonal) y de despliegue (Docker)
- Seguridad y matriz de versiones

### 2.2 Límites

- No cubre detalles de configuración específicos de cada herramienta
- No cubre procedimientos operativos paso a paso (ver 04-operations.md)

### 2.3 Dependencias

- Archivos Docker Compose en `infra/docker/compose/`
- Código fuente en `src/soar_lab/`

---

## 3. Contenido principal

<!-- split-monolith:v1 -->

> Este documento era un monolito. El contenido se dividió en documentos temáticos — este índice es el mapa de navegación.

| Documento | Contenido |
|---|---|
| [`architecture/system-overview.md`](architecture/system-overview.md) | System Overview — secciones 3.1 |
| [`architecture/components.md`](architecture/components.md) | Applications, Components & Domain Inventory — secciones 3.2, 3.7 |
| [`architecture/code-structure.md`](architecture/code-structure.md) | Code Structure & Composition Root — secciones 3.3, 3.4 |
| [`architecture/docker-architecture.md`](architecture/docker-architecture.md) | Docker Architecture — secciones 3.5 |
| [`architecture/hexagonal.md`](architecture/hexagonal.md) | Hexagonal Architecture — secciones 3.6 |
| [`architecture/search-engines.md`](architecture/search-engines.md) | Search Engine Coexistence — secciones 3.8 |
| [`architecture/security-architecture.md`](architecture/security-architecture.md) | Security Architecture — secciones 3.9 |
| [`architecture/version-matrix.md`](architecture/version-matrix.md) | Version Matrix — secciones 3.10 |
| [`architecture/annex-diagrams.md`](architecture/annex-diagrams.md) | Canonical Architecture & Flow Diagrams — secciones 3.11 |
| [`architecture/annex-development.md`](architecture/annex-development.md) | Development Annex — secciones 3.12 |

## 4. Validación

### 4.1 Verificación

La arquitectura se verifica mediante:

- Pruebas de configuración Docker (`tests/integration/test_docker_runtime_status.py`)
- Pruebas de runtime Docker (`tests/integration/test_docker_runtime_status.py`)
- Pruebas de navegador (`tests/e2e/TC-27/test_configuration.py`, `tests/e2e/TC-28/test_ui_e2e.py`)
- Health checks de cada servicio
- Verificación de conectividad entre redes Docker

### 4.2 Criterios de aceptación

La arquitectura se considera válida cuando:

- Todos los servicios inician correctamente
- Los puertos configurados son accesibles
- Las redes Docker permiten la comunicación requerida
- Los volúmenes persistentes montan correctamente
- Los servicios de logging y monitoreo funcionan
- Los health checks pasan para todos los servicios

### 4.3 Evidencias

Las evidencias de validación incluyen:

- Logs de Docker Compose (`docker compose up`)
- Salida de `docker ps` mostrando contenedores en ejecución
- Logs de health checks
- Resultados de pruebas automatizadas
- Capturas de pantalla de interfaces web accesibles

## 5. Problemas

### 5.1 Limitaciones

- **Single-node Elasticsearch**: Configuración actual no soporta clustering
- **Requisitos de recursos**: Mínimo 8GB RAM (16GB recomendado para stack completo con perfiles opcionales)
- **Windows/Hyper-V**: Restricciones en rangos de puertos debido a reservas de Hyper-V
- **Escalabilidad**: Diseño actual no soporta alta disponibilidad nativa
- **Persistencia**: Los volúmenes Docker requieren backup manual

### 5.2 Riesgos o incidencias

- **Pérdida de datos**: Si los volúmenes Docker no se respaldan regularmente
- **Conflictos de puertos**: Puertos ya en uso en el host pueden causar fallos
- **Dependencias de red**: Requiere conectividad a internet para pulls de imágenes
- **Versiones de componentes**: Actualizaciones pueden romper compatibilidad
- **Seguridad**: Configuración por defecto puede no ser adecuada para producción

### 5.3 Recomendaciones / troubleshooting

- **Backup**: Implementar backup automatizado de volúmenes persistentes
 ```bash
 # Crear backup vía API
 curl -X POST <http://localhost:8000/backup/create> \
 -H "Authorization: Bearer $TOKEN" \
 -H "Content-Type: application/json" \
 -d '{"name": "manual-backup"}'
 ```
- **Procedimiento de Backup de Volúmenes**:
  - Los volúmenes Docker usan bind mounts a `runtime/data/`
  - Backup manual: Copiar directorio `runtime/data/` a ubicación segura
  - Backup automatizado: Llamar al endpoint `/api/backup/create` o programar tarea con `curl`
  - Restauración: Llamar al endpoint `/api/backup/restore` con el nombre del backup
- **Monitoreo**: Configurar alertas para health checks y métricas de recursos
- **Seguridad**: Revisar y hardening de configuración antes de despliegue en producción
- **Documentación**: Mantener documentación actualizada con cambios de configuración
- **Testing**: Ejecutar pruebas de configuración antes de cambios en Docker Compose

---

#### Navegación

- [Instalación y guía rápida](01-getting-started.md)
- [API REST, endpoints e integraciones](03-api-and-integrations.md)
- [Configuración, infraestructura, backups, troubleshooting](04-operations.md)
- [Estrategia de pruebas y suite](05-testing.md)
- [Objetivos, plan, riesgos, auditorías](06-project-management.md)
- [Glosario central](glossary.md)
- [Índice](index.md)
## 6. Referencias

- **Repositorio del Proyecto**: [alesanfe/soar-ransomware-lab](https://github.com/alesanfe/soar-ransomware-lab.git)
- **Documentación de Shuffle**: <https://shuffler.io/docs>
- **Documentación de TheHive**: <https://docs.strangebee.com/thehive/>
- **Documentación de Cortex**: <https://docs.strangebee.com/cortex/>
- **Documentación de MISP**: <https://www.misp-project.org/documentation/>
- **Documentación de Elasticsearch**: <https://www.elastic.co/guide/en/elasticsearch/reference/current/index.html>
- **Documentación de Docker Compose**: <https://docs.docker.com/compose/>
- **Documentación de FastAPI**: <https://fastapi.tiangolo.com/>
- **Documentación de Nginx**: <https://nginx.org/en/docs/>
- **Documentación de Seguridad**: [3.9 Seguridad](architecture/security-architecture.md#seguridad)
- **Guía de Usuario**: [docs/01-getting-started.md](01-getting-started.md)
- **Estrategia de Docker**: [3.5 Arquitectura Docker](architecture/docker-architecture.md#arquitectura-docker)