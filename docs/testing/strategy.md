---
id: DOC-STRATEGY
title: "1. Preparar credenciales y datos de prueba"
description: "Este directorio contiene la suite completa de tests para el proyecto SOAR Ransomware Lab."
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
related: [DOC-06-PROJECT-MANAGEMENT, DOC-05-TESTING, DOC-SUITE, DOC-UNIT-INTEGRATION, DOC-E2E-DOCKER, DOC-EXECUTION-EVIDENCE, DOC-INDEX, DOC-40-EVAL-DATA-LAYER]
tags: [explanation, general, testing]
---

## Índice

- [Estrategia general de pruebas](#estrategia-general-de-pruebas)
  - [Estado actual de la suite](#estado-actual-de-la-suite)
  - [Pirámide de calidad](#pirámide-de-calidad)
  - [Flujo canónico de ejecución](#flujo-canónico-de-ejecución)
  - [Estructura de Tests](#estructura-de-tests)
  - [Ejecución de Tests](#ejecución-de-tests)
  - [Comandos canónicos con Make](#comandos-canónicos-con-make)
  - [Ejecutar con pytest directo](#ejecutar-con-pytest-directo)
  - [Ejecutar tests específicos](#ejecutar-tests-específicos)
  - [Ejecutar por marcadores](#ejecutar-por-marcadores)
  - [Marcadores de pytest](#marcadores-de-pytest)
  - [Requisitos](#requisitos)
  - [Para tests unitarios y atómicos](#para-tests-unitarios-y-atómicos)
  - [Para tests de integración](#para-tests-de-integración)
  - [Para tests E2E](#para-tests-e2e)
  - [Configuración](#configuración)
  - [Fixtures Compartidos](#fixtures-compartidos)
  - [Pirámide de calidad (resumen de tipos)](#pirámide-de-calidad-resumen-de-tipos)
  - [Scripts de Ejecución](#scripts-de-ejecución)
  - [Coverage](#coverage)
  - [Mutation Testing](#mutation-testing)
  - [Solución de Problemas](#solución-de-problemas)
  - [Tests fallan por credenciales](#tests-fallan-por-credenciales)
  - [Tests fallan por servicios no disponibles](#tests-fallan-por-servicios-no-disponibles)
  - [Tests de integración fallan](#tests-de-integración-fallan)
  - [Contribución](#contribución)
- [Anexo: Estrategia de Testing Consolidada](#anexo-estrategia-de-testing-consolidada)
  - [E.1. Visión General](#e1-visión-general)
  - [E.2. Inventario de Tests](#e2-inventario-de-tests)
  - [Estadísticas Generales](#estadísticas-generales)
  - [Distribución por Categoría](#distribución-por-categoría)
  - [Distribución por Capa (Pirámide)](#distribución-por-capa-pirámide)
  - [E.3. Cobertura de Código](#e3-cobertura-de-código)
  - [E.4. Marcadores de pytest](#e4-marcadores-de-pytest)
  - [E.5. Tests E2E (48 TCs, 440 tests — campaña 2026-12-01)](#e5-tests-e2e-48-tcs-440-tests--campaña-2026-12-01)
  - [E.6. Salud y Aislamiento](#e6-salud-y-aislamiento)
  - [E.7. Complejidad y Duplicación](#e7-complejidad-y-duplicación)
  - [E.8. Mutation Testing](#e8-mutation-testing)
  - [E.9. Requisitos de Cobertura](#e9-requisitos-de-cobertura)
  - [E.10. Flujo de Ejecución Canónico](#e10-flujo-de-ejecución-canónico)
  - [E.11. Prerrequisitos por Categoría](#e11-prerrequisitos-por-categoría)
  - [E.12. Quality Gates](#e12-quality-gates)
  - [E.13. Resumen de Validación](#e13-resumen-de-validación)
  - [E.14. Gobernanza del backlog y evidencias (FASEs 54–65)](#e14-gobernanza-del-backlog-y-evidencias-fases-5465)
  - [E.15. Arquitectura hexagonal](#e15-arquitectura-hexagonal)
  - [E.16. Matriz de incongruencias (FASE 49)](#e16-matriz-de-incongruencias-fase-49)

## Estrategia general de pruebas

Este directorio contiene la suite completa de tests para el proyecto SOAR Ransomware Lab.

### Estado actual de la suite

- **Python soportado**: `>=3.11` (declarado en `pyproject.toml`).
- **Comando canónico**: `python -m pytest --collect-only -q`
- **Inventario detallado**: `tests/baseline/tests_inventory.json` (fuera del árbol de docs — accesible en el repo)
- **Generación de recuentos**: ejecutar `python -m pytest --collect-only -q` para obtener el recuento actual. Último resultado: `collected 6481 items / 677 deselected / 5804 selected`.

### Pirámide de calidad

```text
 E2E (pocos, lentos)
 Integración (algunos, servicios reales)
 Unitario / Atómico (muchos, rápidos)
```

- **Unit / Atomic**: rápidos, sin dependencias externas, se ejecutan con `make test-unit` / `make test-atomic`.
- **Integración**: validan adaptadores y servicios contra contenedores reales (`make test-integration`).
- **E2E / Smoke**: validan workflows completos del playbook (`make test-e2e`, `make test-smoke`).
- **Rendimiento / Seguridad**: tests específicos con infraestructura dedicada (`make test-performance`, `make test-security`).

### Flujo canónico de ejecución

```bash
# 1. Preparar credenciales y datos de prueba
make generate-secrets
make generate-iocs

# 2. Limpiar y levantar el stack
make reset
make up

# 3. Verificar salud antes de tests que requieren Docker
make health

# 4. Ejecutar tests por categoría
make test-unit # No requiere Docker
make test-integration # Requiere stack levantado
make test-smoke
make test-e2e
make test-all # Requiere stack completo
```

### Estructura de Tests

```text
tests/
├── atomic/ # Tests atómicos
├── integration/ # Tests de integración
├── unit/ # Tests unitarios
├── performance/ # Tests de rendimiento
├── security/ # Tests de seguridad
├── general/ # Utilidades generales
├── e2e/ # Tests end-to-end
├── fixtures/ # Datos de test compartidos
└── runners/ # Scripts de ejecución de tests
```

> Para recuentos reales, consultar `tests/baseline/tests_inventory.json` o ejecutar `python -m pytest --collect-only -q`.

### Ejecución de Tests

### Comandos canónicos con Make

```bash
# Ejecutar tests unitarios (no requieren Docker)
make test-unit

# Ejecutar tests de integración (requiere make up + make health)
make test-integration

# Ejecutar tests E2E
make test-e2e

# Ejecutar smoke tests
make test-smoke

# Ejecutar todos los tests (requiere stack completo)
make test-all

# Ejecutar con cobertura
make test-coverage
```

### Ejecutar con pytest directo

```bash
# Tests unitarios
pytest tests/unit/ -v

# Tests de integración
pytest tests/integration/ -v

# Tests de rendimiento
pytest tests/performance/ -v

# Tests de seguridad
pytest tests/security/ -v

# Tests atómicos
pytest tests/atomic/ -v

# Tests E2E
pytest tests/e2e/ -v

# Todos los tests con cobertura
pytest tests/ --cov=src/soar_lab --cov-report=html --cov-report=term
```

> **Nota:** `pytest` directo no es el flujo recomendado para tests que requieren Docker o variables de entorno del stack. Los targets `make` configuran `.env.full`, perfiles de Compose y demás prerequisitos. Usar `make test-*` salvo para desarrollo aislado.

### Ejecutar tests específicos

```bash
pytest tests/atomic/test_alert_validation.py -v
pytest tests/atomic/test_alert_validation.py::TestAlertValidator::test_validate_structure -v
```

### Ejecutar por marcadores

```bash
# Solo tests unitarios
pytest tests/ -m unit -v

# Solo tests de integración
pytest tests/ -m integration -v

# Solo tests que requieren servicios en vivo
pytest tests/ -m live -v

# Solo tests que pueden ejecutarse offline
pytest tests/ -m offline -v
```

### Marcadores de pytest

- `unit`: Tests unitarios (sin dependencias externas)
- `integration`: Tests de integración (requieren servicios externos)
- `e2e`: Tests end-to-end (sistema completo)
- `performance`: Tests de rendimiento
- `security`: Tests de seguridad
- `live`: Tests que requieren servicios en vivo
- `offline`: Tests que pueden ejecutarse sin servicios externos
- `smoke`: Tests de smoke (validación rápida)
- `regression`: Tests de regresión

### Requisitos

### Para tests unitarios y atómicos

- Python 3.11+
- pytest
- pytest-cov (opcional, para coverage)

### Para tests de integración

- Todos los requisitos anteriores
- Servicios Docker en ejecución:
  - Elasticsearch
  - MISP
  - TheHive
  - Shuffle

### Para tests E2E

- Todos los requisitos anteriores
- Configuración completa del entorno (ver `.env.example`)

### Configuración

Los tests utilizan el archivo `.env.full` para configuración. Asegúrate de:

1. Copiar `.env.example` a `.env.full`
2. Configurar las credenciales de los servicios
3. Asegurarse de que los servicios Docker estén en ejecución

### Fixtures Compartidos

El archivo `tests/conftest.py` en el directorio raíz de tests contiene fixtures compartidos:

- `sample_alert`: Alerta de ejemplo
- `sample_malicious_alert`: Alerta maliciosa de ejemplo
- `sample_benign_alert`: Alerta benigna de ejemplo
- `sample_ioc_package`: Paquete IOC de ejemplo
- `sample_misp_event`: Evento MISP de ejemplo
- `sample_workflow_data`: Datos de workflow de ejemplo
- `sample_metrics_data`: Datos de métricas de ejemplo
- `mock_elasticsearch_client`: Cliente Elasticsearch mockeado
- `mock_thehive_client`: Cliente TheHive mockeado
- `mock_misp_client`: Cliente MISP mockeado
- `mock_shuffle_client`: Cliente Shuffle mockeado

### Pirámide de calidad (resumen de tipos)

| Nivel | Tipo | Qué valida | Ejecución canónica |
| --- | --- | --- | --- |
| Unitarios | `tests/unit/` | Funciones, modelos, utilidades sin dependencias externas | `pytest tests/unit/ -v` |
| Atómicos | `tests/atomic/` | Componentes individuales con mocks | `pytest tests/atomic/ -v` |
| Integración | `tests/integration/` | Interacción entre adaptadores y clientes | `pytest tests/integration/ -v` |
| Seguridad | `tests/security/` | Validación de secretos, permisos, entradas maliciosas | `pytest tests/security/ -v` |
| Rendimiento | `tests/performance/` | Latencia, carga, benchmarks | `pytest tests/performance/ -v` |
| E2E | `tests/e2e/TC-*` | Flujo completo del playbook con servicios en ejecución | `pytest tests/e2e/ -v` |
| Smoke | marcadores `smoke*` | Salud mínima tras despliegue | `pytest -m smoke -v` |

No se incluyen conteos estáticos. Para conocer el estado actual:

```bash
# Linux/macOS
pytest --collect-only -q | grep -c "::"

# Windows
pytest --collect-only -q | find /c /v ""
```

Para obtener el desglose por categoría, usa los marcadores de `pyproject.toml`:

```bash
pytest --collect-only -q -m unit
pytest --collect-only -q -m integration
pytest --collect-only -q -m e2e
```

### Scripts de Ejecución

El directorio `runners/` contiene scripts personalizados para ejecución de tests:

- `pytest_runner.py`: Runner personalizado con reportes detallados
- `run_e2e_tests.sh`: Ejecuta un caso E2E dentro del contenedor `soar_api`

### Coverage

Para asegurar la calidad del código, mantenemos un mínimo de coverage:

- **Coverage general**: 70%
- **Funciones críticas**: 80%
- **Funciones de seguridad**: 90%

### Mutation Testing

Para verificar la calidad de los tests, utilizamos mutation testing:

- **Score mínimo**: 70%
- **Funciones críticas**: 80%
- **Funciones de seguridad**: 90%

### Solución de Problemas

### Tests fallan por credenciales

Verifica que `.env.full` esté configurado correctamente con las credenciales de los servicios.

### Tests fallan por servicios no disponibles

Asegúrate de que los servicios Docker estén en ejecución:

```bash
docker compose ps
```

### Tests de integración fallan

Verifica la conectividad a los servicios:

```bash
docker compose logs
```

### Contribución

Al añadir nuevos tests:

1. Sigue la estructura de directorios existente
2. Usa fixtures compartidos cuando sea posible
3. Añade docstrings claros
4. Usa marcadores apropiados
5. Mantén el coverage mínimo

## Anexo: Estrategia de Testing Consolidada

Referencia TFM: complementa el Capítulo 4 (Desarrollo específico) y el Anexo D (Validación).
Datos extraídos de este documento, `reports/test-review/`, `reports/quality/`,
`reports/holistic/` y `tests/`.

---

### E.1. Visión General

El laboratorio SOAR implementa una estrategia de testing exhaustiva basada en la pirámide
de tests con pytest (pytest, 2024), con cobertura de calidad medida por 3 sistemas independientes:

| Sistema | Score | Dimensiones |
| --------- | ------- | ------------- |
| Quality Score | 92.2/100 | 8 categorías (coverage, complexity, security, linting, typing, docs, architecture, maintainability) |
| Holistic Project Radar | 96.0/100 | 16 dimensiones en 5 capas (core, tests, quality, infra, docs) |
| Test Review | 92.2/100 | 7 dimensiones (cobertura estructural, cobertura lógica, pirámide, salud, aislamiento, complejidad, duplicación) |

---

### E.2. Inventario de Tests

### Estadísticas Generales

| Métrica | Valor |
| --------- | ------- |
| Tests coleccionados | 6481 |
| Tests seleccionados | 5804 |
| Tests deseleccionados | 677 |
| Tests ejecutados (última run) | 5804 (2 skipped esperados) |
| Archivos de test | 415 |
| Tiempo de ejecución | ~200s (3m 20s) |
| Warnings | 4 |

### Distribución por Categoría

| Categoría | Archivos | Tests | % del Total |
| ----------- | ---------- | ------- | ------------- |
| unit | 79 | 1245 | 61.0% |
| integration | 30 | 336 | 16.5% |
| e2e | 49 | 281 | 13.8% |
| atomic | 4 | 101 | 5.0% |
| security | 1 | 27 | 1.3% |
| performance | 4 | 30 | 1.5% |
| general | 2 | 20 | 1.0% |
| architecture | 1 | 1 | 0.05% |
| **Total** | **170** | **2041** | 100% |

Nota: el desglose por categoría (170 archivos, 2041 tests) corresponde a la instantánea del
`holistic_review` en el momento de generación del reporte. El total actual es
415 archivos `test_*.py` y 6481 tests coleccionados (5804 seleccionados, 677 deseleccionados) — ver estadísticas generales.
La diferencia (15 archivos, 192 tests) corresponde a tests añadidos tras la generación del reporte.

### Distribución por Capa (Pirámide)

| Capa | Tests | % Actual | % Ideal | Desviación |
| ------ | ------- | ---------- | --------- | ------------ |
| Unit + Atomic | 1346 | 65.9% | 70% | -4.1% |
| Integration | 336 | 16.5% | 20% | -3.5% |
| E2E | 281 | 13.8% | 10% | +3.8% |
| Other | 78 | 3.8% | — | — |
| **Pirámide score** | | | | **94.3/100** |

---

### E.3. Cobertura de Código

| Métrica | Valor |
| --------- | ------- |
| Cobertura de líneas | 84.6% (4730/5592) |
| Cobertura de ramas | 73.2% |
| Archivos analizados | 98 |
| Archivos < 75% threshold | 17 |
| Umbral mínimo (pyproject.toml) | 80% |

Archivos con menor cobertura: `application/ports/output/__init__.py` (0%), `interfaces/api/__init__.py` (12.5%), `infrastructure/subprocess_runner.py` (30.6%), `interfaces/api/route_helpers.py` (40%), `infrastructure/integrations/shuffle/shuffle_helpers.py` (44.3%).

Archivos con 100% cobertura: `sqlite_alert_repository.py` (143 líneas), `routes_soar.py` (190), `models.py` (104), `validation.py` (52), `auth.py` (22).

---

### E.4. Marcadores de pytest

El proyecto usa marcadores auto-aplicados por directorio (configurados en `tests/conftest.py`):

| Marcador | Auto-aplicado a |
| ---------- | ----------------- |
| `unit` | `tests/unit/` |
| `integration` | `tests/integration/` |
| `e2e` | `tests/e2e/` |
| `performance` | `tests/performance/` |
| `security` | `tests/security/` |
| `atomic` | `tests/atomic/` |
| `quality` | `tests/general/`, `tests/quality/` |
| `architecture` | `tests/architecture/` |
| `smoke` | `tests/integration/test_smoke.py` |
| `requires_docker` | E2E (extra) |
| `requires_external` | E2E (extra) |
| `slow` | E2E, performance (extra) |

Los marcadores se aplican automáticamente según el directorio del test
(`pytest_collection_modifyitems` en `conftest.py`), sin necesidad de
anotar cada archivo. Adicionalmente, `test_smoke.py` usa sub-marcadores
`smoke_critical`, `smoke_high`, `smoke_medium`.

---

### E.5. Tests E2E (48 TCs, 440 tests — campaña 2026-12-01)

Catálogo completo de Test Cases E2E (48 TCs en `tests/e2e/TC-*/`, campaña 2026-12-01: 440/440 tests):

| TC | Nombre | Tests | Descripción |
| ---- | -------- | ------- | ------------- |
| TC-00 | Both Workflows | 4 | Validación parametrizada de ambos escenarios (malicioso/benigno) |
| TC-01 | Malicious | 11 | Alerta maliciosa básica — pipeline SOAR completo |
| TC-02 | Benign | 5 | Alerta benigna (falso positivo) — pipeline SOAR completo |
| TC-03 | Edge Cases | 10 | Resiliencia: payloads edge-case no deben causar crash |
| TC-04 | Performance | 15 | Latencia, throughput y uso de recursos bajo carga |
| TC-05 | Concurrent | 6 | Alertas concurrentes (múltiples simultáneas) |
| TC-06 | Critical | 6 | Severidad crítica — comportamiento del workflow |
| TC-07 | Missing Fields | 5 | Campos ausentes (hash/IP) — manejo de errores |
| TC-08 | Additional Fields | 4 | Campos adicionales — comportamiento del workflow |
| TC-09 | Realistic | 7 | Escenario ransomware realista (224 líneas, el más largo) |
| TC-10 | Tenzir | 11 | Integración Tenzir (ingestión de eventos) |
| TC-11 | Network Watcher | 11 | Integración Network Watcher (conexiones de red) |
| TC-12 | Redis | 10 | Integración Redis (caché de IoCs) |
| TC-13 | Loki | 15 | Integración Loki (ingestión de logs) |
| TC-14 | Complete SOAR + Traceability | 10 | Integración completa SOAR + trazabilidad end-to-end |
| TC-15 | API Latency | 9 | Latencia de API por servicio individual |
| TC-16 | Error Handling | 7 | Clasificación de errores, éxito parcial y modo degradado |
| TC-17 | Network Watcher Monitoring | 9 | Monitorización de conexiones de red |
| TC-18 | Resilience | 5 | Resiliencia y modo degradado (Cortex/MISP no disponibles) |
| TC-19 | Security | 13 | Validación de input y autenticación (payloads malformados) |
| TC-20 | Zero Trust | 4 | Zero trust y segmentación de red (least privilege) |
| TC-21 | Forensic | 7 | Integridad forense (cadena de custodia, audit trail) |
| TC-22 | Persistence | 9 | Persistencia y restauración (reboot, backup) |
| TC-23 | Privacy | 7 | Privacidad y secretos (PII masking, secret redaction) |
| TC-24 | Malware Específico | 4 | Respuesta diferenciada para malware específico |
| TC-25 | Behavioral | 4 | Detección conductual (behavioral detection) |
| TC-26 | Extreme Load | 4 | Carga extrema: alert storm, estrés del sistema |
| TC-27 | Configuration | 4 | Gestión de configuración |
| TC-28 | UI E2E | 12 | UI end-to-end: login, navegación, alert management |
| TC-29 | Compliance + Large Evidence | 5 | Cumplimiento (MITRE/D3FEND) + evidencia grande |
| TC-30 | Offline | 3 | Modo offline / air-gapped |
| TC-31 | Compliance + Containment | 11 | Cumplimiento (MITRE/D3FEND) + contención de endpoint |
| TC-32 | Golden Thread + IOC Analysis | 5 | Hilo dorado (integridad cross-system) + tiempo de análisis IOC |
| TC-33 | Real IoCs (gminst4ll) | 10 | Validación con muestra forense real |
| TC-KPI-01 | MTTR Calculation | 1 | Verificación del cálculo de MTTR |
| TC-KPI-02 | KPI Dashboard | 2 | Dashboard Grafana + percentiles MTTR |
| TC-KPI-03 | KPI Alerts | 1 | Alertas basadas en KPIs |
| TC-KPI-04 | MTTR Percentiles + Success Rates | 3 | Percentiles MTTR (SLA) + tasas de éxito por servicio |
| TC-KPI-05 | Node Timings + Success Rates | 3 | Timing por nodo + tasas de éxito por servicio |
| TC-KPI-06 | KPI Data Coherence + Service Health | 9 | Coherencia Shuffle/TheHive/Cortex + salud de servicios |

Los 49 archivos incluyen `__init__.py`, `conftest.py`, `workflow_validator.py`,
`base/` (8 mixins), `assertions/` (4 módulos) y `helpers/` (4 módulos)
además de los 40 directorios TC-*/TC-KPI-*.

Total de tests largos (>50 líneas): **169** (8.3% del total).

---

### E.6. Salud y Aislamiento

| Métrica | Valor |
| --------- | ------- |
| Tests saltados | 2 (esperados: Tenzir 404, docker compose en contenedor) |
| XFail | 0 |
| Health score | 99.5/100 |
| Tests que requieren Docker | 35 (1.7%) en 3 archivos |
| Tests que requieren servicios externos | 83 (4.0%) en 9 archivos |
| Tests offline | ~1923 (94.3%) |
| Isolation score | 97.5/100 |

---

### E.7. Complejidad y Duplicación

| Métrica | Valor | Score |
| --------- | ------- | ------- |
| Tests largos (>50 líneas) | 169 | — |
| Tests débiles (<1.5 assertions) | 60 | — |
| Complexity score | — | 83.4/100 |
| Nombres únicos | 1947 | — |
| Nombres duplicados | 88 (4.3%) | — |
| Duplication score | — | 86.4/100 |

Los nombres duplicados son principalmente tests que verifican la misma funcionalidad
desde diferentes niveles (unit + integration), lo cual es esperado en una pirámide de tests.

---

### E.8. Mutation Testing

| Métrica | Valor |
| --------- | ------- |
| Mutation Score | 51.8% (Parcial High risk) |
| Total mutantes generados | 13 969 |
| Mutantes con cobertura (probados) | 11 050 |
| Killed | 5603 (50.7% de probados) |
| Survived | 5322 (48.2% de probados) |
| Timeout | 125 (1.1% de probados) |
| Sin cobertura | 2919 (20.9% del total) |
| Throughput | 2.43 mutations/second |
| Duración | ~96 min |

Mutation testing con mutmut (mutmut, 2024) ejecutado en Docker (`make mutation`). El score del 51.8% es inferior al umbral del 70%, indicando margen de mejora en la calidad de los tests. Los módulos con mayor concentración de mutantes sobrevivientes son `infrastructure.integrations` (1132) e `interfaces.api` (614). El módulo `simulator.simulate_alerts` aporta 1321 mutantes sin cobertura (se prueba indirectamente vía E2E).

Configuración en `pyproject.toml`:
```toml
[tool.mutmut]
source_paths = ["src/soar_lab/"]
pytest_add_cli_args = ["-q", "--tb=no", "--timeout=30", "--no-cov", ...]
pytest_add_cli_args_test_selection = ["tests/unit/"]
do_not_mutate = ["src/soar_lab/__init__.py", "*/scripts/*", "*/tests/*"]
```

Reproducción: `make mutation` (60-180 min, reporte en `reports/mutmut/mutation_report.md`).

---

### E.9. Requisitos de Cobertura

| Tipo | Umbral | Actual |
| ------ | -------- | -------- |
| Coverage general | 80% | 84.6% Sí |
| Funciones críticas | 80% | Sí |
| Funciones de seguridad | 90% | Sí |
| Mutation testing (general) | 70% | 51.8% Parcial |
| Mutation testing (críticas) | 80% | Pendiente |

---

### E.10. Flujo de Ejecución Canónico

```bash
# 1. Generar secretos y configuración
make generate-secrets && make generate-iocs

# 2. Levantar stack
make reset && make health

# 3. Tests sin Docker (rápidos): make test-unit, make test-atomic
# 4. Tests con stack (lentos): make test-integration, make test-smoke, make test-e2e
# 5. Tests especializados: make test-performance, make test-security
# 6. Todo en uno: make test-all (6481 coleccionados, 5804 seleccionados)
# 7. Coverage: make test-coverage (HTML + XML + JSON)
# 8. Quality: make quality, make test-review, make holistic-review
```

---

### E.11. Prerrequisitos por Categoría

| Categoría | Python | Docker | .env.full | Stack Up | Shuffle Init |
| ----------- | -------- | -------- | ----------- | ---------- | -------------- |
| Unit/Atomic | 3.11+ | No | placeholders | No | No |
| Integration | 3.11+ | Sí | real creds | Sí | Sí |
| E2E | 3.11+ | Sí | real creds | Sí | Sí |
| Performance | 3.11+ | Sí | real creds | Sí | Sí |
| Security | 3.11+ | No | placeholders | No | No |
| Smoke | 3.11+ | Sí | real creds | Sí | Sí |

---

### E.12. Quality Gates

| Tool | Issues | Score |
| ------ | -------- | ------- |
| ruff | 0 | 100/100 |
| mypy | 0 errors | 100/100 |
| pylint | 528 issues (0 errors) | 9.1/10 |
| bandit | 0 (HIGH=0, MED=0, LOW=0) | 100/100 |
| pip-audit | 0 vulnerabilities | 100/100 |

Complejidad ciclomática: 814 bloques, media 2.61, max 15 (grado C), 0 bloques alto riesgo. Complexity score: 98.6/100.

Documentación: docstrings 94.6% (964/1019 funciones), dead code 18 items (todos en tests). Documentation score: 94.6/100.

---

### E.13. Resumen de Validación

| Aspecto | Score | Estado |
| --------- | ------- | -------- |
| Quality Score global | 92.2/100 | Excellent |
| Holistic Project Radar | 96.0/100 | Excellent |
| Test Review | 92.2/100 | Excellent |
| Coverage de líneas | 84.6% | Sí (>80%) |
| Pirámide de tests | 94.3/100 | Excellent |
| Salud de tests | 99.5/100 | Excellent |
| Aislamiento | 97.5/100 | Excellent |
| Seguridad (bandit) | 0 issues | Sí Clean |
| Linting (ruff) | 0 issues | Sí Clean |
| Tipado (mypy) | 0 errors | Sí Clean |
| Complejidad | 98.6/100 | Excellent |
| Docstrings | 94.6% | Excellent |
| Mutation testing | 51.8% | Parcial High risk |

### E.14. Gobernanza del backlog y evidencias (FASEs 54–65)

- El plan consolidado de trazabilidad, gobernanza, validación reproducible, arquitectura, seguridad, API, Docker, observabilidad, testing y cierre se encuentra en [`docs/06-project-management.md`](../06-project-management.md).
- Plantilla de manifiesto de evidencias y convención de retención definidas en ese documento.
- Registro de decisiones documentales y checklist de privacidad antes de publicar artefactos.

### E.15. Arquitectura hexagonal

- `tests/architecture/test_hexagonal_imports.py` valida que `src/soar_lab/domain` no importe `infrastructure`, `interfaces`, `application`, `scripts`, etc.
- Marcador registrado en `pytest.ini`: `pytest -m architecture`.

### E.16. Matriz de incongruencias (FASE 49)

Se mantiene la matriz de incongruencias detectadas entre documentación, código, infraestructura y tests en [`docs/06-project-management.md`](../06-project-management.md).

Los puntos principales son:

- `.env.full` sigue en el historial de Git (no se purga por decisión del usuario).
- Algunos `docker-compose` y scripts de mantenimiento conservan valores fallback para contraseñas; deben prevalecer las variables de `.env.full`.
- Tests unitarios usan contraseñas dummy (aceptable con mocks), pero tests de integración deben evitar secrets hardcodeados.
- `grafana-datasources.yml` generado en runtime está en `.gitignore`; el template usa placeholders.