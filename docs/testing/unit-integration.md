---
id: DOC-UNIT-INTEGRATION
title: "Tests de clientes"
description: "Tests unitarios para el proyecto SOAR Ransomware Lab. Estos tests verifican el funcionamiento de componentes"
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
related: [DOC-05-TESTING, DOC-STRATEGY, DOC-SUITE, DOC-E2E-DOCKER, DOC-EXECUTION-EVIDENCE, DOC-CONTRACTS]
tags: [explanation, general, testing]
---

## Índice

- [Pruebas unitarias](#pruebas-unitarias)
  - [Propósito](#propósito)
  - [Requisitos](#requisitos)
  - [Mínimos](#mínimos)
  - [No requiere servicios externos](#no-requiere-servicios-externos)
  - [Ejecución](#ejecución)
  - [Ejecutar todos los tests unitarios (canónico)](#ejecutar-todos-los-tests-unitarios-canónico)
  - [Ejecutar tests específicos](#ejecutar-tests-específicos)
  - [Ejecutar con coverage](#ejecutar-con-coverage)
  - [Ejecutar solo tests que fallen](#ejecutar-solo-tests-que-fallen)
  - [Ejecutar tests en paralelo](#ejecutar-tests-en-paralelo)
  - [Categorías de Tests](#categorías-de-tests)
  - [Clientes de Servicios](#clientes-de-servicios)
  - [Servicios](#servicios)
  - [Generadores](#generadores)
  - [Validación y Schemas](#validación-y-schemas)
  - [Utilidades](#utilidades)
  - [Resiliencia](#resiliencia)
  - [Analítica y KPIs](#analítica-y-kpis)
  - [API](#api)
  - [Otros](#otros)
  - [Fixtures](#fixtures)
  - [Fixtures Globales](#fixtures-globales)
  - [Patrones de Tests](#patrones-de-tests)
  - [Test básico](#test-básico)
  - [Test con fixtures](#test-con-fixtures)
  - [Test con excepciones](#test-con-excepciones)
  - [Coverage](#coverage)
  - [Tiempo de Ejecución](#tiempo-de-ejecución)
  - [Solución de Problemas](#solución-de-problemas)
  - [Tests fallan por import errors](#tests-fallan-por-import-errors)
  - [Tests fallan por mocks incorrectos](#tests-fallan-por-mocks-incorrectos)
  - [Coverage bajo](#coverage-bajo)
- [Pruebas de integración](#pruebas-de-integración)
  - [Propósito](#propósito-1)
  - [Requisitos de Servicios](#requisitos-de-servicios)
  - [Servicios Requeridos](#servicios-requeridos)
  - [Verificar Servicios](#verificar-servicios)
  - [Configuración](#configuración)
  - [Preparación y ejecución canónica](#preparación-y-ejecución-canónica)
  - [Ejecutar todos los tests de integración (directo)](#ejecutar-todos-los-tests-de-integración-directo)
  - [Ejecutar tests específicos](#ejecutar-tests-específicos-1)
  - [Ejecutar con coverage](#ejecutar-con-coverage-1)
  - [Categorías de Tests](#categorías-de-tests-1)
  - [Conectividad de Servicios](#conectividad-de-servicios)
  - [Inicialización y Configuración](#inicialización-y-configuración)
  - [Comunicación y Datos](#comunicación-y-datos)
  - [Seguridad y Autorización](#seguridad-y-autorización)
  - [API y Contratos](#api-y-contratos)
  - [Rendimiento y Condiciones de Carrera](#rendimiento-y-condiciones-de-carrera)
  - [Fixtures](#fixtures-1)
  - [Solución de Problemas](#solución-de-problemas-1)
  - [Tests fallan por conexión rechazada](#tests-fallan-por-conexión-rechazada)
  - [Tests fallan por autenticación](#tests-fallan-por-autenticación)
  - [Tests fallan por timeout](#tests-fallan-por-timeout)
  - [Tests de Elasticsearch fallan](#tests-de-elasticsearch-fallan)
  - [Tests de MISP fallan](#tests-de-misp-fallan)
  - [Tiempo de Ejecución](#tiempo-de-ejecución-1)

## Pruebas unitarias

Tests unitarios para el proyecto SOAR Ransomware Lab. Estos tests verifican el funcionamiento de componentes
individuales de forma aislada, sin dependencias externas.

### Propósito

Los tests unitarios validan:

- Funciones y clases individuales
- Lógica de negocio
- Validación de datos
- Generación de datos (IOCs, secretos, KPIs)
- Clientes de servicios (mockeados)
- Utilidades y helpers

### Requisitos

### Mínimos

- Python 3.11+
- pytest
- pytest-cov (opcional, para coverage)

### No requiere servicios externos

Los tests unitarios no requieren servicios Docker en ejecución. Todas las dependencias externas están mockeadas.

### Ejecución

### Ejecutar todos los tests unitarios (canónico)

```bash
make test-unit
```

> `make test-unit` ejecuta `pytest tests/unit -v` dentro del contenedor `soar_api` tras sincronizar el código. Para desarrollo aislado en host (sin Docker):
>
> ```bash
> pytest tests/unit/ -v
> ```

### Ejecutar tests específicos

```bash
# Tests de clientes
pytest tests/unit/clients/test_elasticsearch_client.py -v
pytest tests/unit/clients/test_misp_client.py -v
pytest tests/unit/clients/test_shuffle_client.py -v

# Tests de servicios
pytest tests/unit/services/test_auth_service.py -v
pytest tests/unit/services/test_backup_service.py -v
pytest tests/unit/services/test_health_service.py -v

# Tests de generadores
pytest tests/atomic/test_ioc_generator.py -v
pytest tests/unit/generators/test_generate_secrets.py -v
pytest tests/unit/generators/test_generate_kpi_data.py -v

# Tests de validación
pytest tests/unit/utils/test_validators.py -v
pytest tests/unit/config/test_config_schemas.py -v
```

### Ejecutar con coverage

```bash
pytest tests/unit/ --cov=src/soar_lab --cov-report=html --cov-report=term
```

### Ejecutar solo tests que fallen

```bash
pytest tests/unit/ -v --lf
```

### Ejecutar tests en paralelo

```bash
pytest tests/unit/ -v -n auto
```

### Categorías de Tests

### Clientes de Servicios

- `test_elasticsearch_client.py`: Cliente Elasticsearch
- `test_misp_client.py`: Cliente MISP
- `test_shuffle_client.py`: Cliente Shuffle
- `test_thehive_client.py`: Cliente TheHive
- `test_cortex_client.py`: Cliente Cortex
- `test_base_client.py`: Cliente base
- `test_http_client.py`: Cliente HTTP genérico

### Servicios

- `test_auth_service.py`: Servicio de autenticación
- `test_backup_service.py`: Servicio de backup
- `test_health_service.py`: Servicio de health check
- `test_test_service.py`: Servicio de tests

### Generadores

- `test_ioc_generator.py`: Generador de IOCs
- `test_generate_iocs.py`: Generación de IOCs
- `test_generate_secrets.py`: Generación de secretos
- `test_generate_kpi_data.py`: Generación de datos KPI
- `test_alert_generator.py`: Generador de alertas

### Validación y Schemas

- `test_validators.py`: Validadores
- `test_config_schemas.py`: Schemas de configuración
- `test_domain_models.py`: Modelos de dominio
- `test_schema_validation.py`: Validación de schemas (atomic)

### Utilidades

- `test_path_service.py`: Servicio de rutas
- `test_filesystem_storage.py`: Almacenamiento en filesystem
- `test_file_log_reader.py`: Lector de logs
- `test_log_parser.py`: Parser de logs

### Resiliencia

- `test_circuit_breaker.py`: Circuit breaker
- `test_retry_policy.py`: Política de reintentos
- `test_timeout_handling.py`: Manejo de timeouts
- `test_payload_sanitization.py`: Sanitización de payloads
- `test_structured_logging.py`: Logging estructurado

### Analítica y KPIs

- `test_analytics_service.py`: Servicio de analítica
- `test_kpi_analyzer.py`: Analizador de KPIs
- `test_kpi_alerts.py`: Alertas KPI
- `test_kpi_formatter.py`: Formateador de KPIs
- `test_statistical_calculator.py`: Calculadora estadística
- `test_calc_kpis.py`: Cálculo de KPIs

### API

- `test_api_auth.py`: Autenticación API
- `test_api_models.py`: Modelos API
- `test_api_composition.py`: Composición API
- `test_api_main.py`: App principal API
- `test_api_cli.py`: CLI API
- `test_contracts.py`: Contratos OpenAPI
- `test_routes_analytics.py`: Rutas de analíticas
- `test_routes_soar.py`: Rutas SOAR
- `test_trace_id_middleware.py`: Middleware de trace ID
- `test_validation.py`: Validadores de request/response

### Otros

- `test_settings.py`: Configuración
- `test_exceptions.py`: Excepciones
- `test_domain_ports.py`: Puertos de dominio
- `test_jwt_token_provider.py`: Proveedor de tokens JWT
- `test_websocket_manager.py`: Gestor de WebSockets

### Fixtures

El archivo `conftest.py` en este directorio contiene fixtures específicos para tests unitarios:

- `mock_settings`: Configuración mockeada
- `mock_redis_client`: Cliente Redis mockeado
- `mock_docker_client`: Cliente Docker mockeado

### Fixtures Globales

Los fixtures en `tests/conftest.py` también están disponibles:

- `sample_alert`: Alerta de ejemplo
- `sample_malicious_alert`: Alerta maliciosa de ejemplo
- `sample_benign_alert`: Alerta benigna de ejemplo
- `mock_elasticsearch_client`: Cliente Elasticsearch mockeado
- `mock_misp_client`: Cliente MISP mockeado
- `mock_shuffle_client`: Cliente Shuffle mockeado

### Patrones de Tests

### Test básico

```python
def test_function_name():
 """Test description"""
 # Arrange
 input_data = {...}

 # Act
 result = function_to_test(input_data)

 # Assert
 assert result == expected_value
```

### Test con fixtures

```python
def test_with_fixture(mock_client):
 """Test with mock fixture"""
 mock_client.return_value = expected_data
 result = function_to_test
 assert result == expected_value
```

### Test con excepciones

```python
def test_exception():
    """Test that exception is raised"""
    with pytest.raises(ValueError, match="expected message"):
        function_to_test(invalid_input)
```

### Coverage

Mantenemos un mínimo de coverage para tests unitarios:

- **Coverage general**: 80%
- **Funciones críticas**: 90%
- **Funciones de seguridad**: 95%

### Tiempo de Ejecución

Los tests unitarios son rápidos debido a que no hay dependencias externas:

- Tiempo estimado: 1-3 minutos
- Pueden ejecutarse en paralelo para mayor velocidad

### Solución de Problemas

### Tests fallan por import errors

Verifica que el directorio `src/` esté en el PYTHONPATH:

```bash
export PYTHONPATH="${PYTHONPATH}:$(pwd)/src"
```

### Tests fallan por mocks incorrectos

Verifica que los mocks estén configurados correctamente:

```bash
pytest tests/unit/utils/test_filesystem_storage.py -v -s
```

### Coverage bajo

Añade tests para las rutas no cubiertas:

```bash
pytest tests/unit/ --cov=src/soar_lab --cov-report=html
# Abre htmlcov/index.html para ver el reporte
```

## Pruebas de integración

Tests de integración para el proyecto SOAR Ransomware Lab. Estos tests verifican la interacción entre diferentes
servicios y componentes del sistema.

### Propósito

Los tests de integración validan:

- Conectividad entre servicios (TheHive, MISP, Elasticsearch, Shuffle)
- Intercambio de datos entre componentes
- Manejo de errores en comunicaciones externas
- Idempotencia de operaciones
- Consistencia de datos entre servicios
- Compatibilidad de versiones

### Requisitos de Servicios

Para ejecutar estos tests, los siguientes servicios deben estar en ejecución:

### Servicios Requeridos

- **Elasticsearch**: `localhost:8200` (o puerto configurado en `.env.full`)
- **MISP**: `localhost:8083` (o puerto configurado en `.env.full`)
- **TheHive**: `localhost:8100` (o puerto configurado en `.env.full`)
- **Shuffle**: `localhost:8081` (o puerto configurado en `.env.full`)

### Verificar Servicios

```bash
# Verificar salud real de servicios (recomendado)
make health

# Verificar estado de servicios Docker
docker compose ps

# Verificar logs de servicios
docker compose logs -f <servicio>
```

> Un contenedor en estado `Up` no implica que el servicio esté listo. Usar `make health` antes de lanzar tests.

### Configuración

Asegúrate de que `.env.full` esté configurado con las credenciales correctas:

```bash
# Ejemplo de variables requeridas
ELASTIC_HOST=localhost
ELASTIC_PORT=8200
ELASTIC_USER=elastic
ELASTIC_PASSWORD=<ELASTIC_PASSWORD>

MISP_URL=<http://localhost:8083>
MISP_API_KEY=<MISP_API_KEY>

THEHIVE_URL=<http://localhost:8100>
THEHIVE_API_KEY=<THEHIVE_API_KEY>

SHUFFLE_URL=<http://localhost:8081>
SHUFFLE_DEFAULT_APIKEY=<SHUFFLE_DEFAULT_APIKEY>
```

### Preparación y ejecución canónica

Los tests de integración requieren el stack Docker levantado, `.env.full` correcto y `make health` exitoso.

```bash
# 1. Levantar servicios y verificar salud
make up
make health

# 2. Ejecutar tests de integración (canónico)
make test-integration
```

### Ejecutar todos los tests de integración (directo)

```bash
pytest tests/integration/ -v
```

> **Nota:** `make test-integration` ejecuta `pytest tests/integration -v -m 'requires_docker or not requires_docker'` dentro del contenedor `soar_api`. Ejecutar `pytest` directo en host puede fallar si faltan variables o dependencias reales.

### Ejecutar tests específicos

```bash
# Tests de Elasticsearch
pytest tests/integration/test_elasticsearch_integration.py -v

# Tests de MISP
pytest tests/integration/test_misp_integration.py -v

# Tests de Shuffle
pytest tests/integration/test_init_shuffle_webhook.py -v

# Tests de validación de Docker
pytest tests/integration/test_docker_build_validation.py -v
```

### Ejecutar con coverage

```bash
pytest tests/integration/ --cov=src/soar_lab --cov-report=html
```

### Categorías de Tests

### Conectividad de Servicios

- `test_elasticsearch_integration.py`: Integración completa con Elasticsearch
- `test_misp_integration.py`: Integración completa con MISP
- `test_thehive_integration.py`: Integración con TheHive
- `test_shuffle_integration.py`: Integración con Shuffle
- `test_cortex_integration.py`: Integración con Cortex

### Inicialización y Configuración

- `test_init_shuffle_webhook.py`: Inicialización de webhook Shuffle
- `test_docker_build_validation.py`: Validación de Docker Compose y builds
- `test_docker_runtime_status.py`: Estado de runtime Docker

### Comunicación y Datos

- `test_data_consistency.py`: Consistencia de datos entre servicios
- `test_idempotency.py`: Idempotencia de operaciones
- `test_external_service_failure.py`: Manejo de fallos de servicios externos

### Seguridad y Autorización

- `test_authorization.py`: Tests de autorización RBAC
- `test_security.py`: Tests de seguridad
- `test_auth.py`: Tests de autenticación

### API y Contratos

- `test_api_endpoints.py`: Tests de endpoints API
- `test_api_fastapi.py`: Tests de API FastAPI
- `test_api_integration.py`: Tests de integración API
- `test_contract_compliance.py`: Cumplimiento de contratos de servicio
- `test_openapi_spec_sync.py`: Sincronización de especificación OpenAPI

### Rendimiento y Condiciones de Carrera

- `test_race_conditions.py`: Condiciones de carrera
- `test_version_compatibility.py`: Compatibilidad de versiones
- `test_docker_partial_failure.py`: Recuperación de fallos parciales

### Fixtures

El archivo `conftest.py` en este directorio contiene fixtures específicos para tests de integración:

- `elasticsearch_client`: Cliente Elasticsearch configurado
- `misp_client`: Cliente MISP configurado
- `thehive_client`: Cliente TheHive configurado
- `shuffle_client`: Cliente Shuffle configurado

### Solución de Problemas

### Tests fallan por conexión rechazada

Verifica que los servicios estén en ejecución:

```bash
docker compose ps
```

### Tests fallan por autenticación

Verifica las credenciales en `.env.full`:

```bash
# Verificar variables de entorno
cat .env.full | grep -E "(URL|API_KEY|PASSWORD)"
```

### Tests fallan por timeout

Aumenta el timeout en el test o verifica el rendimiento del servicio:

```bash
# Verificar uso de recursos
docker stats
```

### Tests de Elasticsearch fallan

Verifica que Elasticsearch esté saludable:

```bash
curl -u "elastic:<ELASTIC_PASSWORD>" <http://localhost:8200/_cluster/health>
```

### Tests de MISP fallan

Verifica que MISP esté accesible:

```bash
curl -H "Authorization: <MISP_API_KEY>" <http://localhost:8083/users/me>
```

### Tiempo de Ejecución

Los tests de integración pueden tardar más que los tests unitarios debido a:

- Latencia de red
- Tiempo de respuesta de servicios externos
- Operaciones de I/O

Tiempo estimado: 5-15 minutos (dependiendo de la carga del sistema)