---
id: DOC-HEXAGONAL
title: "Lógica pura de dominio"
description: "El paquete `soar_lab` sigue una arquitectura hexagonal: el dominio define puertos, la aplicación orquesta casos de uso,"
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
related: [DOC-02-ARCHITECTURE, DOC-SYSTEM-OVERVIEW, DOC-COMPONENTS, DOC-CODE-STRUCTURE, DOC-DOCKER-ARCHITECTURE, DOC-SEARCH-ENGINES, DOC-SECURITY-ARCHITECTURE, DOC-VERSION-MATRIX]
tags: [explanation, general, architecture]
---

## Índice

- [Arquitectura hexagonal](#arquitectura-hexagonal)
  - [Capas principales](#capas-principales)
  - [Diagrama de arquitectura hexagonal](#diagrama-de-arquitectura-hexagonal)
  - [Dominio](#dominio)
  - [Aplicación](#aplicación)
  - [Puerto → adaptador → implementación](#puerto--adaptador--implementación)
  - [Ejemplo real de flujo: recepción y contención de una alerta](#ejemplo-real-de-flujo-recepción-y-contención-de-una-alerta)
  - [Convenciones de importación](#convenciones-de-importación)
  - [Notas de migración](#notas-de-migración)

## Arquitectura hexagonal

El paquete `soar_lab` sigue una arquitectura hexagonal: el dominio define puertos, la aplicación orquesta casos de uso,
y la infraestructura e interfaces implementan los adaptadores.

### Capas principales

| Capa | Ubicación | Responsabilidad |
| ------ | ----------- | ---------------- |
| **Dominio** | `src/soar_lab/domain/` | Entidades, value objects, reglas puras y contratos de puertos (`ports/`) |
| **Aplicación** | `src/soar_lab/application/` | Casos de uso, coordinación de adaptadores y DTOs |
| **Infraestructura** | `src/soar_lab/infrastructure/` | Implementaciones de puertos: clientes externos, persistencia, mensajería, monitoreo |
| **Interfaces** | `src/soar_lab/interfaces/` | Puntos de entrada: API REST FastAPI y CLI |
| **Scripts** | `scripts/` | Setup, mantenimiento y depuración (no son runtime) |
| **Soporte / utilidades** | `src/soar_lab/{auth,common,config,data,db,logging,resilience,security,validation,simulator}` | Paquetes de soporte: autenticación/RBAC, excepciones compartidas, configuración, datos, BD, logging estructurado, resiliencia, validaciones, sanitización y simulador. La lógica de negocio pura permanece en `domain/`. |

> **Nota:** El entrypoint `soar-lab` y la imagen Docker usan `src/soar_lab/interfaces/api/` directamente (no hay paquete `src/soar_lab/api/` separado). `composition.py` expone `create_app` y `CompositionRoot`; `main.py` expone la app FastAPI; `cli.py` expone el CLI.

### Diagrama de arquitectura hexagonal

```mermaid
flowchart TD
 subgraph Entrada["Adaptadores de entrada"]
 F[FastAPI routes<br/>src/soar_lab/interfaces/api/main.py]
 C[CLI soar-lab<br/>src/soar_lab/interfaces/api/cli.py]
 W[Web Management SPA<br/>apps/web-management/]
 end

 subgraph Aplicación["Capa de aplicación"]
 AS[AuthService]
 BS[BackupService]
 ANS[AnalyticsService]
 end

 subgraph Dominio["Capa de dominio"]
 PORTS[Puertos: AlertRepository<br/>BackupDriver, TokenProvider<br/>SystemMetricsInterface...]
 ALERT[Alert / IOC]
 KPI[KPIAnalyzer]
 IOC[SimulatedIOCGenerator]
 end

 subgraph Salida["Adaptadores de salida"]
 SQLITE[SqliteAlertRepository]
 TAR[TarBackupDriver]
 JWT[JWTTokenProvider]
 HTTP[HTTPClient → Shuffle/TheHive/Cortex/MISP/ES]
 end

 F -->|/auth/login| AS
 F -->|/backup/create| BS
 F -->|/analytics/kpis| ANS
 C --> AS
 W --> F
 AS -->|TokenProviderInterface| JWT
 BS -->|BackupDriver| TAR
 ANS -->|AlertRepository| SQLITE
 ANS -->|SystemMetricsInterface| HTTP
 KPI -->|StatisticalCalculatorInterface| STAT[StatisticalCalculator]
```

### Dominio

Entidades y value objects (`src/soar_lab/domain/models.py`):

- `Alert`: entidad principal de alerta de seguridad (`alert_id`, `hostname`, `src_ip`, `severity`, `iocs`, ...).
- `Case`: entidad de caso de incidente (`case_id`, `title`, `severity`, `tags`, `tlp`, `alerts`, ...).
- `IOC`: indicador de compromiso con tipo, valor, confianza y tags.
- `AlertSeverity` / `AlertStatus`: enumeraciones de severidad y estado.

Servicios de dominio puros (`src/soar_lab/domain/services/`):

- `KPIAnalyzer`: cálculo de MTTR, percentiles, health score y KPIs agregados.
- `SimulatedIOCGenerator`: generación de IOCs sintéticos (hash, IP, dominio, URL).
- `StatisticalCalculator`: operaciones estadísticas usadas por `KPIAnalyzer`.

Puertos (`src/soar_lab/domain/ports/`): `AlertRepository`, `IocRepository`, `MetricRepository`, `CaseRepository`, `BackupRepository`, `TestResultRepository`, `ChecksumService`, `StorageProvider`, `BackupDriver`, `TokenProviderInterface`, `SystemMetricsInterface`, `FileSystemInterface`, `LogReader`, `LogParser`, `KPIFormatter`, `StatisticalCalculatorInterface`.

### Aplicación

Casos de uso (`src/soar_lab/application/use_cases/`):

- `AuthService`: autenticación, verificación de credenciales (`WEB_UI_USER`/`WEB_UI_PASSWORD`) y creación/validación de JWT a través de `TokenProviderInterface`.
- `BackupService`: creación, listado y restauración de backups `.tar.gz` usando `BackupDriver` y `BackupStorageProvider`.
- `AnalyticsService`: recopilación de métricas del sistema, KPIs y estadísticas, orquestando `KPIAnalyzer`, repositorios y lectores de logs.
- `AggregatedKpisUseCase`: obtención de KPIs agregados desde Elasticsearch.
- `NodeTimingsUseCase`: obtención de timings por nodo de ejecuciones de workflow desde Elasticsearch/OpenSearch.
- `NodeTimingExtractor`: extracción de métricas de timing por nodo desde Shuffle (OpenSearch) para dashboards y análisis.

### Puerto → adaptador → implementación

### Ejemplo real de flujo: recepción y contención de una alerta

> **Nota**: el ingreso de alertas no pasa por la Lab API. El `main.py` de FastAPI expone métricas, estado y orquestación de casos; la ingestión real ocurre a través del webhook de Shuffle generado por `init_shuffle_webhook.py`.

```text
[src/soar_lab/simulator/simulate_alerts.py] genera alerta (dict JSON)
 │
 ▼
[infrastructure/messaging/send_alert.py] POST al webhook de Shuffle
 │
 ▼
[Shuffle workflow] recibe la alerta y ejecuta el workflow de respuesta
 │
 ▼
[infrastructure/integrations/thehive/client.py] crea caso en TheHive
 │
 ▼
[infrastructure/integrations/cortex/client.py] ejecuta analyzers
 │
 ▼
[infrastructure/integrations/misp/client.py] enriquece IoCs
 │
 ▼
[Shuffle workflow] ejecuta lógica de decisión y contención simulada
 │
 ▼
[infrastructure/integrations/thehive/client.py] actualiza caso con resultado
 │
 ▼
[domain/services/kpi_analyzer.py] calcula MTTR
 │
 ▼
[Shuffle workflow] indexa métricas KPI en Elasticsearch (`soar-metrics`)
```

### Convenciones de importación

```python
# Lógica pura de dominio
from soar_lab.domain.services.ioc_generator import SimulatedIOCGenerator
from soar_lab.domain.services.kpi_analyzer import KPIAnalyzer

# Puertos e interfaces del dominio
from soar_lab.domain.ports import BackupDriver, AlertRepository

# Adaptadores de infraestructura
from soar_lab.infrastructure.integrations.shuffle.client import ShuffleClient
from soar_lab.infrastructure.http_alert_sender import HTTPAlertSender
from soar_lab.infrastructure.jwt_token_provider import JWTTokenProvider
from soar_lab.infrastructure.persistence.sqlite_alert_repository import SqliteAlertRepository

# Casos de uso
from soar_lab.application.use_cases.backup_service import BackupService

# Interfaces (API/CLI)
from soar_lab.interfaces.api.composition import create_app
```

### Notas de migración

- `api/` quedó en `src/soar_lab/interfaces/api/`.
- `integrations/` se reubicó en `src/soar_lab/infrastructure/integrations/`.
- `services/` se dividió en `application/use_cases/` (orquestación) y `domain/services/` (lógica pura).
- `infrastructure/setup/` se movió a `scripts/setup/`; la carpeta `infrastructure/scripts/` se
 considera legacy y no forma parte del runtime.
- `exceptions.py` centralizado en `src/soar_lab/common/exceptions.py`.