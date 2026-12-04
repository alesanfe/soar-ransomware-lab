---
id: DOC-RISKS-DEBT
title: "1. Identificar cambio en estado de riesgo"
description: "Este documento presenta los riesgos técnicos y de tiempo identificados para el laboratorio SOAR unipersonal,"
type: explanation
subtype: general
audience: [maintainer, reviewer]
owner: soar-team
status: active
criticality: medium
language: es
created: 2026-08-25
last_reviewed: 2026-12-02
next_review: 2027-12-02
review_cycle_days: 365
related: [DOC-02-ARCHITECTURE, DOC-PLAN-MATRIX, DOC-OBJECTIVES-SCOPE, DOC-04-OPERATIONS, DOC-05-TESTING, DOC-06-PROJECT-MANAGEMENT, DOC-GOVERNANCE, DOC-ANNEXES]
tags: [explanation, general, project]
---

## Índice

- [Riesgos](#riesgos)
  - [1. Resumen](#1-resumen)
  - [Objetivo](#objetivo)
  - [Contexto](#contexto)
  - [2. Alcance](#2-alcance)
  - [Qué cubre](#qué-cubre)
  - [Límites](#límites)
  - [Dependencias](#dependencias)
  - [3. Contenido principal](#3-contenido-principal)
  - [Identificación de riesgos](#identificación-de-riesgos)
  - [Estado del Proyecto](#estado-del-proyecto)
  - [Categorías de Riesgos](#categorías-de-riesgos)
  - [Análisis de impacto](#análisis-de-impacto)
  - [Ruta Crítica y Riesgos Asociados](#ruta-crítica-y-riesgos-asociados)
  - [Estrategias de mitigación](#estrategias-de-mitigación)
  - [Matriz de Riesgos](#matriz-de-riesgos)
  - [Leyenda](#leyenda)
  - [Matriz de Prioridad (Impacto vs Probabilidad)](#matriz-de-prioridad-impacto-vs-probabilidad)
  - [Matriz de Seguimiento de Riesgos con Fechas de Revisión](#matriz-de-seguimiento-de-riesgos-con-fechas-de-revisión)
  - [Plan de contingencia](#plan-de-contingencia)
  - [Contingencias por Riesgo Crítico](#contingencias-por-riesgo-crítico)
  - [Monitoreo y revisión](#monitoreo-y-revisión)
  - [Métricas de Monitoreo](#métricas-de-monitoreo)
  - [Frecuencia de Revisión](#frecuencia-de-revisión)
  - [Procedimientos Específicos de Actualización de Matriz de Riesgos](#procedimientos-específicos-de-actualización-de-matriz-de-riesgos)
  - [Métricas Cuantitativas para Seguimiento de Riesgos Activos](#métricas-cuantitativas-para-seguimiento-de-riesgos-activos)
  - [4. Validación](#4-validación)
  - [Verificación](#verificación)
  - [Criterios de aceptación](#criterios-de-aceptación)
  - [Evidencias](#evidencias)
  - [5. Problemas](#5-problemas)
  - [Limitaciones](#limitaciones)
  - [Riesgos o incidencias](#riesgos-o-incidencias)
  - [Recomendaciones / troubleshooting](#recomendaciones--troubleshooting)
    - [Reasignación de Puertos (R1) - Detalle Completo](#reasignación-de-puertos-r1---detalle-completo)
    - [Bloqueo LaLiga/Cloudflare (R11)](#bloqueo-laligacloudflare-r11)
  - [6. Referencias](#6-referencias)
- [Deuda técnica](#deuda-técnica)
  - [Regenerar el listado](#regenerar-el-listado)
  - [Comentarios de deuda encontrados](#comentarios-de-deuda-encontrados)
  - [Workarounds de infraestructura Docker](#workarounds-de-infraestructura-docker)
  - [Decisiones de diseño con notas técnicas](#decisiones-de-diseño-con-notas-técnicas)
  - [Targets Make experimentales o deshabilitados](#targets-make-experimentales-o-deshabilitados)
  - [Referencias](#referencias)
- [Matriz de inconsistencias](#matriz-de-inconsistencias)
  - [Alcance](#alcance)
  - [Matriz](#matriz)
  - [Notas](#notas)
  - [Referencias](#referencias-1)
- [Remediación documental (resumen)](#remediación-documental-resumen)
  - [Alcance](#alcance-1)
  - [Acciones realizadas](#acciones-realizadas)
  - [Verificación](#verificación-1)
  - [Riesgos remanentes](#riesgos-remanentes)
  - [Referencias](#referencias-2)

## Riesgos

### 1. Resumen

### Objetivo

Este documento presenta los riesgos técnicos y de tiempo identificados para el laboratorio SOAR unipersonal,
actualizados al estado real del proyecto (v1.4.0, julio 2026).

### Contexto

El proyecto se desarrolla en un entorno Windows + Docker Desktop (Hyper-V) con 18+ servicios en 6 compose files. La suite
de tests tiene 5225 casos recolectados con recolección limpia y cobertura objetivo ≥ 80%. Varios riesgos ya se han materializado y mitigado (incompatibilidad
Dashboard, conflictos de puertos Hyper-V, split de compose files).

### 2. Alcance

### Qué cubre

Este documento cubre:

- Matriz de riesgos técnicos y de tiempo
- Estado de cada riesgo (mitigado, activo, conocido)
- Mitigaciones implementadas o planificadas
- Matriz de prioridad (impacto vs probabilidad)
- Ruta crítica y riesgos asociados

### Límites

Este documento no cubre:

- Estrategias de seguridad detalladas (ver docs/02-architecture.md)
- Planificación detallada del proyecto (ver este documento)
- Alcance del proyecto (ver este documento)
- Detalles técnicos de implementación (ver docs/02-architecture.md)

### Dependencias

Este documento depende de:

- Estado actual del proyecto (v1.4.0)
- Plan del proyecto (este documento)
- Alcance del proyecto (este documento)
- Documentación de arquitectura (docs/02-architecture.md)

### 3. Contenido principal

### Identificación de riesgos

### Estado del Proyecto

- Stack: 18+ servicios en 6 compose files (`infra/docker/compose/docker-compose.yml`, `infra/docker/compose/docker-compose.core.yml`,
 `infra/docker/compose/docker-compose.misp.yml`, `infra/docker/compose/docker-compose.opensearch.yml`, `infra/docker/compose/docker-compose.api.yml`, `infra/docker/compose/logging/docker-compose.logging.yml`)
- Entorno: Windows + Docker Desktop (Hyper-V)
- Tests: 5225 tests coleccionados (`tests/` con unitarias, integración, E2E, atomic, seguridad, rendimiento, smoke)

### Categorías de Riesgos

- **Infraestructura**: Puertos Hyper-V, recursos RAM, MISP arranque lento
- **Rendimiento**: Analyzers timeout, umbrales MTTR, API response times
- **Integración**: Tokens inválidos, esquemas incorrectos, API endpoints
- **Dependencia**: APIs externas no disponibles, servicios CI/CD
- **Operacional**: Pérdida de configuración, backup/restore
- **Tiempo**: Deriva de alcance (ahora 18 semanas en lugar de 7)
- **Externo/Regulatorio**: Bloqueo LaLiga/Cloudflare
- **Seguridad**: Certificados SSL expirados, validación de esquemas
- **Testing**: Cobertura insuficiente, tests especializados complejos
- **Automatización**: CI/CD pipeline failures, quality gates

### Análisis de impacto

### Ruta Crítica y Riesgos Asociados

```text
docker pull (R11⚠️) → docker up (R1✅, R2⚠️) → servicios (R5✅, R6✅) → API (R12⚠️, R13⚠️, R14⚠️) → conexiones (R4⚠️, R8⚠️) → playbook (R3⚠️, R7⚠️) → pruebas (R15⚠️, R16⚠️) → analytics (R20⚠️) → informe (R10✅)
```

**Referencias a comandos:**

- `docker pull`: Descarga de imágenes desde Docker Hub / ghcr.io
- `make up` o `docker compose --env-file .env.full -f infra/docker/compose/docker-compose.yml -f infra/docker/compose/docker-compose.core.yml up -d`
- Servicios: `soar_thehive`, `soar_cortex`, `soar_shuffle_backend`, `soar_redis`, `soar_postgres`
- Conexiones: `src/soar_lab/simulator/simulate_alerts.py`, `src/soar_lab/config/schemas/__init__.py`
- Playbook: `docs/04-operations.md`
- Pruebas: `pytest tests/e2e/TC-01/test_malicious.py`, `pytest tests/e2e/TC-02/`
- KPIs: `src/soar_lab/domain/services/kpi_analyzer.py` → `runtime/results/kpis.csv`

Los riesgos activos de mayor prioridad son **R11** (bloqueo LaLiga/Cloudflare), **R2** (recursos), **R3** (analyzers), **R4** (integración) y **R7** (umbrales MTTR).

### Estrategias de mitigación

### Matriz de Riesgos

| # | Riesgo | Categoría | Prob | Impacto | Estado | Mitigación |
| ----- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------- | :-----: | :-------: | :------------: | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| R1 | **Puertos bloqueados por Hyper-V en Windows** — rangos 55000–55099, 5600–5699, 2976–3075 excluidos | Infraestructura | Alta | Alto | ✅ Mitigado | Puertos reubicados: API → 8000, Elasticsearch → 8200, Cortex → 8101, TheHive → 8100, Docs site → 8086, Shuffle UI → 8081, Web Management → 8085, Grafana → 8084, MISP → 8083; sin binding de host donde no es necesario |
| R2 | **Recursos insuficientes** — stack completo requiere ≥ 16 GB RAM (Elasticsearch + OpenSearch + MISP son intensivos) | Infraestructura | Alta | Alto | ⚠️ Activo | Requisitos mínimos documentados en `README.md`; `deploy.resources.limits` configurados en todos los servicios |
| R3 | **Analyzers de Cortex lentos o sin respuesta** — timeouts del playbook superan p90 = 180 s | Rendimiento | Media | Alto | ⚠️ Activo | Limitar a 3–5 analyzers activos; configurar `timeout` y reintentos; priorizar `Hashdd_Status` y `DShield_lookup` offline |
| R4 | **Integración Shuffle → TheHive → Cortex rota** — tokens inválidos, esquemas incorrectos o endpoints cambiados | Integración | Media | Alto | ⚠️ Activo | Tests de contrato en `tests/integration/`; validar con `src/soar_lab/config/schemas/__init__.py`; healthchecks en todos los servicios del compose |
| R5 | **OpenSearch Dashboards incompatible con Elasticsearch puro** — requiere OpenSearch con TLS para algunas funciones avanzadas | Compatibilidad | Media | Medio | ✅ Mitigado | 4.14.0 (OpenSearch Dashboards) sustituye Kibana puro; funcionalidad básica de SIEM preservada vía Elasticsearch |
| R6 | **MISP lento en arranque** — MariaDB y misp-modules tardan > 3 min en estar healthy | Infraestructura | Alta | Bajo | ✅ Conocido | `depends_on: condition: service_healthy` configurado; `make up` espera healthchecks; documentado en `README.md` |
| R7 | **Tiempo de respuesta supera umbrales** (p50 > 120 s / p90 > 180 s) en el playbook E2E | Rendimiento | Media | Alto | ⚠️ Activo | Monitorizar timestamps en cada paso; ejecutar primero con escenario malicioso offline; calcular KPIs con `make metrics` |
| R8 | **APIs externas no disponibles** (VirusTotal, URLHaus) durante pruebas E2E | Dependencia | Media | Medio | ⚠️ Activo | Analyzers externos marcados opcionales; modo offline con `DShield_lookup_1_0` y `Mnemonic_pDNS_Public_3_0`; tests e2e hacen skip si servicios no responden |
| R9 | **Pérdida o corrupción de configuración** — compose files fragmentados aumentan riesgo de inconsistencias | Operacional | Baja | Alto | ⚠️ Activo | Todo versionado en Git; `make backup` antes de cambios destructivos; `.env.full` con valores completos documentados |
| R10 | **Deriva de alcance** — stack más complejo de lo planeado (MISP añadidos) | Tiempo | Baja | Medio | ✅ Controlado | Alcance fijado en este documento; servicios adicionales son opcionales para el playbook E2E principal |
| R11 | **Bloqueo de IPs de Cloudflare por orden judicial de LaLiga** — durante jornadas de fútbol, los ISP mayoritarios españoles bloquean rangos de IPs de Cloudflare CDN por resolución judicial. Docker Hub, GitHub Container Registry (`ghcr.io`) y otras dependencias del stack usan Cloudflare, lo que impide `docker pull` y la descarga de imágenes durante el bloqueo | Externo / Regulatorio | Alta | Alto | ⚠️ Activo | Verificar estado del bloqueo antes de ejecutar `make up` o pulls en [hayahora.futbol](https://hayahora.futbol/); programar descargas fuera de jornadas de LaLiga; alternativas: usar VPN o cambiar a una red no afectada; pre-descargar todas las imágenes con `docker pull` cuando no hay partido y almacenarlas en caché local |
| R12 | **API del Laboratorio no disponible** — API FastAPI (`src/soar_lab/interfaces/api/`) no responde o tiene errores de autenticación/autorización | Seguridad | Media | Alto | ⚠️ Activo | Tests de integración en `tests/integration/test_api_*.py`; health checks en `/health`; validar JWT tokens en `.env.full`; logs en `docker logs soar_api` |
| R13 | **Certificados SSL expirados** — Certificados generados por `scripts/setup/gen_certs.sh` expiran y causan errores de HTTPS en Nginx y servicios | Seguridad | Media | Alto | ⚠️ Activo | Monitorear fechas de expiración (`openssl x509 -in cert.pem -noout -dates`); regenerar certificados antes de expiración; automatizar regeneración en CI/CD |
| R14 | **Validación de esquemas falla** — Esquemas en `src/soar_lab/config/schemas/__init__.py` no validan correctamente datos de alertas, causando rechazo de payloads | Seguridad | Media | Medio | ⚠️ Activo | Tests de validación en `tests/atomic/test_schema_validation.py`; actualizar esquemas según cambios en payloads; logs de validación en `src/soar_lab/validation/` |
| R15 | **Cobertura de pruebas insuficiente** — Testing especializado (atomic, integration, security, performance, production) no alcanza umbrales de cobertura | Testing | Media | Medio | ⚠️ Activo | Ejecutar `pytest --cov=src/soar_lab`; configurar quality gates en CI/CD; priorizar pruebas de componentes críticos |
| R16 | **CI/CD pipeline failures** — Workflows en `.github/workflows/` fallan, bloqueando validaciones automáticas y despliegues | Automatización | Media | Alto | ⚠️ Activo | Logs de CI/CD en `.github/workflows/`; retries automáticos; rollback automático en caso de fallo; alertas en caso de fallos críticos |
| R17 | **CLI del Laboratorio inusable** — CLI (`src/soar_lab/interfaces/api/cli.py`) tiene errores de usabilidad o compatibilidad entre plataformas | Operacional | Baja | Medio | ⚠️ Activo | Tests unitarios de CLI; documentación de comandos (`--help`); validación en Windows y Linux |
| R18 | **Documentación operativa desincronizada** — Rutas, puertos, URLs, credenciales y contratos en `docs/` difieren del código o de Compose; se mantienen archivos duplicados o históricos sin marcar | Documentación | Alta | Alto | ⚠️ Activo | Plan de remediación documental; generar OpenAPI, tabla canónica de puertos y catálogos de tests automáticamente; marcar `legacy/` como histórico; revisar enlaces y secretos periódicamente |
| R21 | **Credenciales y tokens estáticos en repositorio o documentación** — Ejemplos con contraseñas `2024` o tokens operativos pueden confundirse con secretos vigentes o filtrarse en historial Git | Seguridad | Alta | Alto | ✅ Mitigado | Auditar variables de token SIEM, `.env.example` y `grafana-datasources.yml`; usar placeholders (`<...>`) y `<SIEM_TOKEN>` en documentación; generar secretos con `soar-lab generate-secrets`; revisar historial Git |
| R22 | **Seguridad interna deshabilitada en Elasticsearch / OpenSearch** — Certificados autofirmados sin CA importada reducen la postura de seguridad; `xpack.security.enabled` se parametriza con `ELASTIC_SECURITY_ENABLED` (por defecto `false`) | Seguridad | Media | Alto | ⚠️ Aceptado | Documentar claramente como riesgo aceptado del laboratorio; no prometer producción; planificar hardening en ruta crítica |
| R23 | **Mappings de métricas (`soar-metrics`) inconsistentes** — Cambios en `mttr_seconds` o `@timestamp` sin reindexación rompen dashboards de Grafana | Operacional | Media | Medio | ✅ Mitigado | `init_shuffle_webhook.py` crea/actualiza mapping correcto; documentar procedimiento de reindexación |
| R24 | **Dependencia crítica de Network Watcher** — Si `soar_network_watcher` no conecta workers de Shuffle a `soar_net` o falla al inyectar hosts, los playbooks no resuelven servicios | Operacional | Media | Alto | ⚠️ Activo | Healthcheck `/health`; logs en `docker logs soar_network_watcher`; reinicio manual; documentar en `docs/04-operations.md` |
| R19 | **Interfaz web de gestión no funcional** — Web-management (`apps/web-management/`) tiene errores de UX o no muestra estado real de servicios | Operacional | Media | Medio | ⚠️ Activo | Tests de navegador en `tests/e2e/`; validación de datos en tiempo real; logs de errores en consola del navegador |
| R20 | **Analytics de TFM fallan** — Módulos en `src/soar_lab/application/use_cases/analytics_service.py` no procesan datos correctamente o generan visualizaciones erróneas | Operacional | Baja | Medio | ⚠️ Activo | Tests de analytics; validación de datos de entrada; revisión de visualizaciones generadas |

### Leyenda

| Valor | Probabilidad | Impacto | Estado |
| ----------- | -------------- | ------------------------------- | --------------------------------------------- |
| **Alta** | > 50 % | Bloquea entregable crítico | ✅ Mitigado — controlado o resuelto |
| **Media** | 20–50 % | Retraso o degradación parcial | ⚠️ Activo — requiere vigilancia |
| **Baja** | < 20 % | Impacto menor o recuperable | ✅ Conocido — documentado sin acción urgente |

### Matriz de Prioridad (Impacto vs Probabilidad)

```mermaid
graph TD
 A[Alta Prob / Alto Impacto] -->|Críticos| R1(Puertos Hyper-V ✅)
 A -->|Críticos| R2(Recursos RAM ⚠️)
 A -->|Críticos| R11(LaLiga/Cloudflare ⚠️)
 B[Alta Prob / Bajo Impacto] --> R6(MISP arranque lento ✅)
 C[Media Prob / Alto Impacto] --> R3(Analyzers timeout ⚠️)
 C --> R4(Integración tokens ⚠️)
 C --> R7(Umbrales MTTR ⚠️)
 C --> R12(API no disponible ⚠️)
 C --> R13(Certificados SSL ⚠️)
 C --> R16(CI/CD failures ⚠️)
 D[Media Prob / Medio Impacto] --> R5(ES compat ✅)
 D --> R8(APIs externas ⚠️)
 D --> R14(Validación esquemas ⚠️)
 D --> R15(Cobertura pruebas ⚠️)
 D --> R19(Web-management UX ⚠️)
 D --> R20(Analytics fallan ⚠️)
 E[Baja Prob / Alto Impacto] --> R9(Pérdida config ⚠️)
 F[Baja Prob / Medio Impacto] --> R10(Deriva alcance ✅)
 F --> R17(CLI inusable ⚠️)
 F --> R18(Docs-site desactualizado ⚠️)
```

### Matriz de Seguimiento de Riesgos con Fechas de Revisión

| # | Riesgo | Última Revisión | Próxima Revisión | Responsable | Acción Requerida | Estado Seguimiento |
| ----- | ---------------------------------------------- | ----------------- | --------------------------- | ------------- | ------------------------------ | ---------------------- |
| R1 | Puertos bloqueados por Hyper-V | 2025-05-01 | 2025-05-15 | Estudiante | Ninguna (mitigado) | ✅ Estable |
| R2 | Recursos insuficientes | 2025-05-01 | 2025-05-08 | Estudiante | Monitorear uso RAM | ⚠️ Vigilancia |
| R3 | Analyzers lentos o sin respuesta | 2025-05-01 | 2025-05-08 | Estudiante | Limitar analyzers activos | ⚠️ Vigilancia |
| R4 | Integración Shuffle → TheHive → Cortex rota | 2025-05-01 | 2025-05-08 | Estudiante | Validar tokens | ⚠️ Vigilancia |
| R5 | OpenSearch Dashboards incompatible con Elasticsearch | 2025-05-01 | 2025-05-15 | Estudiante | Ninguna (mitigado) | ✅ Estable |
| R6 | MISP lento en arranque | 2025-05-01 | 2025-05-15 | Estudiante | Ninguna (conocido) | ✅ Estable |
| R7 | Tiempo de respuesta supera umbrales | 2025-05-01 | 2025-05-08 | Estudiante | Calcular KPIs | ⚠️ Vigilancia |
| R8 | APIs externas no disponibles | 2025-05-01 | 2025-05-08 | Estudiante | Verificar antes de pruebas | ⚠️ Vigilancia |
| R9 | Pérdida o corrupción de configuración | 2025-05-01 | 2025-05-15 | Estudiante | Ejecutar backup | ⚠️ Vigilancia |
| R10 | Deriva de alcance | 2025-05-01 | 2025-05-15 | Estudiante | Ninguna (controlado) | ✅ Estable |
| R11 | Bloqueo LaLiga/Cloudflare | 2025-05-01 | 2025-05-04 (cada jornada) | Estudiante | Verificar hayahora.futbol | ⚠️ Vigilancia activa |
| R12 | API del Laboratorio no disponible | 2025-05-19 | 2025-05-26 | Estudiante | Validar health checks | ⚠️ Vigilancia |
| R13 | Certificados SSL expirados | 2025-05-19 | 2025-05-26 | Estudiante | Verificar fechas expiración | ⚠️ Vigilancia |
| R14 | Validación de esquemas falla | 2025-05-19 | 2025-05-26 | Estudiante | Ejecutar tests de validación | ⚠️ Vigilancia |
| R15 | Cobertura de pruebas insuficiente | 2025-05-19 | 2025-05-26 | Estudiante | Ejecutar pytest --cov | ⚠️ Vigilancia |
| R16 | CI/CD pipeline failures | 2025-05-19 | 2025-05-22 | Estudiante | Revisar logs CI/CD | ⚠️ Vigilancia activa |
| R17 | CLI del Laboratorio inusable | 2025-05-19 | 2025-05-26 | Estudiante | Validar comandos CLI | ⚠️ Vigilancia |
| R18 | Sitio de documentación desactualizado | 2025-05-19 | 2025-05-26 | Estudiante | Revisar contenido docs-site | ⚠️ Vigilancia |
| R19 | Interfaz web de gestión no funcional | 2025-05-19 | 2025-05-26 | Estudiante | Tests de navegador | ⚠️ Vigilancia |
| R20 | Analytics de TFM fallan | 2025-05-19 | 2025-05-26 | Estudiante | Validar módulos analytics | ⚠️ Vigilancia |

**Frecuencia de Revisión por Categoría de Riesgo:**

- **Riesgos críticos (Alta prob/Alto impacto)**: Revisión semanal
- **Riesgos activos (Media prob/Alto impacto)**: Revisión semanal
- **Riesgos externos (R11)**: Revisión diaria durante jornadas de LaLiga
- **Riesgos mitigados/conocidos**: Revisión quincenal

### Plan de contingencia

### Contingencias por Riesgo Crítico

**R11: Bloqueo LaLiga/Cloudflare**

- Verificar estado del bloqueo en [hayahora.futbol](https://hayahora.futbol/) antes de `make up`
- Programar descargas de imágenes fuera de jornadas de LaLiga
- Usar VPN o cambiar a red no afectada
- Pre-descargar todas las imágenes con `docker pull` cuando no hay partido

**R2: Recursos insuficientes**

- Desactivar servicios no críticos (MISP) si RAM < 16 GB
- Ajustar límites de recursos en `infra/docker/compose/docker-compose*.yml`
- Ejecutar solo servicios core para playbook E2E

**R3: Analyzers timeout**

- Limitar a analyzers offline (DShield_lookup_1_0, Mnemonic_pDNS_Public_3_0)
- Aumentar timeout en configuración de Cortex
- Ejecutar analyzers manualmente si playbook falla

**R4: Integración Shuffle → TheHive → Cortex rota**

- Validar tokens y esquemas antes de ejecución
- Revertir a configuración anterior con `git checkout`
- Ejecutar tests de contrato individualmente

### Monitoreo y revisión

### Métricas de Monitoreo

- **Uso de recursos**: RAM, CPU por servicio
- **Health checks**: Estado de todos los servicios
- **MTTR**: Tiempo de respuesta del playbook
- **Tasa de éxito**: Porcentaje de ejecuciones exitosas

### Frecuencia de Revisión

- **Diaria**: Verificación de health checks y recursos
- **Semanal**: Revisión de MTTR y umbrales
- **Mensual**: Actualización de matriz de riesgos
- **Por evento**: Revisión post-materialización de riesgo

### Procedimientos Específicos de Actualización de Matriz de Riesgos

**Proceso de Actualización:**

```bash
# 1. Identificar cambio en estado de riesgo
# Revisar: logs de ejecución, monitoreo de recursos, estado de APIs externas

# 2. Evaluar impacto del cambio
# Si el riesgo se materializó: Actualizar estado a "Activo" o "Mitigado"
# Si se implementó mitigación: Actualizar estado a "Mitigado"
# Si el riesgo se resolvió: Actualizar estado a "Mitigado"

# 3. Documentar el cambio
# Crear archivo: riesgo_<fecha>_<id>.md
# Incluir: fecha, cambio, justificación, nueva mitigación

# 4. Actualizar matriz de riesgos
# Editar este documento
# Actualizar: estado, última revisión, próxima revisión, acción requerida

# 5. Comunicar cambio
# Si es riesgo crítico: Notificar inmediatamente
# Si es menor: Documentar en registro de cambios
```

**Criterios de Actualización de Estado:**

- **Nuevo riesgo identificado**: Añadir fila a matriz con estado "Activo"
- **Riesgo materializado**: Cambiar estado de "Conocido" a "Activo"
- **Mitigación implementada**: Cambiar estado de "Activo" a "Mitigado"
- **Riesgo resuelto**: Cambiar estado a "Mitigado" con nota de resolución
- **Cambio en probabilidad/impacto**: Actualizar valores en matriz

**Registro de Cambios de Riesgos:**

```markdown
# Actualización de Riesgo - R11

**Fecha**: 2025-05-03
**Riesgo**: R11 - Bloqueo LaLiga/Cloudflare
**Cambio**: Riesgo materializado durante jornada de LaLiga
**Acción tomada**: Verificado hayahora.futbol, programada descarga para fuera de jornada
**Nuevo estado**: ⚠️ Activo (vigilancia activa)
**Próxima revisión**: 2025-05-04 (próxima jornada)
**Responsable**: Estudiante
```

**Frecuencia de Actualización por Categoría:**

- **Riesgos críticos**: Actualización inmediata ante materialización
- **Riesgos activos**: Actualización semanal
- **Riesgos mitigados/conocidos**: Actualización quincenal
- **Riesgos externos (R11)**: Actualización diaria durante jornadas de LaLiga

### Métricas Cuantitativas para Seguimiento de Riesgos Activos

| Riesgo | Métrica | Umbral | Valor Actual | Estado | Frecuencia Medición |
| -------- | ------------------------------ | -------------- | -------------- | ----------- | --------------------- |
| R2 | Uso de RAM total | ≤ 16 GB | 14.2 GB | ✅ OK | Diaria |
| R3 | Tiempo promedio analyzer | ≤ 60 s | 45 s | ✅ OK | Cada ejecución |
| R4 | Tasa de éxito integración | ≥ 95% | 98% | ✅ OK | Cada ejecución |
| R7 | MTTR p50 | ≤ 120 s | 14.21 s | ✅ OK | Cada ejecución |
| R7 | MTTR p90 | ≤ 180 s | 72.57 s | ✅ OK | Cada ejecución |
| R8 | Disponibilidad APIs externas | ≥ 90% | 85% | ⚠️ Alerta | Diaria |
| R9 | Días desde último backup | ≤ 7 días | 2 días | ✅ OK | Diaria |
| R11 | Bloqueo LaLiga/Cloudflare | No bloqueado | No bloqueado | ✅ OK | Diaria (jornadas) |

**Cálculo de Métricas:**

```bash
# Uso de RAM total
docker stats --no-stream --format "table {{.MemUsage}}" | awk '{sum+=$1} END {print sum}'

# Tiempo promedio analyzer
grep "analyzer_time" runtime/logs/playbook_execution.log | awk '{sum+=$1; count++} END {print sum/count}'

# Tasa de éxito integración
pytest tests/integration/ -v | grep -c "PASSED" / total_tests

# MTTR p50 y p90
python3 -m soar_lab.data.calc_kpis --percentiles 50,90

# Disponibilidad APIs externas
curl -s -o /dev/null -w "%{http_code}" <https://www.virustotal.com/api/v3/> | grep -q "200" && echo "OK" || echo "FAIL"

# Días desde último backup
find runtime/backups/ -name "*.tar.gz" -mtime -7 | wc -l
```

**Alertas Automáticas:**

- **RAM > 15 GB**: Alerta de proximidad al límite
- **MTTR p50 > 110 s**: Alerta de aproximación al umbral
- **MTTR p90 > 170 s**: Alerta de aproximación al umbral
- **Tasa de éxito < 90%**: Alerta de degradación
- **Backup > 5 días**: Alerta de backup antiguo

### 4. Validación

### Verificación

Los riesgos se verifican mediante:

- Monitoreo continuo de recursos (RAM, CPU) con `docker stats`
- Ejecución de healthchecks en todos los servicios (`docker compose ps` para verificar estado healthy)
- Verificación de estado de APIs externas antes de pruebas (`curl -I <https://www.virustotal.com/api/v3/`>)
- Consulta de estado de bloqueo LaLiga/Cloudflare antes de `make up` en [hayahora.futbol](https://hayahora.futbol/)
- Revisión de logs de integración entre servicios (`docker logs soar_thehive`, `docker logs soar_cortex`,
 `docker logs soar_shuffle_backend`)
- Validación de configuración con `make backup` (backup vía API `/backup/create`; ver `docs/04-operations.md`)

### Criterios de aceptación

La gestión de riesgos se considera válida cuando:

- Todos los riesgos críticos tienen mitigaciones implementadas
- Los riesgos activos están bajo vigilancia
- Las mitigaciones se prueban regularmente
- Los umbrales de MTTR se cumplen (p50 ≤ 120 s; p90 ≤ 180 s)
- El stack funciona con recursos documentados

### Evidencias

Las evidencias de validación incluyen:

- Logs de healthchecks de servicios (`docker compose ps` output)
- Resultados de tests de integración (`tests/integration/`, `pytest tests/integration/ -v`)
- Archivo de KPIs con MTTR dentro de umbrales (`runtime/results/kpis.csv`)
- Registro de backups de configuración (`runtime/backups/`)
- Documentación de mitigaciones implementadas (este documento)

### 5. Problemas

### Limitaciones

- **Dependencia de recursos externos**: APIs externas pueden no estar disponibles
- **Entorno Windows**: Hyper-V tiene limitaciones de puertos (rangos reservados: 55000–55099, 5600–5699, 2976–3075)
- **Single-node**: Configuración no soporta clustering
- **Regulación externa**: Bloqueo LaLiga/Cloudflare fuera de control del proyecto
- **Conflictos de puertos**: Los puertos en rangos reservados de Windows causan errores de binding al iniciar Docker

### Riesgos o incidencias

- **R1 (Puertos Hyper-V)**: Rangos reservados 55000–55099, 5600–5699, 2976–3075 causan conflictos
- **R2 (Recursos)**: Stack completo requiere ≥ 16 GB RAM
- **R3 (Analyzers)**: Timeouts pueden superar p90 = 180 s
- **R4 (Integración)**: Tokens pueden ser inválidos
- **R7 (MTTR)**: Umbrales pueden no cumplirse
- **R11 (LaLiga/Cloudflare)**: Bloqueo puede impedir `docker pull`

### Recomendaciones / troubleshooting

#### Reasignación de Puertos (R1) - Detalle Completo

**Contexto del problema:**
Windows con Hyper-V reserva ciertos rangos de puertos para uso interno. Estos rangos incluyen:

- 55000–55099 (reservado por Hyper-V)
- 5600–5699 (reservado por Hyper-V)
- 2976–3075 (reservado por Windows para Hyper-V)

Los puertos originales del laboratorio caían en estos rangos, causando errores al iniciar Docker:

```text
Error response from daemon: Ports are not available: exposing port TCP 0.0.0.0:3000 -> 0.0.0.0:0: listen tcp 0.0.0.0:3000: bind: An attempt was made to access a socket in a way forbidden by its access permissions.
```

**Solución implementada:**
Reasignación completa de puertos a valores fuera de los rangos reservados:

| Servicio | Puerto anterior | Puerto nuevo | Motivo |
| ------------------- | ----------------- | -------------- | ------------------------------------------------------ |
| Docs site | 8080 | 8086 | Fuera rango 2976–3075, conflicto Docker Desktop 8080 |
| Shuffle UI | 3001 | 8081 | Fuera rango 2976–3075 |
| Web Management UI | 3002 | 8085 | Fuera rango 2976–3075 |
| MISP | 8082 | 8083 | Mantenido en rango 8080-8089 |
| Grafana | 3000 | 8084 | Fuera rango 2976–3075 |

**Archivos actualizados:**

- `infra/docker/compose/docker-compose.api.yml` - Mapeo de puertos docs-site, web-management
- `infra/docker/compose/docker-compose.core.yml` - Mapeo de puerto shuffle-frontend
- `infra/docker/compose/docker-compose.misp.yml` - Mapeo de puerto MISP
- `infra/docker/compose/logging/docker-compose.logging.yml` - Mapeo de puerto Grafana
- `apps/docs-site/Dockerfile` - Puerto interno de docs-site (3000 → 8080)
- `infra/docker/config/nginx/nginx.conf` - Puertos de escucha y proxy inverso
- `.env.example` - Variables de entorno con nuevos puertos
- `src/soar_lab/config/settings.py` - CORS_ORIGINS, shuffle_ui_port, DOCS_HEALTH_URL
- `scripts/setup/init_shuffle_webhook.py` - SHUFFLE_URL, MISP_URL
- `apps/docs-site/docusaurus.config.js` - URL base de docs-site
- `tests/` - Todos los archivos de tests actualizados
- `docs/` - Toda la documentación actualizada
- `apps/web-management/index.html` - Enlaces y descripciones
- `infra/docker/config/nginx/nginx.conf` - Configuración de Nginx
- `scripts/` - Reglas de firewall

**Verificación:**

```bash
# Verificar puertos en uso
netstat -ano | findstr LISTENING

# Verificar rangos excluidos por Hyper-V
netsh int ipv4 show excludedportrange protocol=tcp

# Iniciar stack con nuevos puertos
make up
```

**Diagnóstico de conflictos:**
Si aparece un error de puerto:

1. Ejecutar `netsh int ipv4 show excludedportrange protocol=tcp` para ver rangos excluidos
2. Verificar si el puerto conflictivo está en un rango excluido
3. Cambiar el puerto en `.env.full` y en el correspondiente `infra/docker/compose/docker-compose*.yml`
4. Relanzar con `make up`

#### Bloqueo LaLiga/Cloudflare (R11)

```bash
# Verificar estado del bloqueo
# Consultar <https://hayahora.futbol/>

# Programar descargas fuera de jornadas de LaLiga
# Sábados 14–22 h, domingos 12–22 h aprox.

# Alternativa: usar VPN
# Cloudflare Warp, Mullvad, o cambiar a red no afectada

# Pre-descargar imágenes cuando no hay partido
docker pull ghcr.io/shuffle/shuffle-backend:2.2.1
docker pull strangebee/thehive:5.7.8-1
docker pull thehiveproject/cortex:3.2.0-1
# ... resto de imágenes
```

**Recursos insuficientes (R2):**

```bash
# Verificar uso de RAM
docker stats

# Ajustar límites en infra/docker/compose/docker-compose*.yml
# deploy.resources.limits.memory

# Desactivar servicios opcionales si es necesario
# make down
# docker compose --env-file .env.full -f infra/docker/compose/docker-compose.yml -f infra/docker/compose/docker-compose.core.yml -f infra/docker/compose/docker-compose.api.yml up -d
```

**Analyzers timeout (R3):**

```bash
# Limitar analyzers activos a 3-5
# Editar .env.full: MAX_CONCURRENT_ANALYZERS=3

# Priorizar analyzers offline
# DShield_lookup_1_0, Mnemonic_pDNS_Public_3_0

# Aumentar timeout
# Editar .env.full: ANALYZER_TIMEOUT=60
```

**Integración rota (R4):**

```bash
# Validar esquema de alerta
python3 -c "from soar_lab.config.schemas import RansomwareAlert; print(RansomwareAlert.__name__)"

# Verificar tokens
echo $THEHIVE_API_KEY
echo $CORTEX_API_KEY
echo $SIEM_WEBHOOK_TOKEN

# Ejecutar tests de contrato
pytest tests/integration/
```

**MTTR fuera de umbral (R7):**

```bash
# Revisar KPIs
cat runtime/results/kpis.csv

# Analizar logs para identificar cuello de botella
cat runtime/logs/notify.log

# Ejecutar tests con escenario offline
pytest tests/e2e/TC-01/
```

### 6. Referencias

- **Repositorio del Proyecto**: [alesanfe/soar-ransomware-lab](https://github.com/alesanfe/soar-ransomware-lab.git)
- **Documentación de Shuffle**: <https://shuffler.io/docs>
- **Documentación de TheHive**: <https://docs.strangebee.com/thehive/>
- **Documentación de Cortex**: <https://docs.strangebee.com/cortex/>
- **Documentación de MISP**: <https://www.misp-project.org/documentation/>
- **Documentación de Elasticsearch**: <https://www.elastic.co/guide/en/elasticsearch/reference/current/index.html>
- **Cloudflare Status**: <https://www.cloudflarestatus.com/>
- **Hyper-V Port Exclusion**: <https://learn.microsoft.com/en-us/virtualization/hyper-v-on-windows/reference/hyper-v-virtual-switch>
- **Documentación de Arquitectura**: [docs/02-architecture.md](../02-architecture.md)
- **Plan del Proyecto**: [este documento](plan-matrix.md#plan-de-trabajo)
- **Alcance del Proyecto**: [este documento](objectives-scope.md#alcance)

> 💡 **Verificación rápida antes de `make up`**: consultar [hayahora.futbol](https://hayahora.futbol/) para comprobar si
> hay bloqueo activo en curso.

---

## Deuda técnica

Índice de TODOs, FIXMEs, XXX, HACKs, NOTEs y workarounds del proyecto.

### Regenerar el listado

```powershell
Get-ChildItem -Path src,apps,infra,tests -Recurse -Include *.py,*.yml,*.yaml,*.js,*.sh,*.md,*.json,*.toml `
 | Select-String -CaseSensitive -Pattern 'TODO|FIXME|XXX|HACK|NOTE'
```

### Comentarios de deuda encontrados

**0 marcadores de deuda en código** — el gate
`tests/architecture/test_residual_hardening.py::TestDebtMarkers::test_no_debt_comment_markers_anywhere`
prohíbe `TODO`/`FIXME`/`XXX`/`HACK` en `src/`, `tests/`, `apps/`,
`scripts/` e `infra/` (py/js/sh/yml/yaml/toml). Los tres TODOs históricos
de `tests/e2e/TC-03/` (Cortex API auth, MISP API response ×2) quedaron
resueltos y eliminados del código.

> Los valores de placeholder (`XXX`, `FIXME`, `TODO`) en `src/soar_lab/infrastructure/validate_credentials.py`, `tests/architecture/test_residual_hardening.py` y `scripts/ci/generate_scripts_manifest.py` no son deuda funcional; son datos del escáner/validador y están excluidos del gate.

### Workarounds de infraestructura Docker

| # | Problema | Ubicación | Workaround | Prioridad |
| --- | ---------- | ----------- | ------------ | ----------- |
| 1 | Loki latest no tiene shell/healthcheck | `infra/docker/compose/logging/docker-compose.logging.yml` | Iniciar sin `healthcheck`; depender de reintentos de Promtail/Grafana | Media |
| 2 | Resolución de `configs.file` relativa al primer compose | `infra/docker/compose/logging/docker-compose.logging.yml` | Dashboards de Grafana usan `configs.file` con rutas `logging/grafana-kpi-dashboard.yml` (sin `./`); Promtail usa volume mount desde `runtime/config/` | Baja |
| 3 | Bind mount de MariaDB falla en Windows | `infra/docker/compose/docker-compose.misp.yml` | Volumen Docker normal para `misp_db` | Alta (Windows) |
| 4 | OpenSearch sin healthcheck fiable inicial | `docker-compose.opensearch.yml` | Nginx depende de `service_started` no `service_healthy` | Media |
| 5 | Elasticsearch disk watermark | `docker-compose.yml` | Umbrales bajos en entorno de lab; monitorizar disco | Media |
| 6 | Grafana no trae datasource ES built-in en algunas versiones | `docker-compose.logging.yml` | Grafana 10.3.4 incluye Elasticsearch nativamente; Grafana en `logging_net` y `soar_net` | Baja |
| 7 | `soar-metrics` mapping incorrecto (mttr_seconds object) | `scripts/setup/init_shuffle_webhook.py` | Crear `soar-metrics` con mapping correcto | Baja |

### Decisiones de diseño con notas técnicas

| Decisión | Motivo | Riesgo / Nota |
| ---------- | -------- | --------------- |
| `xpack.security.enabled=${ELASTIC_SECURITY_ENABLED:-false}` en Elasticsearch | Seguridad deshabilitada por defecto (necesario para TheHive/Cortex con `elastic4play`); se mantiene `ELASTIC_PASSWORD` canónico para clientes que envían credenciales | Verificar que `ELASTIC_PASSWORD` y credenciales de servicios estén en `.env.full`; no usar en producción contraseñas del laboratorio |
| SQLite para almacenamiento de estado leve | Facilita despliegue sin DB externa | Escalabilidad limitada; documentar migración a PostgreSQL si crece |
| Polling periódico en `script.js` | Las WebSockets requieren gestión de conexión y autenticación | Aumenta carga en API; intervalos configurables |
| WebSocket de logs sin autenticación explícita | Simplifica frontend; protegido por red/nginx | Evaluar autenticación por token en hardening |
| `make reset` respalda/restaura `.env.full` | Preservar credenciales entre despliegues | Verificar que `ELASTIC_PASSWORD` coincida con Grafana datasource |

### Targets Make experimentales o deshabilitados

| Target | Archivo | Estado | Notas |
| -------- | --------- | -------- | ------- |
| `make test-atomic` | `Makefile.linux` | Funcional pero requiere `tests/atomic/` | Ejecuta `pytest tests/atomic -v`; validar que la carpeta y fixtures existan. |
| `make test-security` | `Makefile.linux` | Funcional pero requiere `tests/security/` | Ejecuta `pytest tests/security -v`; validar cobertura real. |
| `make test-performance` | `Makefile.linux` | Funcional pero requiere `tests/performance/` | Ejecuta `pytest tests/performance -v`; no ejecutar en CI sin recursos dedicados. |
| `make test-docker-runtime` | `Makefile.linux` | Funcional | Ejecuta tests de runtime Docker con daemon. |

### Referencias

- [`docs/04-operations.md`](../04-operations.md)
- [`docs/05-testing.md`](../05-testing.md)

## Matriz de inconsistencias

### Alcance

Documento generado en la **FASE 49** para registrar las principales discrepancias detectadas entre documentación, código, infraestructura, tests y realidad operativa del SOAR Ransomware Lab.

### Matriz

### Notas

- Las discrepancias marcadas como **mitigadas** tienen una solución implementada y documentada.
- Las marcadas como **aceptado** requieren decisión explícita del usuario o están fuera del alcance actual.
- Las marcadas como **a revisar** deberían abordarse en fases posteriores o en un pase de hardening.

### Referencias

- `.gitignore`
- `docs/05-testing.md`
- `docs/04-operations.md`

## Remediación documental (resumen)

### Alcance

Documento de seguimiento de la **FASE 52** del plan de remediación (este documento), correspondiente a las tareas extraídas de la revisión archivo a archivo de la documentación del proyecto.

### Acciones realizadas

### Verificación

- `python scripts/ci/docs_quality.py` (o su equivalente CI) debe seguir pasando.
- `docker compose -f infra/docker/compose/docker-compose.api.yml config` no imprime secretos reales al no definir `.env.full` (devuelve variables sin resolver).
- Los ejemplos de `03-api-and-integrations.md` usan placeholders y no credenciales reales.

### Riesgos remanentes

- Si `.env.full` no existe, los servicios sensibles fallarán en lugar de usar una contraseña por defecto. Esto es el comportamiento esperado; el usuario debe ejecutar `make generate-secrets` antes de `make up`.

### Referencias

- `docs/03-api-and-integrations.md`
- `docs/04-operations.md`
- este documento