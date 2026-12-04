---
id: DOC-CONTRACTS
title: "Integration Contracts"
description: "Este documento detalla las APIs utilizadas en el SOAR Ransomware Lab, especificando cuáles son reales (contenedores"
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
related: [DOC-03-API-AND-INTEGRATIONS, DOC-OVERVIEW-ENDPOINTS, DOC-AUTH, DOC-INTEGRATIONS, DOC-UNIT-INTEGRATION]
tags: [explanation, general, api]
---

## Índice

- [Contratos de integración](#contratos-de-integración)
  - [Especificación de APIs](#especificación-de-apis)
    - [Clasificación de APIs](#clasificación-de-apis)
    - [APIs reales](#apis-reales)
    - [APIs simuladas](#apis-simuladas)
    - [Endpoints principales (detalle)](#endpoints-principales-detalle)
    - [Resumen de variables de entorno por API](#resumen-de-variables-de-entorno-por-api)
    - [Modelos de datos](#modelos-de-datos)

## Contratos de integración

Este documento detalla las APIs utilizadas en el SOAR Ransomware Lab, especificando cuáles son reales (contenedores
Docker activos) y cuáles son simuladas (`src/soar_lab/simulator/`), con endpoints, autenticación por variables de entorno, payloads
de ejemplo y límites de uso.

Este documento cubre:

- Clasificación de APIs (reales vs simuladas)
- Especificación detallada de endpoints de cada API
- Métodos de autenticación y variables de entorno
- Payloads de ejemplo para cada endpoint
- Límites de uso y configuración de rate limiting
- Scripts de simulación para APIs no HTTP

Este documento no cubre:

- Implementación interna de cada API (ver documentación oficial de cada componente)
- Estrategias de seguridad detalladas (ver docs/02-architecture.md)
- Estrategia de Docker (ver docs/02-architecture.md)
- Planificación del proyecto (ver docs/06-project-management.md)

Este documento depende de:

- Documentación oficial de TheHive API
- Documentación oficial de Cortex API
- Documentación oficial de Shuffle API
- Documentación oficial de FastAPI
- Documentación oficial de MISP API
- Archivo de configuración .env.full

### Especificación de APIs

#### Clasificación de APIs

| API | Tipo | Servicio | Puerto host / Proxy |
| ----------------------------- | -------------- | --------------------------------------- | ---------------------------------- |
| **TheHive** | ✅ Real | Gestión de casos e incidentes | `8100` / `/thehive/` |
| **Cortex** | ✅ Real | Análisis de IoCs (analyzers) | `8101` / `/cortex/` |
| **Shuffle UI** | ✅ Real | Interfaz del orquestador SOAR | `8081` (directo, no Nginx) |
| **Shuffle Backend API** | ✅ Real | API del motor de Shuffle (y webhooks) | `5001` / `/shuffle-api/` |
| **Lab API** | ✅ Real | FastAPI de gestión del laboratorio | `8000` / `/api/` |
| **MISP** | ✅ Real | Inteligencia de amenazas | `8083` (directo, no Nginx) |
| **Elasticsearch** | ✅ Real | Motor de búsqueda / métricas | `8200` (no expuesto) |
| **EDR / Contención** | ⚙️ Simulado* | Contención de endpoints vía scripts | — |
| **Firewall** | 🔲 Simulado | Bloqueo de IPs vía scripts | — |

> *La contención de endpoints (aislamiento de red, bloqueo de cuentas, terminación de procesos) se simula en el
laboratorio. El sistema rastrea estados (`pending`, `executed`, `failed`) pero no ejecuta acciones destructivas reales.
La generación de alertas de prueba se realiza con `src/soar_lab/simulator/simulate_alerts.py`.

#### APIs reales

**TheHive API:**

- Gestión de casos e incidentes
- Autenticación vía API key Bearer token
- Endpoints para creación, actualización y consulta de casos
- Gestión de observables y artefactos

**Cortex API:**

- Análisis de IoCs mediante analyzers
- Ejecución de analyzers offline y online
- Consulta de estado y resultados de jobs
- Configuración de límites de concurrencia

**Shuffle Webhook:**

- Disparo de workflows mediante webhooks
- Autenticación vía Bearer token
- Rate limiting configurado
- Payload de alerta estructurado

**Lab API (FastAPI):**

- Gestión del laboratorio
- Autenticación JWT
- Endpoints para health checks, métricas, tests y backups
- WebSocket para streaming de logs

#### APIs simuladas

**SIEM Simulado :**

- Generación de alertas mediante módulo `src/soar_lab/simulator/simulate_alerts.py`
- POST directo al webhook de Shuffle
- Sin endpoint HTTP externo

**EDR Simulado:**

- Contención de endpoints simulada en código Python
- No hay scripts de shell separados actualmente
- Registro en logs del sistema

**Firewall Simulado:**

- Bloqueo de IPs simulado en código Python
- Integrado en el módulo de contención
- Registro en logs del sistema

#### Endpoints principales (detalle)

##### TheHive API

**Base URL**: `<http://localhost:${THEHIVE_HTTP_PORT:-8100}`>
**Autenticación**: `Authorization: Bearer ${THEHIVE_API_KEY}`
**Variable .env**: `THEHIVE_API_KEY=<thehive-api-key>`

**Endpoints utilizados:**

| Método | Endpoint | Descripción |
| --------- | ---------------------------------- | ------------------------------------------- |
| `GET` | `/api/v1/status/public` | Health check del servicio (sin auth) |
| `GET` | `/api/v1/status` | Health check + versión (con auth) |
| `POST` | `/api/v1/query` | Listar/buscar casos (`{"_name":"listCase"}` + `page`) |
| `POST` | `/api/v1/case` | Crear nuevo caso |
| `GET` | `/api/v1/case/{case_id}` | Obtener caso por ID (`_id`) |
| `PATCH` | `/api/v1/case/{case_id}` | Actualizar estado del caso |
| `POST` | `/api/v1/case/{case_id}/observable` | Añadir observable a un caso |
| `GET` | `/api/v1/query` | Listar observables (`listObservable` + `filter`) |
| `POST` | `/api/v1/alert` | Crear alerta (alternativa a caso directo) |

**Payload — Crear caso (`POST /api/v1/case`):**

```json
{
 "title": "Ransomware detectado en WIN-001 [ALERT-2025-001234]",
 "description": "Ransomware activity detected on WIN-001 - suspicious file encryption patterns observed",
 "severity": 3,
 "tlp": 2,
 "tags": ["ransomware", "soar-lab", "tc-01"],
 "status": "New"
}
```

**Respuesta (201):**

```json
{
 "_id": "~123456789",
 "_type": "case",
 "number": 42,
 "title": "Ransomware detectado en WIN-001 [ALERT-2025-001234]",
 "status": "New",
 "severity": 3,
 "_createdAt": 1746295335000
}
```

> Estados de caso válidos en TheHive 5: `New`, `InProgress`,
> `TruePositive`, `FalsePositive`, `Indeterminate`, `Duplicated`,
> `Other` (`Open`/`Resolved` no existen). Estados de tarea:
> `Waiting`, `InProgress`, `Completed`, `Cancel`.

**Límites de uso:**

| Parámetro | Valor |
| ------------------------ | ------------------------------- |
| Timeout por petición | 30 s |
| Reintentos automáticos | 3 (backoff 5 s) |
| Severidad válida | 1 (Low), 2 (Medium), 3 (High) |
| TLP válido | 0–3 |

##### Cortex API

**Base URL**: `<http://localhost:${CORTEX_HTTP_PORT:-8101}`>
**Autenticación**: `Authorization: Bearer ${CORTEX_API_KEY}`
**Variable .env**: `CORTEX_API_KEY=<cortex-api-key>`

**Endpoints utilizados:**

| Método | Endpoint | Descripción |
| -------- | ---------------------------- | --------------------------------------- |
| `GET` | `/` | Health check (HTTP 200 = disponible) |
| `GET` | `/api/analyzer` | Listar analyzers disponibles |
| `POST` | `/api/analyzer/run` | Ejecutar analyzer sobre un observable |
| `GET` | `/api/job/{job_id}` | Estado de un job de análisis |
| `GET` | `/api/job/{job_id}/report` | Resultado completo del job |

**Payload — Ejecutar analyzer (`POST /api/analyzer/run`):**

```json
{
 "analyzerId": "Hashdd_Status_2_0",
 "dataType": "hash",
 "data": "44d88612fea8a8f36de82e1278abb02f"
}
```

**Analyzers activos en el lab** (ver `scripts/setup/shuffle_workflow/cortex_setup.py`):

| Analyzer ID | Tipo | Modo | Requiere API key externa |
| ---------------------------- | ----------- | --------- | --------------------------- |
| `Hashdd_Status_2_0` | hash | offline | No |
| `IP-API_1_1` | ip | offline | No |
| `DShield_lookup_1_0` | ip | offline | No |
| `Mnemonic_pDNS_Public_3_0` | ip | offline | No |
| `GoogleDNS_resolve_1_0_0` | ip/domain | offline | No |
| `ValidateObservable_1_0` | genérico | offline | No |
| `DomainMailSPFDMARC_1_2` | domain | offline | No |

**Límites de uso:**

| Parámetro | Valor |
| ---------------------------- | ---------------------------------- |
| `MAX_CONCURRENT_ANALYZERS` | `3` (`.env.full`) |
| `ANALYZER_TIMEOUT` | `30` s (`.env.full`) |
| `ANALYZER_RETRIES` | `1` (`.env.full`) |
| Timeout por job | 60 s (configurable en Cortex UI) |

##### Shuffle webhook

**Base URL**: `<http://localhost:${SHUFFLE_API_PORT:-5001}/api/v1/hooks/webhook_{trigger_id}`> (URL devuelta por `init_shuffle_webhook.py`)
**Autenticación**: Token de ruta (`trigger_id`); el `Authorization` Bearer no es requerido por el endpoint de hooks.
**Variables .env**: `SHUFFLE_DEFAULT_APIKEY` (para API de backend), `SIEM_WEBHOOK_TOKEN` (token usado por `simulate_alerts.py` cuando no se dispone de `webhook_info.json`)

**Endpoints utilizados:**

| Método | Endpoint | Descripción |
|--------|--------------------------|-----------------------------------------|
| `GET` | `/health` | Health check del backend |
| `POST` | `/api/v1/hooks/{workflow_id}` | Disparar workflow con payload de alerta |

**Payload — Webhook de alerta (`POST /api/v1/hooks/{workflow_id}`):**

```json
{
 "alert_id": "ALERT-2025-001234",
 "hostname": "WIN-001",
 "src_ip": "185.220.101.182",
 "hash": "44d88612fea8a8f36de82e1278abb02f",
 "severity": 3,
 "source": "siem-ransomware-detection",
 "detection_time": "2025-05-03T18:42:15Z",
 "event_type": "ransomware_detection",
 "confidence": 95,
 "process_name": "ransomware.exe",
 "mitre_techniques": ["T1486"]
}
```

**Límites de uso:**

| Parámetro | Valor |
| ---------------------------- | ----------------------------------- |
| `WEBHOOK_RATE_LIMIT` | 60 req/min (`.env.full`) |
| `WEBHOOK_PAYLOAD_MAX_SIZE` | 65536 bytes / 64 KB (`.env.full`) |
| Timeout cliente | 3 s (tests E2E) |

##### Lab API — FastAPI

> **Fuente de verdad**: el contrato de la API del laboratorio se encuentra en `docs/assets/references/openapi.json` (generado automáticamente por FastAPI). Los modelos de datos de entrada/salida se definen en `src/soar_lab/config/schemas/__init__.py` (validaciones Pydantic) y `src/soar_lab/interfaces/api/models.py` (modelos de dominio del API). Puede explorarse en vivo en `<http://localhost:8000/docs`> / `<https://soar.local/api/docs`>. En caso de discrepancia entre este documento, `openapi.json` y el código, prevalecen el esquema Pydantic y el `openapi.json` actual.

**Base URL**: `<http://localhost:${API_PORT:-8000}`> (directo) / `<https://soar.local/api/`> (vía Nginx)
**Autenticación**: JWT Bearer token (obtenido vía `POST /auth/login`)
**Variables .env**: `JWT_SECRET_KEY` (preferente, leído por `AuthService`) o `API_AUTH_SECRET` (legacy fallback) para firmar/validar tokens; `JWT_EXPIRATION_MINUTES` (default 60).
**Swagger UI**: `<https://soar.local/api/docs`> (Nginx) o `<http://localhost:8000/docs`> (directo)
**ReDoc**: `<https://soar.local/api/redoc`> (Nginx) o `<http://localhost:8000/redoc`> (directo)

**Endpoints:**

| Método | Endpoint | Auth | Descripción |
| -------- | ---------------------- | ------ | -------------------------------------- |
| `GET` | `/health` | No | Health check |
| `GET` | `/` | No | Documentación HTML |
| `POST` | `/auth/login` | No | Obtener JWT token |
| `POST` | `/auth/verify` | JWT | Verificar token |
| `GET` | `/analytics/metrics` | No | CPU, memoria y disco del host |
| `GET` | `/analytics/kpis` | No | KPIs calculados (MTTR, detecciones…) |
| `GET` | `/analytics/kpis/aggregated` | No | KPIs agregados desde Elasticsearch |
| `GET` | `/analytics/node-timings` | No | Timings de nodos del workflow |
| `GET` | `/services/status` | No | Estado de todos los contenedores |
| `POST` | `/api/v1/contain` | No | Contención simulada de endpoints |
| `POST` | `/api/v1/cache/ioc` | `cache` scope | Cachear IoCs en Redis |
| `POST` | `/api/v1/cache/lock` | `cache` scope | Adquirir lock distribuido (`soar:lock:*`, Redis SET NX + TTL) |
| `POST` | `/api/v1/cache/lock/release` | `cache` scope | Liberar lock (solo el token propietario) |
| `GET` | `/api/v1/secrets/{name}` | `secrets` scope | Secreto allowlisted en runtime (nodos del workflow) |
| `POST` | `/api/v1/alerts/callback` | `callback` scope + HMAC | Veredicto del workflow (firma `v1` + anti-replay) |
| `GET` | `/metrics` | `metrics` scope | Exposición Prometheus (cola, admisiones, veredictos) |
| `POST` | `/tests/run` | No | Ejecutar suite de tests |
| `POST` | `/backup/create` | No | Crear backup |
| `GET` | `/backup/list` | No | Listar backups disponibles |
| `POST` | `/backup/restore` | No | Restaurar backup |
| `WS` | `/ws/logs` | No | Stream de logs en tiempo real |
| `GET` | `/soar/status` | No | Health agregado de todas las integraciones |
| `GET` | `/soar/thehive/cases` | No | Listar casos de TheHive |
| `GET` | `/soar/thehive/cases/{case_id}` | No | Obtener caso de TheHive |
| `GET` | `/soar/thehive/cases/{case_id}/observables` | No | Observables de un caso |
| `GET` | `/soar/thehive/cases/{case_id}/tasks` | No | Tareas de un caso |
| `GET` | `/soar/thehive/health` | No | Health check de TheHive |
| `GET` | `/soar/cortex/analyzers` | No | Listar analyzers de Cortex |
| `GET` | `/soar/cortex/jobs` | No | Listar jobs de Cortex |
| `GET` | `/soar/cortex/jobs/{job_id}` | No | Estado de un job de Cortex |
| `GET` | `/soar/cortex/jobs/{job_id}/report` | No | Reporte de un job de Cortex |
| `GET` | `/soar/cortex/health` | No | Health check de Cortex |
| `GET` | `/soar/misp/attributes` | No | Buscar atributos en MISP |
| `GET` | `/soar/misp/events` | No | Listar eventos de MISP |
| `GET` | `/soar/misp/events/{event_id}` | No | Obtener evento de MISP |
| `GET` | `/soar/misp/health` | No | Health check de MISP |
| `GET` | `/soar/shuffle/workflows` | No | Listar workflows de Shuffle |
| `GET` | `/soar/shuffle/workflows/{workflow_id}` | No | Obtener workflow de Shuffle |
| `GET` | `/soar/shuffle/workflows/{workflow_id}/executions` | No | Ejecuciones de un workflow |
| `GET` | `/soar/shuffle/workflows/{workflow_id}/executions/{execution_id}` | No | Ejecución específica |
| `GET` | `/soar/shuffle/health` | No | Health check de Shuffle |
| `GET` | `/soar/elasticsearch/count` | No | Contar documentos en un índice |
| `GET` | `/soar/elasticsearch/latest` | No | Documentos recientes de un índice |
| `GET` | `/soar/elasticsearch/health` | No | Health de Elasticsearch |

**Payload — Login (`POST /auth/login`):**

```json
{ "username": "admin", "password": "<WEB_UI_PASSWORD>" }
```

**Payload — Ejecutar tests (`POST /tests/run`):**

```json
{ "category": "unit" }
```

Valores válidos para `category`: `unit`, `integration`, `e2e`, `atomic`, `performance`, `security`, `smoke`, `all`.

**Respuesta — `GET /analytics/metrics` (`Metrics`)**

```json
{
 "cpu": 12.5,
 "memory": 45.2,
 "disk": 67.8,
 "timestamp": "2026-07-19T10:30:00Z"
}
```

**Parámetros y respuesta — `GET /analytics/kpis`**

- **Query**: `log_file_path` (opcional). Ruta del archivo de logs para calcular KPIs en modo archivo.
- **Response 200**: Diccionario con métricas calculadas por el servicio de analytics (por ejemplo, MTTR, total de ejecuciones, alertas por tipo). El formato exacto depende del adapter disponible.
- **Errores**: `500` si el servicio de analytics no está disponible.

**Respuesta — `GET /analytics/kpis/aggregated`**

```json
{
 "period_hours": 24,
 "timestamp": "2026-07-19T10:30:00Z",
 "total_alerts": 42,
 "mttr_statistics": {
 "mean": 45.2,
 "median": 38.0,
 "p90": 89.5,
 "min": 12.0,
 "max": 120.0
 },
 "by_alert_type": {
 "malicious": {"count": 30, "mean_mttr": 41.1},
 "benign": {"count": 12, "mean_mttr": 52.3}
 },
 "services": {
 "thehive": {"reachable": true, "alerts_processed": 30},
 "cortex": {"reachable": true, "analyzers_run": 28},
 "misp": {"reachable": true, "attributes_enriched": 15}
 }
}
```

#### Resumen de variables de entorno por API

| Variable | API | Descripción |
| ---------------------------- | ------------------- | -------------------------------------------- |
| `THEHIVE_API_KEY` | TheHive | API key de autenticación |
| `THEHIVE_HTTP_PORT` | TheHive | Puerto host (default 8100) |
| `CORTEX_API_KEY` | Cortex | API key de autenticación |
| `CORTEX_HTTP_PORT` | Cortex | Puerto host (default 8101) |
| `SHUFFLE_API_PORT` | Shuffle | Puerto del backend (default 5001, expuesto 8081) |
| `SHUFFLE_UI_PORT` | Shuffle UI | Puerto host (default 8081) |
| `SIEM_WEBHOOK_TOKEN` | Shuffle webhook | Token Bearer del webhook |
| `API_PORT` | Lab API | Puerto del servidor FastAPI (default 8000) |
| `JWT_SECRET_KEY` | Lab API | Secreto preferente de firma JWT (>=32 chars) |
| `JWT_ALGORITHM` | Lab API | Algoritmo de firma JWT (default `HS256`) |
| `JWT_EXPIRATION_MINUTES` | Lab API | Tiempo de expiración del token (default 60) |
| `API_AUTH_SECRET` | Lab API | Secreto legacy de firma JWT (fallback) |
| `WEB_UI_USER` | Lab API | Usuario para `/auth/login` |
| `WEB_UI_PASSWORD` | Lab API | Contraseña para `/auth/login` |
| `CORS_ORIGINS` | Lab API | Orígenes permitidos para CORS |
| `EDR_SIM_TOKEN` | EDR simulado | Token reservado (simulado) |
| `FIREWALL_SIM_TOKEN` | Firewall simulado | Token reservado (simulado) |
| `MAX_CONCURRENT_ANALYZERS` | Cortex | Máx. analyzers en paralelo |
| `ANALYZER_TIMEOUT` | Cortex | Timeout por job (segundos) |
| `WEBHOOK_RATE_LIMIT` | Shuffle | Máx. peticiones/min al webhook |
| `WEBHOOK_PAYLOAD_MAX_SIZE` | Shuffle | Tamaño máximo del payload (bytes) |
| `DECISION_SCORE_THRESHOLD` | Playbook | Umbral de contención (default 80) |

#### Modelos de datos

##### Payload de alerta

Modelo canónico: `RansomwareAlert` en `src/soar_lab/config/schemas/__init__.py`. Todos los campos deben cumplir las validaciones Pydantic del esquema.

```json
{
 "alert_id": "ALERT-2025050318-0001",
 "hostname": "WIN-001",
 "src_ip": "185.220.101.182",
 "hash": {
 "sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
 "md5": "d41d8cd98f00b204e9800998ecf8427e",
 "sha1": "da39a3ee5e6b4b0d3255bfef95601890afd80709"
 },
 "severity": "3",
 "source": "siem-ransomware-detection",
 "detection_time": "2025-05-03T18:42:15Z",
 "event_type": "ransomware_detection",
 "description": "Ransomware activity detected on WIN-001 - suspicious file encryption patterns observed",
 "affected_files": [
 {
 "path": "C:/Users/victim/Documents/encrypted.docx",
 "name": "encrypted.docx",
 "size": 10240,
 "extension": ".docx",
 "encrypted": true
 }
 ],
 "mitre_tactics": ["TA0010"],
 "mitre_techniques": ["T1486"],
 "network_events": [
 {
 "src_ip": "192.168.1.10",
 "dst_ip": "185.220.101.182",
 "src_port": 49152,
 "dst_port": 443,
 "protocol": "TCP"
 }
 ],
 "user_context": {"user": "alice"},
 "process_info": {"name": "ransomware.exe", "pid": 1234}
}
```

> **Nota:** `severity` es un string del enum `"0"` (Low), `"1"` (Medium), `"2"` (High), `"3"` (Critical). `alert_id` debe cumplir `^ALERT-\d{10}-\d{4}$`. `hash.sha256` es obligatorio y debe ser 64 caracteres hexadecimales. Valores extra como `confidence` o `process_name` no están en `RansomwareAlert`; si se envían al webhook de Shuffle, deben colocarse en `metadata` del `WebhookPayload` para no violar el esquema.

##### Payload de caso

```json
{
 "title": "Ransomware detectado en WIN-001 [ALERT-2025-001234]",
 "description": "Ransomware activity detected on WIN-001 - suspicious file encryption patterns observed",
 "severity": 3,
 "tlp": 2,
 "tags": ["ransomware", "soar-lab", "tc-01"],
 "status": "New"
}
```

##### Payload de analyzer

```json
{
 "analyzerId": "Hashdd_Status_2_0",
 "dataType": "hash",
 "data": "44d88612fea8a8f36de82e1278abb02f"
}
```

##### Modelos Pydantic de Lab API

**`LoginRequest`**

```json
{
 "username": "admin",
 "password": "..."
}
```

**`LoginResponse`**

```json
{
 "token": "eyJ0...",
 "message": "Login successful",
 "token_type": "Bearer"
}
```

**`RunRequest`**

```json
{
 "category": "unit"
}
```

Valores válidos: `unit`, `integration`, `e2e`, `atomic`, `performance`, `security`, `smoke`, `all`.

**`BackupRequest`**

```json
{
 "backup_name": "manual-backup.tar.gz"
}
```

Validación: no permite `..`, `/`, `\` y requiere extensión `.tar.gz`.

**`Metrics`**

```json
{
 "cpu": 12.5,
 "memory": 45.2,
 "disk": 67.8,
 "timestamp": "2026-07-18T00:00:00Z"
}
```

**`RunResults`**

```json
{
 "category": "unit",
 "passed": 79,
 "failed": 0,
 "skipped": 0,
 "coverage": 85.4,
 "output": "...",
 "duration": 12.3
}
```

##### Modelos avanzados: contención, KPIs y seguridad

Los modelos definidos en `src/soar_lab/config/schemas/__init__.py` extienden las validaciones de payloads y son la fuente de verdad
para los campos que llegan a `init_shuffle_webhook.py` y a la API.

| Modelo | Campos principales | Validaciones |
| --- | --- | --- |
| `RansomwareAlert` | `alert_id`, `hostname`, `src_ip`, `hash`, `severity`, `source`, `detection_time`, `event_type`, `description`, `affected_files`, `mitre_tactics`, `mitre_techniques`, `network_events` | `alert_id`: `^ALERT-\d{10}-\d{4}$`; `hostname`: `[a-zA-Z0-9\-]{1,255}`; `detection_time` no futuro; `hash.sha256` 64 hex. |
| `MITREInfo` | `tactics`, `techniques`, `sub_techniques` | Tácticas limitadas a `TA0001`–`TA0011`, `TA0040`–`TA0043`. |
| `ContainmentAction` | `action_id`, `alert_id`, `hostname`, `action_type`, `status`, `execution_time`, `details`, `error_message` | `action_id`: `^ACTION-\d{10}-\d{4}$`; `action_type` ∈ `{network_isolation, process_termination, account_lockdown}`; `status` ∈ `{pending, executed, failed, completed}`. |
| `KPIReport` | `total_executions`, `mean_mttr`, `median_mttr`, `p50_mttr`, `p90_mttr`, `min_mttr`, `max_mttr`, `std_deviation`, `threshold_p50` (120 s), `threshold_p90` (180 s) | Valores `>= 0`; `p50_within_threshold = p50_mttr <= threshold_p50`; `p90_within_threshold = p90_mttr <= threshold_p90`. |
| `HealthCheck` | `service_name`, `status`, `timestamp`, `response_time_ms`, `error_message`, `metadata` | `status` ∈ `{healthy, unhealthy, degraded}`; `response_time_ms <= 30000`. |
| `BackupReport` | `backup_id`, `timestamp`, `backup_type`, `components`, `total_size_mb`, `compression_ratio`, `success`, `retention_days` | `backup_id`: `^BACKUP-\d{8}_\d{6}$`; `backup_type` ∈ `{manual, scheduled, auto}`; `retention_days >= 1`. |
| `SecurityScan` | `scan_id`, `timestamp`, `scanner`, `target`, `vulnerabilities`, `total_vulnerabilities`, `scan_duration_seconds`, `success`, `recommendations` | `scan_id`: `^SCAN-\d{8}_\d{6}$`; severidades válidas: `critical`, `high`, `medium`, `low`, `info`; counts `>= 0`. |

**Ejemplo `ContainmentAction`:**

```json
{
 "action_id": "ACTION-2025071812-0001",
 "alert_id": "ALERT-2025071812-0001",
 "hostname": "WIN-001",
 "action_type": "network_isolation",
 "status": "executed",
 "execution_time": "2025-07-18T12:05:00Z",
 "details": {"isolated_by": "soar-lab", "rule_id": "drop-ransomware-001"}
}
```

**Ejemplo `KPIReport`:**

```json
{
 "total_executions": 16,
 "mean_mttr": 45.2,
 "median_mttr": 42.0,
 "p50_mttr": 41.0,
 "p90_mttr": 78.5,
 "threshold_p50": 120.0,
 "threshold_p90": 180.0,
 "p50_within_threshold": true,
 "p90_within_threshold": true
}
```

---