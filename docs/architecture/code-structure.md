---
id: DOC-CODE-STRUCTURE
title: "Punto de entrada de la aplicación"
description: "Este documento describe la organización del código fuente en `src/soar_lab/` siguiendo una arquitectura hexagonal"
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
related: [DOC-SYSTEM-OVERVIEW, DOC-COMPONENTS, DOC-HEXAGONAL, DOC-04-OPERATIONS, DOC-02-ARCHITECTURE, DOC-DOCKER-ARCHITECTURE, DOC-SEARCH-ENGINES, DOC-SECURITY-ARCHITECTURE]
tags: [explanation, general, architecture]
---

## Índice

- [Estructura de código](#estructura-de-código)
  - [1. Resumen](#1-resumen)
  - [Objetivo](#objetivo)
  - [Contexto](#contexto)
  - [2. Visión general de `src/soar_lab`](#2-visión-general-de-srcsoar_lab)
  - [Correspondencia puertos → adaptadores](#correspondencia-puertos--adaptadores)
  - [Paquetes auxiliares en la raíz de `src/soar_lab/`](#paquetes-auxiliares-en-la-raíz-de-srcsoar_lab)
  - [3. Domain Layer](#3-domain-layer)
  - [4. Application Layer](#4-application-layer)
  - [5. Infrastructure Layer](#5-infrastructure-layer)
  - [6. Interface Layer](#6-interface-layer)
  - [7. Código compartido](#7-código-compartido)
  - [8. Scripts y simulador](#8-scripts-y-simulador)
  - [9. Referencias](#9-referencias)
- [Composition root](#composition-root)
  - [1. Resumen](#1-resumen-1)
  - [Objetivo](#objetivo-1)
  - [Contexto](#contexto-1)
  - [2. Ubicación](#2-ubicación)
  - [3. Responsabilidades](#3-responsabilidades)
  - [4. Componentes cableados](#4-componentes-cableados)
  - [5. Cómo añadir un nuevo adaptador](#5-cómo-añadir-un-nuevo-adaptador)
  - [6. Ejemplo de flujo](#6-ejemplo-de-flujo)
  - [7. Referencias](#7-referencias)

## Estructura de código

### 1. Resumen

### Objetivo

Este documento describe la organización del código fuente en `src/soar_lab/` siguiendo una arquitectura hexagonal
(ports and adapters). El objetivo es separar la lógica de negocio pura de los detalles de infraestructura e interfaces.

### Contexto

Tras la refactorización, el código se reorganizó en cuatro capas principales:

- **Domain** — Lógica de negocio pura e interfaces abstractas.
- **Application** — Casos de uso y orquestación de servicios.
- **Infrastructure** — Implementaciones concretas, adaptadores y clientes externos.
- **Interfaces** — Puntos de entrada (API REST, CLI, webhooks).

---

### 2. Visión general de `src/soar_lab`

> El árbol de directorios completo de `src/soar_lab/` está en la [sección 3.1](system-overview.md#visión-general-de-arquitectura).

### Correspondencia puertos → adaptadores

Tabla one-to-one entre los protocolos del dominio y sus implementaciones concretas en infraestructura. Cada fila muestra el contrato (puerto), el adaptador que lo materializa y el archivo principal.

| Puerto (Protocol) | Definición | Adaptador / Implementación | Archivo principal |
| --- | --- | --- | --- |
| `AlertRepository` | `domain/ports/repositories.py` | `SqliteAlertRepository`, `InMemoryAlertRepository` | `infrastructure/persistence/sqlite_alert_repository.py`, `infrastructure/in_memory_alert_repository.py` |
| `BackupDriver` | `domain/ports/infrastructure.py` | `TarBackupDriver` | `infrastructure/tar_backup_driver.py` |
| `StorageProvider` | `domain/ports/infrastructure.py` | `FilesystemStorage` | `infrastructure/filesystem_storage.py` |
| `TestRunner` | `domain/ports/infrastructure.py` | `PytestTestRunner` | `infrastructure/pytest_test_runner.py` |
| `TestResultParserInterface` | `domain/ports/infrastructure.py` | `PytestOutputParser` | `infrastructure/pytest_output_parser.py` |
| `ConfigProvider` | `domain/ports/infrastructure.py` | `InfrastructureConfigProvider` | `infrastructure/config_provider.py` |
| `TokenProviderInterface` | `domain/ports/infrastructure.py` | `JWTTokenProvider` | `infrastructure/jwt_token_provider.py` |
| `HTTPClient` | `domain/ports/infrastructure.py` | `AioHTTPClient` | `infrastructure/http_client.py` |
| `SyncHTTPClient` | `domain/ports/infrastructure.py` | `BaseHTTPClient` | `infrastructure/integrations/base_client.py` |
| `WebSocketManager` | `domain/ports/infrastructure.py` | `ConnectionManager` | `infrastructure/websocket_manager.py` |
| `SystemMetricsInterface` | `domain/ports/infrastructure.py` | `SystemMetricsDriver` | `infrastructure/monitoring/system_metrics_driver.py` |
| `HealthCheckInterface` | `domain/ports/infrastructure.py` | `HTTPHealthCheckAdapter`, `HealthService` | `infrastructure/monitoring/health_check_adapter.py`, `infrastructure/monitoring/health_service.py` |
| `SubprocessRunner` | `domain/ports/infrastructure.py` | `SubprocessRunner` | `infrastructure/subprocess_runner.py` |
| `LogReader` | `domain/ports/infrastructure.py` | `FileLogReader` | `infrastructure/file_log_reader.py` |
| `LogParser` | `domain/ports/infrastructure.py` | `ExecutionLogParser` | `infrastructure/log_parser.py` |
| `KPIFormatter` | `domain/ports/infrastructure.py` | `CSVKPIFormatter` | `infrastructure/kpi_formatter.py` |
| `ChecksumService` | `domain/ports/infrastructure.py` | `ChecksumService` | *no implementado* |
| `CacheInterface` | `domain/ports/infrastructure.py` | `Redis` client wrapper | `infrastructure/clients.py` |
| `PathProviderInterface` | `domain/ports/infrastructure.py` | *(sin adaptador — puerto sin implementación)* | — |
| `FileSystemInterface` | `domain/ports/infrastructure.py` | `FilesystemStorage` | `infrastructure/filesystem_storage.py` |
| `IOCGenerator` | `domain/ports/integrations.py` | `IOCGenerator` | `domain/services/ioc_generator.py` |
| `AlertTransporter` | `domain/ports/integrations.py` | `HTTPAlertSender` | `infrastructure/http_alert_sender.py` |

> Nota: el dominio depende únicamente de los protocolos (`Protocol`). El `CompositionRoot` (`src/soar_lab/interfaces/api/composition.py`) es el único lugar donde se inyectan las implementaciones reales, manteniendo la independencia de capas.

### Paquetes auxiliares en la raíz de `src/soar_lab/`

Además de las cuatro capas hexagonales, el código fuente contiene paquetes de conveniencia y soporte:

| Paquete | Contenido destacado | Responsabilidad |
| --- | --- | --- |
| `auth/` | `models.py` | Modelos de autenticación/RBAC (`Permission`, `Role`, `User`). `AuthService` vive en `application/use_cases/auth_service.py`. |
| `common/` | `exceptions.py` | Excepciones base compartidas por todas las capas. |
| `config/` | `settings.py`, `schemas/`, `logging.py` | Configuración central, Pydantic settings y logging. |
| `data/` | `generate_iocs.py`, `calc_kpis.py` | Esquemas de datos y helpers de transformación. |
| `db/` | `transaction.py` | Inicialización y gestión de transacciones de BD. |
| `logging/` | `structured.py` | `StructuredLogger` wrapper sobre `logging`. |
| `resilience/` | `circuit_breaker.py`, `retry.py`, `timeout.py` | Patrones de tolerancia a fallos (reintentos, circuit breaker, timeouts). |
| `security/` | `sanitization.py` | `PayloadSanitizer` para saneamiento básico de entradas. |
| `validation/` | `validators.py` | Validadores centralizados (IP, hash, rutas, alertas). |

---

### 3. Domain Layer

Ubicación: `src/soar_lab/domain/`

Responsabilidad: Contener la lógica de negocio pura sin dependencias externas.

| Módulo | Propósito |
| -------- | ----------- |
| `models.py` | Entidades de dominio (`IOC`, `Alert`, `Case`) con validación |
| `ports/repositories.py` | Protocolos de repositorios (`AlertRepository`, `CaseRepository`, etc.) |
| `ports/infrastructure.py` | Protocolos de infraestructura (`ConfigProvider`, `HTTPClient`, etc.) |
| `ports/integrations.py` | Protocolos de integraciones (`IOCGenerator`, `AlertTransporter`) |
| `ports/` | Submódulos organizados por categoría de puerto |
| `services/kpi_analyzer.py` | Cálculo de métricas KPI |
| `services/ioc_generator.py` | Generación de IOCs simulados |
| `statistical_calculator.py` | Cálculos estadísticos puros |

---

### 4. Application Layer

Ubicación: `src/soar_lab/application/`

Responsabilidad: Orquestar casos de uso utilizando los puertos del dominio.

| Módulo | Propósito |
| -------- | ----------- |
| `ports/` | Definición de puertos (interfaces) de entrada/salida |
| `use_cases/analytics_service.py` | Cálculo y exportación de estadísticas y KPIs |
| `use_cases/auth_service.py` | Autenticación JWT y verificación de credenciales |
| `use_cases/backup_service.py` | Creación, listado y restauración de backups |
| `use_cases/aggregated_kpis.py` | Agregación de KPIs |
| `use_cases/node_timings.py` | Métricas de tiempos por nodo del workflow |
| `use_cases/node_timing_extractor.py` | Extracción de tiempos de ejecución por nodo |

---

### 5. Infrastructure Layer

Ubicación: `src/soar_lab/infrastructure/`

> El inventario completo de módulos de infraestructura está en [Infrastructure Layer](components.md#infrastructure-layer-srcsoar_labinfrastructure).

---

### 6. Interface Layer

Ubicación: `src/soar_lab/interfaces/`

Responsabilidad: Exponer la funcionalidad al exterior.

| Módulo | Propósito |
| -------- | ----------- |
| `api/composition.py` | `CompositionRoot` y `create_app`: cableado de dependencias de la app FastAPI |
| `api/main.py` | Aplicación FastAPI principal con todos los endpoints REST |
| `api/cli.py` | CLI nativo `soar-lab` (api, generate-secrets, generate-iocs, version) |
| `api/models.py` | Modelos Pydantic para request/response |
| `api/auth.py` | Dependencias de autenticación |

---

### 7. Código compartido

| Módulo | Propósito |
| -------- | ----------- |
| `common/` | Excepciones y utilidades compartidas |
| `config/` | `settings.py`, `logging.py`, `schemas/` |
| `data/` | Esquemas de datos y utilidades |
| `validation/` | Validadores reutilizables |

---

### 8. Scripts y simulador

| Módulo | Propósito |
|--------|-----------|
| `scripts/` | Scripts del laboratorio: `setup/`, `debug/`, `maintenance/`, generación de KPI/alertas, tests |
| `simulator/simulate_alerts.py` | Simulador de alertas SIEM para pruebas (genera y envía payloads al webhook de Shuffle) |

---

### 9. Referencias

- [Arquitectura hexagonal](hexagonal.md#arquitectura-hexagonal)
- [Arquitectura general del sistema](system-overview.md#visión-general-de-arquitectura)
- [Aplicaciones del proyecto](components.md#aplicaciones-y-componentes)
- [Composition Root](#composition-root)
- [Guía de infraestructura](../04-operations.md)

## Composition root

### 1. Resumen

### Objetivo

Este documento describe el **Composition Root** del proyecto: el punto único donde se instancian y conectan las
dependencias de la aplicación siguiendo el patrón de arquitectura hexagonal.

### Contexto

En arquitectura hexagonal, el dominio define puertos (interfaces) y la infraestructura proporciona adaptadores
(implementaciones). El Composition Root es el único lugar con permiso para conocer ambos lados y cablearlos juntos.
Esto garantiza que el dominio y la aplicación permanezcan independientes de detalles técnicos.

---

### 2. Ubicación

**Archivo:** `src/soar_lab/interfaces/api/composition.py`

**Clase principal:** `CompositionRoot`

**Factory pública:** `create_app` — crea y configura la aplicación FastAPI con todas las dependencias resueltas.

---

### 3. Responsabilidades

El `CompositionRoot` realiza las siguientes tareas:

1. **Configuración:** Carga ajustes mediante `create_settings` y `InfrastructureConfigProvider`.
2. **Logging:** Inicializa el sistema de logging con `setup_logging`.
3. **Directorios:** Garantiza que los directorios necesarios existen a través de `PathService`.
4. **Adaptadores de infraestructura:** Crea repositorios, clientes HTTP, almacenamiento, etc.
5. **Servicios de dominio:** Instancia `KPIAnalyzer` y `StatisticalCalculator`.
6. **Servicios de aplicación:** Crea `AnalyticsService`, `AuthService`, `BackupService` y `TestService`.
7. **Clientes utilitarios:** Crea `docker_client` y `redis_client`.
8. **Integración externa:** Inicializa clientes para Shuffle, TheHive, Cortex, MISP, Elasticsearch y OpenSearch.
9. **Aplicación FastAPI:** Construye la API con `create_app` y le inyecta todas las dependencias.

---

### 4. Componentes cableados

| Componente | Tipo | Rol |
| ------------ | ------ | ----- |
| `InfrastructureConfigProvider` | Adaptador de config | Lee variables de entorno y `.env.full` |
| `PathService` | Utilidad | Resuelve rutas del proyecto y crea directorios |
| `FilesystemStorage` | Adaptador de almacenamiento | Acceso a archivos del sistema |
| `SqliteAlertRepository` | Adaptador de persistencia | Almacena alertas en SQLite |
| `AioHTTPClient` | Adaptador HTTP | Fachada async sobre `requests` pooled (mono-stack HTTP — D2) |
| `HTTPHealthCheckAdapter` | Adaptador de health | Realiza health checks HTTP |
| `SystemMetricsDriver` | Adaptador de métricas | Recolecta CPU, RAM, disco |
| `JWTTokenProvider` | Adaptador de seguridad | Genera y valida tokens JWT |
| `TarBackupDriver` | Adaptador de backup | Crea backups comprimidos |
| `ConnectionManager` (`websocket_manager.py`) | Adaptador WebSocket | Gestiona conexiones WS para logs |
| `Docker Client` | Cliente utilitario | Interacción con Docker |
| `Redis Client` | Cliente utilitario | Conexión a Redis |
| `KPIAnalyzer` | Servicio de dominio | Calcula métricas KPI |
| `StatisticalCalculator` | Servicio de dominio | Cálculos estadísticos |
| `AnalyticsService` | Servicio de aplicación | Orquesta analytics y exportación |
| `AuthService` | Servicio de aplicación | Autenticación JWT |
| `BackupService` | Servicio de aplicación | Crea, lista y restaura backups |
| `TestService` | Servicio de aplicación | Ejecuta tests y parsea resultados |
| `HealthService` | Servicio de aplicación | Verifica salud de todos los servicios |
| `ShuffleClient` | Cliente externo | Integración con Shuffle SOAR |
| `TheHiveClient` | Cliente externo | Integración con TheHive |
| `CortexClient` | Cliente externo | Integración con Cortex |
| `MISPClient` | Cliente externo | Integración con MISP |
| `ElasticsearchClient` | Cliente externo | Integración con Elasticsearch |

---

### 5. Cómo añadir un nuevo adaptador

Para añadir una nueva dependencia sin romper la arquitectura:

1. Define un **puerto** en `src/soar_lab/domain/ports/` (Protocol).
2. Implementa el **adaptador** en `src/soar_lab/infrastructure/`.
3. Registra el adaptador en `CompositionRoot.__init__`.
4. Inyecta el adaptador en el servicio de aplicación o dominio correspondiente.
5. Expón el servicio a `create_app` si debe usarse desde la API.

---

### 6. Ejemplo de flujo

```python
# Punto de entrada de la aplicación
from soar_lab.interfaces.api.composition import create_app

app = create_app
```

Dentro de `CompositionRoot`:

1. Se crea `settings` y `config_provider`.
2. Se instancian `SqliteAlertRepository`, `SystemMetricsDriver`, `AioHTTPClient`.
3. Se crea `AnalyticsService` con `KPIAnalyzer` y `StatisticalCalculator`.
4. Se crean los clientes utilitarios (`docker_client`, `redis_client`) y los clientes externos (Shuffle, TheHive, Cortex, MISP, Elasticsearch).
5. Se construye `create_app(...)` y se le pasan todas las dependencias.

---

### 7. Referencias

- [Arquitectura general](system-overview.md#visión-general-de-arquitectura)
- [Estructura del código fuente](#estructura-de-código)
- [Arquitectura hexagonal](hexagonal.md#arquitectura-hexagonal)
- `../src/soar_lab/interfaces/api/composition.py`