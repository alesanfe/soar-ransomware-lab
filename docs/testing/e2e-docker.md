---
id: DOC-E2E-DOCKER
title: "1. Generar secretos e IOCs de prueba"
description: "Tests end-to-end (E2E) para el proyecto SOAR Ransomware Lab. Estos tests validan el flujo completo del sistema desde la"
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
related: [DOC-SUITE, DOC-05-TESTING, DOC-STRATEGY, DOC-UNIT-INTEGRATION, DOC-EXECUTION-EVIDENCE, DOC-38-EVAL-PKI-SECRETS, DOC-58-EVAL-PKI-SECRETS-80057-OWASP, DOC-67-EVAL-PKI-CRL-RENEWAL-ZERO-RESIDUAL]
tags: [explanation, general, testing]
---

## Índice

- [Pruebas E2E](#pruebas-e2e)
  - [Propósito](#propósito)
  - [Requisitos](#requisitos)
  - [Servicios Requeridos](#servicios-requeridos)
  - [Configuración Requerida](#configuración-requerida)
  - [Preparación del Entorno](#preparación-del-entorno)
  - [Verificar configuración](#verificar-configuración)
  - [Ejecución](#ejecución)
  - [Ejecutar todos los tests E2E](#ejecutar-todos-los-tests-e2e)
  - [Ejecutar tests específicos](#ejecutar-tests-específicos)
  - [Ejecutar con timeout extendido](#ejecutar-con-timeout-extendido)
  - [Ejecutar en modo verbose](#ejecutar-en-modo-verbose)
  - [Catálogo de escenarios E2E](#catálogo-de-escenarios-e2e)
  - [Escenarios funcionales representativos](#escenarios-funcionales-representativos)
  - [Targets Make y comandos canónicos](#targets-make-y-comandos-canónicos)
  - [Estructura de directorios](#estructura-de-directorios)
  - [Fixtures](#fixtures)
  - [Tiempo de Ejecución](#tiempo-de-ejecución)
  - [Solución de Problemas](#solución-de-problemas)
  - [Tests fallan por servicios no disponibles](#tests-fallan-por-servicios-no-disponibles)
  - [Tests fallan por servicios no listos, recursos insuficientes o Docker Desktop](#tests-fallan-por-servicios-no-listos-recursos-insuficientes-o-docker-desktop)
  - [Tests fallan por webhook no inicializado](#tests-fallan-por-webhook-no-inicializado)
  - [Tests fallan por timeout](#tests-fallan-por-timeout)
  - [Tests fallan por credenciales incorrectas](#tests-fallan-por-credenciales-incorrectas)
  - [Tests fallan por índices Elasticsearch no creados](#tests-fallan-por-índices-elasticsearch-no-creados)
  - [Limpieza después de Tests](#limpieza-después-de-tests)
  - [Limpiar Elasticsearch](#limpiar-elasticsearch)
  - [Limpiar TheHive](#limpiar-thehive)
  - [Limpiar MISP](#limpiar-misp)
  - [Limpiar Shuffle](#limpiar-shuffle)
  - [Best Practices](#best-practices)
  - [Ejecutar tests E2E](#ejecutar-tests-e2e)
  - [Desarrollo de tests E2E](#desarrollo-de-tests-e2e)
- [Pruebas con Docker](#pruebas-con-docker)
  - [1. Resumen](#1-resumen)
  - [Objetivo](#objetivo)
  - [Contexto](#contexto)
  - [2. Alcance](#2-alcance)
  - [Qué cubre](#qué-cubre)
  - [Límites](#límites)
  - [Dependencias](#dependencias)
  - [Estrategia de pruebas](#estrategia-de-pruebas)
    - [Niveles de pruebas](#niveles-de-pruebas)
    - [Fases de ejecución](#fases-de-ejecución)
  - [Tipos de pruebas](#tipos-de-pruebas)
    - [Fase 1: pruebas de configuración](#fase-1-pruebas-de-configuración)
    - [Fase 2: pruebas de runtime](#fase-2-pruebas-de-runtime)
    - [Fase 3: pruebas de navegador](#fase-3-pruebas-de-navegador)
  - [Herramientas y frameworks](#herramientas-y-frameworks)
    - [Cobertura de servicios](#cobertura-de-servicios)
  - [Servicios SOAR Core](#servicios-soar-core)
  - [Threat Intelligence](#threat-intelligence)
    - [Validación de red](#validación-de-red)
    - [Validación de volúmenes](#validación-de-volúmenes)
  - [Ejecución de pruebas](#ejecución-de-pruebas)
    - [Comandos de ejecución](#comandos-de-ejecución)
    - [Integración CI/CD](#integración-cicd)
  - [Reportes y métricas](#reportes-y-métricas)
    - [Reportes generados](#reportes-generados)
    - [Métricas clave](#métricas-clave)
  - [4. Validación](#4-validación)
    - [Verificación](#verificación)
  - [Validación de health checks](#validación-de-health-checks)
  - [Validación de rendimiento](#validación-de-rendimiento)
  - [Validación de seguridad](#validación-de-seguridad)
    - [Criterios de aceptación](#criterios-de-aceptación)
  - [Evidencias](#evidencias)
  - [5. Problemas](#5-problemas)
    - [Limitaciones](#limitaciones)
  - [Limitaciones de pruebas de configuración](#limitaciones-de-pruebas-de-configuración)
  - [Limitaciones de pruebas de runtime](#limitaciones-de-pruebas-de-runtime)
  - [Limitaciones de pruebas de navegador](#limitaciones-de-pruebas-de-navegador)
    - [Riesgos o incidencias](#riesgos-o-incidencias)
  - [Docker daemon not running](#docker-daemon-not-running)
  - [Port conflicts](#port-conflicts)
  - [Resource constraints](#resource-constraints)
  - [Network connectivity](#network-connectivity)
  - [Volume mounting](#volume-mounting)
    - [Recomendaciones / troubleshooting](#recomendaciones--troubleshooting)
  - [Comandos de debug](#comandos-de-debug)
  - [Integración CI/CD](#integración-cicd-1)
  - [Mejoras futuras](#mejoras-futuras)
  - [6. Referencias](#6-referencias)

## Pruebas E2E

Tests end-to-end (E2E) para el proyecto SOAR Ransomware Lab. Estos tests validan el flujo completo del sistema desde la
recepción de una alerta hasta la respuesta automatizada.

### Propósito

Los tests E2E validan:

- Flujo completo de ransomware detection
- Integración de todos los servicios
- Coordinación de workflows
- Generación y uso de IOCs
- Actualización de métricas KPI
- Respuesta automatizada a incidentes

### Requisitos

### Servicios Requeridos

Todos los servicios deben estar en ejecución:

- **Elasticsearch**: `localhost:8200`
- **MISP**: `localhost:8083`
- **TheHive**: `localhost:8100`
- **Shuffle**: `localhost:8081`
- **Grafana**: `localhost:8084`
- **Promtail/Loki**: Logging stack

### Configuración Requerida

- `.env.full` configurado con todas las credenciales
- Webhook Shuffle inicializado
- Índices Elasticsearch creados
- Workflows Shuffle configurados

### Preparación del Entorno

El flujo canónico utiliza los targets de `make`. No se recomienda levantar el stack con `docker compose up -d` directamente porque `make` configura `.env.full`, perfiles, secretos y datos previos.

```bash
# 1. Generar secretos e IOCs de prueba
make generate-secrets
make generate-iocs

# 2. Limpiar entorno previo y levantar stack completo
make reset
make up

# 3. Verificar salud de los servicios
make health

# 4. Inicializar workflow y webhook de Shuffle
make init-webhook
```

### Verificar configuración

```bash
# Verificar Elasticsearch
curl -u "elastic:$ELASTIC_PASSWORD" <http://localhost:8200/_cluster/health>

# Verificar MISP
curl -H "Authorization: $MISP_API_KEY" <http://localhost:8083/users/me>

# Verificar Shuffle (API backend en 5001)
curl -H "Authorization: $SHUFFLE_DEFAULT_APIKEY" <http://localhost:5001/api/v1/workflows>
```

### Ejecución

### Ejecutar todos los tests E2E

```bash
make test-e2e
```

> **Nota:** `make test-e2e` ejecuta `pytest tests/e2e -v --no-cov` dentro del contenedor `soar_api`. Ejecutar `pytest tests/e2e/ -v` directamente en host puede fallar si el entorno no está preparado.

### Ejecutar tests específicos

```bash
# Tests de casos específicos
pytest tests/e2e/TC-01/ -v
pytest tests/e2e/TC-02/ -v

# Tests de KPI
pytest tests/e2e/TC-KPI-01/ -v
```

### Ejecutar con timeout extendido

```bash
pytest tests/e2e/ -v --timeout=300
```

### Ejecutar en modo verbose

```bash
pytest tests/e2e/ -v -s
```

### Catálogo de escenarios E2E

> **Nota:** La suite E2E evoluciona con el proyecto. Para obtener el listado real y recogible en cualquier entorno,
> ejecutar `python -m pytest tests/e2e --collect-only -q`.

### Escenarios funcionales representativos

| Caso | Archivo(s) | Objetivo | Servicios implicados | Artefactos generados |
| ------ | ------------ | ---------- | --------------------- | ---------------------- |
| TC-00 | `TC-00/test_both_workflows*.py` | Validar comparación entre workflows de ransomware y benigno | Shuffle, TheHive | `webhook_info.json` |
| TC-01 | `TC-01/test_malicious.py` | Flujo completo de alerta maliciosa: recepción, caso y contención simulada | Shuffle, TheHive, Elasticsearch | Caso en TheHive, métricas en `soar-metrics` |
| TC-02 | `TC-02/test_benign.py` | Flujo de alerta benigna sin contención | Shuffle, TheHive | Caso cerrado/marcado benigno |
| TC-03 | `TC-03/test_edge_cases.py` | Manejo de casos límite (campos faltantes, URLs inválidas, concurrencia) | Shuffle, API | Logs de ejecución |
| TC-04 | `TC-04/test_performance.py` | Métricas de rendimiento bajo carga controlada | API, Elasticsearch | Métricas de latencia |
| TC-05 | `TC-05/test_concurrent_alerts.py` | Procesamiento concurrente de alertas | Shuffle, orborus | Múltiples ejecuciones de workflow |
| TC-06 | `TC-06/test_critical_severity.py` | Priorización por severidad crítica | Shuffle, TheHive | Caso crítico con escalación |
| TC-07 | `TC-07/test_missing_fields.py` | Robustez ante alertas con campos incompletos | API, Shuffle | Errores controlados |
| TC-08 | `TC-08/test_additional_fields.py` | Campos personalizados y extensibilidad de alertas | Shuffle, TheHive | Caso con observables extra |
| TC-09 | `TC-09/test_realistic_ransomware.py` | Fidelidad del simulador frente a ransomware real | API, Shuffle (simulado) | Alertas enriquecidas |
| TC-10 | `TC-10/test_tenzir_integration.py` | Integración con Tenzir (planificada/parcial) | Tenzir | Logs exportados |
| TC-11 | `TC-11/test_network_watcher_integration.py` | Conectividad del Network Watcher con la red de Shuffle | Docker, `soar_net` | Estado de red verificado |
| TC-12 | `TC-12/test_redis_integration.py` | Estado compartido y caché vía Redis | Redis | Claves de prueba |
| TC-13 | `TC-13/test_loki_integration.py` | Logging centralizado Loki/Promtail/Grafana | Logging stack | Logs consultables en Grafana |
| TC-14 | `TC-14/test_complete_soar_integration.py`, `test_traceability.py` | Flujo SOAR completo y trazabilidad de ejecución | Todos | Métricas, casos, logs enlazados |
| TC-15 | `TC-15/test_api_latency.py` | Latencia de endpoints críticos | API | Métricas de latencia |
| TC-16 | `TC-16/test_error_handling.py`, `test_error_rate.py` | Manejo y tasa de errores | API, Shuffle | Reporte de errores |
| TC-17 | `TC-17/test_network_watcher_monitoring.py` | Monitoreo del Network Watcher | Docker, Prometheus | Métricas de red |
| TC-18 | `TC-18/test_resilience.py` | Recuperación ante fallos de workflow | Shuffle, orborus | Reintentos exitosos |
| TC-19 | `TC-19/test_security.py` | Validación de autenticación y seguridad | API, JWT | Tokens validados |
| TC-20 | `TC-20/test_zero_trust.py` | Validación de políticas de acceso | API, Nginx | Políticas aplicadas |
| TC-21 | `TC-21/test_forensic.py` | Recolección de evidencia digital | MISP, TheHive | Evidencias adjuntas |
| TC-22 | `TC-22/test_persistence.py` | Persistencia de datos tras reinicios | SQLite, Elasticsearch | Datos recuperados |
| TC-23 | `TC-23/test_privacy.py` | Anonimización y privacidad de datos | API, Elasticsearch | Datos anonimizados |
| TC-24 | `TC-24/test_malware_specific.py` | Detección de comportamiento ransomware | MISP (simulado) | IoCs de malware |
| TC-25 | `TC-25/test_behavioral_detection.py` | Detección basada en comportamiento | Shuffle, Cortex (parcial) | Análisis de comportamiento |
| TC-26 | `TC-26/test_extreme_load.py` | Carga extrema y estabilidad | Todo el stack | Métricas de saturación |
| TC-27 | `TC-27/test_configuration.py` | Validación de configuración del entorno | CLI, `.env.full` | Configuración verificada |
| TC-28 | `TC-28/test_ui_e2e.py` | Navegación básica de la Web Management | Selenium (opcional) | Capturas/logs |
| TC-29 | `TC-29/test_large_evidence.py` | Manejo de grandes volúmenes de evidencia | TheHive | Evidencias grandes |
| TC-30 | `TC-30/test_offline_mode.py` | Modo offline y mocks de servicios | API, mocks | Tests aislados |
| TC-31 | `TC-31/test_compliance.py` | Cumplimiento de controles de seguridad | API | Reporte de compliance |
| TC-32 | `TC-32/test_golden_thread.py` | Trazabilidad completa del flujo E2E | Todos | Golden thread verificado |
| TC-KPI-01 | `TC-KPI-01/test_mttr_calculation.py` | Cálculo de MTTR | Elasticsearch, `soar-metrics` | Valor MTTR |
| TC-KPI-02 | `TC-KPI-02/test_kpi_dashboard.py` | Disponibilidad del dashboard Grafana | Grafana, Elasticsearch | Dashboard accesible |
| TC-KPI-03 | `TC-KPI-03/test_kpi_alerts.py` | KPIs derivados de alertas | Elasticsearch | Métricas indexadas |
| TC-KPI-04 | `TC-KPI-04/test_mttr_percentiles.py` | Percentiles de respuesta | Elasticsearch, `soar-metrics` | P50/P95 |
| TC-KPI-05 | `TC-KPI-05/test_service_success_rates.py` | Tasa de éxito de servicios | API, Elasticsearch | Ratios por servicio |
| TC-KPI-06 | `TC-KPI-06/test_kpi_data_coherence.py` | Coherencia entre KPIs y datos de origen | Elasticsearch, API | Validación cruzada |

### Targets Make y comandos canónicos

```bash
# Ejecutar toda la suite E2E
make test-e2e

# Casos individuales (targets make disponibles)
make test-e2e-tc01
make test-e2e-tc02
make test-e2e-tc10
make test-e2e-tc11
make test-e2e-tc12
make test-e2e-tc13
make test-e2e-tc14
make test-e2e-tc16
make test-e2e-tc18
make test-e2e-tc24
make test-e2e-tc26
make test-e2e-tc27
make test-e2e-tc30
make test-e2e-tc32
make test-e2e-kpi-01
make test-e2e-kpi-02
make test-e2e-kpi-03
make test-e2e-kpi-04
make test-e2e-kpi-05

# Alternativa directa con pytest (tras make up + make health)
python -m pytest tests/e2e/TC-01/ -v
python -m pytest tests/e2e/TC-03/ -v --timeout=300
python -m pytest tests/e2e/TC-KPI-01/ -v

# Recolección reproducible (fuente de verdad para conteos)
python -m pytest tests/e2e --collect-only -q
```

### Estructura de directorios

```text
tests/e2e/
├── base/ # Clases base y utilidades compartidas
├── TC-00/ to TC-33/ # Casos de prueba funcionales
├── TC-KPI-01/ to TC-KPI-06/ # Casos de validación de KPIs
├── assertions/ # Helpers de aserciones compartidas
├── conftest.py # Fixtures globales (clientes, alertas, credenciales)
├── fixtures/ # Datos de prueba
├── helpers/ # Utilidades de los tests E2E
└── pytest.ini # Configuración específica de la suite E2E
```

### Fixtures

El archivo `conftest.py` en este directorio contiene fixtures específicos para tests E2E:

- `workflow_client`: Cliente Shuffle configurado
- `thehive_client`: Cliente TheHive configurado
- `misp_client`: Cliente MISP configurado
- `elasticsearch_client`: Cliente Elasticsearch configurado

### Tiempo de Ejecución

Los tests E2E son los más lentos debido a:

- Latencia de red entre servicios
- Tiempo de ejecución de workflows
- Operaciones de I/O en múltiples servicios
- Tiempo de espera para respuestas asíncronas

Tiempo estimado: 15-30 minutos (dependiendo de la carga del sistema)

### Solución de Problemas

### Tests fallan por servicios no disponibles

Verifica que todos los servicios estén en ejecución y realmente listos:

```bash
make health
docker compose ps
docker compose logs -f <servicio>
```

> Un contenedor en estado `Up` no garantiza que el servicio esté listo. `make health` verifica endpoints internos.

### Tests fallan por servicios no listos, recursos insuficientes o Docker Desktop

1. **Servicios no listos:**
  - Ejecutar `make health` antes del test.
  - Consultar logs del servicio específico: `docker compose logs -f <servicio>`.
  - Esperar a que healthchecks finalicen; algunos servicios (TheHive) tardan minutos.

2. **Recursos insuficientes:**
  - Asignar al menos 8 GB de RAM y 4 vCPU a Docker / WSL.
  - Revisar `OOMKilled` con `docker inspect <contenedor> --format='{{.State.OOMKilled}}'`.

3. **Docker Desktop / WSL / Windows:**
  - Activar integración WSL2 y file sharing para el directorio del repo.
  - Ejecutar `make` desde WSL2 o PowerShell (no `cmd`).
  - Si `make` no está disponible: `make -f Makefile.win <target>` o usar WSL.

4. **Credenciales / `.env.full` desactualizadas:**
  - Tras `make reset` el apikey de Shuffle cambia; actualizar `.env.full` o confiar en `ShuffleClient._fetch_real_apikey`.
  - Regenerar secretos: `make generate-secrets`.

### Tests fallan por webhook no inicializado

Inicializa el webhook Shuffle:

```bash
python scripts/setup/init_shuffle_webhook.py
```

### Tests fallan por timeout

Aumenta el timeout o verifica el rendimiento del sistema:

```bash
pytest tests/e2e/ -v --timeout=600
```

### Tests fallan por credenciales incorrectas

Verifica las credenciales en `.env.full`:

```bash
cat .env.full | grep -E "(API_KEY|PASSWORD)"
```

### Tests fallan por índices Elasticsearch no creados

Crea los índices necesarios:

```bash
curl -u elastic:$ELASTIC_PASSWORD -X PUT <http://localhost:8200/soar-alerts>
curl -u elastic:$ELASTIC_PASSWORD -X PUT <http://localhost:8200/soar-iocs>
curl -u elastic:$ELASTIC_PASSWORD -X PUT <http://localhost:8200/soar-metrics>
```

### Limpieza después de Tests

Los tests E2E pueden dejar datos en los servicios. Para limpiar:

### Limpiar Elasticsearch

```bash
curl -u elastic:$ELASTIC_PASSWORD -X DELETE <http://localhost:8200/soar-*>
```

### Limpiar TheHive

```bash
# Eliminar casos de prueba vía API o UI
```

### Limpiar MISP

```bash
# Eliminar eventos de prueba vía API o UI
```

### Limpiar Shuffle

```bash
# Eliminar ejecuciones de prueba vía API o UI
```

### Best Practices

### Ejecutar tests E2E

- Ejecutar en un entorno de pruebas aislado
- No ejecutar en producción
- Limpiar datos después de cada ejecución
- Verificar que no haya tests ejecutándose simultáneamente

### Desarrollo de tests E2E

- Mantener tests independientes entre sí
- Usar datos de prueba consistentes
- Limpiar recursos en teardown
- Documentar dependencias externas

## Pruebas con Docker

### 1. Resumen

### Objetivo

Este documento describe la estrategia integral de pruebas de Docker para el proyecto SOAR Ransomware Lab, incluyendo
validación de configuración y runtime para garantizar que el entorno Docker completo funcione correctamente.

### Contexto

La estrategia de pruebas incluye tres niveles: validación de configuración (sin requerir Docker daemon), validación de
runtime (con contenedores reales) y validación de navegador/UI (con automatización de navegador). Este enfoque multicapa
proporciona confianza en que el entorno Docker funcionará correctamente en producción.

### 2. Alcance

### Qué cubre

Este documento cubre:

- Estrategia de pruebas de Docker en tres niveles (configuración, runtime, navegador)
- Validación de servicios SOAR core (Elasticsearch, TheHive, Cortex, Shuffle Dashboard)
- Validación de servicios de threat intelligence (MISP, Redis, MariaDB)
- Validación de redes, volúmenes, health checks, rendimiento y seguridad
- Integración con CI/CD mediante GitHub Actions
- Troubleshooting de problemas comunes
- Mejoras futuras planeadas

### Límites

Este documento no cubre:

- Estrategias de seguridad avanzadas del proyecto (ver docs/02-architecture.md)
- Arquitectura detallada del sistema (ver docs/02-architecture.md)
- Detalle de casos de prueba específicos (ver [3.2.3 Casos de prueba](suite.md#casos-de-prueba))
- Guía de usuario para ejecutar pruebas (ver [3.2.4 Ejecución de pruebas](suite.md#ejecución-de-pruebas-1))

### Dependencias

Este documento depende de:

- Documentación de arquitectura (docs/02-architecture.md)
- Documentación de Docker (docs/02-architecture.md)
- Guía de pruebas (este documento)
- Especificación de casos de prueba (este documento)

### Estrategia de pruebas

#### Niveles de pruebas

**Nivel 1: Validación de Configuración**

- Archivos: `tests/integration/test_docker_build_validation.py`
- Propósito: Validar configuración de `infra/docker/compose/docker-compose*.yml` sin requerir Docker daemon
- Ventajas: Ejecución rápida, puede ejecutarse en cualquier entorno, amigable para CI/CD
- Limitaciones: No valida inicio real de servicios, conectividad de red real, funcionalidad de servicios

**Nivel 2: Validación de Runtime**

- Archivos: `tests/integration/test_docker_runtime_status.py`, `tests/integration/test_docker_partial_failure.py`
- Propósito: Validar funcionalidad del entorno Docker real
- Requisitos: Docker daemon ejecutándose, docker compose disponible, recursos suficientes

**Nivel 3: Validación de Navegador/UI**

- Archivo: `tests/e2e/TC-14/test_complete_soar_integration.py`
- Propósito: Validar interfaces web con automatización de navegador real
- Requisitos: Selenium WebDriver, navegador Chrome/Chromium, servicios Docker ejecutándose

#### Fases de ejecución

Flujo canónico con `make`:

```bash
# 1. Preparar secretos, IOCs y limpiar entorno
make generate-secrets
make generate-iocs
make reset

# 2. Levantar stack y verificar salud
make up
make health

# 3. Ejecutar tests según nivel
make test-unit # Fase de pruebas unitarias (no requiere Docker)
make test-integration # Fase de runtime e integración
make test-e2e # Fase de navegador/UI y flujos completos
make test-all # Ejecuta toda la suite
```

**Selección de perfiles de Docker Compose:**

El proyecto no utiliza el campo `profiles:` de Docker Compose; en su lugar, `Makefile.linux` / `Makefile.win` definen `COMPOSE_FILES` como conjunto de archivos `docker-compose*.yml` y el target `make` selecciona el escenario:

| Escenario | Archivos de compose incluidos | Target make |
| ----------- | ------------------------------ | ------------- |
| Stack completo | `docker-compose.yml`, `docker-compose.core.yml`, `docker-compose.misp.yml`, `docker-compose.opensearch.yml`, `docker-compose.logging.yml` | `make up` |
| Tests unitarios | Ninguno | `make test-unit` |
| Tests de integración | Stack completo + contenedor `soar_api` | `make test-integration` |
| Tests E2E | Stack completo + `soar_api` | `make test-e2e` |

> Para escenarios personalizados, sobreescribir `COMPOSE_FILES` o `ENV_FILE`: `make up ENV_FILE=.env.testing`.

### Tipos de pruebas

#### Fase 1: pruebas de configuración

```bash
python -m pytest tests/integration/test_docker_build_validation.py -v
```

- Validación rápida de `infra/docker/compose/docker-compose*.yml`
- Puede ejecutarse durante el desarrollo
- Integración en pipeline CI/CD

#### Fase 2: pruebas de runtime

```bash
python -m pytest tests/integration/test_docker_runtime_status.py tests/integration/test_docker_partial_failure.py -v
```

- Validación completa del entorno Docker
- Verificación de inicio de servicios
- Prueba de conectividad de red
- Validación de uso de recursos

#### Fase 3: pruebas de navegador

```bash
python -m pytest tests/e2e/TC-14/test_complete_soar_integration.py -v
```

- Validación de interfaces web
- Prueba de experiencia de usuario
- Validación de rendimiento y seguridad

### Herramientas y frameworks

#### Cobertura de servicios

### Servicios SOAR Core

| Servicio | Puerto | Configuración | Runtime | Navegador |
| --------------------- | -------- | ------------------------------------- | ------------------------------------------------ | ------------------------------------------- |
| **Elasticsearch** | 8200 | Imagen, puertos, volúmenes, entorno | Salud del cluster, accesibilidad de API | No aplicable (solo API) |
| **TheHive** | 8100 | Imagen, puertos, volúmenes, redes | Salud del contenedor (`/api/status`), endpoints de API | Interfaz de login, UI de gestión de casos |
| **Cortex** | 8101 | Imagen, puertos, volúmenes, redes | Container health, analyzer endpoints | Login interface, analyzer management |
| **Shuffle** | 8081 | Imagen, puertos, volúmenes, redes | Container health, workflow engine | Login interface, workflow builder |
| **OpenSearch Dashboards** | 8202 | Imagen, puertos, volúmenes, redes | Dashboard rendering, OpenSearch integration | Login interface, visualization dashboards |
| **Redis** | 6379 | Imagen, puertos, volúmenes, redes | Conectividad, autenticación | No aplicable (solo API) |

### Threat Intelligence

| Servicio | Configuración | Runtime | Navegador |
| ------------- | ----------------------------------- | ------------------------------ | ----------------------------------------- |
| **MISP** | Imagen, puertos, volúmenes, redes | Threat intelligence platform | Login interface, threat data management |
| **Redis** | Imagen, puertos, volúmenes, redes | Cache and message broker | No aplicable (data service) |
| **MariaDB** | Imagen, puertos, volúmenes, redes | Database for MISP | No aplicable (data service) |

#### Validación de red

**Redes Esperadas:**

- **soar_net**: Internal service communication

**Pruebas de Red:**

- Network creation and configuration
- Container connectivity within networks
- Inter-network communication rules
- DNS resolution within networks
- Port exposure and routing

#### Validación de volúmenes

**Volúmenes Esperados:**

- **es_data**: Elasticsearch data persistence
- **thehive_files**: TheHive case files
- **cortex_data**: Cortex analyzer data
- **shuffle_app_storage**: Shuffle workflow apps
- **shuffle_file_storage**: Shuffle workflow files
- **misp_data**: MISP database and files
- **misp_logs**: MISP logs
- **misp_uploads**: MISP file uploads
- **misp_gpg**: MISP GPG keys
- **misp_smime**: MISP S/MIME keys
- **misp_ca**: MISP CA certificates
- **redis_data**: Redis persistence
- **mariadb_data**: MariaDB database persistence

**Pruebas de Volúmenes:**

- Volume creation and mounting
- Data persistence across restarts
- File permissions and ownership
- Backup and restore capabilities

### Ejecución de pruebas

#### Comandos de ejecución

Los comandos canónicos para ejecutar tests del stack Docker son los targets `make`. `pytest` directo funciona para desarrollo aislado pero no configura el entorno completo.

**Ejecutar todas las pruebas:**

```bash
make test-all
```

**Ejecutar pruebas por nivel:**

```bash
make test-unit # No requiere Docker
make test-integration # Requiere make up + make health
make test-e2e # Requiere stack completo
```

**Ejecutar pruebas de configuración directas:**

```bash
python -m pytest tests/integration/test_docker_build_validation.py -v
```

**Ejecutar pruebas de runtime directas:**

> Ver comando en [Fase 2: pruebas de runtime](#fase-2-pruebas-de-runtime).

**Ejecutar pruebas de navegador directas:**

```bash
python -m pytest tests/e2e/TC-14/test_complete_soar_integration.py -v
```

**Generar reporte de cobertura:**

```bash
make test-coverage
```

> Los reportes se generan en `runtime/coverage/htmlcov/` y `runtime/coverage/coverage.xml`.

**Controles previos en CI:**

```bash
python -m pytest --collect-only -q
make docs-lint
```

#### Integración CI/CD

Las pruebas se integran en GitHub Actions mediante workflows en `.github/workflows/`:

- Ejecución automática en cada PR a main
- Validación de configuración Docker Compose en CI
- Validación de runtime en rama main
- Reportes de cobertura de código

### Reportes y métricas

#### Reportes generados

- **Reportes pytest**: Resultados de ejecución de pruebas
- **Cobertura de código**: Porcentaje de código cubierto por pruebas
- **Logs de contenedores**: Registros de ejecución de servicios
- **Capturas de pantalla**: Evidencias de pruebas de navegador
- **Métricas de rendimiento**: Tiempos de respuesta, uso de recursos

#### Métricas clave

| Métrica | Objetivo | Método de Medida |
| -------------------------------------- | ---------- | ------------------------------- |
| **Tasa de éxito** | ≥ 95% | Porcentaje de pruebas pasadas |
| **Cobertura de código** | ≥ 80% | pytest-cov |
| **Tiempo de ejecución** | ≤ 5 min | pytest --durations |
| **Tiempo de inicio de contenedores** | ≤ 2 min | docker ps + timestamps |

### 4. Validación

#### Verificación

### Validación de health checks

**Métodos de Health Check:**

- Docker native health checks
- HTTP endpoint validation
- TCP port connectivity
- Service-specific health endpoints

**Pruebas de Health Check:**

- Container startup time
- Health check frequency
- Failure detection and recovery
- Health status reporting para servicios core (Elasticsearch, TheHive, Cortex, Shuffle Dashboard, MISP)

### Validación de rendimiento

**Métricas Recopiladas:**

- Container startup time
- Memory usage patterns
- CPU utilization
- Network I/O
- Disk I/O
- Response times

**Pruebas de Rendimiento:**

- Resource limit validation
- Performance regression detection
- Scalability testing
- Load testing scenarios

### Validación de seguridad

**Headers de Seguridad Probados:**

- X-Content-Type-Options
- X-Frame-Options
- X-XSS-Protection
- Strict-Transport-Security
- Content-Security-Policy

**Pruebas de Seguridad:**

- Authentication endpoint validation
- Authorization testing
- SSL/TLS certificate validation
- Secure communication testing
- Vulnerability scanning integration

#### Criterios de aceptación

Las pruebas de Docker se consideran exitosas cuando:

- Todas las pruebas de configuración pasan sin errores
- Todos los contenedores inician correctamente y reportan estado healthy
- Todos los servicios son accesibles en sus puertos esperados
- La comunicación entre servicios funciona correctamente
- Los volúmenes se montan correctamente y persisten datos
- Las interfaces web cargan sin errores de consola
- Los headers de seguridad están configurados correctamente
- Las métricas de rendimiento están dentro de los límites aceptables

### Evidencias

Las evidencias de ejecución de pruebas incluyen:

- Reportes de pytest con resultados de pruebas
- Logs de contenedores sin errores críticos
- Capturas de pantalla de interfaces web (para pruebas de navegador)
- Métricas de rendimiento recopiladas
- Reportes de seguridad (headers, vulnerabilidades)

### 5. Problemas

#### Limitaciones

### Limitaciones de pruebas de configuración

- No valida el inicio real de servicios
- No prueba la conectividad de red real
- No valida la funcionalidad de servicios

### Limitaciones de pruebas de runtime

- Requiere Docker daemon ejecutándose
- Requiere recursos del sistema suficientes
- Puede ser lento en comparación con pruebas de configuración

### Limitaciones de pruebas de navegador

- Requiere instalación de navegador y WebDriver
- Puede ser frágil debido a cambios en UI
- Requiere servicios ejecutándose

#### Riesgos o incidencias

### Docker daemon not running

- Start Docker service
- Check Docker permissions
- Verify Docker installation

### Port conflicts

- Check port availability
- Update port mappings
- Stop conflicting services

### Resource constraints

- Check system resources
- Adjust memory limits
- Monitor disk space

### Network connectivity

- Verify network creation
- Check firewall rules
- Validate DNS resolution

### Volume mounting

- Check volume permissions
- Verify mount points
- Validate disk space

#### Recomendaciones / troubleshooting

### Comandos de debug

**Comandos de Debug:**

```bash
# Check Docker status
docker version
docker info

# Check running containers
docker ps
docker compose ps

# Check container logs
docker logs <container_name>
docker compose logs <service_name>

# Check network status
docker network ls
docker network inspect <network_name>

# Check volume status
docker volume ls
docker volume inspect <volume_name>

# Check resource usage
docker stats
docker system df
```

### Integración CI/CD

**Integración CI/CD:**

La estrategia de pruebas se integra con GitHub Actions mediante tres jobs:

- `docker-config`: Ejecuta pruebas de configuración sin Docker
- `docker-runtime`: Ejecuta pruebas de runtime con Docker-in-Docker
- `browser-tests`: Ejecuta pruebas de navegador con Chrome

### Mejoras futuras

1. Multi-platform testing (Windows, Linux, cross-platform)
2. Performance benchmarking (baseline metrics, regression detection)
3. Security scanning (container image vulnerability, network security)
4. Monitoring integration (real-time monitoring, alert integration)
5. Automated remediation (self-healing tests, automatic issue detection)

### 6. Referencias

- **Project Repository**: [alesanfe/soar-ransomware-lab](https://github.com/alesanfe/soar-ransomware-lab.git)
- **Docker Documentation**: <https://docs.docker.com/>
- **Docker Compose Documentation**: <https://docs.docker.com/compose/>
- **pytest Documentation**: <https://docs.pytest.org/>
- **Playwright Documentation**: <https://playwright.dev/>
- **GitHub Actions Documentation**: <https://docs.github.com/en/actions>
- **Shuffle Documentation**: <https://shuffler.io/docs>
- **TheHive Documentation**: <https://docs.strangebee.com/thehive/>
- **Cortex Documentation**: <https://docs.strangebee.com/cortex/>