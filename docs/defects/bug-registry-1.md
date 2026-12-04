---
id: DOC-BUG-REGISTRY-1
title: "Registro de defectos — BUG-076 a BUG-112"
description: "Durante la rotación masiva de credenciales (P0 del backlog) se encontraron"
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
related: [DOC-13-DEFECT-DRIVEN-TESTING, DOC-BUG-REGISTRY-2, LOG-001, DOC-24-OBSERVABILITY-BACKLOG-203, ADR-0009, DOC-SESSION-LOGS-1, DOC-SESSION-LOGS-2, DOC-RISK-REGISTER]
tags: [explanation, general, defects]
---

## Índice

- [BUG-076 — Rotación de credenciales: drift env↔live y pérdida de valores](#bug-076--rotación-de-credenciales-drift-envlive-y-pérdida-de-valores)
- [BUG-077 — `security_opt` merge por append: `seccomp:unconfined` sobrevive al overlay](#bug-077--security_opt-merge-por-append-seccompunconfined-sobrevive-al-overlay)
- [BUG-078 — `/ws/logs` sin autenticación (WEB-AUTH-001)](#bug-078--wslogs-sin-autenticación-web-auth-001)
- [BUG-079 — CORS reflectivo en nginx (WEB-CORS-001)](#bug-079--cors-reflectivo-en-nginx-web-cors-001)
- [BUG-080 — Clave privada TLS versionada (WEB-TLS-001/002)](#bug-080--clave-privada-tls-versionada-web-tls-001002)
- [BUG-081 — Puerto 8000 de la API expuesto a la LAN (WEB-TLS-006)](#bug-081--puerto-8000-de-la-api-expuesto-a-la-lan-web-tls-006)
- [BUG-082 — Fallback `_inter_arrival_times` medía otra cosa (M-005)](#bug-082--fallback-_inter_arrival_times-medía-otra-cosa-m-005)
- [BUG-083 — Tres implementaciones de percentil divergentes (M-001)](#bug-083--tres-implementaciones-de-percentil-divergentes-m-001)
- [BUG-084 — `nodes[label]` sobrescribía ejecuciones duplicadas (M-016)](#bug-084--nodeslabel-sobrescribía-ejecuciones-duplicadas-m-016)
- [BUG-085 — Timestamps corruptos se medían sin validación (M-018/019)](#bug-085--timestamps-corruptos-se-medían-sin-validación-m-018019)
- [BUG-086 — Cluster ES/OS "red" reportado healthy (M-022)](#bug-086--cluster-esos-red-reportado-healthy-m-022)
- [M-031 — `scripts/` dentro del perímetro de cobertura](#m-031--scripts-dentro-del-perímetro-de-cobertura)
- [BUG-087 — Bypass de longitud JWT con `api_auth_secret` (SEC-001)](#bug-087--bypass-de-longitud-jwt-con-api_auth_secret-sec-001)
- [BUG-088 — `grant_temporary_permission` era permanente y self-granted (SEC-002/003)](#bug-088--grant_temporary_permission-era-permanente-y-self-granted-sec-002003)
- [BUG-089 — `raise Exception("Circuit breaker is open")` (RES-001/002/003/004)](#bug-089--raise-exceptioncircuit-breaker-is-open-res-001002003004)
- [BUG-090 — `requests` importado en capa application (ARC-001)](#bug-090--requests-importado-en-capa-application-arc-001)
- [ARC-002/006 — Contratos de arquitectura reales en CI](#arc-002006--contratos-de-arquitectura-reales-en-ci)
- [ARC-003 — Ratchet de lazy imports](#arc-003--ratchet-de-lazy-imports)
- [DEV-001/002/003 — DevSecOps en CI](#dev-001002003--devsecops-en-ci)
- [BUG-091 — API default-open: 30 rutas GET sin autenticación (AUTH-001/002)](#bug-091--api-default-open-30-rutas-get-sin-autenticación-auth-001002)
- [BUG-092 — Race de idempotencia find-then-bind (IDEMP-001)](#bug-092--race-de-idempotencia-find-then-bind-idemp-001)
- [QUEUE-001..006 — Hardening operacional de la cola Redis](#queue-001006--hardening-operacional-de-la-cola-redis)
- [VAL-001/002 — Schema formal de alerta](#val-001002--schema-formal-de-alerta)
- [LOG-001 — Redacción automática de secretos en logs](#log-001--redacción-automática-de-secretos-en-logs)
- [BUG-093 — Watcher: confianza por nombre + inyección de socket + sin reconnect (P0.1/P0.2)](#bug-093--watcher-confianza-por-nombre--inyección-de-socket--sin-reconnect-p01p02)
- [BUG-094 — Backups: `.env.full` y secretos entraban en los archivos (P0.3)](#bug-094--backups-envfull-y-secretos-entraban-en-los-archivos-p03)
- [BUG-095 — MISPClient.get() bypassaba circuit breaker, retries y Request-ID (P0.1)](#bug-095--mispclientget-bypassaba-circuit-breaker-retries-y-request-id-p01)
- [BUG-096 — Falso negativo por diseño en MISP search_events (P0.2)](#bug-096--falso-negativo-por-diseño-en-misp-search_events-p02)
- [BUG-097 — Errores de transporte aplanados a `False`/`[]`/`IntegrationError` (P0.2)](#bug-097--errores-de-transporte-aplanados-a-falseintegrationerror-p02)
- [BUG-098 — `get_latest_documents()` no ordenaba: "latest" era orden de segmento (P0.3)](#bug-098--get_latest_documents-no-ordenaba-latest-era-orden-de-segmento-p03)
- [BUG-099 — severity=0 violaba el schema de ingesta propio (P0.4)](#bug-099--severity0-violaba-el-schema-de-ingesta-propio-p04)
- [BUG-100 — Shuffle: `requests.Session()` nuevo por webhook (leak) (P0.5)](#bug-100--shuffle-requestssession-nuevo-por-webhook-leak-p05)
- [BUG-101 — Validador de credenciales validaba rutas inexistentes → éxito vacío (P0.6)](#bug-101--validador-de-credenciales-validaba-rutas-inexistentes--éxito-vacío-p06)
- [BUG-102 — Cuatro definiciones incompatibles de `severity` (CFG-001..005)](#bug-102--cuatro-definiciones-incompatibles-de-severity-cfg-001005)
- [BUG-103 — Containment `mode` str libre: downgrade silencioso (CFG-016/017)](#bug-103--containment-mode-str-libre-downgrade-silencioso-cfg-016017)
- [BUG-104 — `severity: true` JSON se aceptaba como LOW (pydantic lax bool→int)](#bug-104--severity-true-json-se-aceptaba-como-low-pydantic-lax-boolint)
- [BUG-105 — IPValidator solo IPv4 vía regex; schemas IPv4Address (CFG-048/049)](#bug-105--ipvalidator-solo-ipv4-vía-regex-schemas-ipv4address-cfg-048049)
- [BUG-106 — `.env.full` ganaba a variables de entorno reales (anti-12-Factor) (CFG-031/032)](#bug-106--envfull-ganaba-a-variables-de-entorno-reales-anti-12-factor-cfg-031032)
- [Residual CFG (backlog)](#residual-cfg-backlog)
- [BUG-107 — Path traversal en `FilesystemStorage` + `read_file` mentía en el tipo (BL-FS-001/003)](#bug-107--path-traversal-en-filesystemstorage--read_file-mentía-en-el-tipo-bl-fs-001003)
- [BUG-108 — `proc.returncode or 0`: `None` coaccionado a éxito (BL-TEST-001)](#bug-108--procreturncode-or-0-none-coaccionado-a-éxito-bl-test-001)
- [BUG-109 — `load_password` leía credenciales por substring y desde CWD (BL-SEC-010)](#bug-109--load_password-leía-credenciales-por-substring-y-desde-cwd-bl-sec-010)
- [BUG-110 — TLS `verify=False` como default en producción (BL-SEC-001/002)](#bug-110--tls-verifyfalse-como-default-en-producción-bl-sec-001002)
- [BUG-111 — Rate limiter bypasseable por `X-Forwarded-For` forjado (BL-RATE-003)](#bug-111--rate-limiter-bypasseable-por-x-forwarded-for-forjado-bl-rate-003)
- [BUG-112 — `send_batch` abandonaba workers zombie tras `join(timeout=30)` (BL-CONC-001/002)](#bug-112--send_batch-abandonaba-workers-zombie-tras-jointimeout30-bl-conc-001002)

## BUG-076 — Rotación de credenciales: drift env↔live y pérdida de valores

**Severidad**: alta (operativa) | **Detectado**: SEC-002, ejecución real de rotación | **Estado**: corregido

Durante la rotación masiva de credenciales (P0 del backlog) se encontraron
tres defectos que solo emergen al ejecutar la operación real, no al leer el
código:

1. **`ENV_FILE` hardcodeado** (`init_thehive.py`, `reset_cortex.py`):
   `ENV_FILE = ".env.full"` no existe dentro del contenedor → el `key/renew`
   renovaba la clave en el servicio pero no la persistía en ningún env →
   drift silencioso env↔live (los ficheros decían A, el servicio tenía B).
   **Fix**: resolución con fallback `.env.full → .env.container → .env`.
   Regla: todo script que renueve credenciales debe persistir en el fichero
   que realmente existe en el entorno donde corre.

2. **Escritura tardía en `rotate_secrets.py`**: los valores rotados vivían
   solo en memoria hasta la fase de sync; un crash entre rotación y sync
   dejaba credenciales desconocidas en el servicio (requirió recuperación
   vía borrado de docs de usuario en ES + rebootstrap `init:init`).
   **Fix**: `_flush_new()` persiste cada valor en los env inmediatamente tras
   cada rotación exitosa.

3. **`GENERATORS` sin guardia de estado-live**: la fase env-only regeneraba
   cualquier variable del mapa aunque su rotación live hubiera fallado →
   env decía X pero el servicio seguía con Y (Shuffle apikey, Grafana DB).
   **Fix**: `live_state_vars` — si la rotación live falla, el env no se toca
   y se reporta `NEEDS-MANUAL`.

**Lección sistémica**: las credenciales son *estado dual* (fichero + servicio).
Rotar solo un lado es peor que no rotar: produce drift invisible. Todo cambio
de credencial debe ser atómico-env↔live o marcado manual. Las claves rotadas
por `init_thehive.py` dentro del contenedor requieren regenerar el workflow de
Shuffle después (el workflow embebe Bearer/Basic), o el pipeline queda con
credenciales muertas — causa raíz de BUG-062 revisitado.


## BUG-077 — `security_opt` merge por append: `seccomp:unconfined` sobrevive al overlay

**Severidad**: alta (silenciosa) | **Detectado**: `validate_compose_security.py` sobre `docker compose config` | **Estado**: corregido

Al añadir `no-new-privileges` a orborus en el overlay hardened con una lista
YAML normal, el renderizado conservaba `seccomp:unconfined` del fichero base
— las listas en overrides se **concatenan**, no se sustituyen. El patrón
exacto de BUG-053 (semántica de overlay perdida silenciosamente), reaparecido
en una edición nueva.

**Fix**: `security_opt: !override` con la lista completa deseada.
**Regla general**: en Compose, TODO campo lista que quiera *eliminar* un
valor del base necesita `!override`/`!reset`; un append solo sirve para
añadir. Las comprobaciones de seguridad sobre el YAML fuente no bastan —
hay que validar el `config` renderizado (de ahí DK-P0-004).
**Regresión**: `test_orborus_seccomp_list_is_overridden_not_appended` +
`test_orborus_not_unconfined` (rendered, requires_docker).


## BUG-078 — `/ws/logs` sin autenticación (WEB-AUTH-001)

**Severidad**: crítica (P0) | **Detectado**: auditoría de capa web | **Estado**: corregido
**Clasificación**: CWE-306 Missing Authentication for Critical Function, CWE-200,
OWASP A01 Broken Access Control.

El endpoint WebSocket `/ws/logs` aceptaba conexiones de cualquier cliente
sin verificar identidad ni permisos: un atacante en la red recibía el stream
de logs del laboratorio (puede contener identificadores, IPs, rutas internas).

**Fix**: flujo de ticket efímero — `POST /auth/ws-ticket` (Bearer JWT o
service token, scope `logs:read`, rate limit por tickets pendientes) emite
un token aleatorio de un solo uso y 30 s de TTL; `/ws/logs?ticket=` lo
consume. Códigos de cierre: 4401 sin/inválido/reusado, 4403 sin permiso,
4408 expirado, 4429 límite por usuario (3 conexiones).
**Limitación aceptada**: los JWT v1 del lab no emiten claim `scopes`; cuando
el claim existe se exige `logs:read`, documentado en
`ws_ticket_store.has_logs_read_scope`.
**Tests**: `tests/unit/api/test_ws_ticket.py` — 21 tests (emisión, expiración,
single-use, race de consumo, 4429, 429, service-token, ticket nunca en logs).


## BUG-079 — CORS reflectivo en nginx (WEB-CORS-001)

**Severidad**: alta (P0) | **Estado**: corregido

`location /api/` reflejaba `$http_origin` en `Access-Control-Allow-Origin`
con `Allow-Credentials: true` — cualquier origen malicioso podía leer la API
con las credenciales del navegador.

**Fix**: `map $http_origin $cors_allow_origin` con allowlist explícita
(localhost/soar.local), `Vary: Origin`, headers/métodos mínimos.
**Test**: `tests/unit/api/test_web_security_static.py` — ningún `add_header`
ACAO puede usar `$http_origin` en bruto; prohibido wildcard.


## BUG-080 — Clave privada TLS versionada (WEB-TLS-001/002)

**Severidad**: alta (P0) | **Estado**: corregido

`infra/docker/config/nginx/ssl/soar.local.key` y `soar.local.pfx` estaban
versionados → la clave privada del edge TLS era pública. Considerada
comprometida.

**Fix**: untracked + `.gitignore` (`*.key *.pfx *.p12 *.csr *.srl *.pem`),
par clave/certificado rotado (RSA-2048, SANs soar.local/localhost/api/nginx/
127.0.0.1, 825 días), `.pfx` eliminado (no era referenciado por ningún
artefacto). Pendiente: purga del historial Git (mismo ticket SEC-004 —
requiere confirmación de reescritura).


## BUG-081 — Puerto 8000 de la API expuesto a la LAN (WEB-TLS-006)

**Severidad**: media-alta (P0 backlog) | **Estado**: corregido

`docker-compose.api.yml` publicaba `${API_PORT:-8000}:8000` en todas las
interfaces → el API era alcanzable desde la LAN saltándose nginx.

**Fix**: `127.0.0.1:${API_PORT:-8000}:8000` — acceso local preservado, edge
externo es nginx. Test estático lo fija en regresión.


## BUG-082 — Fallback `_inter_arrival_times` medía otra cosa (M-005)

**Severidad**: crítica metrológica | **Detectado**: auditoría ISO 15939 | **Estado**: corregido

`StatisticalCalculator.calculate_execution_times` usaba, como último
recurso, los deltas entre llegadas consecutivas de Step-1 (tasa de
**arribo**) y los reportaba como **tiempos de ejecución** → MTTR
silenciosamente incorrecto cuando faltaban pares STARTED/PASSED.

**Fix**: fallback eliminado → métrica honestamente no computable (`[]`).
El helper sigue existiendo como `inter_arrival_times()` (nombre honesto,
uso explícito para análisis de tasa de arribo).
**Regresión**: `test_calculate_execution_times_step1_keys_not_computable`.


## BUG-083 — Tres implementaciones de percentil divergentes (M-001)

**Severidad**: alta (consistencia metrológica) | **Estado**: corregido

`_percentile` en `generate_e2e_report` (interpolación lineal), un
`_nearest_rank` anidado en `StatisticalCalculator`, y otro nearest-rank en
`tests/e2e/helpers/timing.py` — tres algoritmos, resultados distintos para
la misma métrica → violación directa de ISO 15939 (definición única).

**Fix**: núcleo canónico `src/soar_lab/domain/statistics.py` —
`percentile()` (interpolación lineal = convención ya usada en las tablas
del TFM), `percentiles()`, `summary_stats()` (M-010: mad/iqr/skew/kurt),
`iqr_outlier_bounds()`/`mad_outlier_bounds()` (M-009 Tukey/MAD),
`MetricNotComputable`. Las tres implementaciones ahora delegan.
**Tests**: `test_statistics_core.py` (18 tests, invariantes y caso
metamórfico M-044-lite).


## BUG-084 — `nodes[label]` sobrescribía ejecuciones duplicadas (M-016)

**Severidad**: alta (pérdida de medición) | **Estado**: corregido

Retries o fan-out con el mismo label machacaban la entrada anterior en
`node_timing_extractor` → duraciones y estados perdidos.

**Fix**: acumulación — `occurrences`, `durations_s[]`, `statuses[]`,
`duration_s` = tiempo total, `start_offset_s` = mínimo, `status` = último
run (retrocompatible con TC-KPI-05 y la ruta de analytics).


## BUG-085 — Timestamps corruptos se medían sin validación (M-018/019)

**Severidad**: media-alta | **Estado**: corregido

Entradas con `completed_at < started_at` (reloj corrupto) entraban al
cálculo con duración negativa.

**Fix**: rechazadas y contadas. Cada extracción reporta `data_quality`
{invalid_node_timings, duplicate_labels, wf_timestamp_parse_error} —
semilla del Data Quality Framework (M-011).


## BUG-086 — Cluster ES/OS "red" reportado healthy (M-022)

**Severidad**: alta (falso verde) | **Estado**: corregido

`fetch_service_health` clasificaba por `status_code < 500`; pero
`/_cluster/health` devuelve HTTP 200 incluso en estado **red** → clúster
roto contado como sano en el reporte E2E.

**Fix**: ES/OS parsean `status` del cuerpo → taxonomía real
HEALTHY/DEGRADED/UNHEALTHY/UNREACHABLE (`green`/`yellow` operativos en
single-node, `red` no sano). Los jobs de Cortex ya agregaban por `status`
real (verificado — el patrón `job_id != None` no existe en el código).


## M-031 — `scripts/` dentro del perímetro de cobertura

Nuevo target `make test-coverage-scripts` (win+linux): mide cobertura de
`scripts/` → `coverage_scripts.json`, sin aflojar el gate 80% de
`src/soar_lab`. El gate de scripts arranca en 0 (medir primero, rampa
después — documentado, no maquillado).


## BUG-087 — Bypass de longitud JWT con `api_auth_secret` (SEC-001)

**Severidad**: alta | **Detectado**: auditoría global | **Estado**: corregido

`_validate_secret_length` saltaba la validación de 32 caracteres cuando
`api_auth_secret` estaba configurado (`if not api_secret and len(secret) < 32`)
— un secreto de 5 chars firmaba JWT. El test
`test_create_jwt_token_short_secret_legacy` codificaba exactamente el bug.

**Fix**: validar siempre el secreto efectivo (`len(secret) < 32 → AuthError`).
**Regresión**: el test ahora exige `AuthError`; parametrizados en
`test_auth_service_security.py`.


## BUG-088 — `grant_temporary_permission` era permanente y self-granted (SEC-002/003)

**Severidad**: crítica (escalada de privilegios) | **Estado**: corregido

El método ignoraba `_duration_seconds` y escribía el permiso directamente
en `user.permissions` sin granter → primitiva de auto-escalada permanente.

**Fix**: `PermissionGrant{permission, granted_at, expires_at, granted_by}`
en `user.temp_permissions`; `has_permission` filtra y purga expirados;
requiere admin (sin self-grants); audit trail `_AuthAudit` (grant/revoke,
acotado a 1000 eventos). 6 tests de expiración, borde, pruning, escalada.


## BUG-089 — `raise Exception("Circuit breaker is open")` (RES-001/002/003/004)

**Severidad**: media | **Estado**: corregido

**Fix**:
- `CircuitOpenError` tipado con `retryable=False` — el retry policy lo
  honra (`getattr(error,"retryable",True) is False → no retry`), evitando
  que los reintentos anulen el propósito del breaker.
- `max_probe_requests` (3): en HALF_OPEN solo se admiten N sondas; el
  resto se rechaza sin llamar a `func` (RES-003).
- `_pre_call()` compartido: `__enter__` ya hace la transición
  OPEN→HALF_OPEN idéntica a `call()` (RES-004).


## BUG-090 — `requests` importado en capa application (ARC-001)

**Severidad**: arquitectónica | **Estado**: corregido

`node_timing_extractor` (application) hacía HTTP directo. Ahora recibe
`http_post` inyectado; el composition root en `routes_analytics` pasa
`requests.post`. Tests usan el mock inyectado (mismo patrón que el resto
de adaptadores).


## ARC-002/006 — Contratos de arquitectura reales en CI

`.importlinter` con 2 contratos `forbidden`: domain standalone (sin
infra/interfaces/requests/fastapi/pydantic) y application sin infra ni
frameworks. `lint-imports` corre en CI: **2 kept, 0 broken** (191 ficheros,
609 dependencias).


## ARC-003 — Ratchet de lazy imports

79 imports `soar_lab` a nivel función existen para romper ciclos. Test
`test_lazy_imports_do_not_grow` fija el baseline: cualquier lazy import
nuevo rompe el test. Eliminarlos completos queda en backlog.


## DEV-001/002/003 — DevSecOps en CI

- `dependabot.yml`: pip, github-actions, docker, npm (semanal).
- Job `sbom`: CycloneDX JSON → artefacto por commit.
- Job `mutation-gate`: mutmut acotado a `domain/statistics.py` con gate
  ≥80% vía `junitxml` (TST-003, alcance deliberadamente acotado al núcleo
  nuevo — mutmut global sigue siendo `make mutation` on-demand por coste).
- Trivy fs-scan ya existía (DEV-003 parcial — image-scan en backlog).


## BUG-091 — API default-open: 30 rutas GET sin autenticación (AUTH-001/002)

**Síntoma**: la auditoría endpoint-por-endpoint (matriz generada desde
`app.routes`) encontró 30 rutas sin `require_api_auth`: `/analytics/*`,
`/services/status` y todos los GETs `/soar/*` (TheHive, Cortex, MISP,
Shuffle, Elasticsearch). La postura era "auth donde alguien se acordó de
poner el Depends" — default-open.

**Fix**: `DefaultDenyAuthMiddleware` (ASGI puro) en `interfaces/api/auth.py`,
registrado en `create_app`. Toda ruta HTTP fuera de la whitelist pública
(`/health`, `/metrics`, `/docs`, `/redoc`, `/openapi.json`, `/auth/*`,
`/static*`, `/`, preflights CORS) exige el mismo gate que
`require_api_auth` (Bearer JWT o `X-Service-Token`). Al estar antes del
routing, **rutas futuras sin `Depends` también quedan cubiertas** — la
postura no puede regresar silenciosamente. WS sigue con su gate de ticket
(scope `websocket`, no HTTP). Test funcional: GET `/analytics/kpis` sin
credenciales → 401; `/health` → 200. La matriz exportable se genera en
`test_auth_matrix_and_queue.py` (AUTH-002).


## BUG-092 — Race de idempotencia find-then-bind (IDEMP-001)

**Síntoma**: `admit()` hacía `find_by_key()` → `create()` → `bind_key()`.
Dos submits concurrentes con la misma clave pasaban ambos el `find` antes
de que ninguno bindeara → **doble enqueue** (duplicados downstream).

**Fix**: `AdmissionStore.try_bind_key(key, admission_id) -> str|None`
(SET NX como operación ganadora, en `infrastructure.py` +
`RedisAdmissionStore`); `admit()` clama la clave ANTES de persistir —
el perdedor recibe el `admission_id` del ganador. Compensación:
`unbind_key` (Lua compare-and-delete) si `create`/`enqueue` fallan tras
ganar el NX, para no dejar la clave apuntando a una admisión fantasma.
Tests: carrera concurrente → 1 solo enqueue; fallo de enqueue → clave liberada.


## QUEUE-001..006 — Hardening operacional de la cola Redis

- **QUEUE-001**: `_decode_fields` devolvía `None` → el entry quedaba
  *pending forever* (re-clamado en cada recovery). Ahora poison → DLQ
  (`reason=decode_failed`) + `XACK` — la PEL ya no crece.
- **QUEUE-002**: la DLQ era write-only. Añadidos `dlq_size`, `dlq_list`,
  `dlq_redrive` (re-enqueue con `attempts=0` + `XDEL`), `dlq_purge`
  (`XTRIM 0`) + endpoints autenticados `GET/DELETE /api/v1/queue/dlq` y
  `POST /api/v1/queue/dlq/redrive`.
- **QUEUE-003**: retries se re-encolaban inmediato. Ahora backoff
  exponencial *full-jitter* estilo AWS: `sleep = uniform(0, min(cap,
  base·2^attempts))` — 1s→32s nominal, acotado por `stale_ms` para que
  XAUTOCLAIM no recame mientras dormimos.
- **QUEUE-004**: `XADD` sin límite → fuga de memoria ante ráfaga.
  `maxlen=100_000` aproximado (~) en stream y DLQ, configurable.
- **QUEUE-005**: `recover()` solo corría al arrancar → stale entries de
  un consumidor muerto a mitad de run esperaban al próximo restart.
  `run()` ahora re-ejecuta `recover()` cada `recover_interval_s` (60s).
- **QUEUE-006-lite**: `queue.metrics()` → `queue_depth`, `dlq_size`,
  `pending`, `consumer_lag` (XINFO GROUPS) en `GET /api/v1/queue/metrics`.
  Exportación a Prometheus queda en backlog (OBS).


## VAL-001/002 — Schema formal de alerta

`POST /api/v1/alerts` ya no acepta `dict[str, Any]` crudo:
`AlertIngestSchema` (Pydantic v2, `extra="allow"` para no romper el
formato heterogéneo del simulador/Shuffle) valida tipos y límites de los
campos conocidos: `severity` int 1..5 o str ≤32, `hash` longitud
MD5/SHA1/SHA256, `mitre_techniques` lista, longitudes acotadas en
`título/descripcion/source/hostname/domain`. JSON Schema exportable vía
OpenAPI automático (VAL-003 gratis con FastAPI).


## LOG-001 — Redacción automática de secretos en logs

`SecretRedactorFilter` en `config/logging.py`, adjunto a todos los
handlers en `setup_logging`. Patrones: `Bearer <tok>`, JWT `eyJ…`,
`key=value` con esquema opcional (`Authorization=Basic QWxh…` redacta
todo), AWS `AKIA…`, cookies/`X-Service-Token`. Los args no-string se
preservan (un bug propio convertía args a str y rompía `%d` — detectado
por la suite). La redacción nunca rompe el logging (try/except).


## BUG-093 — Watcher: confianza por nombre + inyección de socket + sin reconnect (P0.1/P0.2)

**Síntoma**: el peor componente AppSec del sistema. (a) `is_shuffle_container`
era la ÚNICA prueba de propiedad — `startswith("worker-")` es spoofeable:
cualquier `docker run --name worker-evil` recibía inyección de hosts Y un
socket del daemon forwardado. (b) `setup_docker_socket` copiaba `socat`
dentro del worker y levantaba `/var/run/docker.sock` → TCP 2375 —
escalada worker→daemon-root automática e invisible. (c) `client.events`
sin supervisión: un error del stream mataba el watcher silenciosamente.

**Fix**:
- `verify_managed_container(name, labels, image)` — veredicto multi-factor:
  label `com.shuffle.managed=true` (fuerte), allowlist de imágenes
  (`WATCHER_MANAGED_IMAGES`), ownership compose; nombre solo como
  pre-filtro/fallback en `TRUST_MODE=hybrid`. `TRUST_MODE=label` es el
  modo estricto; `name` loguea SECURITY deprecated.
- `attach()` verifica ANTES de cualquier mutación; rechazos contados
  (`_REJECTED`) + log `[SECURITY] REJECTED`.
- `WATCHER_DOCKER_SOCKET_INJECT=false` por defecto — el forward socat ya
  no corre salvo opt-in explícito (flujo DinD de Cortex analyzers).
- `WATCHER_HOST_INJECT` gobierna hosts/resolv (sigue ON — necesario para
  DNS de Shuffle en el lab, residual documentado).
- `_watch_forever`: supervisión con backoff exponencial + full jitter
  (1s→60s cap) y recreación del client Docker por ciclo.
- 3 tests preexistentes actualizados al contrato Zero-Trust (label en vez
  de nombre para containers no-shuffle; 2 hilos en vez de 3 sin socket).


## BUG-094 — Backups: `.env.full` y secretos entraban en los archivos (P0.3)

**Síntoma**: `--exclude=.env` solo cubría el nombre exacto — `.env.full`,
`.env.testing`, `.env.container` (credenciales reales) entraban en cada
`soar_backup_*.tar.gz`. Sin checksums, sin verificación de integridad,
sin dry-run, sin retención — un restore corrupto sobrescribía el árbol
vivo sin comprobar nada.

**Fix** en `TarBackupDriver` + `BackupService`:
- Exclusiones: `.env.*`, `*.pem`, `*.key`, `*.crt`, `*.pfx`, `*.p12`,
  `*.srl`, `*.csr`, `secrets/`, `nginx/ssl`.
- Sidecar `*.sha256` por backup + `verify()` (`tar -tzf` + checksum).
- `extract()` verifica ANTES de extraer (corrupto/tampered no clobber).
- `BackupService.validate(name)` — dry-run `restore --validate`.
- `BackupService.apply_retention(keep)` — count-based prune + sidecar.
- `--force-local` en tar (los paths `C:` se tomaban como host remoto).
- Pendiente honesto en backlog: cifrado AES-256/age de backups.


## BUG-095 — MISPClient.get() bypassaba circuit breaker, retries y Request-ID (P0.1)

**Síntoma**: `MISPClient.get()` llamaba a `self._session.get()`
directamente — el breaker heredado de `BaseHTTPClient` era código
muerto para el 100% de las lecturas MISP, sin propagación de
`X-Request-ID`, sin política de retry y con errores aplanados a
`IntegrationError` genérico.

**Fix**: `get()` delega en `super().get()` (breaker + retry + traza +
`_translate_error` tipado), fijando solo `Accept: application/json` —
la única personalización real que MISP necesita. Test: espía sobre
`circuit_breaker.call` confirma que todo GET pasa por el breaker.


## BUG-096 — Falso negativo por diseño en MISP search_events (P0.2)

**Síntoma**: `_search_by_value` y `_search_by_attributes` tragaban
`except Exception → []`; si MISP caía, `search_events()` devolvía `[]`
idéntico a "IOC no encontrado" — indistinguible para el pipeline.

**Fix**: los helpers dejan propagar `IntegrationError` tipado;
`search_events()` solo hace fallback al segundo endpoint cuando el
primero falla, y propaga el primer error si AMBOS fallan. Regla:
`[]` solo es legítimo cuando MISP respondió al menos una vez.


## BUG-097 — Errores de transporte aplanados a `False`/`[]`/`IntegrationError` (P0.2)

**Síntoma**: `except: return False` confundía "servicio caído" con
"respuesta negativa" en `login()`, `delete_workflow()`,
`download_remote_apps()`; los 5 verbos de `BaseHTTPClient` aplanaban
timeout/conn/HTTP al mismo `IntegrationError` — el breaker no podía
distinguir fallo de infra de fallo de dominio.

**Fix**:
- Jerarquía tipada en `common/exceptions.py`:
  `IntegrationTimeoutError`, `IntegrationAuthError` (401),
  `IntegrationAuthorizationError` (403), `IntegrationRateLimitError`
  (429), `IntegrationUnavailableError`, `IntegrationPayloadError`,
  y marcador `RetryableError` (padre de Unavailable + RateLimit).
- `BaseHTTPClient._translate_error()` centraliza el mapeo
  `requests.Timeout`→Timeout, `ConnectionError`→Unavailable,
  `HTTPError`→Auth/AuthZ/RateLimit por status — los 5 verbos lo usan.
- Métodos bool operativos: `resp.ok==False` sigue siendo `False`
  (respuesta de dominio), transporte → `raise` tipado.
- `health_check()` mantienen semántica bool pero ahora loguean la causa.
- 4 tests que codificaban el comportamiento tragado reescritos como
  regresiones del nuevo contrato.


## BUG-098 — `get_latest_documents()` no ordenaba: "latest" era orden de segmento (P0.3)

**Síntoma**: `search(size=N)` con `match_all` devuelve hits por orden
interno de segmentos/Lucene, NO por recencia — "latest" era un nombre
incorrecto; alertas reindexadas aparecían como más recientes.

**Fix**: `sort=[{"@timestamp": {"order": "desc",
"unmapped_type": "date"}}]` — `unmapped_type` mantiene la query
funcionando en índices sin el campo. Tests: orden desc solicitado,
índice vacío, empates de timestamp no se descartan.


## BUG-099 — severity=0 violaba el schema de ingesta propio (P0.4)

**Síntoma**: `AlertGenerator.generate_benign()` emitía
`severity ∈ {0,1}` mientras `AlertIngestSchema` exige `severity ≥ 1`
(`AlertSeverity.LOW=1`) — el generador producía alertas que la propia
API rechazaba con 422.

**Fix**: `severity=1` fijo (LOW; el ruido ya se modela con
`alert_type="benign"`). Tests de contrato: 50 benignas + 50 maliciosas
siempre `≥1`.


## BUG-100 — Shuffle: `requests.Session()` nuevo por webhook (leak) (P0.5)

**Síntoma**: `send_webhook_payload()` creaba una `Session()` local por
llamada — un pool de conexiones/sockets huérfano por cada alerta
reenviada a Shuffle, pese a que `__init__` ya creaba
`_webhook_session` con pool dimensionado y `close()` la cerraba.

**Fix**: usa `self._webhook_session`. Tests: dos envíos comparten la
misma sesión; `close()` la cierra. Efecto secundario descubierto: los
tests viejos parcheaban `requests.Session` — el de éxito llegó a hacer
una request REAL a localhost:5001 (recibió 401). Ahora mockean
`_webhook_session.post` — ya no hay escape de red en unit tests.


## BUG-101 — Validador de credenciales validaba rutas inexistentes → éxito vacío (P0.6)

**Síntoma**: `_get_file_lists()` apuntaba a `src/soar_lab/scripts/setup/`
(elimidado en la reorganización a `scripts/` raíz) y a
`infrastructure/external/integrations/cortex_client.py` (nunca
existió). Resultado: todos los checks Python eran warnings
"File not found" y `validate_credentials()` devolvía `True` sin
validar NADA — falso verde en `make validate-credentials`.

**Fix**:
- Descubrimiento con `Path.rglob`: compose bajo
  `infra/docker/compose/**/docker-compose*.yml`, scripts bajo
  `scripts/**/*.py` (canónico), configs `thehive.conf`/`cortex.conf`
  bajo `infra/docker` y `runtime/config`.
- Lista de descubrimiento vacía → ERROR (no warning): "no hay ficheros
  que validar" ya no puede suplantar "todo validado".
- Fixture de tests actualizado: un repo "válido" debe incluir
  `scripts/` (el mock anterior modelaba un repo roto y pasaba).


## BUG-102 — Cuatro definiciones incompatibles de `severity` (CFG-001..005)

**Síntoma**: la misma entidad Alert tenía cuatro contratos distintos:
`AlertSeverity` (enum int 1-4), `SeverityLevel` (str base-0 "0"-"3" en
config/schemas), `AlertValidator.VALID_SEVERITIES=(0,1,2,3)` (aceptaba
0 — violando el schema de ingesta — y rechazaba 4 CRITICAL), e inline
`1..5` en `AlertIngestSchema`. El KPI `critical_count` usaba
`severity == 3` — contaba HIGH como CRITICAL y CRITICAL (4) jamás.
El simulador hardcodeaba `severity: 3` en 23 lugares con doc
"3=high/critical" (una quinta escala informal).

**Fix**: `AlertSeverity` → `IntEnum` canónico (1-4, escala
TheHive/MISP). `VALID_SEVERITIES` deriva del enum; `kpi_analyzer` usa
`>= AlertSeverity.CRITICAL`; `AlertIngestSchema` bounds 1-4; simulador
referencia `int(AlertSeverity.HIGH)`; `SeverityLevel` eliminado y
`RansomwareAlert.severity` migrado. Guardia anti-regresión: test que
falla si `SeverityLevel` reaparece.


## BUG-103 — Containment `mode` str libre: downgrade silencioso (CFG-016/017)

**Síntoma**: `mode: str` + `(mode or "simulated").lower() == "enforce"`.
Un typo (`"enforc"`, `"ENFORCE"`) caía silenciosamente al path
simulado — el operario creía haber contenido el host y no pasó nada.
El script de workflow incluso enviaba `"simulation"` (tercera grafía
aceptada por accidente).

**Fix**: `mode: Literal["simulated","enforce"]` — inválido → 422.
Callers migrados a `"simulated"` canónico (script containment.py,
TC-31, test unitario).


## BUG-104 — `severity: true` JSON se aceptaba como LOW (pydantic lax bool→int)

**Síntoma**: con `severity: int | str`, pydantic coerce `True` → `1`
en modo lax ANTES del field_validator — un JSON `"severity": true`
pasaba como severity LOW legítimo.

**Fix**: `_severity_bounds` a `mode="before"` + rechazo explícito de
`isinstance(v, bool)`. Cubierto por test.


## BUG-105 — IPValidator solo IPv4 vía regex; schemas IPv4Address (CFG-048/049)

**Síntoma**: `IPValidator` usaba regex IPv4-only; `RansomwareAlert` y
`NetworkEvent` tipaban `IPv4Address` — alertas con IOCs IPv6 (comunes
en telemetría moderna) quedaban rechazadas o sin validar.

**Fix**: `IPValidator` sobre `ipaddress.ip_address` (v4+v6, zone IDs,
compressed); schemas a `IPvAnyAddress`; `is_valid_ip_address` idem.
Tests parametrizados v4/v6/válidos/inválidos.


## BUG-106 — `.env.full` ganaba a variables de entorno reales (anti-12-Factor) (CFG-031/032)

**Síntoma**: `settings.py` cargaba `.env.full` con `override=True` —
cualquier var de entorno real perdía contra el fichero, incluyendo
config inyectada por orquestador/CI. Razón histórica documentada:
scripts regeneran claves en `.env.full` y shells con vars obsoletas
ganaban por el lado contrario.

**Fix**: `override` gobernado por `SOAR_DOTENV_OVERRIDE` (default off =
12-Factor correcto; opt-in `=1` para el workflow de regeneración de
claves). conftest mantiene su propio override para tests.
Auto-resolución `BASE_DIR` (CFG-034): `Path(__file__).parents[3]` —
`import soar_lab.interfaces.api` ya no explota sin la var.


## Residual CFG (backlog)

EPIC-2 (validadores paralelos→Pydantic único), EPIC-5 (Settings
god-dict→nested pydantic-settings), EPIC-6 (ConfigService único,
os.environ directos), EPIC-8 defaults audit, EPIC-9/10 contratos+
JSON-schema oficial, EPIC-12..15 (structlog, mutation>80%, OpenAPI
gen, oasdiff, config-lint/doctor, fitness functions extra). Indexado
en el todo — no completado, no fingido.


## BUG-107 — Path traversal en `FilesystemStorage` + `read_file` mentía en el tipo (BL-FS-001/003)

**Síntoma**: `write(key)` hacía `self._base / key` sin validar — `write("../../etc/x")`
escribía fuera del almacenamiento (misma vía en `read`/`delete`/`exists`/`list_keys`/
`store_backup_metadata`). `read_file` devolvía `None` con anotación `-> str` y además
tragaba TODOS los errores (permisos, encoding) indistinguibles de "no existe".
`main.py` usaba un path absoluto `/app/api-docs.html` apoyándose en el propio agujero.

**Fix**: `_resolve_key` — rechaza absolutas, `..`, claves vacías y symlinks que
escapan vía `.resolve()`+`relative_to`, en TODAS las ops key-based (`*_file`/
`*_directory` con paths explícitos quedan fuera del scope, contrato del backup).
`read_file` → `str | None`: `None` solo = ausente; I/O/decode propagan.
`UnsafeStorageKey(ValueError)` específica. Tests adversariales: `../..`, absolutas
POSIX/Windows, symlink escape, metadata, prefijos de `list_keys`.


## BUG-108 — `proc.returncode or 0`: `None` coaccionado a éxito (BL-TEST-001)

**Síntoma**: `pytest_test_runner` y `subprocess_runner` devolvían
`returncode: proc.returncode or 0` — si el proceso terminaba con estado
desconocido (`None`), el runner reportaba éxito: falso-verde potencial.

**Fix**: `returncode if returncode is not None else -1` en ambos.
`SubprocessResult.success` ya era correcto (`== 0`); el campo ahora también
es honesto. Tests con FakeProc(returncode=None) → -1 + success=False.


## BUG-109 — `load_password` leía credenciales por substring y desde CWD (BL-SEC-010)

**Síntoma**: buscaba `"SHUFFLE_DEFAULT_PASSWORD" in line` — aceptaba líneas
comentadas (`# SHUFFLE_DEFAULT_PASSWORD=x`) y nombres parecidos
(`MY_SHUFFLE_DEFAULT_PASSWORD`); `Path(".env.full")` dependía del CWD del
proceso; tragar `Exception` devolvía "" silencioso.

**Fix**: `_dotenv_lookup` con parsing estricto `KEY=value` (comentarios
saltados, key exacto, primer `=` separa, quotes stripped), repo_root fijo
desde `__file__.parents[4]` (nunca CWD), env var con precedencia. 6 tests
adversariales (comentario, nombre parecido, `=` en valor, quotes, ausente,
precedencia).


## BUG-110 — TLS `verify=False` como default en producción (BL-SEC-001/002)

**Síntoma**: `HTTPAlertSender.__init__` hardcodeaba `self._session.verify=False`
(MITM en el envío de alertas al webhook); composition root tenía
`default_verify_ssl=False` + `verify_ssl_config={...: False}` inline — defaults
inseguros invisibles fuera de `.env`.

**Fix**: `verify_tls: bool = True` parámetro explícito + warning al desactivar;
`send_alert.py` lee `ALERT_SENDER_VERIFY_TLS` (default true, opt-out explícito);
composition deriva `AIOHTTP_VERIFY_TLS`/`THEHIVE_VERIFY_TLS`/`CORTEX_VERIFY_TLS`/
`SHUFFLE_VERIFY_TLS` con default `true` — ya no hay `False` hardcodeado en src.


## BUG-111 — Rate limiter bypasseable por `X-Forwarded-For` forjado (BL-RATE-003)

**Síntoma**: `_client_key` tomaba `XFF.split(",")[0]` de CUALQUIER peer — un
cliente rotando el header creaba buckets frescos infinitos → bypass total del
throttle de fuerza bruta (`/auth/*` incluido). El test existente codificaba
la vulnerabilidad (dos XFF = dos buckets).

**Fix**: XFF solo se honra si el peer TCP directo pertenece a
`RATE_LIMIT_TRUSTED_PROXIES` (CIDRs; default vacío = ignorar XFF = fail-closed);
resolución right-to-left saltando proxies confiables; cap 20 hops; validación
`ipaddress` (v4/v6); token Bearer sigue keyed por fingerprint sha256[:16].
Test viejo reescrito como `test_spoofed_xff_does_not_bypass_limit`.


## BUG-112 — `send_batch` abandonaba workers zombie tras `join(timeout=30)` (BL-CONC-001/002)

**Síntoma**: al expirar el join, los threads seguían consumiendo la cola y
enviando en background mientras el caller recibía `{"error": "worker timeout"}`
— si reintentaba, envíos duplicados. Un lote agotado mentía sobre su estado.

**Fix**: deadline absoluto `batch_timeout` + `threading.Event` de cancelación
cooperativa chequeada entre items; el productor deja de encolar al expirar;
los pendientes reportan `status_code=504, error="batch deadline exceeded"`
(distinto de 503 backpressure y de fallo de envío); join con presupuesto
restante + grace tras cancelación. Tests: batch lento → 504 sin zombies,
503 por cola llena, validación de parámetros.