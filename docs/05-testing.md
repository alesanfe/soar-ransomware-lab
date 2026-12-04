---
id: DOC-05-TESTING
title: "Testing — SOAR Ransomware Lab"
description: "Documentar la estrategia de pruebas, la suite completa y los diferentes niveles de testing del SOAR Ransomware Lab."
type: explanation
subtype: testing
audience: [maintainer, reviewer]
owner: soar-team
status: active
criticality: high
language: es
created: 2026-08-25
last_reviewed: 2026-12-02
next_review: 2027-05-31
review_cycle_days: 180
related: [DOC-STRATEGY, DOC-SUITE, DOC-UNIT-INTEGRATION, DOC-E2E-DOCKER, DOC-EXECUTION-EVIDENCE, DOC-01-GETTING-STARTED, DOC-02-ARCHITECTURE, DOC-03-API-AND-INTEGRATIONS]
tags: [explanation, testing]
---

# Testing — SOAR Ransomware Lab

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
    - [5.1.1 Limitaciones de pruebas de navegador](#511-limitaciones-de-pruebas-de-navegador)
    - [5.1.2 Limitaciones de pruebas de seguridad](#512-limitaciones-de-pruebas-de-seguridad)
  - [5.2 Riesgos o incidencias](#52-riesgos-o-incidencias)
    - [5.2.1 Servicios faltantes](#521-servicios-faltantes)
    - [5.2.2 Problemas de permisos](#522-problemas-de-permisos)
    - [5.2.3 Problemas de Docker](#523-problemas-de-docker)
  - [5.3 Recomendaciones / troubleshooting](#53-recomendaciones--troubleshooting)
    - [5.3.1 Depuración de pruebas](#531-depuración-de-pruebas)
    - [5.3.2 Mejores prácticas](#532-mejores-prácticas)
    - [5.3.3 Integración continua](#533-integración-continua)
    - [5.3.4 Contribución](#534-contribución)
    - [5.3.5 Pruebas de seguridad](#535-pruebas-de-seguridad)
    - [5.3.6 Pruebas de rendimiento](#536-pruebas-de-rendimiento)
    - [5.3.7 Tests fallan por servicios no listos, recursos insuficientes o Docker Desktop](#537-tests-fallan-por-servicios-no-listos-recursos-insuficientes-o-docker-desktop)
    - [Navegación](#navegación)
- [6. Referencias](#6-referencias)

## 1. Resumen

### 1.1 Objetivo

Documentar la estrategia de pruebas, la suite completa y los diferentes niveles de testing del SOAR Ransomware Lab.

### 1.2 Contexto

El proyecto cuenta con 6481 tests coleccionados (5804 seleccionados, 677 deselected) organizados en unit, integration, atomic, e2e, architecture, contracts, security, performance y quality.

---

## 2. Alcance

### 2.1 Qué cubre

- Estrategia general de pruebas
- Pruebas unitarias, de integración y E2E
- Estrategia de testing con Docker
- Ejecución y evidencias

### 2.2 Límites

- No cubre arquitectura (ver 02-architecture.md)
- No cubre operaciones (ver 04-operations.md)

### 2.3 Dependencias

- `pyproject.toml` — configuración de pytest
- `tests/` — suite de pruebas
- `Makefile.win` / `Makefile.linux` — targets de test

---

## 3. Contenido principal

<!-- split-monolith:v1 -->

> Este documento era un monolito. El contenido se dividió en documentos temáticos — este índice es el mapa de navegación.

| Documento | Contenido |
|---|---|
| [`testing/strategy.md`](testing/strategy.md) | Test Strategy & Consolidated Annex — secciones 3.1, 3.8 |
| [`testing/suite.md`](testing/suite.md) | Test Suite Overview — secciones 3.2 |
| [`testing/unit-integration.md`](testing/unit-integration.md) | Unit & Integration Tests — secciones 3.3, 3.4 |
| [`testing/e2e-docker.md`](testing/e2e-docker.md) | E2E & Docker Tests — secciones 3.5, 3.6 |
| [`testing/execution-evidence.md`](testing/execution-evidence.md) | Execution & Evidence — secciones 3.7 |

## 4. Validación

### 4.1 Verificación

La suite ha sido depurada de referencias a módulos heredados y errores de sintaxis. `pytest --collect-only` finaliza sin errores de importación (`0 errors`). Los conteos se actualizan de forma reproducible con `tests/baseline/tests_inventory.json`.

### 4.2 Criterios de aceptación

La suite de pruebas se considera exitosa cuando:

- Todas las categorías de pruebas alcanzan sus objetivos de cobertura
- Todas las pruebas pasan sin errores en los entornos local y CI/CD
- Los reportes de cobertura muestran los porcentajes esperados
- Las pruebas de seguridad están limpias
- Las pruebas de rendimiento cumplen con los baselines

### 4.3 Evidencias

Las evidencias de ejecución de pruebas incluyen:

- Reportes de pytest con resultados de pruebas
- Reportes de cobertura de código
- Logs de ejecución de pruebas
- Resultados de pruebas de navegador (capturas de pantalla)
- Reportes de seguridad y vulnerabilidades

## 5. Problemas

### 5.1 Limitaciones

#### 5.1.1 Limitaciones de pruebas de navegador

- Requieren instalación de navegador y WebDriver
- Pueden ser frágiles debido a cambios en UI
- Requieren servicios ejecutándose

#### 5.1.2 Limitaciones de pruebas de seguridad

- Requieren herramientas de escaneo de vulnerabilidades
- Pueden ser lentas en comparación con otras categorías
- Requieren acceso a servicios externos para algunas validaciones

### 5.2 Riesgos o incidencias

#### 5.2.1 Servicios faltantes

**Las Pruebas Fallan Debido a Servicios Faltantes:**

```bash
# Iniciar servicios requeridos
make up

# Verificar salud de servicios
make health
```

#### 5.2.2 Problemas de permisos

**Problemas de Permisos:**

```bash
# Corregir permisos de pruebas
chmod +x tests/**/*.py
```

#### 5.2.3 Problemas de Docker

**Problemas de Pruebas Docker:**

```bash
# Limpiar entorno Docker
docker system prune -f
docker compose down -v
```

### 5.3 Recomendaciones / troubleshooting

#### 5.3.1 Depuración de pruebas

**Depuración de Pruebas:**

**Salida Verbosa:**

```bash
pytest -v -s tests/unit/services/test_calc_kpis.py
```

**Modo de Depuración:**

```bash
pytest --pdb tests/unit/services/test_calc_kpis.py
```

**Detener en Primer Fallo:**

```bash
pytest -x tests/
```

#### 5.3.2 Mejores prácticas

**Mejores Prácticas:**

**Escritura de Pruebas:**

1. **Nombres Descriptivos:** Usar nombres de pruebas claros y descriptivos
2. **Organizar-Actuar-Assertar:** Estructurar pruebas claramente
3. **Aislamiento de Pruebas:** Las pruebas no deben depender unas de otras
4. **Mock de Dependencias Externas:** Usar mocks para servicios externos
5. **Prueba de Edge Cases:** Incluir condiciones límite y escenarios de error

**Organización de Pruebas:**

1. **Agrupar Pruebas Relacionadas:** Organizar por funcionalidad
2. **Usar Fixtures:** Compartir código de configuración común
3. **Parametrizar Pruebas:** Probar múltiples escenarios con una prueba
4. **Aserciones Claras:** Usar mensajes de aserción descriptivos

**Pruebas de Rendimiento:**

1. **Mediciones de Baseline:** Establecer baselines de rendimiento
2. **Aislar Pruebas:** Ejecutar pruebas de rendimiento por separado
3. **Medir Recursos:** Monitorear uso de CPU, memoria y red
4. **Análisis Estadístico:** Usar métodos estadísticos para validación de rendimiento

#### 5.3.3 Integración continua

**Integración Continua:**

**GitHub Actions:**
Las pruebas se ejecutan en:

- Ejecutores de Ubuntu y Windows
- Python 3.11
- Múltiples versiones de Docker

**Matriz de Pruebas:**

```yaml
strategy:
 matrix:
 python-version: [3.11]
 os: [ubuntu-latest, windows-latest]
```

**Quality Gates:**

- Todas las pruebas deben pasar
- El umbral de cobertura debe cumplirse
- Los escaneos de seguridad deben estar limpios
- Las pruebas de rendimiento deben cumplir con los baselines

#### 5.3.4 Contribución

**Contribución:**

Al agregar nuevas pruebas:

1. **Seguir Convenciones de Nomenclatura:** Usar nomenclatura `test_*.py`
2. **Agregar Documentación:** Documentar escenarios de prueba complejos
3. **Actualizar Cobertura:** Mantener umbrales de cobertura
4. **Categorías de Pruebas:** Usar marcadores apropiados
5. **Incluir Ejemplos:** Proporcionar ejemplos de uso en docstrings

#### 5.3.5 Pruebas de seguridad

**Pruebas de Seguridad:**

**Escaneos Automatizados:**

- **Bandit:** Escáner de seguridad de Python
- **Safety:** Escáner de vulnerabilidades de dependencias
- **Semgrep:** Análisis estático para bugs de seguridad

**Pruebas Manuales:**

- **Pruebas de Penetración:** Evaluaciones de seguridad regulares
- **Modelado de Amenazas:** Identificar vectores de ataque potenciales
- **Verificación de Cumplimiento:** Verificar cumplimiento de seguridad

#### 5.3.6 Pruebas de rendimiento

**Pruebas de Rendimiento:**

**Pruebas de Carga:**

- **Usuarios Concurrentes:** Probar con 10, 50, 100 usuarios concurrentes
- **Tiempos de Respuesta:** Verificar tiempos de respuesta <2s
- **Throughput:** Medir solicitudes por segundo

**Pruebas de Estrés:**

- **Límites de Recursos:** Probar límites del sistema y degradación
- **Fugas de Memoria:** Verificar fugas de memoria
- **Rendimiento de Base de Datos:** Probar rendimiento de consultas bajo carga

#### 5.3.7 Tests fallan por servicios no listos, recursos insuficientes o Docker Desktop

**Síntoma:**
Tests de integración/E2E fallan con `ConnectionRefusedError`, `skipped`, timeouts o `docker.errors.DockerException`.

**Causas probables y soluciones:**

1. **Servicios no listos:**
  - Ejecutar `make health` antes de tests. No basta con `docker compose ps` (contenedor en ejecución != servicio listo).
  - Verificar logs: `docker compose logs <servicio>`.
  - Aumentar `HEALTHCHECK` esperas si los servicios arrancan lentamente.

2. **Recursos insuficientes:**
  - Asignar al menos 8 GB de RAM y 4 vCPU a Docker Desktop / WSL.

3. **Docker Desktop / WSL en Windows:**
  - Activar integración de WSL2 y file sharing para el directorio del repo.
  - Usar PowerShell o WSL; en `cmd` puede fallar la interpretación de variables `$(...)`.
  - Si `make` no está disponible en Windows, usar `Makefile.win`: `make -f Makefile.win <target>` o ejecutar comandos equivalentes manualmente.

4. **Variables de entorno o `.env.full` ausentes:**
  - Asegurar `cp .env.example .env.full` y regenerar secretos: `make generate-secrets`.
  - Tras `make reset`, `make init-webhook` puede cambiar `SHUFFLE_DEFAULT_APIKEY`; actualizar `.env.full` o confiar en el self-heal de `ShuffleClient`.

5. **Contenedores sin acceso al socket de Docker:**
  - Algunos tests `requires_docker` necesitan acceso al socket (`/var/run/docker.sock`). En Windows/WSL montar el socket correctamente o ejecutar esos tests desde el host.

---

#### Navegación

- [Instalación y guía rápida](01-getting-started.md)
- [Arquitectura hexagonal, Docker, código, seguridad](02-architecture.md)
- [API REST, endpoints e integraciones](03-api-and-integrations.md)
- [Configuración, infraestructura, backups, troubleshooting](04-operations.md)
- [Objetivos, plan, riesgos, auditorías](06-project-management.md)
- [Glosario](glossary.md)
- [Índice](index.md)
## 6. Referencias

- **Repositorio del Proyecto**: [alesanfe/soar-ransomware-lab](https://github.com/alesanfe/soar-ransomware-lab.git)
- **Documentación de pytest**: <https://docs.pytest.org/>
- **Documentación de Playwright**: <https://playwright.dev/>
- **Documentación de Docker**: <https://docs.docker.com/>
- **Guía de Pruebas de Shuffle**: <https://shuffler.io/docs/testing>
- **Documentación de TheHive**: <https://docs.strangebee.com/thehive/>
- **Documentación de Cortex**: <https://docs.strangebee.com/cortex/>
- **Plan de Gobernanza y Validación**: [06-project-management.md](06-project-management.md)
- **README Principal**: [/README.md](./README.md)
- **Documentación del Proyecto**: [../](../)
- [02-architecture.md](02-architecture.md)
- [04-operations.md](04-operations.md)
- [glossary.md](glossary.md)