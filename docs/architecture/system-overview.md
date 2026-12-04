---
id: DOC-SYSTEM-OVERVIEW
title: "System Overview"
description: "El código Python sigue una **arquitectura hexagonal (Ports and Adapters)**. Las dependencias apuntan siempre hacia el"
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
related: [DOC-VERSION-MATRIX, DOC-04-OPERATIONS, DOC-SEARCH-ENGINES, DOC-SECURITY-ARCHITECTURE, DOC-02-ARCHITECTURE, DOC-COMPONENTS, DOC-CODE-STRUCTURE, DOC-DOCKER-ARCHITECTURE]
tags: [explanation, general, architecture]
---

## Índice

- [Visión general de arquitectura](#visión-general-de-arquitectura)
  - [Arquitectura de Código (Python)](#arquitectura-de-código-python)
  - [Arquitectura de Despliegue (Docker)](#arquitectura-de-despliegue-docker)
  - [Servicios SOAR Core](#servicios-soar-core)
  - [SIEM / Detección](#siem--detección)
  - [Inteligencia de Amenazas](#inteligencia-de-amenazas)
  - [Capa de Datos](#capa-de-datos)
  - [Acceso y Gestión](#acceso-y-gestión)
  - [Zonas de Seguridad](#zonas-de-seguridad)
  - [Componentes y servicios](#componentes-y-servicios)
  - [Estado Actual de la Arquitectura Hexagonal](#estado-actual-de-la-arquitectura-hexagonal)
  - [Lógica de Negocio / Servicios (Python)](#lógica-de-negocio--servicios-python)
  - [Flujos principales](#flujos-principales)
  - [Pipeline de Procesamiento de Alertas](#pipeline-de-procesamiento-de-alertas)
  - [Flujo de Respuesta](#flujo-de-respuesta)
  - [Real vs. Simulado en la Respuesta](#real-vs-simulado-en-la-respuesta)
  - [Integraciones Externas](#integraciones-externas)
  - [Patrones de Integración](#patrones-de-integración)
  - [Diagramas de Secuencia de Integración](#diagramas-de-secuencia-de-integración)
  - [Redes, puertos y dependencias](#redes-puertos-y-dependencias)
  - [Servicios, Puertos y Redes](#servicios-puertos-y-redes)
  - [Redes Docker](#redes-docker)
  - [Volúmenes Persistentes](#volúmenes-persistentes)
  - [Stack Tecnológico](#stack-tecnológico)
  - [Diagramas y tablas de apoyo](#diagramas-y-tablas-de-apoyo)
  - [Diagrama de Arquitectura de Capas](#diagrama-de-arquitectura-de-capas)
  - [Zonas de Seguridad](#zonas-de-seguridad-1)
  - [Matriz de estado funcional por componente](#matriz-de-estado-funcional-por-componente)

## Visión general de arquitectura

### Arquitectura de Código (Python)

El código Python sigue una **arquitectura hexagonal (Ports and Adapters)**. Las dependencias apuntan siempre hacia el
interior; el dominio no conoce detalles de infraestructura ni de interfaces de usuario.

```text
src/soar_lab/
├── application/ # Capa de aplicación
│ ├── ports/ # Definición de puertos (interfaces) de entrada/salida
│ └── use_cases/ # analytics_service, auth_service, backup_service, etc.
├── auth/ # Re-export de AuthService (fachada)
├── common/ # Excepciones y utilidades compartidas
├── config/ # Configuración, esquemas y logging
├── data/ # Esquemas y utilidades de datos
├── domain/ # Capa de dominio
│ ├── models.py # Entidades: IOC, Alert, Case
│ ├── ports/ # Protocolos (repositories, integrations, infrastructure)
│ ├── services/ # kpi_analyzer, ioc_generator
│ └── statistical_calculator.py # Cálculos estadísticos puros
├── infrastructure/ # Capa de infraestructura
│ ├── integrations/ # Clientes externos (Shuffle, TheHive, Cortex, MISP, Elasticsearch)
│ ├── messaging/ # Envío de alertas
│ ├── monitoring/ # Health checks, HealthService, SystemMetricsDriver, KPIAlertManager
│ ├── network_watcher/ # Conectividad dinámica de workers Shuffle
│ ├── persistence/ # Repositorios (SQLite, InMemory)
│ ├── scripts/ # Scripts auxiliares de infraestructura
│ ├── security/ # Hardening (no implementado; escaneo vía Trivy en CI)
│ ├── templates/ # Plantillas de configuración
│ ├── jwt_token_provider.py # Generación y validación de tokens JWT
│ ├── pytest_test_runner.py # Ejecución remota de pruebas
│ ├── tar_backup_driver.py # Driver de backups en tar
│ └── validate_credentials.py # Validación de credenciales de servicios
├── interfaces/ # Capa de interfaces
│ └── api/ # FastAPI: main.py, auth.py, models.py, cli.py, composition.py
├── logging/ # StructuredLogger wrapper
├── resilience/ # Circuit breaker, retry, timeout
├── security/ # PayloadSanitizer
├── simulator/ # Simulador de alertas SIEM
└── validation/ # Validadores reutilizables
```

**Composition Root:** `src/soar_lab/interfaces/api/composition.py` centraliza el cableado de dependencias. Es el único
lugar donde se instancian adaptadores de infraestructura y se inyectan en los servicios de aplicación y dominio.
Nuevos adaptadores o servicios deben registrarse aquí para mantener la separación de capas.

> **Matrices de referencia**: versiones en [sección 3.10](version-matrix.md#matriz-de-versiones) y mapeo de puertos/URLs en
> [`04-operations.md`](../04-operations.md).

### Arquitectura de Despliegue (Docker)

```mermaid
graph TD
 subgraph "Acceso recomendado (soar.local 443 / Nginx)"
 User -->|<https://soar.local|> Nginx
 Nginx -->|/| WebMgmt[Web Management]
 Nginx -->|/api/| LabAPI[Lab API]
 Nginx -->|/thehive/| TheHive
 Nginx -->|/cortex/| Cortex
 Nginx -->|/shuffle-api/| ShuffleBackend
 end

 subgraph "Acceso directo (solo diagnóstico)"
 ShuffleUI[Shuffle UI :8081]
 MISP[MISP :8083]
 Grafana[Grafana :8084]
 DocsSite[Docs Site :8086]
 end

 subgraph "Docker network: soar_net"
 LabAPI -- HTTP --> ShuffleBackend[Shuffle Backend :5001]
 LabAPI -- HTTP --> TheHive[TheHive :9000]
 LabAPI -- HTTP --> Cortex[Cortex :9001]
 LabAPI -- HTTP --> ES[Elasticsearch :9200]
 LabAPI -- HTTP --> Redis[Redis :6379]
 LabAPI -- HTTP --> MISPInternal[MISP :80]
 LabAPI -- HTTP --> GrafanaInternal[Grafana :3000]

 ShuffleBackend -- HTTP --> OS[OpenSearch :9200]
 ShuffleBackend -- HTTP --> Redis
 ShuffleBackend -- HTTP --> Orborus[Orborus :5000]

 TheHive -- HTTP --> Cortex

 Cortex -- HTTP --> ES
 Cortex -- HTTP --> MISPInternal

 MISPInternal -- SQL --> MariaDB[MariaDB :3306]

 GrafanaInternal -- HTTP --> ES
 GrafanaInternal -- HTTP --> Loki[Loki :3100]
 Promtail[Promtail] --> Loki
 end

 subgraph "Docker network: logging_net"
 Promtail
 Loki
 GrafanaInternal
 end

 Nginx -. Directo .-> LabAPI
```

> **Nota sobre accesos directos:** Shuffle UI Dashboard, MISP, Grafana y Docs Site usan SPA/assets absolutos y no funcionan correctamente bajo subpath en Nginx. Se acceden por sus puertos de host (`8081`, `8202`, `8083`, `8084`, `8086`).

### Servicios SOAR Core

1. **Shuffle** (`:8081` UI host / `:5001` API host)
  - Orquestador SOAR principal
  - Constructor de workflows drag-and-drop
  - Ejecuta playbooks de respuesta automatizada
  - Orborus ejecuta contenedores de apps como workers

2. **TheHive** (`:8100` host → `:9000` container)
  - Plataforma de gestión de casos de incidentes
  - Seguimiento de evidencias y observables
  - Asignación de tareas y línea de tiempo
  - Se integra con Cortex para enriquecimiento

3. **Cortex** (`:8101` host → `:9001` container)
  - Motor de análisis de IoCs
  - Ejecuta analyzers y responders
  - Se integra con MISP, VirusTotal, etc.
  - Soporte para analyzers personalizados en Python

### SIEM / Detección

4. **OpenSearch Dashboards** (`:8202` host → `:5601` container)
  - Exploración de logs vía Discover

### Inteligencia de Amenazas

5. **MISP** (`:8083`)
  - Plataforma de inteligencia de amenazas open-source
  - Compartición y gestión de IoCs
  - Integración de feeds
  - Conectado a analyzers de Cortex

### Capa de Datos

6. **Elasticsearch** (red Docker interna)
  - `docker.elastic.co/elasticsearch/elasticsearch:7.10.2`
  - Backend para TheHive, Cortex, métricas del Lab API (`soar-metrics`) y datasource de Grafana
  - Agregación de logs y búsqueda full-text
  - Configuración single-node con `xpack.security.enabled=false`; se mantiene un password canónico `ELASTIC_PASSWORD=ElasticLab2024SecurePass` en `.env.full` y en las aplicaciones para compatibilidad con clientes que sí envían credenciales.
  - **No es redundancia**: OpenSearch 2.10.0 se despliega en paralelo porque Shuffle requiere un motor OpenSearch nativo, mientras que TheHive/Cortex dependen de `elastic4play` / ES 7.x (ver [Motores de búsqueda: coexistencia de Elasticsearch y OpenSearch](search-engines.md#coexistencia-de-motores-de-búsqueda)).

7. **Redis** (interno)
  - Almacenamiento de sesiones y caché para Shuffle
  - Cola de mensajes

8. **MariaDB** (interno)
  - Backend de base de datos para MISP

9. **Tenzir** (nodo de desarrollo, opcional)
  - Imagen: `tenzir/tenzir:v6.8.1`
  - Puertos host: `15160` → `5160`, `15140` → `1514/udp`
  - Estado: desplegado en `docker-compose.core.yml` pero su pipeline de ingestión no está integrado en los playbooks activos del laboratorio.

### Acceso y Gestión

10. **Nginx** (`:80`, `:443`)
  - Terminación TLS y proxy inverso en `:443`; `:80` redirige a HTTPS
  - Expone `/` → Web Management, `/thehive/` → TheHive, `/cortex/` → Cortex, `/shuffle-api/` → Shuffle Backend
  - Shuffle UI (`:8081`), Web Management (`:8085`), Docs Site (`:8086`) y Grafana (`:8084`) se acceden directamente por sus puertos
  - **Shuffle UI no soporta subpath en Nginx** (`/shuffle` no funciona por rutas SPA absolutas); usar siempre `<http://localhost:8081`>

11. **Lab API** (`:8000`)
  - Aplicación FastAPI (`src/soar_lab/interfaces/api/main.py`)
  - Endpoints de gestión y automatización del laboratorio
  - Health check en `/health`
  - WebSocket `/api/ws/logs` para streaming de logs en vivo

12. **Docs Site** (`:8086`)
  - Sitio estático Docusaurus
  - Servido directamente en puerto 8086

### Zonas de Seguridad

```text
┌─────────────────────────────────────────────────────────────┐
│ Zona DMZ │
│ Web UI │ API Gateway │ Load Balancer │
├─────────────────────────────────────────────────────────────┤
│ Zona de Aplicación │
│ FastAPI │ Lógica de Negocio │ Autenticación │
├─────────────────────────────────────────────────────────────┤
│ Zona de Datos │
│ TheHive │ Cortex │ OpenSearch │ PostgreSQL │
├─────────────────────────────────────────────────────────────┤
│ Zona de Gestión │
│ Docker │ Monitoreo │ Logging │ Backup │
└─────────────────────────────────────────────────────────────┘
```

### Componentes y servicios

### Estado Actual de la Arquitectura Hexagonal

El proyecto organiza el código en capas con dirección de dependencias hacia el interior:

- **`src/soar_lab/domain/`**: modelos (`models.py`), puertos (`ports/`) y servicios de dominio (`services/`).
- **`src/soar_lab/application/`**: casos de uso (`use_cases/`) que dependen de los puertos del dominio.
- **`src/soar_lab/infrastructure/`**: adaptadores concretos (`integrations/*`, `persistence/*`, `monitoring/`, `messaging/`, `jwt_token_provider.py`, etc.).
- **`src/soar_lab/interfaces/api/composition.py`**: Composition Root que crea los adaptadores, repositorios y servicios y los inyecta en la aplicación FastAPI.

**Deuda Técnica:**

- `domain/ports/` es extenso; su adopción parcial hace que algunos scripts y helpers aún usen implementaciones concretas.
- Los clientes externos (`infrastructure/integrations/`) se usan mayoritariamente vía la fachada de la API y tests; parte del wiring legacy queda por migrar al CompositionRoot.
- La trayectoria es seguir consolidando el CompositionRoot como único punto de creación de instancias.

### Lógica de Negocio / Servicios (Python)

**Servicios Actuales:**

- **`src/soar_lab/application/use_cases/analytics_service.py`**: Servicio de análisis de alertas y métricas. Depende de domain/ports (AlertRepository,
 MetricRepository, IocRepository, IOCGenerator, StatisticalCalculatorInterface)
- **`src/soar_lab/application/use_cases/auth_service.py`**: Servicio de autenticación y autorización. Depende de domain/ports (TokenProviderInterface)
- **`src/soar_lab/application/use_cases/backup_service.py`**: Servicio de backup y restauración. Depende de domain/ports (BackupDriver,
 BackupStorageProvider)
- **`src/soar_lab/infrastructure/monitoring/health_service.py`**: Servicio de health checks. Depende de domain/ports (HealthCheckInterface,
 SystemMetricsInterface)
- **`src/soar_lab/domain/services/kpi_analyzer.py`**: Analizador de KPIs y métricas. Depende de domain/ports (StatisticalCalculatorInterface)
- **`src/soar_lab/application/use_cases/test_service.py`**: Servicio de ejecución de pruebas. Depende de domain/ports (CacheInterface, TestRunner,
 TestResultParserInterface)
- **`scripts/setup/generate_secrets.py`**: Generador de secretos y claves. Depende de domain/ports (FileSystemInterface)

**Dependencias:**

- Los servicios dependen correctamente de domain/ports/ para interfaces (no de infrastructure directamente)
- Esto es consistente con el patrón hexagonal
- Sin embargo, la inyección de dependencias no está completamente implementada en toda la aplicación

### Flujos principales

### Pipeline de Procesamiento de Alertas

```text
Fuentes de Alertas → API de Ingestión → Validación → Enriquecimiento → Scoring → Almacenamiento → Análisis → Respuesta
```

1. **Ingestión**: Múltiples fuentes de alertas (SIEM, EDR, APIs personalizadas)
2. **Validación**: Validación de esquema y normalización de datos
3. **Enriquecimiento**: Extracción de IoCs, búsqueda de inteligencia de amenazas
4. **Scoring**: Evaluación automatizada de severidad
5. **Almacenamiento**: Almacenamiento persistente en TheHive/OpenSearch
6. **Análisis**: Reconocimiento de patrones y detección de anomalías
7. **Respuesta**: Ejecución automatizada de playbooks

### Flujo de Respuesta

```text
Detección de Alerta → Triage → Investigación → Contención → Erradicación → Recuperación → Reporte
```

### Real vs. Simulado en la Respuesta

| Fase | Estado | Evidencia / Notas |
| ------ | -------- | ------------------- |
| Detección | Real | Agentes y manager levantados en Docker; alertas generadas por simulador o agente real |
| Ingesta Webhook (Shuffle) | Real | `init_shuffle_webhook.py` crea workflow y webhook en Shuffle |
| Triage (Shuffle) | Real | Reglas del workflow evalúan severidad y contexto |
| Enriquecimiento (Cortex/MISP) | Real | Analyzers y búsquedas en MISP ejecutados en contenedores |
| Creación de caso (TheHive) | Real | Caso, observables y tareas creados por API |
| Contención de endpoint | Simulado | `notify.sh` / acciones de contención notifican pero no aíslan la red real; requiere agente EDR real para acción real |
| Erradicación/Recuperación | Simulado | Scripts de notificación y métricas; no se eliminan amenazas reales |
| Métricas (MTTR/KPIs) | Real | Cálculo e indexación en `soar-metrics` y Grafana |

> Ver también [sección 3.9 Seguridad](security-architecture.md#seguridad) para la matriz de controles de seguridad.

### Integraciones Externas

1. **Herramientas de Seguridad**
  - Sistemas SIEM (Splunk, ELK)
  - Soluciones EDR (CrowdStrike, SentinelOne)
  - Plataformas de inteligencia de amenazas
  - Escáners de vulnerabilidades

2. **Sistemas de Comunicación**
  - Notificaciones por email
  - Integración Slack/Teams
  - Alertas SMS
  - Callbacks de webhook

3. **Infraestructura**
  - Proveedores cloud (AWS, Azure, GCP)
  - Orquestación de contenedores (Kubernetes)
  - Plataformas de logging (Splunk, ELK)

### Patrones de Integración

1. **Integración basada en API**
  - APIs RESTful
  - Interfaces GraphQL
  - Suscripciones de webhook
  - Arquitectura event-driven

2. **Integración basada en Mensajes**
  - Colas RabbitMQ
  - Streams Apache Kafka
  - Redis pub/sub
  - Event sourcing

3. **Integración basada en Archivos**
  - Importaciones CSV/JSON
  - Parsing de archivos de log
  - Sincronización de configuración
  - Operaciones de backup/restore

### Diagramas de Secuencia de Integración

**Flujo de Alerta SIEM → Shuffle → TheHive → Cortex:**

```mermaid
sequenceDiagram
 participant SIEM as SIEM Simulado
 participant Shuffle as Shuffle Webhook
 participant Backend as Shuffle Backend
 participant TheHive as TheHive API
 participant Cortex as Cortex API
 participant OS as OpenSearch
 participant ES as Elasticsearch

 SIEM->>Shuffle: POST /api/v1/hooks/webhook (alert)
 Shuffle->>Backend: Reenvía alerta
 Backend->>OS: Valida y almacena alerta
 Backend->>TheHive: POST /api/v1/case (crear caso)
 Note over TheHive: almacenamiento embebido (JanusGraph/Lucene)
 Backend->>Cortex: POST /api/analyzer/run (analyzers)
 Cortex->>ES: Consulta IoCs
 Cortex-->>Backend: Resultados de análisis
 Backend->>TheHive: PATCH /api/v1/case (actualizar con IoCs)
 Backend-->>SIEM: Confirmación de procesamiento
```

**Flujo de Respuesta Automatizada:**

```mermaid
sequenceDiagram
 participant Shuffle as Shuffle Orborus
 participant TheHive as TheHive
 participant Cortex as Cortex
 participant Scripts as Scripts de Contención

 Shuffle->>TheHive: Consulta caso y observables
 TheHive-->>Shuffle: Datos del caso
 Shuffle->>Cortex: Ejecuta analyzers en IoCs
 Cortex-->>Shuffle: Resultados (score, verdict)
 alt Score ≥ 80 or verdict malicioso
 Shuffle->>Scripts: Ejecuta contención simulada
 Scripts-->>Shuffle: Notificación de aislamiento
 Shuffle->>TheHive: Marca como "contención activada"
 else Score < 80 and verdict benigno
 Shuffle->>TheHive: Marca como "benigno"
 end
 Shuffle-->>TheHive: Actualización final del caso
```

### Redes, puertos y dependencias

### Servicios, Puertos y Redes

| Servicio | Imagen | Puerto host→contenedor | Redes |
| -------------------- | ------------------------------------------------------- | --------------------------------------- | ----------------------- |
| `nginx` | nginx:1.25-alpine | `80:80`, `443:443` | soar_net, logging_net |
| `thehive` | strangebee/thehive:5.7.8-1 | `${THEHIVE_HTTP_PORT:-8100}:9000` | soar_net |
| `cortex` | build `infra/docker/images/cortex/Dockerfile` (FROM `thehiveproject/cortex:3.2.0-1`) | `${CORTEX_HTTP_PORT:-8101}:9001` | soar_net |
| `shuffle-backend` | ghcr.io/shuffle/shuffle-backend:2.2.1 | `${SHUFFLE_API_PORT:-5001}:5001` | soar_net |
| `shuffle-frontend` | ghcr.io/shuffle/shuffle-frontend:2.2.1 | `${SHUFFLE_UI_PORT:-8081}:80` | soar_net |
| `orborus` | build `infra/docker/images/orborus/Dockerfile` (tag `ghcr.io/shuffle/shuffle-orborus:2.2.1-patched`) | — (interno) | soar_net |
| `elasticsearch` | docker.elastic.co/elasticsearch/elasticsearch:7.10.2 | `${ELASTICSEARCH_PORT:-8200}:9200` | soar_net, ti_net |
| `opensearch` | opensearchproject/opensearch:2.10.0 | `${OPENSEARCH_PORT:-8201}:9200` | soar_net |
| `opensearch-dashboards` | opensearchproject/opensearch-dashboards:2.10.0 | `${OPENSEARCH_DASHBOARDS_PORT:-8202}:5601` | soar_net |
| `redis` | redis:7-alpine | `${REDIS_PORT:-6379}:6379` | soar_net, ti_net |
| `misp` | ghcr.io/misp/misp-docker/misp-core:v2.5.44 | `${MISP_PORT:-8083}:80` | soar_net |
| `misp-db` | mariadb:10.11 | — (interno) | soar_net |
| `misp-modules` | ghcr.io/misp/misp-docker/misp-modules:v3.0.9 | — (interno) | soar_net |
| `api` | build: apps/api/Dockerfile | `${API_PORT:-8000}:8000` | soar_net, ti_net |
| `web-management` | build: apps/web-management/Dockerfile | `8085:80` | soar_net |
| `docs-site` | build: apps/docs-site/Dockerfile | `${DOCS_PORT:-8086}:8080` | soar_net |
| `loki` | grafana/loki:2.9.10 | — (interno) | logging_net |
| `promtail` | grafana/promtail:2.9.9 | — (interno) | logging_net |
| `s3` | chrislusf/seaweedfs:4.53 | — (interno, S3 :8333) | logging_net |
| `s3-vol2` | chrislusf/seaweedfs:4.53 | — (interno, volume rack2) | logging_net |
| `s3-init` | chrislusf/seaweedfs:4.53 | one-shot (buckets) | logging_net |
| `grafana` | grafana/grafana:10.3.4 | `${GRAFANA_PORT:-8084}:3000` | logging_net, soar_net |
| `grafana` (TLS vía nginx) | — | `127.0.0.1:${GRAFANA_TLS_PORT:-8444}:8444` | soar_net, logging_net |
| `grafana-db` | postgres:14-alpine | — (interno) | logging_net |

### Redes Docker

| Red | Driver | Subred | Propósito |
| --------------- | ------------------- | ----------------- | ----------------------------------------------------------------------------------- |
| `soar_net` | bridge | `10.100.0.0/16` | Red interna principal — todos los servicios SOAR |
| `ti_net` | bridge (internal) | `172.22.0.0/16` | Red de Threat Intelligence — Elasticsearch, Redis, API, Shuffle backend/frontend (sin acceso externo) |
| `logging_net` | bridge | `172.23.0.0/16` | Red de logging — Loki, Promtail, Grafana |

> ⚠️ **Windows/Hyper-V**: rangos de puertos 2976–3075, 5600–5699 y 55000–55099 están excluidos por reservas de Hyper-V. Los puertos
> del stack están configurados fuera de esos rangos (ver `.env.full`).

### Volúmenes Persistentes

| Volumen | Servicio | Contenido persistido |
| --------------------------- | ----------------- | ------------------------------------------------------------------ |
| `thehive_files` | thehive | Ficheros adjuntos a casos e incidentes |
| `cortex_data` | cortex | Configuración y datos de analyzers |
| `es_data` | elasticsearch | Índices y datos de búsqueda (TheHive, Cortex, métricas del Lab API) |
| `opensearch_data` | opensearch | Índices y datos de Shuffle (backend del orquestador) |
| `redis_data` | redis | Persistencia de sesiones y caché de Shuffle |
| `shuffle_apps` | shuffle-backend | Apps y workflows de Shuffle |
| `shuffle_files` | shuffle-backend | Ficheros subidos al orquestador |
| `misp_files` | misp | Eventos e IoCs de MISP |
| `misp_db` | misp-db | Base de datos MariaDB de MISP |
| `misp_configs` | misp | Configuración de MISP |
| `misp_logs` | misp | Logs de aplicación de MISP |
| `nginx_logs` | nginx | Logs de acceso y error del proxy |
| `loki_data` | loki | Índice boltdb-shipper/WAL (chunks van a S3 — GRAF-D5) |
| `tempo_data` | tempo | WAL local de Tempo (bloques van a S3 — GRAF-D5) |
| `prometheus_data` | prometheus | TSDB de métricas |
| `s3_data` | s3 (SeaweedFS) | Object storage S3: chunks de Loki + bloques de Tempo (rack1) |
| `s3_vol2_data` | s3-vol2 (SeaweedFS) | Réplica 010 de los volúmenes S3 (rack2) |
| `grafana_data` | grafana | Configuración y dashboards de Grafana |
| `grafana_db_data` | grafana-db | Base de datos PostgreSQL de Grafana |

> **Named volumes (GRAF-D6, 2026-11-09)**: los volúmenes de datos del stack
> de observabilidad (`es_data`, `loki_data`, `tempo_data`, `prometheus_data`,
> `grafana_data`, `grafana_db_data`, `s3_data`, `s3_vol2_data`,
> `opensearch_data`) son named volumes reales de
> Docker (ext4 del VHDX), no bind-mounts de `runtime/data/`. Beneficios: IO
> 10-50× más rápido que el filesystem compartido de Windows, y los exporters
> de disco miden el disco Docker (no el host C:). Los bind dirs históricos
> se archivaron a `runtime/backups/legacy/*.tar.gz`
> (`scripts/maintenance/archive_legacy_data.py`).
> Procedimiento de migración: docs/20 RB-10.

### Stack Tecnológico

**Tecnologías principales**

- **Backend**: Python 3.11, FastAPI (`src/soar_lab/interfaces/api/main.py`)
- **Frontend**: HTML/JS estático (Web Management), React (Shuffle)
- **Orquestación SOAR**: Shuffle (`ghcr.io/shuffle/shuffle-backend`, `-frontend`, `-orborus` 2.2.1)
- **Gestión de casos**: TheHive 5.7.8-1 + Cortex 3.2.0-1
- **Inteligencia de amenazas**: MISP 2.5.44 (`ghcr.io/misp/misp-docker/misp-core`)
- **Búsqueda e índices**: Elasticsearch 7.10.2
- **Caché**: Redis 7
- **Proxy inverso / TLS**: Nginx 1.25
- **Documentación**: Docusaurus 3 (`apps/docs-site`)
- **Contenerización**: Docker Compose 2

**Tecnologías de seguridad**

- **Autenticación**: JWT con `PyJWT`, algoritmo `HS256`
- **Cifrado en tránsito**: TLS 1.2/1.3 vía Nginx (borde) + TLS interno en el stack de observabilidad (Loki/Tempo/Prometheus/Grafana con certs de la CA del lab — GRAF-D10, RB-13)
- **Escaneo de vulnerabilidades**: Trivy en CI (`.github/workflows/ci.yml`, job `security-scan`)
- **Gestión de secretos**: Variables de entorno `.env.full`; generación mediante `soar-lab generate-secrets`

**Herramientas de desarrollo**

- **Control de versiones**: Git, GitHub
- **CI/CD**: GitHub Actions
- **Pruebas**: pytest (unit, integration, atomic, e2e, contracts, security, performance)
- **Documentación**: Docusaurus (portal oficial); Swagger/OpenAPI como fuente de contratos HTTP

### Diagramas y tablas de apoyo

### Diagrama de Arquitectura de Capas

El diagrama de arquitectura de alto nivel presentado en la sección 3.1 muestra la organización en capas del sistema,
desde la capa de acceso hasta la capa de datos e infraestructura.

### Zonas de Seguridad

El diagrama de zonas de seguridad presentado en la sección 3.1 muestra la segmentación de red en cuatro zonas
principales: DMZ, Aplicación, Datos y Gestión.

### Matriz de estado funcional por componente

| Componente / Capacidad | Estado | Evidencia / Notas |
| ------------------------ | -------- | --------------------- |
| Nginx (proxy inverso + TLS) | Parcial | Termina TLS en `<https://soar.local`>; no incluye WAF ni rate limiting avanzado |
| Lab API (FastAPI) | Implementado | Endpoints de auth, analytics, backups, tests y proxy SOAR en `src/soar_lab/interfaces/api/main.py` |
| Shuffle (workflows + webhook) | Implementado | Contenedores `shuffle-frontend`, `shuffle-backend`, `orborus`; workflow creado por `init_shuffle_webhook.py` |
| TheHive | Implementado | Gestión de casos vía API en `soar_thehive:9000`; conexión con Cortex |
| Cortex | Implementado | Analyzers ejecutados en contenedor; conexión con TheHive y MISP |
| MISP | Implementado | Servicio `misp` en Docker; enriquecimiento de IoCs |
| Elasticsearch | Implementado | `elasticsearch:9200`; backend para TheHive, Cortex, métricas `soar-metrics` |
| OpenSearch | Implementado | `opensearch:9200`; backend para Shuffle (orquestador) |
| Redis | Implementado | Sesiones/caché de Shuffle |
| Grafana + Loki + Promtail | Implementado | Dashboards en `:8084`; logs centralizados; plugin ES instalado |
| Web Management | Implementado | SPA en `:8085` |
| Network Watcher | Implementado | Reconecta workers de Shuffle a `soar_net` |
| Tenzir Node | Parcial / No verificado | Desplegado en `docker-compose.core.yml` pero pipeline no integrado en playbooks activos |
| Autenticación JWT | Implementado | Firma `HS256`; secret en `.env.full`; endpoints `/auth/login` y `/auth/verify` |
| Autenticación MFA | Planificado | No hay implementación operativa |
| Single Sign-On (SSO/SAML/OIDC) | Planificado | No implementado |
| WAF | No verificado / Planificado | Nginx no está configurado como WAF |
| DMZ / segmentación de red real | Simulado | Diagramas conceptuales; contenedores comparten Docker networks |
| Contención de endpoints | Simulado | Acciones de contención son notificaciones/logs; no aísla endpoints reales sin agente EDR |
| Erradicación / recuperación automatizada | Simulado | Backups y métricas reales; la erradicación real no se ejecuta |
| Cifrado en tránsito (TLS) | Parcial | TLS en Nginx, observabilidad interna (Loki/Tempo/Prometheus/Grafana) y MISP/OpenSearch edge; residual en claro: OTLP gRPC, ES/OS, api:8000 (RB-13) |
| Cifrado en reposo | Parcial / No verificado | Depende de configuración de Elasticsearch/OpenSearch |