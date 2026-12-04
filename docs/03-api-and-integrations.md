---
id: DOC-03-API-AND-INTEGRATIONS
title: "API e Integraciones — SOAR Ransomware Lab"
description: "Documentar la API REST del SOAR Lab, sus endpoints, contratos de integración y la conexión con servicios externos."
type: reference
subtype: api
audience: [maintainer, analyst]
owner: soar-team
status: active
criticality: high
language: es
created: 2026-08-25
last_reviewed: 2026-12-02
next_review: 2027-05-31
review_cycle_days: 180
related: [DOC-OVERVIEW-ENDPOINTS, DOC-CONTRACTS, DOC-AUTH, DOC-INTEGRATIONS, DOC-01-GETTING-STARTED, DOC-02-ARCHITECTURE, DOC-04-OPERATIONS, DOC-05-TESTING]
tags: [reference, api]
---

# API e Integraciones — SOAR Ransomware Lab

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

Documentar la API REST del SOAR Lab, sus endpoints, contratos de integración y la conexión con servicios externos.

### 1.2 Contexto

La API FastAPI expone endpoints para gestión de alertas, casos, métricas y tests. Se integra con TheHive, Cortex, Shuffle y MISP mediante adaptadores de infraestructura.

---

## 2. Alcance

### 2.1 Qué cubre

- Endpoints de la API REST
- Contratos de integración con servicios externos
- Autenticación JWT y RBAC
- OpenAPI spec y documentación técnica

### 2.2 Límites

- No cubre instalación (ver 01-getting-started.md)
- No cubre operaciones detalladas (ver 04-operations.md)

### 2.3 Dependencias

- `docs/assets/references/openapi.json` — spec OpenAPI
- `src/soar_lab/interfaces/api/` — código de la API
- `src/soar_lab/infrastructure/integrations/` — adaptadores

---

## 3. Contenido principal

<!-- split-monolith:v1 -->

> Este documento era un monolito. El contenido se dividió en documentos temáticos — este índice es el mapa de navegación.

| Documento | Contenido |
|---|---|
| [`api/overview-endpoints.md`](api/overview-endpoints.md) | API Overview & Main Endpoints — secciones 3.1, 3.2 |
| [`api/contracts.md`](api/contracts.md) | Integration Contracts — secciones 3.3 |
| [`api/auth.md`](api/auth.md) | Authentication & Authorization — secciones 3.4 |
| [`api/integrations.md`](api/integrations.md) | TheHive, Cortex, Shuffle & Technical References — secciones 3.5, 3.6, 3.7, 3.8 |

## 4. Validación

### 4.1 Verificación

Las APIs se verifican mediante:

- Health checks de cada servicio (`curl <http://localhost:8100/api/status`> para TheHive,
 `curl <http://localhost:8101/api/status`>
 para Cortex, `curl <http://localhost:5001/api/v1/health`> para Shuffle, `curl <http://localhost:8000/health`> para Lab
 API)
- Verificación de tokens de autenticación (variables en `.env.full`: `THEHIVE_API_KEY`, `CORTEX_API_KEY`,
 `SHUFFLE_DEFAULT_APIKEY`)
- Ejecución de tests de integración (`pytest tests/integration/ -v`)
- Verificación de rate limiting y límites de uso (`.env.full`: `WEBHOOK_RATE_LIMIT`, `MAX_CONCURRENT_ANALYZERS`)
- Validación de payloads con Pydantic (`src/soar_lab/interfaces/api/models.py`)

### 4.2 Criterios de aceptación

Las APIs se consideran válidas cuando:

- Todos los endpoints responden con códigos HTTP correctos
- La autenticación funciona correctamente para cada servicio
- Los payloads de ejemplo son aceptados por las APIs
- Los límites de uso (rate limiting, timeouts) se respetan
- Los scripts de simulación ejecutan sin errores

### 4.3 Evidencias

Las evidencias de validación incluyen:

- Resultados de health checks de cada API (output de `curl` commands)
- Logs de autenticación exitosa (`docker logs soar_thehive`, `docker logs soar_cortex`,
 `docker logs soar_shuffle_backend`)
