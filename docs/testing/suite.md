---
id: DOC-SUITE
title: "1. Generar secretos e IOCs previos a los tests"
description: "Suite de pruebas integral para el proyecto SOAR Ransomware Lab, cubriendo pruebas unitarias, de integración, de"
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
related: [DOC-E2E-DOCKER, DOC-05-TESTING, DOC-STRATEGY, DOC-UNIT-INTEGRATION, DOC-EXECUTION-EVIDENCE, DOC-38-EVAL-PKI-SECRETS, DOC-58-EVAL-PKI-SECRETS-80057-OWASP, DOC-67-EVAL-PKI-CRL-RENEWAL-ZERO-RESIDUAL]
tags: [explanation, general, testing]
---

## Índice

- [Suite de pruebas](#suite-de-pruebas)
  - [Estructura de pruebas](#estructura-de-pruebas)
    - [Estructura de directorios](#estructura-de-directorios)
    - [Categorías de pruebas](#categorías-de-pruebas)
    - [Recuento de casos recogidos](#recuento-de-casos-recogidos)
    - [Variables de entorno requeridas](#variables-de-entorno-requeridas)
    - [Flujo real y recomendado de pruebas](#flujo-real-y-recomendado-de-pruebas)
  - [Categorías de pruebas](#categorías-de-pruebas-1)
    - [Ejecución de pruebas](#ejecución-de-pruebas)
    - [Eliminaciones y omisiones](#eliminaciones-y-omisiones)
    - [Ejecución individual](#ejecución-individual)
    - [Script de ejecución](#script-de-ejecución)
    - [Configuración de pruebas](#configuración-de-pruebas)
    - [Datos y fixtures](#datos-y-fixtures)
    - [Tests de autenticación JWT](#tests-de-autenticación-jwt)
  - [Casos de prueba](#casos-de-prueba)
    - [Objetivos de cobertura](#objetivos-de-cobertura)
    - [Entornos de pruebas](#entornos-de-pruebas)
    - [Generación de reportes](#generación-de-reportes)
    - [Smoke tests y cobertura histórica](#smoke-tests-y-cobertura-histórica)
  - [Ejecución de pruebas](#ejecución-de-pruebas-1)
    - [Comandos de ejecución](#comandos-de-ejecución)
    - [Entornos de ejecución](#entornos-de-ejecución)
    - [Ejecución remota vía `PytestTestRunner`](#ejecución-remota-vía-pytesttestrunner)
  - [Reportes y métricas](#reportes-y-métricas)
    - [Reportes generados](#reportes-generados)
    - [Métricas clave](#métricas-clave)

## Suite de pruebas

Suite de pruebas integral para el proyecto SOAR Ransomware Lab, cubriendo pruebas unitarias, de integración, de
rendimiento, de seguridad y de extremo a extremo (E2E).

La suite de pruebas valida todos los componentes del sistema SOAR Ransomware Lab, incluyendo APIs, workflows de
automatización, integraciones de servicios y rendimiento bajo carga.

Este documento cubre:

- Estructura y organización de la suite de pruebas
- Categorías de pruebas (unitarias, atómicas, integración, navegador, rendimiento, seguridad, E2E)
- Ejecución de pruebas (comandos, cobertura, ejecutores de pruebas)
- Configuración de pruebas (pytest.ini, marcadores, fixtures)
- Entornos de pruebas (local, CI/CD, Docker)
- Mejores prácticas y solución de problemas

Este documento no cubre:

- Estrategia detallada de pruebas de Docker (ver [3.6 Pruebas con Docker](e2e-docker.md#pruebas-con-docker))
- Arquitectura detallada del sistema (ver docs/02-architecture.md)
- Planificación del proyecto (ver docs/06-project-management.md)

Este documento depende de:

- Estrategia de pruebas de Docker ([3.6 Pruebas con Docker](e2e-docker.md#pruebas-con-docker))
- Documentación de arquitectura (docs/02-architecture.md)
- Documentación de Docker (docs/02-architecture.md)
- Guía de usuario (docs/01-getting-started.md)

### Estructura de pruebas

#### Estructura de directorios

**Estado Actual:**

```text
tests/
├── unit/          # 79 archivos de pruebas unitarias (test_*.py)
├── atomic/        # 4 archivos de pruebas atómicas
├── integration/   # 30 archivos de pruebas de integración
├── e2e/           # 49 archivos de pruebas E2E (TC-00..TC-33, TC-KPI-01..06)
├── architecture/  # 1 archivo de tests de arquitectura
├── performance/   # 4 archivos de pruebas de rendimiento
├── security/      # 1 archivo de pruebas de seguridad
├── quality/       # 14 archivos de tests de calidad
├── general/       # 2 archivos de utilidades generales
├── baseline/      # Inventario de tests (tests_inventory.json)
├── contracts/     # Tests de contratos
├── reports/       # Tests de reportes
├── runners/       # Scripts de ejecución de suites
├── runtime/       # Tests de runtime
├── conftest.py    # Configuración global de pytest
└── __init__.py
```

**Conteo total de archivos `test_*.py`:** 415 archivos.

> **Nota:** `tests/e2e/` SÍ existe como directorio con 49 archivos organizados por test case (TC-00..TC-42, TC-KPI-01..06 — 48 TCs). Los tests marcados `smoke` se encuentran además en `tests/integration/test_smoke.py` y mediante el marcador `smoke` de pytest.

**Nota:** Los tests unitarios cubren `src/soar_lab/` de forma aislada; los E2E validan workflows completos del playbook
Shuffle, TheHive, Cortex, MISP y Elasticsearch; las pruebas de integración verifican adaptadores y servicios del dominio.

#### Categorías de pruebas

**Pruebas Unitarias:** Prueban componentes y funciones individuales de forma aislada.

**Pruebas Atómicas:** Prueban funciones y métodos individuales en el nivel más granular.

**Pruebas de Integración:** Prueban interacciones entre diferentes componentes y servicios.

**Pruebas de Navegador:** Prueban interfaces web con automatización Selenium.

**Pruebas de Rendimiento:** Prueban el rendimiento del sistema bajo diversas condiciones de carga.

**Pruebas de Seguridad:** Prueban aspectos de seguridad y detección de vulnerabilidades.

**Pruebas E2E:** Prueban workflows completos de principio a fin.

#### Recuento de casos recogidos

El recuento exacto depende de la versión actual del código. El inventario detallado se encuentra en `tests/baseline/tests_inventory.json`. Para obtener el recuento reproducible en cualquier entorno:

```bash
python -m pytest --collect-only -q
```

**Conceptos de recuento:**

- `collected`: todos los casos encontrados por `pytest`.
- `deselected`: casos filtrados por los marcadores de `pytest.ini` (por defecto `-m "not requires_docker"`).
- `selected`: casos que finalmente se ejecutarían.
- `skipped`: casos que se omiten en runtime por dependencias no disponibles.

> Para actualizar el inventario o validar el recuento, ejecutar el comando anterior y comparar con `tests/baseline/tests_inventory.json`.

#### Variables de entorno requeridas

La suite usa `tests/conftest.py` para fijar unas variables mínimas y delega las credenciales operativas a `.env.full` (cuando existe) o a los overrides del entorno de ejecución.

**Variables internas (fijadas por `conftest.py`):**

| Variable | Propósito | Ejemplo / Origen |
|----------|-----------|------------------|
| `BASE_DIR` | Raíz del repositorio para `Settings` | `<repositorio>` |
| `SOAR_SKIP_EAGER_INIT` | Evita la creación temprana de la app FastAPI durante la recogida de tests | `1` |

**Variables operativas (esperadas en `.env.full` o `docker exec -e`):**

| Variable | Servicio / Uso | Notas |
| ---------- | ---------------- | ------- |
| `SHUFFLE_DEFAULT_APIKEY` | Cliente Shuffle API | Obligatorio para tests E2E contra Shuffle |
| `SHUFFLE_DEFAULT_PASSWORD` | Autenticación admin Shuffle | Solo necesario si se regeneran credenciales |
| `THEHIVE_API_KEY` | Cliente TheHive API | Obligatorio para tests E2E |
| `CORTEX_API_KEY` | Cliente Cortex API | Obligatorio para tests E2E |
| `MISP_API_KEY` | Cliente MISP API | Obligatorio para tests E2E |
| `REDIS_PASSWORD` | Conexión Redis / Shuffle | Se escapa en conexiones `redis://` |
| `ELASTIC_PASSWORD` | Elasticsearch + Grafana datasource | También usado por `E2E` para indexar métricas |
| `JWT_SECRET_KEY` | Firma/validación de tokens JWT | `>=32` caracteres; el `conftest.py` usa un secreto de prueba si no existe |

> **Seguridad:** No se deben incluir valores reales en este documento. Las credenciales se cargan desde `.env.full` y se tratan como secretos. Para ejecuciones locales se recomienda usar `cp .env.example .env.full` y ejecutar `make generate-secrets` / `soar-lab generate-secrets`.

#### Flujo real y recomendado de pruebas

El flujo canónico en un entorno local utiliza los targets `make` definidos en `Makefile.linux` / `Makefile.win`. No se recomienda ejecutar `pytest` directamente sin el entorno y perfiles Docker correctos.

```bash
# 1. Generar secretos e IOCs previos a los tests
make generate-secrets
make generate-iocs

# 2. Limpiar entorno previo (volúmenes, contenedores, redes y artefactos)
make reset

# 3. Levantar el stack completo
make up

# 4. Verificar salud de los servicios antes de lanzar tests de integración/E2E
make health

# 5. Ejecutar tests según la categoría
make test-unit # No requiere Docker (usa mocks)
make test-atomic
make test-integration # Requiere stack completo levantado y saludable
make test-smoke # Requiere stack mínimo post-deploy
make test-e2e # Requiere stack completo y Shuffle configurado
make test-performance
make test-security
make test-all # Requiere stack completo y saludable

# 6. Generar cobertura y reportes
make test-coverage
```

**Targets Make disponibles:**

| Target | Requiere Docker | Descripción |
| -------- | ----------------- | ------------- |
| `make test` (sin alias) | No* | Equivalente a `pytest` base; evitar en flujo operativo |
| `make test-unit` | No | Ejecuta `tests/unit/`; no requiere servicios |
| `make test-atomic` | No | Ejecuta `tests/atomic/` |
| `make test-integration` | Sí | Ejecuta `tests/integration/`; requiere `make up` y `make health` |
| `make test-smoke` | Sí | Ejecuta tests marcados `smoke`; validación rápida post-deploy |
| `make test-e2e` | Sí | Ejecuta `tests/e2e/`; requiere todos los servicios y el workflow Shuffle |
| `make test-performance` | Sí | Ejecuta `tests/performance/` |
| `make test-security` | No/Sí* | Ejecuta `tests/security/`; algunos casos escanean dependencias |
| `make test-all` | Sí | Ejecuta todas las categorías; requiere stack completo |
| `make test-coverage` | Sí (para E2E/integración) | Genera reporte HTML/XML de cobertura en `runtime/coverage/` |

> *`make test-security` puede ejecutar análisis estático sin Docker; los tests de seguridad del repositorio requieren el entorno de Python.

**Prerrequisitos por categoría:**

- **Unit / Atomic**: Python 3.11+, dependencias de desarrollo (`make deps-test`), `.env.full` con placeholders o secretos.
- **Integración / E2E / Smoke / Performance**: Stack Docker levantado (`make up`), `make health` exitoso, `.env.full` con credenciales reales, workflow Shuffle inicializado (`make init-webhook`), índices `soar-metrics` disponibles.

**Control previo en CI:**

```bash
# Asegurar que pytest puede recolectar todos los tests sin errores de importación
python -m pytest --collect-only -q

# Control de calidad de documentación
make docs-lint
```

### Categorías de pruebas

#### Ejecución de pruebas

**Inicio Rápido:**

```bash
# Ejecutar todas las pruebas
make test-all

# Ejecutar categorías específicas de pruebas
make test-unit
make test-atomic
make test-security
make test-integration
make test-performance
make test-smoke
make test-e2e

# Ejecutar con cobertura
make test-coverage
```

#### Eliminaciones y omisiones

Varios archivos de prueba obsoletos han sido eliminados para mantener una alta relación señal-ruido. Algunas pruebas usan
`pytest.skip` en runtime cuando faltan dependencias externas (Docker, servicios SOAR levantados, API keys, workflow
creado) o cuando se ejecutan dentro de un contenedor sin acceso al código/host. Esto se refleja en el recuento final de
`pytest` como `skipped`, no como `error`.

#### Ejecución individual

```bash
# Ejecutar pruebas unitarias
python3 -m pytest tests/unit/ -v

# Ejecutar pruebas atómicas
python3 -m pytest tests/atomic/ -v

# Ejecutar pruebas de seguridad
python3 -m pytest tests/security/ -v

# Ejecutar pruebas de integración
python3 -m pytest tests/integration/ -v

# Ejecutar pruebas de rendimiento
python3 -m pytest tests/performance/ -v

# Ejecutar pruebas E2E
python3 -m pytest tests/e2e/ -v

# Ejecutar archivo de prueba específico
python3 -m pytest tests/unit/services/test_calc_kpis.py -v

# Ejecutar con cobertura
python3 -m pytest tests/ --cov=src/soar_lab --cov-report=html --cov-report=term --cov-fail-under=80
```

#### Script de ejecución

```bash
# Ejecutar suite de pruebas integral
make test-all

# Ejecutar por categoría
make test-unit
make test-integration
make test-e2e

# Generar reporte de cobertura
make test-coverage
```

#### Configuración de pruebas

**Configuración pytest.ini:**

```ini
[pytest]
asyncio_mode = auto
markers =
    slow: marks tests as slow (deselect with '-m "not slow"')
    requires_docker: marks tests that require Docker to be running
    requires_external: marks tests that depend on external services (TheHive, Cortex, Shuffle, etc.)
    e2e: marks end-to-end tests that may take longer to run
    unit: marks unit tests that don't require external dependencies
    integration: marks integration tests that require multiple components
    atomic: marks atomic red-team simulation tests
    performance: marks performance and load tests
    security: marks security hardening and vulnerability tests
    kpi: marks KPI-related tests
    smoke: fast post-deployment smoke tests
    smoke_critical: P0 — rollback immediately if these fail
    smoke_high: P1 — investigate immediately, consider rollback
    smoke_medium: P2 — degraded platform, investigate within 24h
    architecture: marks architecture/hexagonal dependency tests
    quality: marks code quality tests (radon, bandit, vulture, coverage, etc.)
```

**Marcadores de Pruebas:**

```bash
# Ejecutar solo pruebas unitarias
pytest -m unit

# Ejecutar solo pruebas de integración
pytest -m integration

# Ejecutar solo pruebas E2E
pytest -m e2e

# Saltar pruebas lentas
pytest -m "not slow"

# Ejecutar pruebas que requieren Docker
pytest -m requires_docker

# Ejecutar pruebas que requieren servicios externos levantados
pytest -m requires_external
```

> **Conceptos de recuento**: `collected` son todos los casos encontrados; `deselected` los filtrados por `-m`; `selected` los que finalmente se ejecutarán. `skipped` aparece cuando una prueba llama a `pytest.skip` en runtime (por ejemplo, falta de servicio externo o ejecución dentro del contenedor). `xfail` indica un caso marcado como fallo esperado; en este repositorio no se usa `xfail` de forma masiva, pero puede existir en pruebas experimentales.

#### Datos y fixtures

**Ubicación de Datos de Pruebas:**

- Archivos de datos de pruebas: `tests/e2e/fixtures/`
- Configuraciones de muestra: `tests/e2e/fixtures/`
- Respuestas mock: `tests/e2e/fixtures/`

**Fixtures de Pruebas:**
Las fixtures comunes de pruebas están disponibles en `tests/conftest.py`:

```python
@pytest.fixture
def sample_alert():
    """Alerta de ransomware de muestra para pruebas"""
    return {
        "alert_id": "TEST-001",
        "event_type": "ransomware_detection",
        "severity": "2",
        "timestamp": "2024-01-01T12:00:00Z",
        "source": "test_source"
    }

@pytest.fixture
def mock_thehive_client():
    """Mock del cliente API de TheHive"""
    with patch('soar_lab.infrastructure.integrations.thehive.client.TheHiveClient') as mock:
        yield mock
```

#### Tests de autenticación JWT

Los tests del proveedor JWT y del servicio de autenticación se encuentran en:

- `tests/unit/infrastructure/test_jwt_token_provider.py`
- `tests/integration/test_authorization.py`

**Escenarios cubiertos por `test_jwt_token_provider.py`:**

| Escenario | Entrada esperada | Comportamiento validado |
| ----------- | ------------------ | ------------------------- |
| Creación exitosa | `username`, secret `>= 32` chars, `expiration_minutes=60`, algoritmo `HS256` | Token JWT no vacío y verificable |
| Secret corto | secret `short` (menos de 32 chars) | `PyJWT` permite crear el token; la validación de longitud se delega a `AuthService` |
| Verificación exitosa | Token creado con el mismo secret | Payload con `user`, `method=jwt` y `exp` |
| Token inválido | Cadena aleatoria | `AuthError` con mensaje de credenciales inválidas |
| Secret incorrecto | Token firmado con `secret1`, verificado con `secret2` | `AuthError` |
| Expiración personalizada | `expiration_minutes=120` | Token verificable y payload correcto |
| Algoritmo inválido | `INVALID_ALGORITHM` | `AuthError` "Failed to create authentication token" |
| Payload sin `sub` | Token sin claim `sub` | `AuthError` "Invalid token payload" |
| Token expirado | `exp` en el pasado | `AuthError` "Invalid authentication credentials" |

**Algoritmo y expiración canónicos:**

- Algoritmo: `HS256` (`src/soar_lab/config/settings.py` → `JWT_ALGORITHM`).
- Expiración por defecto: `60` minutos (`JWT_EXPIRATION_MINUTES`).
- Secret canónico: `JWT_SECRET_KEY`; fallback legacy `API_AUTH_SECRET`.
- Longitud mínima de secret: `32` caracteres (validada en `src/soar_lab/application/use_cases/auth_service.py`).

**Ejecución:**

```bash
python -m pytest tests/unit/infrastructure/test_jwt_token_provider.py -v
python -m pytest tests/integration/test_authorization.py -v
```

### Casos de prueba

#### Objetivos de cobertura

| Categoría de Pruebas | Objetivo de Cobertura |
| ------------------------ | --------------------------------- |
| Pruebas unitarias | >80% |
| Pruebas atómicas | >70% |
| Pruebas de integración | >60% |
| Pruebas de navegador | >50% |
| Pruebas de seguridad | >60% |
| Pruebas de rendimiento | N/A (benchmarks de rendimiento) |
| Pruebas E2E | >50% |

**Estado Actual de la Suite (v1.4.0):**

- **Python soportado**: `>=3.11` (declarado en `pyproject.toml`; CI y entorno de desarrollo usan 3.11.x).
- **Objetivo mínimo global**: ≥ 80% de cobertura.
- **Inventario de tests**: `tests/baseline/tests_inventory.json` (actualizado mediante `pytest --collect-only`); para el recuento real ejecutar:

 ```bash
 python -m pytest --collect-only -q
 ```

 > El recuento exacto depende de la versión actual del código, parametrizaciones y entorno. Los conteos detallados por directorio se encuentran en `tests/baseline/tests_inventory.json`.

- **Ejecución real (`pytest -q`)**: el número de `passed`/`failed`/`skipped`/`error` depende del entorno. Con los servicios levantados la mayoría de E2E e integración pasan; sin servicios externos se observan `skipped` en tests marcados con `requires_external` o `requires_docker`.

- **Restricciones de plataforma**: algunas pruebas de Docker e integración se omiten si no se detecta el socket de Docker (`/var/run/docker.sock` o equivalente) o si se ejecutan dentro de un contenedor sin acceso al repo/host. En Windows se recomienda ejecutar pruebas E2E e integración con Docker Desktop activo.

- **Smoke tests**: marcador `smoke` de pytest; archivo principal `tests/integration/test_smoke.py`.
- **Reporte de coverage**: `runtime/coverage/htmlcov/` y `runtime/coverage/coverage.xml`.
- **Comando para generar reporte**: `make test-coverage` (Linux/Mac) o `make -f Makefile.win test-coverage` (Windows).

#### Entornos de pruebas

**Desarrollo Local:**

```bash
# Configurar entorno de pruebas
make deps-test

# Ejecutar pruebas localmente
make test-all
```

**Pipeline CI/CD:**
Las pruebas se ejecutan automáticamente en:

- Pull requests
- Push a rama main
- Ejecuciones programadas diarias

**Entorno de Pruebas Docker:**

```bash
# Ejecutar pruebas en Docker
docker compose --env-file .env.full -f infra/docker/compose/docker-compose.yml -f infra/docker/compose/docker-compose.core.yml -f infra/docker/compose/docker-compose.misp.yml -f infra/docker/compose/docker-compose.opensearch.yml -f infra/docker/compose/docker-compose.api.yml -f infra/docker/compose/logging/docker-compose.logging.yml up -d
python -m pytest tests/ -v
```

#### Generación de reportes

```bash
# Generar reporte de cobertura HTML
make test-coverage

# Ver reporte de cobertura
open htmlcov/index.html
```

**Archivos de Resultados:**

- Resultados de pruebas: `reports/test_results/test_results.json`
- Reportes de cobertura: `runtime/coverage/htmlcov/`
- Reportes de rendimiento: `reports/performance/`
- Reportes de seguridad: `reports/security/`

**Formatos de Reporte:**

- JSON: Resultados legibles por máquina
- HTML: Reportes de cobertura legibles por humanos
- JUnit XML: Integración CI/CD
- Consola: Salida en tiempo real

#### Smoke tests y cobertura histórica

**Smoke tests (`pytest -m smoke`)**

- Valoran la salud mínima del despliegue después de `make up`.
- Marcadores: `smoke`, `smoke_critical`, `smoke_high`, `smoke_medium`.
- Ejecución: `make test-smoke` o `pytest -m smoke`.
- Cubren endpoints críticos como `GET /health`, `GET /services/status`, login y el webhook de Shuffle.

**Cobertura histórica en SQLite**

- Los resultados históricos de cobertura se almacenan en `runtime/coverage/history.db` (o similar en SQLite) para comparar
 evolución entre despliegues.
- `make test-coverage` genera tanto el reporte HTML como la métrica consolidada.
- El CLI `soar-lab` y el dashboard de `web-management` pueden consultar los datos de cobertura actuales via API.

### Ejecución de pruebas

#### Comandos de ejecución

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

#### Entornos de ejecución

- **Local**: Ejecución en máquina de desarrollo
- **CI/CD**: Ejecución automática en GitHub Actions
- **Docker**: Ejecución dentro de contenedores
- **Remoto vía API / Web Management**: La API SOAR expone `POST /tests/run` que delega en `PytestTestRunner`
 (`src/soar_lab/infrastructure/pytest_test_runner.py`).

#### Ejecución remota vía `PytestTestRunner`

`PytestTestRunner` es el adaptador de infraestructura que encapsula la ejecución de `pytest`:

- Ubicación: `src/soar_lab/infrastructure/pytest_test_runner.py`
- Métodos: `run_suite(category, coverage)` (síncrono) y `run_suite_async(category, coverage)` (para FastAPI).
- Categorías soportadas: `unit`, `integration`, `e2e`, `atomic`, `performance`, `security`, `smoke`, `all`.
- Timeout por defecto: 300 s. Ajustable en la inyección del `CompositionRoot`.
- Cobertura: si `coverage=True`, añade `--cov=src/soar_lab --cov-report=json`.
- Resultados: se devuelven como JSON con `status`, `output`, `error`, `duration` y `returncode`.

Ejemplo de uso desde el panel Web Management o cURL:

```bash
# Obtener token JWT
TOKEN=$(curl -s -X POST <http://localhost:8000/auth/login> \
 -H "Content-Type: application/json" \
 -d '{"username":"admin","password":"<WEB_UI_PASSWORD>"}' | jq -r '.token')

# Lanzar suite E2E
curl -s -X POST <http://localhost:8000/tests/run> \
 -H "Authorization: Bearer $TOKEN" \
 -H "Content-Type: application/json" \
 -d '{"category":"e2e","coverage":false}'
```

> **Nota:** La ejecución remota requiere que el contenedor `soar_api` tenga acceso al socket/código y a las variables
> de entorno de `.env.full`. Para tests E2E e integración, los servicios Docker deben estar levantados.

### Reportes y métricas

#### Reportes generados

- **Resultados de pruebas**: `reports/test_results/test_results.json`
- **Reportes de cobertura**: `runtime/coverage/htmlcov/`
- **Reportes de rendimiento**: `reports/performance/`
- **Reportes de seguridad**: `reports/security/`

#### Métricas clave

| Categoría de Pruebas | Objetivo de Cobertura |
| ------------------------ | --------------------------------- |
| Pruebas unitarias | >80% |
| Pruebas atómicas | >70% |
| Pruebas de integración | >60% |
| Pruebas de navegador | >50% |
| Pruebas de seguridad | >60% |
| Pruebas de rendimiento | N/A (benchmarks de rendimiento) |
| Pruebas E2E | >50% |