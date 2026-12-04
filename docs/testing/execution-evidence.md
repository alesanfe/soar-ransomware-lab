---
id: DOC-EXECUTION-EVIDENCE
title: "Conteo de archivos test_*.py por categoría"
description: "Este directorio contiene documentación integral para la suite de pruebas del SOAR Ransomware Lab."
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
related: [DOC-SUITE, DOC-E2E-DOCKER, DOC-02-ARCHITECTURE, DOC-README, DOC-04-OPERATIONS, DOC-05-TESTING, DOC-STRATEGY, DOC-UNIT-INTEGRATION]
tags: [explanation, general, testing]
---

## Índice

- [Ejecución y evidencias](#ejecución-y-evidencias)
  - [1. Resumen](#1-resumen)
  - [Objetivo](#objetivo)
  - [Contexto](#contexto)
  - [2. Alcance](#2-alcance)
  - [Qué cubre](#qué-cubre)
  - [Límites](#límites)
  - [Dependencias](#dependencias)
  - [3. Contenido principal](#3-contenido-principal)
  - [Estrategia de pruebas](#estrategia-de-pruebas)
  - [Archivos de Documentación](#archivos-de-documentación)
  - [Estructura de la Suite de Pruebas](#estructura-de-la-suite-de-pruebas)
  - [Stack Actual](#stack-actual)
  - [Tipos de pruebas](#tipos-de-pruebas)
  - [Estado Actual de las Pruebas](#estado-actual-de-las-pruebas)
  - [Inicio Rápido](#inicio-rápido)
  - [Herramientas y frameworks](#herramientas-y-frameworks)
    - [Objetivos de Cobertura](#objetivos-de-cobertura)
  - [Ejecución de pruebas](#ejecución-de-pruebas)
    - [Comandos de Ejecución](#comandos-de-ejecución)
  - [Entornos de Ejecución](#entornos-de-ejecución)
  - [Reportes y métricas](#reportes-y-métricas)
    - [Reportes Generados](#reportes-generados)
  - [Métricas Clave](#métricas-clave)
  - [4. Validación](#4-validación)
  - [Verificación](#verificación)
  - [Criterios de aceptación](#criterios-de-aceptación)
  - [Evidencias](#evidencias)
  - [5. Problemas](#5-problemas)
  - [Limitaciones](#limitaciones)
  - [Riesgos o incidencias](#riesgos-o-incidencias)
  - [Recomendaciones / troubleshooting](#recomendaciones--troubleshooting)
  - [6. Referencias](#6-referencias)
  - [4. Validación](#4-validación-1)
  - [Verificación](#verificación-1)
  - [Criterios de aceptación](#criterios-de-aceptación-1)
  - [Evidencias](#evidencias-1)
  - [5. Problemas](#5-problemas-1)
  - [Limitaciones](#limitaciones-1)
  - [Riesgos o incidencias](#riesgos-o-incidencias-1)
  - [Recomendaciones / troubleshooting](#recomendaciones--troubleshooting-1)

## Ejecución y evidencias

### 1. Resumen

### Objetivo

Este directorio contiene documentación integral para la suite de pruebas del SOAR Ransomware Lab.

### Contexto

El proyecto SOAR Ransomware Lab incluye una suite de pruebas integral que cubre pruebas unitarias, pruebas de
integración, pruebas de navegador, pruebas de rendimiento, pruebas de seguridad y pruebas de extremo a extremo (E2E).

### 2. Alcance

### Qué cubre

Este documento cubre:

- Visión general de la suite de pruebas del SOAR Ransomware Lab
- Estructura de la suite de pruebas (unit, atomic, integration, browser, performance, security, e2e)
- Stack actual de servicios validados
- Comandos de inicio rápido para ejecutar pruebas
- Objetivos de cobertura por categoría de pruebas

### Límites

Este documento no cubre:

- Detalle de casos de prueba específicos (ver [3.2.3 Casos de prueba](suite.md#casos-de-prueba))
- Estrategia detallada de pruebas de Docker (ver [3.6 Pruebas con Docker](e2e-docker.md#pruebas-con-docker))
- Arquitectura detallada del sistema (ver docs/02-architecture.md)

### Dependencias

Este documento depende de:

- Documentación de arquitectura (docs/02-architecture.md)
- README principal del proyecto (/README.md)

### 3. Contenido principal

### Estrategia de pruebas

### Archivos de Documentación

Este documento es la fuente canónica de la suite de pruebas. La estrategia de pruebas de Docker se cubre en
[3.6 Pruebas con Docker](e2e-docker.md#pruebas-con-docker).

### Estructura de la Suite de Pruebas

```text
tests/
├── unit/ # Pruebas unitarias para componentes individuales
├── atomic/ # Pruebas atómicas para validación granular de funciones
├── integration/ # Pruebas de integración para interacciones de componentes
├── browser/ # Pruebas de navegador con automatización Selenium (no activas; se usan pruebas E2E)
├── performance/ # Pruebas de rendimiento y estrés
├── security/ # Pruebas de escaneo de seguridad y vulnerabilidades
├── e2e/ # Pruebas de flujo de trabajo de extremo a extremo
├── general/ # Pruebas transversales no asociadas a una categoría
├── conftest.py # Configuración de pytest y fixtures
└── runners/ # Utilidades de ejecución de pruebas
```

### Stack Actual

La suite de pruebas valida los siguientes servicios:

- **Elasticsearch** (localhost:8200) - Motor de búsqueda y analytics
- **TheHive** (localhost:8100) - Plataforma de respuesta a incidentes
- **Cortex** (localhost:8101) - Motor de análisis de amenazas
- **Shuffle** (localhost:8081) - Orquestación de workflows
- **MISP** (localhost:8083) - Plataforma de inteligencia de amenazas
- **Redis** - Caché y broker de mensajes
- **PostgreSQL** - Base de datos para TheHive
- **MariaDB** - Base de datos para MISP

### Tipos de pruebas

### Estado Actual de las Pruebas

**Nota Importante:** La estructura actual de pruebas ha sido reconciliada con la implementación. Última actualización: 2026-08-21.

```text
# Conteo de archivos test_*.py por categoría
- unit: 79 archivos
- integration: 30 archivos
- e2e: 49 archivos (TC-00..TC-33, TC-KPI-01..06)
- atomic: 4 archivos
- architecture: 1 archivo
- performance: 4 archivos
- security: 1 archivo
- quality: 14 archivos
- general: 2 archivos
- Total: 415 archivos, 6481 items coleccionados
```

```text
# Recolección canónica
python -m pytest --collect-only -q
6481 items / 677 deselected / 5804 selected
```

> Todos los errores previos de recolección (`ModuleNotFoundError`, `NameError`, `SyntaxError`) están resueltos. La fuente de verdad para conteos detallados es `tests/baseline/tests_inventory.json`.

**Objetivo de Cobertura:**

- El objetivo mínimo es **≥ 80% de coverage**
- **Estado actual**: `pytest --collect-only` finaliza con 0 errores de importación/sintaxis; 5804 casos seleccionados (6481 totales con e2e)
- Las pruebas unitarias cubren la mayoría del código Python en `src/soar_lab/`
- El reporte de coverage se genera con `make test-coverage` (ver `runtime/coverage/`)

**Dependencias de Pruebas:**

- **Unit tests**: Usan mocks (unittest.mock) para aislar componentes. No dependen de infraestructura real.
- **Integration tests**: Pueden requerir servicios Docker ejecutándose. Algunos usan infraestructura real.
- **E2E tests**: Requieren el stack completo de Docker Compose ejecutándose.

### Inicio Rápido

```bash
# Listar casos recolectables antes de ejecutar
python -m pytest --collect-only -q

# Ejecutar todas las pruebas
make test-all

# Ejecutar categorías específicas de pruebas
make test-unit
make test-atomic
make test-integration
make test-smoke
make test-e2e

# Ejecutar con cobertura
make test-coverage

# Ejecutar suite E2E remota desde la API (requiere token JWT)
curl -s -X POST <http://localhost:8000/tests/run> \
 -H "Authorization: Bearer $TOKEN" \
 -H "Content-Type: application/json" \
 -d '{"category":"e2e","coverage":false}'
```

> Los resultados exactos dependen del entorno y del estado de los servicios Docker. Consulta las secciones anteriores de este documento para detalles
> de recolección, reportes y ejecución remota.

### Herramientas y frameworks

#### Objetivos de Cobertura

| Categoría de Pruebas | Objetivo de Cobertura |
| ------------------------ | ----------------------- |
| Pruebas unitarias | >80% |
| Pruebas atómicas | >70% |
| Pruebas de integración | >60% |
| Pruebas de navegador | >50% |
| Pruebas de seguridad | >60% |
| Pruebas E2E | >50% |

### Ejecución de pruebas

#### Comandos de Ejecución

**Ejecutar todas las pruebas:**

```bash
make test-all
```

**Ejecutar categorías específicas de pruebas:**

```bash
make test-unit
make test-atomic
make test-integration
make test-smoke
make test-e2e
```

**Ejecutar con cobertura:**

```bash
make test-coverage
```

### Entornos de Ejecución

- **Local**: Ejecución en máquina de desarrollo
- **CI/CD**: Ejecución automática en GitHub Actions
- **Docker**: Ejecución dentro de contenedores
- **Remoto vía API / Web Management**: a través del endpoint `POST /tests/run` delegado a `PytestTestRunner`
 (`src/soar_lab/infrastructure/pytest_test_runner.py`). Ver [sección 3.2.4.3](suite.md#ejecución-remota-vía-pytesttestrunner).

### Reportes y métricas

#### Reportes Generados

- **Reportes pytest**: Resultados de ejecución de pruebas
- **Cobertura de código**: Porcentaje de código cubierto por pruebas
- **Logs de ejecución**: Registros de ejecución de pruebas
- **Capturas de pantalla**: Evidencias de pruebas de navegador

### Métricas Clave

| Categoría de Pruebas | Objetivo de Cobertura |
| ------------------------ | ----------------------- |
| Pruebas unitarias | >80% |
| Pruebas atómicas | >70% |
| Pruebas de integración | >60% |
| Pruebas de navegador | >50% |
| Pruebas de seguridad | >60% |
| Pruebas E2E | >50% |

### 4. Validación

### Verificación

Todas las pruebas han sido corregidas y ahora están pasando. No se necesitan eliminaciones de pruebas actualmente.

### Criterios de aceptación

La suite de pruebas se considera exitosa cuando:

- Todas las categorías de pruebas alcanzan sus objetivos de cobertura

- Todos los servicios del stack son validados correctamente
- Las pruebas se ejecutan sin errores en los entornos local y CI/CD
- Los reportes de cobertura muestran los porcentajes esperados

### Evidencias

Las evidencias de ejecución de pruebas incluyen:

- Reportes de pytest con resultados de pruebas
- Reportes de cobertura de código
- Logs de ejecución de pruebas
- Resultados de pruebas de navegador (capturas de pantalla)
- Reportes de seguridad y vulnerabilidades

### 5. Problemas

### Limitaciones

**Limitaciones de Pruebas de Navegador:**

- Requiere instalación de navegador y WebDriver
- Puede ser frágil debido a cambios en UI
- Requiere servicios ejecutándose

**Limitaciones de Pruebas de Seguridad:**

- Requiere herramientas de escaneo de vulnerabilidades
- Puede ser lento en comparación con otras categorías
- Requiere acceso a servicios externos para algunas validaciones

### Riesgos o incidencias

No hay riesgos o incidencias conocidas actualmente. Todas las pruebas han sido corregidas y están pasando.

### Recomendaciones / troubleshooting

**Recomendaciones:**

- Ejecutar pruebas de configuración de Docker antes de pruebas de runtime
- Ejecutar pruebas de navegador solo cuando los servicios estén ejecutándose
- Revisar los reportes de cobertura regularmente para identificar áreas de mejora
- Mantener actualizada la documentación de pruebas eliminadas

**Troubleshooting:**

- Para problemas de ejecución de pruebas, revisar [3.2.4 Ejecución de pruebas](suite.md#ejecución-de-pruebas-1)
- Para problemas de pruebas de Docker, revisar [3.6 Pruebas con Docker](e2e-docker.md#pruebas-con-docker)
- Para problemas de configuración del entorno, revisar docs/02-architecture.md

### 6. Referencias

- **Repositorio del Proyecto**: [alesanfe/soar-ransomware-lab](https://github.com/alesanfe/soar-ransomware-lab.git)
- **Documentación de Arquitectura**: [docs/02-architecture.md](../02-architecture.md)
- **README Principal**: [/README.md](../README.md)
- **Documentación de pytest**: <https://docs.pytest.org/>
- **Documentación de Playwright**: <https://playwright.dev/>
- **Documentación de Docker**: <https://docs.docker.com/>
- **Guía de Pruebas de Shuffle**: <https://shuffler.io/docs/testing>

---

### 4. Validación

### Verificación

La validación se realiza mediante tests automatizados, health checks y verificación manual del stack.

### Criterios de aceptación

- Todos los servicios críticos responden a health checks
- Los tests unitarios y de integración pasan sin errores
- El composition root cablea correctamente las dependencias

### Evidencias

- Resultados de `pytest` en CI
- `docker ps` mostrando servicios healthy
- Reportes de cobertura en `runtime/coverage/`

---

### 5. Problemas

### Limitaciones

- Algunos componentes requieren Docker-in-Docker para funcionar completamente
- Elasticsearch single-node: estado `yellow` es normal

### Riesgos o incidencias

- Dependencia de imágenes Docker externas para servicios core
- Fragmentación de configuración entre múltiples archivos Compose

### Recomendaciones / troubleshooting

- Usar `make health` tras `make up` para verificar el stack
- Revisar `make logs` si un servicio no responde
- Consultar [04-operations.md](../04-operations.md) para troubleshooting detallado

---