- Respuestas HTTP de endpoints de prueba (capturas en `tests/integration/`)
- Resultados de tests de integración (`pytest tests/integration/ -v` output)
- Logs de scripts de simulación (`runtime/logs/soar_lab.log`, `src/soar_lab/simulator/simulate_alerts.py`
 logs)

## 5. Problemas

### 5.1 Limitaciones

- **APIs simuladas**: EDR y Firewall no tienen endpoints HTTP reales
- **Dependencia de servicios externos**: Algunos analyzers requieren API keys externas (VirusTotal)
- **Rate limiting**: Límites configurados pueden ser insuficientes para escenarios de alta carga
- **Single-node**: Configuración actual no soporta clustering para alta disponibilidad

### 5.2 Riesgos o incidencias

- **API keys comprometidas**: Credenciales en `.env.full` pueden ser expuestas si no se protegen adecuadamente
- **Fallo de autenticación**: Tokens expirados o incorrectos pueden bloquear el flujo de trabajo
- **Rate limiting excedido**: Peticiones excesivas pueden ser rechazadas
- **Scripts de simulación fallidos**: Errores en scripts pueden interrumpir el flujo de simulación

### 5.3 Recomendaciones / troubleshooting

**API no responde:**

```bash
# Verificar health check
curl <http://localhost:8100/api/status> # TheHive
curl <http://localhost:8101/api/status> # Cortex
curl <http://localhost:5001/api/v1/health> # Shuffle
curl <http://localhost:8000/health> # Lab API

# Verificar logs de contenedor
docker logs soar_thehive
docker logs soar_cortex
docker logs soar_shuffle_backend
docker logs soar_api
```

**Error de autenticación:**

```bash
# Verificar variable de entorno
echo $THEHIVE_API_KEY
echo $CORTEX_API_KEY
echo $SIEM_WEBHOOK_TOKEN

# Verificar token JWT
curl -X POST <http://localhost:8000/auth/login> \
 -H "Content-Type: application/json" \
 -d '{"username": "admin", "password": "<WEB_UI_PASSWORD>"}'
```

**Rate limiting excedido:**

```bash
# Ajustar límites en .env.full
WEBHOOK_RATE_LIMIT=120
MAX_CONCURRENT_ANALYZERS=5

# Reiniciar servicios
make down && make up
```

**Script de simulación fallido:**

```bash
# Verificar script de simulación
PYTHONPATH=src python3 -m soar_lab.simulator.simulate_alerts --count 5 --delay 1 --webhook <http://localhost:5001/api/v1/hooks/<workflow_id>>

# Verificar logs de simulación
cat runtime/logs/soar_lab.log
```

---

#### Navegación

- [Instalación y guía rápida](01-getting-started.md)
- [Arquitectura hexagonal, Docker, código, seguridad](02-architecture.md)
- [Configuración, infraestructura, backups, troubleshooting](04-operations.md)
- [Estrategia de pruebas y suite](05-testing.md)
- [Objetivos, plan, riesgos, auditorías](06-project-management.md)
- [Glosario central](glossary.md)
- [Índice](index.md)

---

## 6. Referencias

- **Repositorio del Proyecto**: [alesanfe/soar-ransomware-lab](https://github.com/alesanfe/soar-ransomware-lab.git)
- **Documentación de TheHive API**: <https://docs.strangebee.com/thehive/api-docs/>
- **Documentación de Cortex API**: <https://docs.strangebee.com/cortex/api-docs/>
- **Documentación de Shuffle API**: <https://shuffler.io/docs/api>
- **Documentación de FastAPI**: <https://fastapi.tiangolo.com/>
- **Documentación de MISP API**: <https://www.misp-project.org/api/>
- **Arquitectura y seguridad**: [docs/02-architecture.md](02-architecture.md)
- **Seguridad de secretos**: Nunca commitear valores reales de API keys al repositorio. Usar `.env.full` (incluido en `.gitignore`).