---
id: DOC-COMPONENTS
title: "Applications, Components & Domain Inventory"
description: "Este documento describe las aplicaciones del proyecto ubicadas en `apps/`. Cada aplicación se empaqueta como un"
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
related: [DOC-DOCKER-ARCHITECTURE, DOC-SYSTEM-OVERVIEW, DOC-04-OPERATIONS, DOC-README, DOC-02-ARCHITECTURE, DOC-CODE-STRUCTURE, DOC-HEXAGONAL, DOC-SEARCH-ENGINES]
tags: [explanation, general, architecture]
---

## Índice

- [Aplicaciones y componentes](#aplicaciones-y-componentes)
  - [1. Resumen](#1-resumen)
  - [Objetivo](#objetivo)
  - [Contexto](#contexto)
  - [2. `apps/api`](#2-appsapi)
  - [3. `apps/docs-site`](#3-appsdocs-site)
  - [4. `apps/web-management`](#4-appsweb-management)
  - [5. Tabla resumen](#5-tabla-resumen)
  - [6. Referencias](#6-referencias)
- [Inventario de dominio y aplicaciones](#inventario-de-dominio-y-aplicaciones)
  - [Domain Layer (`src/soar_lab/domain/`)](#domain-layer-srcsoar_labdomain)
  - [Application Layer (`src/soar_lab/application/`)](#application-layer-srcsoar_labapplication)
  - [Interface/API Layer (`src/soar_lab/interfaces/api/`)](#interfaceapi-layer-srcsoar_labinterfacesapi)
  - [Infrastructure Layer (`src/soar_lab/infrastructure/`)](#infrastructure-layer-srcsoar_labinfrastructure)
  - [Notas de coherencia](#notas-de-coherencia)

## Aplicaciones y componentes

### 1. Resumen

### Objetivo

Este documento describe las aplicaciones del proyecto ubicadas en `apps/`. Cada aplicación se empaqueta como un
contenedor Docker independiente y cumple una función específica dentro del laboratorio SOAR.

### Contexto

La carpeta `apps/` contiene tres aplicaciones:

- `api/` — API REST del laboratorio basada en FastAPI.
- `docs-site/` — Sitio de documentación estática generado con Docusaurus.
- `web-management/` — Panel de gestión web con HTML, CSS y JavaScript.

Cada aplicación tiene su propio `Dockerfile` y se despliega mediante `infra/docker/compose/docker-compose.api.yml`.

---

### 2. `apps/api`

**Propósito:** Contenedor principal de la API REST del laboratorio.

**Base:** `python:3.11-slim`

**Componentes:**

- `Dockerfile` — Imagen Docker con dependencias Python, pytest y código fuente.
- `api-docs.html` — Documentación HTML de la API (legacy; la documentación actual está en `docs/` y `docs/03-api-and-integrations.md`).
- `docs/` — Documentación adicional empaquetada en el contenedor (legacy).
- `pyproject.toml` — Dependencias Python del servicio.

**Punto de entrada:**

```bash
uvicorn soar_lab.interfaces.api.composition:create_app --host 0.0.0.0 --port 8000 --factory
```

**Puerto expuesto:** `8000`

**Health check:** `curl -f <http://localhost:8000/health> || exit 1`

**Variables de entorno principales (`.env.full`):**

- `API_PORT` — puerto host para la API (por defecto `8000`).
- `CORS_ORIGINS` — orígenes permitidos para peticiones CORS.
- `JWT_SECRET_KEY` — secret preferente para firma JWT (mínimo 32 caracteres).
- `API_AUTH_SECRET` — secret legacy para firma JWT; solo se usa si `JWT_SECRET_KEY` no está definido.
- `WEB_UI_USER` / `WEB_UI_PASSWORD` — credenciales de acceso al Web Management.
- `THEHIVE_API_KEY`, `CORTEX_API_KEY`, `SHUFFLE_DEFAULT_APIKEY`, `MISP_API_KEY`, etc.

**Redes Docker:** `soar_net`, `ti_net`, `logging_net`.

**Acceso:**

- Directo: `<http://localhost:8000`>.
- A través de Nginx: `<https://soar.local/api/`>.
- Swagger/OpenAPI: `<http://localhost:8000/docs`> o `<https://soar.local/api/docs`>.

**Funciones expuestas:**

- `/health`, `/auth/login`, `/auth/verify`.
- `/analytics/metrics`, `/analytics/kpis`.
- `/services/status`.
- `/backup/create`, `/backup/list`, `/backup/restore`.
- `/tests/run`.
- `/ws/logs` (WebSocket de logs).
- Proxy a integraciones bajo `/soar/thehive/`, `/soar/cortex/`, `/soar/misp/`, `/soar/shuffle/`, etc.

**Notas:**

- El `Dockerfile` copia `src/` y `tests/` dentro del contenedor.
- Se usa el usuario `app` para ejecutar el servicio.
- El contenedor también se utiliza para ejecutar tests.

---

### 3. `apps/docs-site`

**Propósito:** Sitio de documentación del proyecto construido con Docusaurus.

**Archivos principales:**

- `Dockerfile` — Imagen Docker basada en Node.js para servir el sitio estático.
- `docusaurus.config.js` — Configuración de Docusaurus.
- `package.json` — Dependencias Node.js.
- `sidebars.js` — Configuración de la barra lateral.
- `src/` — Código fuente y páginas del sitio.
- `docs/` — Documentación en formato Markdown.

**Puerto expuesto:** `8086` (mapeado al puerto `8080` del contenedor)

**Acceso:**

- Directo: `<http://localhost:8086`>.
- **No** se expone a través de Nginx con subpath; acceso directo únicamente.

**Dependencias:** Ninguna obligatoria; solo requiere la documentación Markdown en `docs/` montada en `/opt/docusaurus/docs`.

---

### 4. `apps/web-management`

**Propósito:** Panel de gestión web estático del laboratorio.

**Archivos principales:**

- `Dockerfile` — Imagen ligera basada en Nginx.
- `index.html` — Página principal del panel.
- `script.js` — Lógica JavaScript del frontend.
- `styles.css` — Hojas de estilo.
- `nginx.conf` — Configuración de Nginx para servir la aplicación.

**Puerto expuesto:** `8085` (mapeado al puerto `80` del contenedor)

**Acceso:**

- Directo: `<http://localhost:8085`>.
- A través de Nginx: `<https://soar.local/`> (raíz del proxy).

**Comunicación con la API:**

- `script.js` usa `const API_BASE = '/api'` (ruta relativa), por lo que depende de que Nginx reescriba `<https://soar.local/api/`> a `<http://api:8000`>.
- El acceso directo `<http://localhost:8085`> **no expone `/api`**; en ese modo `script.js` intentará `<http://localhost:8000/api/...`>, que tampoco estará disponible en el puerto 8085. Para desarrollo o pruebas directas, setear `API_BASE = '<http://localhost:8000'`> temporalmente y permitir `CORS_ORIGINS`.
- El token JWT se almacena en `localStorage`; no debe guardarse en cookies sin `HttpOnly`.
- Reconexión WebSocket contra `/ws/logs` (o `/api/ws/logs` si pasa por Nginx); Nginx transmite `Upgrade` y `Connection`.

**Nota:** Si se accede directamente por `<http://localhost:8085`>, asegúrate de que `CORS_ORIGINS` incluye `<http://localhost:8085`> y considera que `/api` no estará disponible sin un proxy inverso.

---

### 5. Tabla resumen

| Aplicación | Servicio Compose | Contenedor (proyecto `soar`) | Tecnología | Puerto host | Puerto contenedor | Acceso recomendado | Vía Nginx |
| ------------ | ------------------ | ------------------------------ | ------------ | ------------- | ------------------- | -------------------- | ----------- |
| `apps/api` | `api` | `soar_api` | FastAPI / Python 3.11 | `8000` | `8000` | `<http://localhost:8000`> | Sí (`/api/`) |
| `apps/docs-site` | `docs-site` | `soar_docs_site` | Docusaurus / Node.js | `8086` | `8080` | `<http://localhost:8086`> | No |
| `apps/web-management` | `web-management` | `soar_web_management` | HTML / JS / Nginx | `8085` | `80` | `<http://localhost:8085`> | Sí (`/`) |

---

### 6. Referencias

- [Arquitectura Docker](docker-architecture.md#arquitectura-docker)
- [Arquitectura general](system-overview.md#visión-general-de-arquitectura)
- [Guía de infraestructura](../04-operations.md)
- [README principal](../README.md)

## Inventario de dominio y aplicaciones

Este documento inventaria las clases y responsabilidades de las capas internas del proyecto, sirviendo de mapa rápido para
mantenedores y revisores.

### Domain Layer (`src/soar_lab/domain/`)

Responsabilidad: modelos de negocio, reglas puras, contratos de puertos y servicios del dominio.

| Archivo / Módulo | Responsabilidad principal |
| ------------------ | --------------------------- |
| `models.py` | Entidades de dominio (`Alert`, `IOC`, `Case`, `AlertSeverity`, `AlertStatus`) |
| `alert_generator.py` | Generación de alertas de prueba para simulación |
| `statistical_calculator.py` | Utilidades estadísticas para comparaciones y tests |
| `ports/` | Contratos de puertos (driven/driving) para persistencia, mensajería, backups y KPIs, organizados por categoría (`infrastructure.py`, `integrations.py`, `repositories.py`) |
| `services/ioc_generator.py` | Generación de IoCs de ejemplo para tests y simulación |
| `services/kpi_analyzer.py` | Cálculo de MTTR, percentiles y métricas de respuesta |
| `services/_ioc_helpers.py` | Funciones auxiliares para generación de IoCs |

### Application Layer (`src/soar_lab/application/`)

Responsabilidad: casos de uso, orquestación de dominio, coordinación de adaptadores.

| Archivo / Módulo | Responsabilidad principal |
| ------------------ | --------------------------- |
| `use_cases/analytics_service.py` | Casos de uso de analytics y generación de KPIs |
| `use_cases/auth_service.py` | Casos de uso de autenticación (login, validación JWT) |
| `use_cases/backup_service.py` | Casos de uso de backup/restore |
| `dto/` | Objetos de transferencia de datos (DTOs) entre capas |

### Interface/API Layer (`src/soar_lab/interfaces/api/`)

Responsabilidad: exponer la aplicación como CLI y API REST.

| Archivo | Responsabilidad principal |
| --------- | --------------------------- |
| `main.py` | Aplicación FastAPI: endpoints REST, routers, health y wiring general |
| `composition.py` | `CompositionRoot` / `create_app`: creación y cableado de dependencias |
| `cli.py` | CLI nativo `soar-lab` (api, generate-secrets, generate-iocs, version) |
| `auth.py` | Dependencias de autenticación y autorización FastAPI |
| `route_helpers.py` | Constantes compartidas y factorías de dependencias para los módulos de rutas |
| `routes_soar.py` | Endpoints `/soar/*` (TheHive, Cortex, MISP, Shuffle, Elasticsearch) |
| `routes_services.py` | Endpoints `/services/status`, `/api/v1/contain`, `/api/v1/cache/ioc` |
| `routes_analytics.py` | Endpoints de analíticas y KPIs |
| `models.py` | Modelos Pydantic para request/response |
| `contracts.py` | Validación de contratos OpenAPI y sincronización de schemas |
| `validation.py` | Validadores de request/response reutilizables |
| `middleware/trace_id.py` | Middleware de trace ID para correlación de logs |
| `static/` | Recursos estáticos servidos por la API |
| `__init__.py` | Package init con exports y metadata del módulo API |

### Infrastructure Layer (`src/soar_lab/infrastructure/`)

Responsabilidad: implementar los puertos del dominio y conectar con sistemas externos.

| Archivo / Módulo | Responsabilidad principal |
| ------------------ | --------------------------- |
| `integrations/` | Clientes HTTP de Elasticsearch, Shuffle, TheHive, Cortex, MISP |
| `messaging/` | Transporte de alertas (`send_alert.py`) |
| `monitoring/` | Health checks, `HealthService`, `SystemMetricsDriver`, `KPIAlertManager` |
| `network_watcher/` | Servicio para conectar workers de Shuffle a `soar_net` |
| `persistence/` | Implementaciones de repositorios (`SqliteAlertRepository`) |
| `scripts/` | Scripts auxiliares de infraestructura (setup, utilidades) |
| `security/` | Hardening (no implementado; escaneo vía Trivy en CI) |
| `templates/` | Plantillas de configuración |
| `jwt_token_provider.py` | `JWTTokenProvider`: generación y validación de tokens JWT |
| `pytest_test_runner.py` | `PytestTestRunner`: ejecución remota de pruebas |
| `tar_backup_driver.py` | `TarBackupDriver`: copias de seguridad en tar |
| `validate_credentials.py` | Validación de credenciales de servicios externos |
| `websocket_manager.py` | Gestión de WebSockets para logs y eventos en tiempo real |
| `config_provider.py` | Proveedor centralizado de configuración basado en variables de entorno |
| `filesystem_storage.py` | Almacenamiento basado en filesystem |
| `in_memory_storage.py` | Almacenamiento en memoria para tests |
| `log_parser.py` | Parsing de logs de ejecución |
| `kpi_formatter.py` | Formateo de resultados de KPI |
| `file_log_reader.py` | Lectura de archivos de log para análisis |
| `subprocess_runner.py` | Ejecución de subprocesos con manejo de salida |
| `path_service.py` | Utilidades de resolución de rutas |
| `http_client.py` | Cliente HTTP reutilizable |
| `clients.py` | Fábricas de clientes externos |
| `pytest_output_parser.py` | Parser de salida de pytest |
| `http_alert_sender.py` | Envío de alertas por HTTP |
| `in_memory_alert_repository.py` | Repositorio en memoria de alertas (para tests) |
| `auth_defaults.py` | Valores por defecto de autenticación |
| `cleanup_service.py` | Servicio de limpieza de recursos |

### Notas de coherencia

- `src/soar_lab/interfaces/api/models.py` contiene los modelos Pydantic de la API REST; los modelos de negocio viven en
 `src/soar_lab/domain/models.py`.
- Los servicios `analytics_service.py` y `auth_service.py` en `application/use_cases/` actúan como fachadas que
 orquestan adaptadores de infraestructura; las implementaciones finales están en `infrastructure/`.
- `infrastructure/security/` contiene únicamente scripts de hardening; no contiene lógica de aplicación Python.
- `infrastructure/scripts/` está marcado como **legacy**; para scripts canónicos ver `scripts/`.