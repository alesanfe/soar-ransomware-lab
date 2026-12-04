---
id: DOC-OVERVIEW-ENDPOINTS
title: "API Overview & Main Endpoints"
description: "La fuente de verdad de los contratos de la API es el archivo `openapi.json`"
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
related: [DOC-04-OPERATIONS, DOC-01-GETTING-STARTED, DOC-03-API-AND-INTEGRATIONS, DOC-CONTRACTS, DOC-AUTH, DOC-INTEGRATIONS, DOC-INDEX, DOC-19-THREAT-MODEL-STRIDE]
tags: [explanation, general, api]
---

## Índice

- [Visión general de la API](#visión-general-de-la-api)
  - [Información general](#información-general)
  - [Autenticación](#autenticación)
  - [Endpoints](#endpoints)
  - [Notas](#notas)
  - [Servicios externos](#servicios-externos)
  - [Alcance](#alcance)
  - [Validación](#validación)
  - [Referencias](#referencias)
- [Endpoints principales](#endpoints-principales)

## Visión general de la API

La fuente de verdad de los contratos de la API es el archivo `openapi.json`
generado automáticamente por FastAPI.

- **OpenAPI**: [`docs/assets/references/openapi.json`](assets/references/openapi.json)
- **Swagger UI** (en ejecución): `<http://localhost:8000/docs`> o `<https://soar.local/api/docs`>
- **ReDoc** (en ejecución): `<http://localhost:8000/redoc`>

El spec publicado declara además las respuestas que pueden producir los
middlewares y dependencias (`429` rate-limit en toda operación, `400`/`404`
en operaciones con parámetros, `502` en rutas proxy `/soar/*`, `503` en
rutas dependientes de datastores `/soar/*` y `/analytics/*`). Esto hace el
contrato verificable por fuzzing: `tests/integration/test_schemathesis_fuzz.py`
(Schemathesis + Hypothesis, modo positivo, 52 operaciones GET, throttle
cliente bajo el presupuesto de rate-limit) — ejecución dentro del
contenedor con `-m requires_docker`.

### Información general

- **Título**: SOAR Lab Management API
- **Versión**: 1.0.0
- **Descripción**: REST API for SOAR Ransomware Lab Management
- **Base URL**: `<http://localhost:8000`> / `<https://soar.local/api/`>
- **Autenticación**: JWT Bearer (`Authorization: Bearer <token>`)

### Autenticación

Obtén un token con el endpoint `POST /auth/login`:

```bash
TOKEN=$(curl -s -X POST <http://localhost:8000/auth/login> \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"<WEB_UI_PASSWORD>"}' | jq -r '.token')
```

Usa el token en siguientes peticiones:

```bash
curl -H "Authorization: Bearer $TOKEN" <http://localhost:8000/health>
```

### Endpoints

| Método | Ruta | Resumen | Tags |
| ------ | ---- | ------- | ---- |
| `GET` | `/` | Root |  |
| `GET` | `/.well-known/jwks.json` | Jwks |  |
| `GET` | `/analytics/attack-coverage` | Get Attack Coverage |  |
| `GET` | `/analytics/experiment/compare` | Compare Experiments |  |
| `GET` | `/analytics/incident-report/{alert_id}` | Get Incident Report |  |
| `GET` | `/analytics/kpis` | Get Kpis |  |
| `GET` | `/analytics/kpis/aggregated` | Get Aggregated Kpis |  |
| `GET` | `/analytics/metrics` | Get Metrics |  |
| `GET` | `/analytics/node-timings` | Get Node Timings |  |
| `GET` | `/analytics/sigma/matches` | Get Sigma Matches |  |
| `GET` | `/analytics/slo` | Get Slo Compliance |  |
| `POST` | `/api/v1/alerts` | Admit an alert for asynchronous processing | ingest |
| `GET` | `/api/v1/alerts/aggregations` | Alert aggregations for ops dashboards | ingest |
| `POST` | `/api/v1/alerts/callback` | CONTRACT-004: workflow verdict callback (callback scope + HMAC) | ingest |
| `POST` | `/api/v1/alerts/grafana` | Receive Grafana alert notifications (Alertmanager webhook) | observability |
| `GET` | `/api/v1/alerts/search` | Search the soar-alerts index | ingest |
| `POST` | `/api/v1/alerts/simulate` | Generate a synthetic alert and admit it | ingest |
| `GET` | `/api/v1/alerts/{admission_id}` | Admission status for an alert | ingest |
| `GET` | `/api/v1/alerts/{alert_id}/timeline` | Per-alert processing timeline | ingest |
| `GET` | `/api/v1/analytics/anomalies` | Alert Anomalies | ops |
| `GET` | `/api/v1/analytics/saturation` | Saturation Forecast | ops |
| `GET` | `/api/v1/audit` | AUTH-004: bounded auth/RBAC audit trail (admin only) | ingest |
| `GET` | `/api/v1/audit/export` | O1.8: signed audit export — events + RS256 signature (admin only) | ingest |
| `POST` | `/api/v1/auth/grants` | Grant Create | ops |
| `GET` | `/api/v1/auth/grants` | Grant List | ops |
| `DELETE` | `/api/v1/auth/grants/{sub}/{grant_id}` | Grant Revoke | ops |
| `GET` | `/api/v1/auth/permissions-matrix` | Permissions Matrix | ops |
| `GET` | `/api/v1/auth/sessions` | List Sessions |  |
| `GET` | `/api/v1/auth/users` | List Users |  |
| `POST` | `/api/v1/auth/users` | Create User |  |
| `POST` | `/api/v1/auth/users/{username}/status` | Set User Status |  |
| `POST` | `/api/v1/cache/ioc` | Cache Ioc Endpoint |  |
| `POST` | `/api/v1/cache/lock` | Cache Lock Endpoint |  |
| `POST` | `/api/v1/cache/lock/release` | Cache Lock Release Endpoint |  |
| `GET` | `/api/v1/config` | BL-CFG: effective runtime configuration, secrets redacted (admin only) | ingest |
| `GET` | `/api/v1/config/certs` | S1.5: lab certificate expiry monitor (admin only) | ingest |
| `POST` | `/api/v1/contain` | Contain Endpoint |  |
| `GET` | `/api/v1/contain/approvals` | List Pending Approvals |  |
| `POST` | `/api/v1/contain/{approval_id}/approve` | Approve Containment |  |
| `POST` | `/api/v1/contain/{approval_id}/reject` | Reject Containment |  |
| `GET` | `/api/v1/decisions/compare` | Decisions Compare | ops |
| `GET` | `/api/v1/queue/dlq` | List dead-lettered admission entries | ingest |
| `DELETE` | `/api/v1/queue/dlq` | Purge the admission dead-letter queue | ingest |
| `GET` | `/api/v1/queue/dlq/diagnose` | Dlq Diagnose | ops |
| `POST` | `/api/v1/queue/dlq/forward` | Dlq Forward | ops |
| `POST` | `/api/v1/queue/dlq/import` | Dlq Import | ops |
| `POST` | `/api/v1/queue/dlq/redrive` | Redrive a dead-lettered entry back to the admission stream | ingest |
| `POST` | `/api/v1/queue/dlq/redrive-later` | Dlq Redrive Later | ops |
| `GET` | `/api/v1/queue/metrics` | Admission queue metrics (depth, lag, dlq size) | ingest |
| `GET` | `/api/v1/secrets/{name}` | Secret Endpoint |  |
| `POST` | `/api/v1/services/{name}/restart` | Restart Service | ops |
| `GET` | `/api/v1/services/{service_name}/logs` | Service Logs | ops |
| `GET` | `/api/v1/stix/bundle` | Get Stix Bundle |  |
| `GET` | `/api/v1/taxii2/` | TAXII-lite discovery | taxii |
| `GET` | `/api/v1/taxii2/api/` | TAXII-lite API root | taxii |
| `GET` | `/api/v1/taxii2/api/collections/` | List TAXII collections | taxii |
| `GET` | `/api/v1/taxii2/api/collections/{collection_id}/` | Collection metadata | taxii |
| `GET` | `/api/v1/taxii2/api/collections/{collection_id}/manifest/` | Object manifest (TAXII media type) | taxii |
| `GET` | `/api/v1/taxii2/api/collections/{collection_id}/objects/` | STIX objects envelope (TAXII media type) | taxii |
| `POST` | `/api/v1/taxii2/api/collections/{collection_id}/objects/` | Add STIX objects (T1.7) | taxii |
| `GET` | `/api/v1/taxii2/api/status/{status_id}/` | Add-objects status resource (T1.7) | taxii |
| `GET` | `/api/v1/tests/alerts` | Test Run Alerts | ops |
| `POST` | `/api/v1/tests/jobs` | Create Test Job | ops |
| `GET` | `/api/v1/tests/jobs` | List Test Jobs | ops |
| `GET` | `/api/v1/tests/jobs/{job_id}` | Get Test Job | ops |
| `POST` | `/api/v1/tests/jobs/{job_id}/cancel` | Cancel Test Job | ops |
| `GET` | `/api/v1/tests/jobs/{job_id}/export` | Export Job | ops |
| `GET` | `/api/v1/tests/jobs/{job_id}/junit` | Get Test Job Junit | ops |
| `GET` | `/api/v1/tests/jobs/{job_id}/output` | Get Test Job Output | ops |
| `POST` | `/api/v1/tests/jobs/{job_id}/rerun-failed` | Rerun Failed Tests | ops |
| `POST` | `/api/v1/tests/jobs/{job_id}/retry` | Retry Test Job | ops |
| `GET` | `/api/v1/tests/trends` | Test Trends | ops |
| `POST` | `/auth/login` | Login |  |
| `POST` | `/auth/logout` | Logout |  |
| `POST` | `/auth/mfa/disable` | Mfa Disable |  |
| `POST` | `/auth/mfa/enroll` | Mfa Enroll |  |
| `POST` | `/auth/verify` | Verify Auth |  |
| `POST` | `/auth/ws-ticket` | Issue Ws Ticket |  |
| `POST` | `/backup/create` | Create Backup |  |
| `GET` | `/backup/list` | List Backups |  |
| `POST` | `/backup/restore` | Restore Backup |  |
| `POST` | `/backup/retention` | Apply Backup Retention |  |
| `POST` | `/backup/validate` | Validate Backup |  |
| `GET` | `/config/service-links` | Get Service Links |  |
| `POST` | `/frontend/telemetry` | Frontend Telemetry | ops |
| `GET` | `/health` | Health |  |
| `GET` | `/health/live` | Health |  |
| `GET` | `/health/ready` | Readiness |  |
| `GET` | `/services/detail` | Services Detail | ops |
| `GET` | `/services/status` | Get Services Status |  |
| `GET` | `/soar/cortex/analyzers` | Cortex List Analyzers |  |
| `GET` | `/soar/cortex/health` | Cortex Health |  |
| `GET` | `/soar/cortex/jobs` | Cortex List Jobs |  |
| `GET` | `/soar/cortex/jobs/summary` | Cortex Jobs Summary |  |
| `GET` | `/soar/cortex/jobs/{job_id}` | Cortex Get Job |  |
| `GET` | `/soar/cortex/jobs/{job_id}/report` | Cortex Get Job Report |  |
| `GET` | `/soar/elasticsearch/count` | Es Count |  |
| `GET` | `/soar/elasticsearch/health` | Es Health |  |
| `GET` | `/soar/elasticsearch/latest` | Es Latest |  |
| `GET` | `/soar/misp/attributes` | Misp Search Attributes |  |
| `GET` | `/soar/misp/events` | Misp List Events |  |
| `GET` | `/soar/misp/events/{event_id}` | Misp Get Event |  |
| `GET` | `/soar/misp/health` | Misp Health |  |
| `GET` | `/soar/shuffle/decisions` | Shuffle Recent Decisions |  |
| `GET` | `/soar/shuffle/executions/{execution_id}/decision` | Shuffle Execution Decision |  |
| `GET` | `/soar/shuffle/health` | Shuffle Health |  |
| `GET` | `/soar/shuffle/workflows` | Shuffle List Workflows |  |
| `GET` | `/soar/shuffle/workflows/{workflow_id}` | Shuffle Get Workflow |  |
| `GET` | `/soar/shuffle/workflows/{workflow_id}/executions` | Shuffle Get Executions |  |
| `GET` | `/soar/shuffle/workflows/{workflow_id}/executions/{execution_id}` | Shuffle Get Execution |  |
| `GET` | `/soar/status` | Soar Status |  |
| `GET` | `/soar/thehive/cases` | Thehive List Cases |  |
| `GET` | `/soar/thehive/cases/{case_id}` | Thehive Get Case |  |
| `GET` | `/soar/thehive/cases/{case_id}/observables` | Thehive Get Observables |  |
| `GET` | `/soar/thehive/cases/{case_id}/tasks` | Thehive Get Tasks |  |
| `GET` | `/soar/thehive/health` | Thehive Health |  |
| `POST` | `/tests/run` | Run Tests |  |

### Notas

- Todos los endpoints protegidos requieren `Authorization: Bearer <token>`.
- Las respuestas de error usan el esquema HTTP estándar de FastAPI.
- Para detalles de esquemas de petición/respuesta, consulta `openapi.json` o Swagger UI.
- `WebSocket /ws/logs`: endpoint de streaming de logs en tiempo real. No aparece en `openapi.json` porque FastAPI no genera WebSockets en la especificación OpenAPI de forma automática.
- `POST /api/v1/alerts` (PERF-001): admisión asíncrona. Devuelve `202 Accepted` con `{admission_id, status_url}`; un worker reenvía la alerta al webhook de Shuffle con reintentos y DLQ en Redis Streams (`soar:admissions`, `soar:admissions:dlq`). `GET /api/v1/alerts/{admission_id}` expone el ciclo de vida (`queued` → `forwarded`/`dead`). Requiere `REDIS_URL` y `ALERT_INGEST_ENABLED=true` (default); devuelve 503 si la cola no está disponible.

### Servicios externos

> **Fuente canónica:** Los puertos host se documentan en [`docs/04-operations.md`](../04-operations.md).
> La siguiente tabla indica únicamente el **endpoint interno** que usa la API para hablar con cada servicio.

La API del laboratorio actúa como fachada sobre servicios desplegados en Docker:

| Servicio | Contenedor (red `soar_net`) |
| ----------------- | ----------------------------- |
| TheHive | `thehive:9000` |
| Cortex | `cortex:9001` |
| MISP | `misp:80` |
| Shuffle Backend | `shuffle-backend:5001` |
| Elasticsearch | `elasticsearch:9200` (métricas `soar-metrics`) |
| OpenSearch | `opensearch:9200` (backend de Shuffle) |
| Grafana | `grafana:3000` |

Para la configuración de Nginx, DNS local y certificados, ver
[`docs/04-operations.md`](../04-operations.md) y
[`docs/01-getting-started.md`](../01-getting-started.md).

### Alcance

- **Cubre**: endpoints REST de la API SOAR Lab, autenticación JWT, integraciones con servicios externos.
- **Límites**: no cubre la configuración de infraestructura (ver `docs/04-operations.md`), ni los flujos internos de cada integración (ver secciones 3.3 y siguientes de este documento).
- **Dependencias**: FastAPI, Pydantic v2, JWT, servicios Docker (TheHive, Cortex, MISP, Shuffle, Elasticsearch).

### Validación

- **Verificación**: ejecutar `make health` para verificar que todos los servicios están activos.
- **Criterios de aceptación**: la API responde en `/health` con status 200, todos los endpoints documentados en `openapi.json` responden.
- **Evidencias**: el archivo `docs/assets/references/openapi.json` es generado automáticamente por FastAPI y contiene la especificación completa.

### Referencias

- [OpenAPI Specification](assets/references/openapi.json)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [Guía de inicio rápido](../01-getting-started.md)
- [Guía de infraestructura](../04-operations.md)

## Endpoints principales

Ver [sección 3.1](#visión-general-de-la-api) para la tabla completa de endpoints, autenticación y servicios externos.