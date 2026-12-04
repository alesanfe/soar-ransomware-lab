---
id: DOC-17-TECHNICAL-BACKLOG-9OF10
title: "17 — Backlog Técnico Priorizado: de 7.9 a 9.0+"
description: "Documento vivo. Cada ítem se marca DONE solo cuando cumple su Definición de Hecho completa (§4.3), con evidencia E3/E4 preservada en `reports/`."
type: explanation
subtype: backlog
audience: [maintainer, reviewer]
owner: soar-team
status: active
criticality: medium
language: es
created: 2026-11-09
last_reviewed: 2026-12-02
next_review: 2027-12-02
review_cycle_days: 365
related: [DOC-CONVENTIONS-BACKLOG, DOC-SESSION-LOGS-1, DOC-SESSION-LOGS-2, DOC-INDEX, DOC-18-E2E-SUITE-BACKLOG-9OF10]
tags: [explanation, backlog]
---

# 17 — Backlog Técnico Priorizado: de 7.9 a 9.0+

> Documento vivo. Cada ítem se marca DONE solo cuando cumple su Definición de
> Hecho completa (§4.3), con evidencia E3/E4 preservada en `reports/`.

## Índice

- [1. Resumen](#1-resumen)
  - [1.1 Objetivo](#11-objetivo)
  - [1.2 Contexto](#12-contexto)
- [2. Alcance](#2-alcance)
  - [2.1 Qué cubre](#21-qué-cubre)
  - [2.2 Límites](#22-límites)
  - [2.3 Dependencias](#23-dependencias)
- [3. Contenido principal](#3-contenido-principal)
- [4. Validación](#4-validación)
  - [4.1 Verificación](#41-verificación)
  - [4.2 Criterios de aceptación globales](#42-criterios-de-aceptación-globales)
  - [4.3 Evidencias](#43-evidencias)
- [5. Problemas y consideraciones](#5-problemas-y-consideraciones)
  - [5.1 Limitaciones](#51-limitaciones)
  - [5.2 Riesgos](#52-riesgos)
  - [5.3 Recomendaciones](#53-recomendaciones)
  - [3.33 Sesión 2026-11-08 (cont. 18) — resiliencia/observabilidad/supply-chain/K8s](#333-sesión-2026-11-08-cont-18--resilienciaobservabilidadsupply-chaink8s)
  - [3.34 Ventana E4 ejecutada (2026-11-09) — evidencia real sobre el stack vivo](#334-ventana-e4-ejecutada-2026-11-09--evidencia-real-sobre-el-stack-vivo)
  - [3.35 CLEAN-01 ejecutada (2026-11-09, cont.) — reset fresco + suite E2E completa verde](#335-clean-01-ejecutada-2026-11-09-cont--reset-fresco--suite-e2e-completa-verde)
  - [3.36 Backlog GRAF-E1..E12 ejecutado (2026-11-09, cont.) — observabilidad a 9.5](#336-backlog-graf-e1e12-ejecutado-2026-11-09-cont--observabilidad-a-95)
  - [3.37 Cierre de deuda observabilidad residual (2026-11-09, cont. 2)](#337-cierre-de-deuda-observabilidad-residual-2026-11-09-cont-2)
  - [3.38 Cierre de deuda residual post-3.37 (2026-11-10)](#338-cierre-de-deuda-residual-post-337-2026-11-10)
  - [3.39 Sesión 2026-11-10 — cierre del backlog DT/H/O/A + TC-35 + fix MTTR](#339-sesión-2026-11-10--cierre-del-backlog-dthoa--tc-35--fix-mttr)
  - [3.40 Cierre de TODA la deuda residual (2026-11-10, cont.)](#340-cierre-de-toda-la-deuda-residual-2026-11-10-cont)
  - [Sesión resiliencia/safety (TC-36..39 extendidos)](#sesión-resilienciasafety-tc-3639-extendidos)
- [6. Referencias](#6-referencias)

## 1. Resumen

### 1.1 Objetivo

Convertir los hallazgos de la auditoría ISO/IEC 25040 (`docs/16`) y del
scorecard de 16 campos (`docs/15`) en un backlog ejecutable que eleve la
nota holística de ~7.9/10 a ≥9.0/10, con evidencia reproducible por ítem.

### 1.2 Contexto

- Scorecard actual: ~7.94/10 (`docs/15`); auditoría live con gates: 5.9/10
  (`docs/16`, GATE-2 por auth deshabilitada en despliegue lab).
- Este backlog define la ruta a ≥9.0 con gates explícitos (§3.4) que deben
  cumplirse con evidencia E4 antes de reclamar la nota.

## 2. Alcance

### 2.1 Qué cubre

Los 16 campos del scorecard: arquitectura, núcleo SOAR, API, integraciones,
infraestructura, seguridad, testing, proceso de defectos, observabilidad,
rendimiento, resiliencia, documentación, DevOps/CI, mantenibilidad,
estándares y frontend/UX.

### 2.2 Límites

- `.env.full` es intencional en este laboratorio; su presencia no es un
  defecto (riesgo residual documentado en `docs/16` §SEC-01).
- La contención real permanece protegida por `SOAR_CONTAIN_ENFORCE` y
  allowlist `victim_*`; este backlog no habilita contención destructiva.

### 2.3 Dependencias

Cadena E2E (`TC-00..TC-33` + KPI) en ejecución sobre el stack actual. Los
ítems que recrean contenedores o regeneran el workflow se ejecutan DESPUÉS
de que la cadena finalice (§3.5, orden de despliegue).

## 3. Contenido principal

<!-- split-monolith:v1 -->

> Este documento era un monolito. El contenido se dividió en documentos temáticos — este índice es el mapa de navegación.

| Documento | Contenido |
|---|---|
| [`backlog/conventions-backlog.md`](backlog/conventions-backlog.md) | Convenciones, estado y backlog priorizado — secciones 3.1, 3.2, 3.3, 3.4, 3.5, 3.6 |
| [`backlog/session-logs-1.md`](backlog/session-logs-1.md) | Registro de sesiones 2026-11-07/08 (1) — secciones 3.7, 3.8, 3.9, 3.10, 3.11, 3.12, 3.13, 3.14, 3.15, 3.16 |
| [`backlog/session-logs-2.md`](backlog/session-logs-2.md) | Registro de sesiones 2026-11-08 (2) — secciones 3.17, 3.18, 3.19, 3.20, 3.21, 3.22, 3.23, 3.24, 3.25, 3.26, 3.28, 3.29, 3.30, 3.31, 3.32 |

## 4. Validación

### 4.1 Verificación

- Cada ítem exige: código/config + test automatizado + ejecución real +
  evidencia en `reports/` + documentación + sin regresiones.
- La nota solo se recalcula tras verificación E4 del ítem, no al escribirlo.

### 4.2 Criterios de aceptación globales

DoD por ítem: implementación; lint/format; tipado; tests unitarios y de
error; regresión si corrige defecto; integración/E2E si aplica; doc;
OpenAPI si toca API; métricas; sin secretos; sin CVEs críticos nuevos;
evidencia guardada; criterios verificados; matriz de marcos y scorecard
actualizados.

### 4.3 Evidencias

- Tests nuevos: `tests/unit/test_workflow_service_token.py` (4),
  `test_require_api_auth.py::test_default_enforces_auth`,
  `test_docker_socket_access.py::test_readonly_consumers_mount_socket_ro`.
- Última ejecución local: 26/26 verde (2026-11-05 22:48, seed 1366215114).

## 5. Problemas y consideraciones

### 5.1 Limitaciones

- El flip de env no afecta al stack en ejecución hasta recreate: entre
  `.env.full=true` y el recreate hay una ventana donde el live sigue con
  auth OFF — intencional para no romper la cadena E2E.
- ~~El pin de Actions queda congelado en el SHA actual~~ — **RESUELTO
  2026-11-15**: `.github/dependabot.yml` ya cubre el ecosistema
  `github-actions` (líneas 69–73), los SHA reciben PRs de bump.

### 5.2 Riesgos

- Regenerar el webhook antes de tiempo reemplaza `workflow_id` y puede
  confundir TCs en vuelo — por eso §3.5 ordena la secuencia post-cadena.
- `trufflehog --only-verified` reduce falsos positivos pero puede omitir
  secretos no verificables — aceptado para este laboratorio.

### 5.3 Recomendaciones

- Ejecutar §3.5 en cuanto termine la cadena; no acumular más cambios de
  seguridad sin verificación E4.
- Rendimiento: el cuello de botella medido (§3.8) es la cadena secuencial
  de ~20 nodos del workflow (P50=266 s); paralelizar analyzers en Shuffle
  es el mayor retorno estructural. La admisión ya está a nivel producción
  (P95=174 ms, queue-wait 7 ms).

### 3.33 Sesión 2026-11-08 (cont. 18) — resiliencia/observabilidad/supply-chain/K8s

**Entregado (verificado):**

- **UUIDv7** — `common/ids.py` (RFC-9562, lock thread-safe, hex completo →
  orden + unicidad); `new_id(prefix)` migrado a `alert_admission`
  (alr-/adm-), `trace_context`, `http_alert_sender`, `run_context_mixin`.
  12/12 tests.
- **Bulkheads (RES-03)** — `resilience/bulkhead.py`: `Bulkhead` sync
  (queue permit + slot permit, fail-fast `BulkheadFullError`→503
  `IntegrationUnavailableError`) + `AsyncBulkhead`; `GLOBAL_BULKHEAD` (64
  conc/256 queue) + per-cliente en `BaseHTTPClient._run` (env
  `SOAR_BULKHEAD_*`). Regresión hallada y arreglada en la propia sesión:
  `self._session.verify` quedó tragado dentro de `_run` (unreachable).
  253/253 tests clientes+bulkhead.
- **mypy-strict** — `strict=true` en overrides gotea a los 161 ficheros
  en esta versión (155 errores espurios); sustituido por el set de flags
  strict explícitas por-módulo en `soar_lab.common.*` + domain stats.
  `warn_redundant_casts` es global-only → retirada del override.
  `mypy src/soar_lab`: 0 errores. Fix preexistente: `secret_generator`
  `key: list[str]`.
- **Locust formal** — `scripts/perf/run_load_report.py`: wrapper headless
  → `reports/perf/load_report.json` (schema `soar.load-report.v1`,
  veredicto PASS/WARN/FAIL vs SLO P95≤1s/fail≤1%; dry-run sin locust).
  `make load-report` en ambos Makefiles. 10/10 tests.
- **Chaos formal (RES-02 ext.)** — `scripts/perf/chaos_campaign.py`:
  multi-escenario sobre `chaos_lite` (cortex/thehive/misp pause),
  verificación de recuperación healthy entre fallos (sin compounding),
  informe `chaos-campaign-<ts>.json` con veredicto y max recovery.
  `make chaos-campaign`. 6/6 tests.
- **OTel stack (OBS-01)** — otel-collector 0.114 (OTLP :4317/4318 →
  Tempo) + tempo 2.6.1 en `docker-compose.logging.yml`; datasource Tempo
  en `grafana-datasources.yml(.template)` con `tracesToLogsV2`→Loki y
  `derivedFields` trace_id→Tempo; `OTEL_*`+`SOAR_BULKHEAD_*` env en
  `docker-compose.api.yml`. `check_grafana_provisioning`: 4 uids OK.
- **Contracts (TEST-01 ext.)** — `tests/contracts/cortex.json` +
  `misp.json` extraídos de los fixtures inline (misma forma que
  `thehive.json`); fixtures ahora cargan el artefacto. 13/13.
  Decisión documentada: Pact framework NO se adopta — el suite
  contract-compliance + schemas JSON por integración + TC-34 webhook
  matrix cubren la verificación sin añadir broker/FFI deps.
- **cosign-E4 (SUP-02)** — release.yml verificado completo (keyless
  sign + provenance max + SBOM + verify self-gate + actions SHA-pin).
  Nuevo `docs/security/image-signing.md` (verify + verify-attestation +
  límites honestos). Residual declarado: tag push real + scorecard ≥8.5.
- **Helm skeleton** — `charts/soar-api/` (Deployment+Service+SA+NP+HPA,
  non-root/ro-FS/cap_drop/seccomp, secrets solo por `secretEnvRefs`,
  OTEL/bulkhead env). Test estructural 8/8 (helm binario ausente →
  render completo queda para CI).
- **SEC-03 residual** — `DOCKER_PROXY_HOST/PORT`→docker-socket-proxy en
  hardened para el forward socat a workers + `IMAGES:1` en whitelist.
  Bug de test arreglado: `yaml.safe_load(Loader=)`→`yaml.load(Loader=)`;
  check en vivo corregido (Desktop vs Linux nativo). 15/15 architecture.

**Deuda añadida explícitamente:** ninguna — cada ítem deja gate o
documentación honesta. Pendiente de ventana: `make load-report` real,
`make chaos-campaign` real, stack recreate con hardened+OTEL para E4.

### 3.34 Ventana E4 ejecutada (2026-11-09) — evidencia real sobre el stack vivo

La ventana aprobada se ejecutó con resultados reales (no dry-run):

- **OTel E2E E4** — stack recreate con `OTEL_ENABLED=1`
  (`.env`); `soar_tempo`+`soar_otel_collector` UP, API exportando spans
  OTLP→collector→Tempo. Verificado: `GET /api/search` en Tempo devuelve
  trazas `soar-api` reales (`GET /health`, `POST`); Grafana lista el
  datasource `Tempo` con trace-link a Loki. Cadena completa
  instrumentación→collector→backend→UI.
- **`make chaos-campaign` real — PASS 3/3.** Fallo inyectado real
  (pause 30 s) sobre `soar_cortex`, `soar_thehive`, `soar_misp`
  mid-workflow: `fault_overlapped_execution: true`, workflow llega a
  `FINISHED`, recovery 10.2–20.2 s (< SLO 120 s). Artefactos:
  `reports/perf/chaos-campaign-1794209389.json` + 3 `chaos-*.json`.
- **`make load-report` real — PASS.** Locust en contenedor propio en
  `soar_net` (sin port-proxy; `locustio/locust:2.32.4`), 30 users/90 s:
  **15 583 req, 0 fallos, admisión P95 = 67 ms, p99 = 230 ms,
  175.7 req/s** — SLO admisión (P95 ≤ 1 s, fallos ≤ 1 %) cumplido con
  margen ×15. Artefactos: `reports/perf/load_report.json`,
  `locust_report.html`, CSVs. Stream `soar:admissions` purgado tras el
  run (tráfico de test, no datos).

**Bug real encontrado por la propia campaña (deuda corregida):**
`workflowexecution-*` rota por ISM y 10+ ficheros consultaban el literal
`-000001` → invisible cualquier ejecución nueva tras rollover
`workflowexecution-000002`. Además el template de Shuffle no mapeaba
`execution_argument` → mapping `text`+`.keyword` rompía el wildcard
term-level. Fixes: (a) todos los literales → alias `workflowexecution`
(src, scripts, tests); (b) queries wildcard → `bool.should` sobre
`execution_argument`+`.keyword`; (c) template parcheado en vivo +
`configure_es.py` lo persiste (`execution_argument: keyword` en próximos
rollovers). Otros aprendizajes → AGENTS.md (`../config/` relativo al
primer `-f`, `SHUFFLE_DEFAULT_APIKEY` stale, XTRIM tras load).

### 3.35 CLEAN-01 ejecutada (2026-11-09, cont.) — reset fresco + suite E2E completa verde

`make reset && make up` sobre stack limpio (OTEL persistió vía `.env`
regenerado, datasource Tempo y template `soar_workflowexecution_kw`
reaplicados por `configure_es.py`). Defectos reales destapados y
corregidos en la ventana:

- **Patch worker 0001 en CRLF** rompía `git apply` → LF + `.gitattributes`.
- **`update_env_from_webhook.py` corre en host** (no en contenedor; el
  contenedor no monta `.env.full`) con `SHUFFLE_OPENSEARCH_URL` al puerto
  publicado; clave sincronizada antes de recrear `soar_api`.
- **Credenciales post-reset**: TheHive key renovada persistida solo a
  `runtime/results/thehive_api_key.txt` (`.env.full` no montado) → sync
  host-side; Cortex key idem vía `reset_cortex.py`+`sync_cortex_key.py`.
- **Discos al 94 %** → flood-stage + timeouts de escritura OpenSearch
  bajo ráfaga → `refresh_interval` subido en índices calientes.
- **`workflowexecution`/`execution_id`/`workflow_id`/`status` con
  mapping `text`+`.keyword`** (dynamic) → todas las queries migradas a
  `bool.should` campo+`.keyword`; helper común en `common/opensearch.py`;
  template propio prioridad 250 creado por `configure_es.py` cubre el
  índice plano y `-NNNNNN` (`status`/`execution_*` keyword).
- **TH5 `customFields` lista→dict** normalizado en `_alias` del cliente
  (tests esperan forma TH3) — TC-14 verde.
- **`_createdAt`→`createdAt`/`number`→`caseId`** añadidos al alias.
- **TheHive case refs en scripts Shuffle**: la respuesta real va envuelta
  `message.body._id` (no `body._id`); `build_metrics_json.py` acepta
  ambas. Workflow vivo parcheado directo en OpenSearch (`PUT` del API
  rechaza el objeto persistido) + **`docker restart soar_shuffle_backend`
  obligatorio** (el backend cachea la def en memoria).
- **Dedup TheHive real y verificado**: `dedup_or_create_case.py` busca
  por `alert_id` (tags/descripción) con `sort number desc` antes de
  crear — 3 envíos idénticos → 1 caso (`deduped:true`).
- **`API_DOCS_ENABLED`** — hardened overlay fija `spec` → `/docs` 404;
  `true` en `.env` + `docker compose up -d api` (restart no re-interpola).
- **Falsos FAIL de test (no del sistema)**:
  - TC-26 storm: substring `aid` matcheaba `aid-10` → regex boundary.
  - TC-26 dup: `match alert_id` (analyzed) sumaba docs ajenos →
    `term alert_id.keyword`.
  - TC-33: `/app/runtime` root-owned en el contenedor → tmpdir picker
    (`/tmp` primero) + retry ×3 de descarga (timeout mid-stream de GitHub).
- **KPI-05** webhook 500 ×15 — ventana del workflow roto; verde tras el
  parche.

**Resultado E2E CLEAN-01**: runner detached 166 tests → 156 PASS /
10 FAIL; rerun de los 10 tras fixes → **10/10 PASS → 166/166** (más
TC-00→04 = 21 PASS previos). Evidencia: `reports/perf/e2e-rerun-status.txt`,
`e2e-rerun2-status.txt`, logs por test en `e2e-rerun{,2}-logs/`.

### 3.36 Backlog GRAF-E1..E12 ejecutado (2026-11-09, cont.) — observabilidad a 9.5

Ejecución completa del backlog priorizado de observabilidad (60+ items).
Detalle y evidencias en `docs/19-eval-observability-stack.md` §"Backlog GRAF
ejecutado" y runbooks en `docs/20-observability-runbooks.md`. Resumen:

- **Dominio canónico anti-self-match** aplicado a dashboards Y alert rules
  (`compose_service!~"loki|grafana.*|prometheus|cadvisor|tempo|otel-collector|promtail"`);
  guardas: `scripts/quality/validate_dashboards.py` (estático, 0 violations)
  + TC-35 `test_error_query_excludes_observability_stack` (E2E).
- **Legacy eliminado**: `grafana-dashboard-soar-kpis.json` borrado;
  `kpi-dashboard.json` es la fuente única (TC-KPI-02 migrado).
- **Ventanas temporales**: `timeFrom: 30d` en agregaciones KPI; macros
  `${__from:date:seconds}`/`${__to:date:seconds}` verificados interpolando en
  `urlPath` del JSON datasource (tabla de trazas respeta rango global).
- **Nuevas capacidades con datos reales**: DLQ/Redis Streams lag, alert-rule
  state (alertlist + timeline + metamonitoring `grafana_rule_eval_error`),
  ES cluster health vía `elasticsearch-exporter` (`job=elasticsearch`,
  `{color=green}=1`), p50/p95/p99 reales con `histogram_quantile` sobre
  `traces_spanmetrics_latency_bucket` (p99≈29ms medido).
- **Contrato operativo de alertas**: 10 reglas con `severity`
  (critical/warning/info), `team: soar-ops` y `runbook` → docs/20 RB-01..07.
  Alerting real verificado: 21 notificaciones `firing` + 1 `resolved`
  entregadas al webhook del API.
- **Tests**: TC-35 ampliado 11→17 tests (17/17 verde): render de los 49
  paneles, exporter scraped+green, reglas provisionadas/sanidad, anti
  self-match, p99, descripciones.
- **Defectos corregidos**: YAML `summary:` empezando por `>` (crash-loop de
  Grafana), flag inexistente `--es.ca-skip-verify` del exporter, label
  `color` vs `status` en la query de cluster health (test).
- **Hallazgo real**: filesystem de datos ES al ~94% (6% libre) — riesgo
  flood-stage documentado en RB-03.
- **SLOs + ownership + retención** documentados (AGENTS.md §Observability,
  docs/20 §4.3). GRAF-062 (vista exec-by-exec) no ejecutado: P3 justificado.

### 3.37 Cierre de deuda observabilidad residual (2026-11-09, cont. 2)

La deuda "aceptada" de §3.36 (GRAF-D3/D5/D6/D8/D9/D10 + disco ES + GRAF-062)
se atacó con fixes reales verificados — detalle en docs/19 §"Quinta revisión":

- **D6 + disco ES**: bind-mounts `runtime/data/*` → named volumes reales
  (`soar_es_data`, `soar_loki_data`, `soar_grafana_data`, `soar_tempo_data`,
  `soar_prometheus_data`, `soar_s3_data`). Bug de merge corregido: las defs
  bind-mount de `docker-compose.yml` persistían via `driver_opts` tras el
  merge con el file de logging. ES migrado con `alpine cp -a`, cluster
  **green** e índices intactos; el exporter mide ahora el disco Docker:
  **92% libre** (antes 6%). `docker image prune -a` recuperó 8.57GB del host.
- **D5**: SeaweedFS 4.53 (`s3` + `s3-init` one-shot que crea buckets
  `loki`/`tempo` vía `weed shell` — autoCreateBucket no basta con clientes
  que LISTan antes de PUT). Loki `common.storage.s3`, Tempo `backend: s3`,
  credenciales IAM por env. MinIO descartado por pull-denied de Docker Hub.
- **D3**: `scripts/maintenance/grafana_dashboards_deploy.py` — epoch-version
  bump monotónico + validación + recreate con el set completo de compose
  files. `make grafana-reload` / `make check-grafana` (paridad win/linux).
- **D8**: `HttpAlertSender.send()` retry 3× con backoff sobre 5xx/429/
  `RequestException` (4xx nunca; excepciones no-HTTP caen en el except
  genérico). 23/23 tests unit reescritos al nuevo contrato.
- **D9**: renderer `shm_size: 512m` + concurrency 3 — burst de 12 renders
  en 41s sin degradación (previamente degradaba ~render 25).
- **D10**: nginx `listen 8444 ssl` → grafana:3000 con cert `soar.local`
  **firmado por la CA del lab** (SANs soar.local/grafana/localhost/127.0.0.1)
  — el anterior era autofirmado. Verificado TLSv1.3 contra ca.crt.
- **GRAF-062**: panel 10 "Workflow executions (exec-by-exec)" en soar-logs —
  JSON datasource `workflowexec-json`→OpenSearch, alias `workflowexecution`,
  `script_fields` painless con guard de `completed_at` vacío/cero
  (EXECUTING→"running"). Render PNG real verificado con 397 ejecuciones.
- **Deriva**: rutas stale de `grafana-datasources.yml` corregidas en
  `generate_env.py`/`rotate_secrets.py` (el archivo que generaban nunca se
  montaba — la fuente real es `config/templates/`→`runtime/config/`).

### 3.38 Cierre de deuda residual post-3.37 (2026-11-10)

La lista residual de §3.37 quedó ejecutada — evidencia en docs/19
§"Sexta revisión":

- **TLS interno (GRAF-D10 completo)**: loki/tempo/prometheus/grafana HTTPS
  con certs de la CA del lab (`certs/{loki,tempo,prometheus,grafana}.{crt,key}`).
  Verifican: promtail→loki (`tls_config.ca_file`), grafana→4 datasources
  (`secureJsonData.tlsCACert` PEM embebido en template), prometheus→4 jobs
  (`scheme: https` + `ca_file`), tempo→prometheus remote_write, API health
  (`health_check_ssl_config` pinna `/app/certs/ca.crt`; nuevo tipo
  `VerifySSL = bool | str` en `http_client`), nginx 8444→grafana
  (`proxy_ssl_verify on` + `proxy_ssl_trusted_certificate`). Superficie
  residual en claro documentada: OTLP gRPC, ES/OS, api:8000 (RB-13).
  `curl --cacert` (sin -k) → 200 en los 4 endpoints; **TC-35 17/17** en 187s.
- **Replicación S3**: `s3-vol2` (volume, rack2, `-max=64`) +
  `-master.defaultReplication=010`. Backfill ejecutado:
  `volume.configure.replication -collectionPattern="*"` +
  `volume.fix.replication -apply` → 35 vols por rack, 0 under-replicated
  (RB-14). Límite: filer/gateway single-instance, mismo host.
- **VHDX**: `scripts/maintenance/compact_vhdx.ps1` — guardas (rechaza si
  Docker/WSL activo), Optimize-VHD o diskpart, `-AutoStop` para el ciclo
  completo (RB-08/RB-15).
- **Historial fs loki/tempo**: `archive_legacy_data.py` ejecutado — 6 dirs,
  1837 ficheros, ~255MB → `runtime/backups/legacy/*.tar.gz` verificados
  (141MB); orígenes borrados.
- **Shuffle 5xx — causa raíz eliminada**: `opensearch_data` era bind-mount
  Windows → migrado a `soar_opensearch_data` (397 execs conservados,
  yellow single-node). Burst 15 alertas: 0 timeouts, 0 persist-failures,
  0 5xx API. Antes: `timeout awaiting response headers` recurrentes.
- **Promtail**: `positions.filename: /tmp/positions.yaml` — fin de errores
  `read-only file system` (tmpfs ephemeral by design).

### 3.39 Sesión 2026-11-10 — cierre del backlog DT/H/O/A + TC-35 + fix MTTR

Backlog ejecutado sobre el stack vivo (42/42 TCs verdes como baseline):

| Item | Estado | Evidencia |
|------|--------|-----------|
| DT-01 Cortex guardado | DONE | `cortex_run_guarded.py` en nodos static+dyn; envelope `{status,body}` + `_unwrap` en consumidores; `domain=""` → `skipped`, no job fallido |
| DT-02 node_timings | DONE | `backfill_node_timings.py` (status.keyword fix) — 99 docs parcheados con `results[].started_at/completed_at` reales; MTTR-VERIFY-1: 56/57 nodos |
| DT-03 Grafana auth report | DONE | `GRAFANA_ADMIN_USER/PASSWORD` en compose api; dashboard API 200, render PNG 9.4KB |
| DT-04 Loki saturación | DONE | scrape `loki` en Prometheus + panel go_goroutines/fds/rss + alerta `>80% pids_limit` provisioned |
| H-01 validate-workflows | DONE | `scripts/setup/validate_workflows.py` — nodos huérfanos, refs `$x`, compat analyzer↔observable contra workflow vivo |
| H-02 matriz Observable→Analyzer | DONE | `analyzer_matrix.py` — compatible/file-only/forbidden/unavailable/disabled + normalized-base-name skip |
| H-03 pre-gen checks | DONE | `cortex_setup` usa la matriz: file-only → `continue` verificado ("Not wiring …: no compatible observable field") |
| H-04 JSON schemas | DONE | `tests/contracts/` — 10/10 verde |
| O-01..04 observabilidad | DONE | dashboards `soar-slo`+`soar-e2e-quality` provisionados (descriptions + bucketAggs válidos); `e2e-history` indexado desde el report (42/42, 1869/1869); 12 reglas `health=ok` |
| A-01 catálogo TCs | DONE | `tests/e2e/TC_catalog.yaml` + `tests/contracts/test_tc_catalog.py` 4/4 — detectó TC-35 huérfano real |
| A-02 versionado workflow | DONE | `webhook_info.json`: `workflow_id`, `workflow_hash` (sha256), `generator_version`, `generated_at` |
| A-03 trazabilidad | DONE | `alert_id` (_id doc) ↔ `execution_id` (via `execution_argument`) ↔ 56 node timings ↔ `thehive_case_id` ↔ cortex job ids |
| A-04 inventario analyzers | DONE | `analyzer_inventory.json` vía Cortex API (Bearer) |
| QA-01 CI e2e | PARCIAL | `ci.yml` corre unit+integration en runners GitHub; e2e requiere el stack Docker completo (~16 GB, 1.5-3 h) — documentado como ejecución local/`make test-e2e` programada, no PR-gate |
| QA-02 gaps resiliencia | PARCIAL | Cubierto: restart recovery (TC-17-03), Cortex/MISP/Orborus caídos + timeout degradado (TC-18-01..05), inputs malformados (TC-19). Gap restante: OpenSearch saturado, Loki caído, pérdida de red parcial |
| QA-03 chaos | DONE | `make chaos-campaign` → `scripts/perf/chaos_campaign.py` (multi-fault + evidencia de recuperación); `chaos_lite.py` pausa Cortex mid-exec |
| QA-04 mutation | DONE | `make mutation` → mutmut en Docker (on-demand, 60-180 min) |

Bugs reales encontrados y corregidos esta sesión:

- **TC-35 huérfano**: suite Grafana (17 tests) sin target make — cableada
  `test-e2e-tc35` en ambos Makefiles + agregado `test-e2e` + `.PHONY`. 17/17 verde.
- **Regla `cortex_success_rate_low` en error**: dos defectos — (a)
  `classic_conditions`/`math` no aceptan inputs `__expr__` → patrón
  reduce→math→threshold (documentado en ejemplos oficiales Grafana);
  (b) queries ES sin `bucketAggs` → `date_histogram` sobre `createdAt`
  (el `startDate` es `long`, no `date`); (c) NaN por división por cero →
  `+0.0001` en denominador. Resultado: `inactive ok`, instancia `Normal`,
  cero alerts error/nodata.
- **MTTR negativo (-3913s)**: `calc_mttr.py` restaba `detection_time` en el
  futuro (alertas con skew de reloj) y no soportaba epoch-ms → guarda
  `start_time>now→now`, `>1e11→/1000`, `max(0,…)`. Workflow re-horneado;
  verificado live `mttr_seconds=0.26`. 2 docs históricos sanados a 0.
- **Mapping explosion soar-metrics**: `node_timings{node:{start,end,duration}}`
  crecía ~3 campos/nodo dinámico → 813/1000 campos, updates 400.
  `index.mapping.total_fields.limit: 4000` aplicado; deuda: migrar
  `node_timings` a lista `[{node,start,end,duration}]` en próxima reindex.
- **Stat panels sin bucketAggs**: 7 paneles stat nuevos → `terms` agg
  (patrón de `kpi-dashboard`). Render PNG ya era válido; ahora datos reales.
- **SHUFFLE_DEFAULT_APIKEY drift** (recurrente tras `init-webhook`):
  resincronizada `.env`/`.env.full`/`.env.container` + recreate api → 200.

Residual honesto:

- `execErrState: Error` activo en reglas — cualquier regla que vuelva a
  `error` dispara la metamonitorización `grafana_rule_eval_error`.

### 3.40 Cierre de TODA la deuda residual (2026-11-10, cont.)

| Ítem | Fix aplicado | Verificación |
|------|--------------|--------------|
| `node_timings` null al escribir | Backfill integrado en el loop `StaleExecutionGC` del api (`lifecycle.py`, cada `SHUFFLE_STALE_GC_INTERVAL_S`, toggle `TIMINGS_BACKFILL_ENABLED`) — auto-curación, ya no manual | loop registrado en `register_stale_exec_gc`; backfill 50/50 docs |
| Schema `soar-metrics` (mapping explosion) | Reindex a `soar-metrics-v2` con `node_timings: {type:object, enabled:false}` (legible en `_source`, nunca indexado → acotado para siempre) + `total_fields.limit:4000` + swap por alias `soar-metrics` | 626/626 docs reindexados; write-via-alias verificado; mapping no crece con nuevos nombres de nodo |
| Loki crecimiento goroutines | `memberlist` gossip eliminado (ring ya era `inmemory` — gossip inútil single-node) + `retention_delete_worker_count` 150→10 | config aplicada; baseline ~314 goroutines; bound `pids_limit:1024` + alerta `>80%` siguen armados |
| QA-01 e2e en CI | `.github/workflows/e2e-smoke.yml`: schedule semanal + dispatch — stack compose real + subset (TC-19, TC-34, TC-00-01) + init-webhook + evidencia on-failure | workflow añadido |
| QA-02 gaps resiliencia | **TC-36** nuevo: `soar_loki`/`soar_opensearch`/`soar_grafana` down → pipeline sobrevive/recupera; `E2E_SKIP_SERVICES` conectado (era feature muerta — no estaba en `env_keys`); teardown class-level como red | TC-36 **3/3 PASSED (211s)**, contrato catálogo **5/5** |
| Catálogo incompleto | TC-35 tenía 4/17 tests catalogados, TC-28 1 hueco — completados (314 tests); nuevo contrato `test_every_disk_test_cataloged` (disco→catálogo) | 5/5 contract verde |
| Makefile inalcanzable en contenedor | `Makefile.linux` montado ro en `soar_api` (hardened.yml — `volumes: !override` descubierto) | contrato corre in-container |

### Sesión resiliencia/safety (TC-36..39 extendidos)

| Ítem | Fix aplicado | Verificación |
|------|--------------|--------------|
| **GC zombie muerto en producción** (bug real cazado por TC-38) | `workflowexecution.status` es `text`+`keyword`; el GC consultaba `{"term":{"status":"EXECUTING"}}` sobre el campo analizado → `find_stale` devolvía siempre `[]`. Query corregida a `status.keyword` | TC-38 **3/3 PASSED (76s)**: zombie `EXECUTING` abortado, `FINISHED`/frescos intactos, GC idempotente |
| ES outage (TC-36-04) | stop `soar_elasticsearch` durante consulta → fallo acotado, recuperación, sin falsos OK | en suite TC-36 |
| Redis outage (TC-36-05) | stop `soar_redis` → degradación acotada + recuperación | en suite TC-36 |
| Degradación parcial | **TC-37**: `docker pause` thehive (hang acotado), `docker update --cpus` cortex (workflow sobrevive CPU-starved) | TC-37 PASS |
| Timeout/GC workflow | **TC-38**: zombie stale → `ABORTED` preservando doc; solo stale abortados; idempotente doble-pasada | 3/3 PASSED |
| Contratos safety | **TC-39**: canary `THEHIVE_API_KEY` jamás en Loki (LogQL `{job=~".+"} \|= "..."` — la query anterior sin selector era inválida); backup corrupto rechazado antes de tocar datos; sidecar ausente sigue verificando tar; skew ±24h respuesta acotada; key Shuffle env↔servicio | **5/5 PASSED (210s)** |
| JUnit exportable | hook `pytest_configure` en `tests/e2e/conftest.py`: todo run e2e emite `reports/junit/junit-<suite>-<ts>.xml` salvo `--junitxml` explícito | consumido por `flaky_report.py` |
| Perfiles de suite | `test-e2e-destructive` (`-m destructive`, gate nightly) y `test-e2e-non-destructive` (`-m "not destructive"`, gate merge) en ambos Makefiles + markers aplicados a TC-36/37 (resilience+destructive), TC-38 (resilience), TC-39 (security) | contrato catálogo 5/5 sigue verde |
| Targets TC-37/38/39 rotos | los targets apuntaban a `tests/e2e/TC37/` (sin guion) → `pytest` ERROR en ambos Makefiles | rutas corregidas a `TC-37/TC-38/TC-39` |
| Makefile.win no montado | añadido bind-mount ro en `docker-compose.api.yml` (solo estaba el linux) | `e2e_suites.py validate` corre in-container |
| Timeout map incompleto | TC-33..39 ausentes de `TIMEOUTS` en conftest e2e → caían al default | añadidos (1500s TC-36, 1200s TC-37) |
| TLS/PKI, watermark, analyzer, feed, zero-trust | **TC-40** nuevo: CA no confiable rechazada + IP/SAN mismatch rechazado + CA lab OK (nunca `verify=False`); `read_only_allow_delete` → 429 `cluster_block_exception` + recovery; job Cortex real a estado terminal <180s; IoC push→pull→uuid round-trip MISP (`Attribute` capitalizado — el lowercase se ignoraba); matriz anonymous en api/shuffle/cortex/thehive/misp | **5/5 PASSED (43s)**; ES real reporta flood-stage watermark en el mensaje de bloqueo |
| TAXII dedicado (E2E-MISP-001) | Overlay `docker-compose.taxii.yml`: `soar_taxii` = medallion 3.0.0 pineado (`infra/docker/taxii/`), api_root `soarlab`, colección `ransomware-iocs` con seed STIX 2.1. **TC-41**: discovery, pull, push+pull-back por `match[id]`, malformed-bundle bounded, anonymous 401/403, y path real TAXII→MISP | **6/6 PASSED (66s)**; overlay opt-in, no contamina `make up` |

Residual honesto tras 3.40:

- Shuffle 2.2.1 no evalúa branch conditions → los nodos Cortex *ejecutan*
  aunque el observable sea vacío/inválido (devuelven `skipped` — no job, no
  fallo). Es arquitectura de la plataforma, mitigada en el guard.
- `soar-metrics` legacy quedó eliminado tras reindex; docs pre-v2 se
  preservan en `soar-metrics-v2` con mapping estable.
- e2e-smoke CI corre subset (~25-40 min) — la suite completa sigue siendo
  de host/self-hosted por RAM del runner.

## 6. Referencias

- `docs/16-formal-audit-iso25040.md` — auditoría y gates de origen.
- `docs/15-project-evaluation-scorecard.md` — 16 campos y scores actuales.
- `docs/13-defect-driven-testing.md` — registro de defectos (BUG-066/067).
- ISO/IEC 25010:2023, ISO/IEC 25040:2024 — modelo y procedimiento.
- SLSA, OpenSSF Scorecard, CIS Docker Benchmark — supply chain y hardening.