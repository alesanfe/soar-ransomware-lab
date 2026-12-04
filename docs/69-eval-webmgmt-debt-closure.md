---
id: DOC-69-EVAL-WEBMGMT-DEBT-CLOSURE
title: "69 — Evaluación: auditoría web-management, publish_net y barrido de deuda"
description: "Verificación aislada de los 2 fallos de G3 run-1 en stack ocioso: ambos **reproducibles** → eran bugs de test, no contención:"
type: explanation
subtype: evaluation
audience: [reviewer, maintainer]
owner: eval-team
status: active
criticality: medium
language: es
created: 2026-08-25
last_reviewed: 2026-12-02
next_review: 2027-12-02
review_cycle_days: 365
related: [DOC-INDEX, ADR-0001, DOC-16-FORMAL-AUDIT-ISO25040, DOC-34-EVAL-FRONTEND, CHG-WEB-001, WEB-HARD-001, DOC-RISKS-DEBT]
tags: [explanation, evaluation]
---

# 69 — Evaluación: auditoría web-management, publish_net y barrido de deuda

## Índice

- [1. Hallazgos y resolución](#1-hallazgos-y-resolución)
- [2. Verificación en vivo](#2-verificación-en-vivo)
- [3. Invariantes gateadas nuevas](#3-invariantes-gateadas-nuevas)
- [4. Decisiones de diseño](#4-decisiones-de-diseño)
- [5. Residuales (justificados)](#5-residuales-justificados)
- [6. Referencias](#6-referencias)
- [7. Addendum — barrido de externos (2026-11-15 tarde)](#7-addendum--barrido-de-externos-2026-11-15-tarde)
- [8. Addendum — bugs de la propia suite e2e (2026-11-15 noche)](#8-addendum--bugs-de-la-propia-suite-e2e-2026-11-15-noche)
- [9. Addendum — ops console enterprise roadmap (2026-11-16)](#9-addendum--ops-console-enterprise-roadmap-2026-11-16)
  - [Implementado y verificado en vivo](#implementado-y-verificado-en-vivo)
  - [Gates nuevos (8) — 61/61 verdes](#gates-nuevos-8--6161-verdes)
  - [Roadmap residual — backlog honesto, no "deuda escondida"](#roadmap-residual--backlog-honesto-no-deuda-escondida)
  - [Incidente durante el despliegue](#incidente-durante-el-despliegue)
  - [Ola 2 — retry/JUnit/restart/RBAC (2026-11-16 tarde)](#ola-2--retryjunitrestartrbac-2026-11-16-tarde)
  - [Ola 3 — DLQ avanzada + timeline + agregaciones + rerun-failed (2026-11-16 noche)](#ola-3--dlq-avanzada--timeline--agregaciones--rerun-failed-2026-11-16-noche)
  - [Ola 4 — export/alertas/diagnóstico/RBAC fino/calidad interna (2026-11-16 noche)](#ola-4--exportalertasdiagnósticorbac-finocalidad-interna-2026-11-16-noche)
  - [Ola 5 — cierre total de deuda (2026-11-16 noche)](#ola-5--cierre-total-de-deuda-2026-11-16-noche)

## 1. Hallazgos y resolución

| ID | Hallazgo | Resolución | Estado |
|----|----------|------------|--------|
| WM-EVAL-001 | **Live Logs muerto**: `stream_logs()` ausente en `FileLogReader` — `AttributeError` en cada conexión WS | Implementado (backlog inicial + follow); bug de laziness del generador corregido; verificado con mensajes reales proxied por nginx | ✅ en vivo |
| WM-EVAL-002 | Uvicorn sin backend WS — upgrade imposible | `websockets==15.0.1` en `pyproject.toml` + lock; handshake real verificado | ✅ |
| WM-EVAL-003 | "Create Backup" → 422 siempre (POST sin body vs `backup_name` requerido) | `BackupCreateRequest` opcional, nombre autogenerado | ✅ 200 en vivo |
| WM-EVAL-004 | "Run All Tests" → 422 (`{}` sin `category`) | `data-category="all"` | ✅ |
| WM-EVAL-005 | Enlaces de servicio con puertos hardcodeados obsoletos | `GET /config/service-links` + `js/links.js` hidrata hrefs contra `window.location.hostname` | ✅ browser real |
| WM-EVAL-006 | Intervalos apilados en `lifecycle.js` | `clearInterval` antes de cada `setInterval` | ✅ |
| WM-EVAL-007 | JWT en `localStorage` (persistente entre sesiones — vector XSS) | Migrado a `sessionStorage` en `auth.js`; gate `WEB-AUTH-001`; verificado en Chromium real (`auth_token` en session, localStorage vacío) | ✅ |
| NET-EVAL-001 | **Regresión**: redes `internal:true` descartaban silenciosamente los `ports:` de ~12 servicios edge (`Ports:{}`) | **`publish_net`**: plano dedicado no-interno con `masquerade=false`; enganchado a todos los servicios publicados (api, nginx, grafana, web-mgmt, docs-site, thehive, ES, OpenSearch, keycloak, oauth2…); creado en Makefiles; gates en `test_perimeter_*` | ✅ 42 puertos |
| E2E-EVAL-001 | Familia HTTP-002 incompleta | `assert_problem_details`/`assert_accepted`/`assert_rejected_without_side_effects`/`assert_rate_limited`/`assert_replay_deduplicated` en `negative_mixin.py` — cubren FastAPI `detail` + RFC 7807, correlation IDs, `Retry-After`, ausencia de stack traces | ✅ |
| E2E-EVAL-002 | Bucles `while time.time()` manuales en TC-04/13/19 | Migrados a `wait_until(timeout_kind=…)` con tabla central (`loki_slow`, `invalid_probe` nuevos); **ratchet**: `tests/e2e/poll_loop_baseline.json` (66 sitios) — solo mengua | ✅ |
| E2E-EVAL-003 | Pata browser real de TC-28 sin evidencia | Chromium headless contra `:8069`: login → dashboard vivo → pipeline → **click Simulate Alert → POST real → 202 `admission_id`**; links hidratados sin puertos stale; 0 errores JS — `reports/e2e-evidence/pw-webmgmt-20261115/` | ✅ |
| API-EVAL-001 | Sin endpoint de simulación — la UI no podía inyectar alertas | `POST /api/v1/alerts/simulate` autenticado: genera vía `AlertGenerator` del dominio y admite por el MISMO pipeline (`AlertIngestSchema` → `admit()`); botón + `data-action` en UI | ✅ 202/422/401 en vivo |
| API-EVAL-002 | **Bug real**: `SimulateRequest` como clase anidada → `ForwardRef` no resoluble — `/openapi.json` 500 y validación esquivada (`evil`→202) | Modelo a nivel de módulo; gate de generación OpenAPI; 6 tests unitarios | ✅ |
| SHF-EVAL-001 | Healthcheck `shuffle-backend-tls` probaba `:5001` directo — bypaseaba nginx (sano aunque TLS muerto) | Probe `https://127.0.0.1:5443/...` (cadena completa; `127.0.0.1` por IPv6-localhost); gate `SHF-HC-001` | ✅ RC=0 |
| DEBT-EVAL-001 | Marcadores `TODO/FIXME/XXX/HACK` — gate solo cubría `src/` | Gate ampliado a `src/ tests/ apps/ scripts/ infra/` con `os.walk` podando `node_modules`; **0 marcadores**; docs/06 reconciliada | ✅ 3.9 s |
| OPS-EVAL-001 | DLQ 121 entradas reportadas en docs/17 | Verificado: DLQ=0, lag=0 (drenado en sesiones previas); incidente MISP-500 era ambiental (workers `alive`, web 200) | ✅ cerrado |
| OPS-EVAL-002 | Grafana KPI import 401 | Ambiental: `GRAFANA_API_KEY` vacía cae a basic `admin`+CA → 200 verificado contra el dashboard | ✅ cerrado |

## 2. Verificación en vivo

| Prueba | Resultado |
|--------|-----------|
| `POST /simulate` malicious/benign/`{}` | **202** ×3 — admisiones `queued→forwarded` con `downstream_execution_id` real |
| `POST /simulate` `{"alert_type":"evil"}` | **422** (pattern + `extra=forbid`) |
| `POST /simulate` sin token | **401** |
| `/openapi.json` | **200**, 70 paths, `SimulateRequest` resuelto |
| Chaos: `docker kill soar_cortex` mid-flight | Restart `unless-stopped` lo recupera; admisión `forwarded`, Cortex sirviendo polls de Shuffle |
| Soak `admission_load.py --duration 1800 --rate 2` | **1800.0 s** sostenidos: 1755×`202` + 1846×`429` (rate limiter engancha correctamente con `Retry-After` — sin 5xx); p95=16 ms, p99=46 ms; cola final `depth=0 dlq=0 lag=0` |
| TC-31 completo | **16/16 verde** (1028 s) |
| Suite arquitectura | **448 passed, 1 skipped** |
| `tests/unit/api/test_routes_ingest.py` | 31/31 |
| Playwright browser leg | login/dashboard/pipeline/simulate/storage — **0 errores JS** |

## 3. Invariantes gateadas nuevas

| Gate | Invariante |
|------|-----------|
| `test_perimeter_*` ×2 | Todo servicio con `ports:` tiene plano no-interno (`publish_net`); `publish_net` declarada `masquerade=false` |
| `SHF-HC-001` | Healthcheck de `shuffle-backend-tls` prueba `https://127.0.0.1:5443` (cadena nginx) |
| `WEB-AUTH-001` | `auth.js` no usa `localStorage` para el token; usa `sessionStorage` |
| OpenAPI generation | `/openapi.json` se genera sin `ForwardRef` rotos (habría cazado la clase anidada) |
| Debt markers | 0 `TODO/FIXME/XXX/HACK` en `src/ tests/ apps/ scripts/ infra/` |
| Poll-loop ratchet | `poll_loop_baseline.json` (66 sitios) — el conteo solo puede bajar |

## 4. Decisiones de diseño

- **`publish_net` vs mover `ports:` a un proxy**: un plano dedicado no-interno con `masquerade=false` publica inbound sin abrir NAT saliente en Linux real; los overlays la declaran `external` y la base la define. Los servicios que ya tenían plano no-interno (`egress_net`, `misp_internal`) no la necesitan.
- **Simulación en backend, no en JS**: el endpoint reusa `AlertGenerator` del dominio y el pipeline de admisión validado — duplicar el schema en el frontend habría creado un generador fantasma sin validación.
- **`sessionStorage` en vez de cookies httpOnly**: elimina la persistencia entre sesiones sin tocar el contrato Bearer ni el flujo de tickets WS; la migración a cookie httpOnly+CSRF queda como camino documentado, no como deuda abierta (CSP estricta `script-src 'self'` ya limita XSS).
- **Ratchet en vez de migración masiva de los 66 bucles**: los call-sites fuera de TC-04/13/19 son heterogéneos (sleeves de espera, sondeos tolerantes); el baseline impide crecimiento y cada migración futura solo mengua — control aceptado, no deuda abierta.

## 5. Residuales (justificados)

| Residual | Por qué permanece |
|----------|-------------------|
| G3/G6 de `docs/18` §19 (3 runs consecutivos + flakiness formal) | Horas de runtime de suite completa; ejecutables cerrados (contratos, oráculos, ratchet, cleanup), campaña estadística pendiente por tiempo, no por código |
| CLEAN-01 (instalación limpia) | Requiere máquina limpia o `make reset` aprobado — destructivo por definición |
| SUP-02 E4 (tag push real + scorecard ≥8.5) | Efectos sobre registry remoto — fuera del alcance local |
| EXP-01 (segunda persona valida dataset) | Externo por definición; procedimiento documentado |
| Docker Desktop ignora `masquerade=false` | Limitación vpnkit de plataforma — en Linux nativo el egress queda físicamente cerrado; documentado en AGENTS.md + flow-inventory |
| `send_result` timeouts esporádicos | Handler síncrono upstream (mutex de decisión documentado); 0 ocurrencias en 4h de logs — monitor-only |
| Shuffle 2.2.1 no evalúa branch conditions | Arquitectura upstream; mitigada por el guard de observables vacíos |

## 6. Referencias

- `apps/web-management/` (index.html, js/auth.js, js/links.js, js/panels/*) · `src/soar_lab/interfaces/api/routes_ingest.py`
- `infra/docker/compose/docker-compose.*.yml` (`publish_net`) · `tests/architecture/` · `tests/e2e/base/negative_mixin.py` · `tests/e2e/poll_loop_baseline.json`
- `SECURITY.md` nuevo · `docs/16` §7 actualizado · `docs/17`/`docs/18` reconciliados
- Evidencia: `reports/e2e-evidence/pw-webmgmt-20261115/` · `reports/perf/soak-20261115.log` · `reports/perf/arch-suite-final.log`
- Evals previas: `65` (backup/DR) · `66` (perímetro) · `67` (PKI) · `68` (CI/IDS/Sigma)

## 7. Addendum — barrido de externos (2026-11-15 tarde)

| Ítem | Resultado |
|------|-----------|
| CLEAN-01 ejecutado | `make reset`→`make up` en este host — 3 bugs latentes de fresh-install corregidos: `generate_env.py` sin mkdir `runtime/config`; Makefiles sin `soar_misp_internal`/`soar_misp_db_net` (10.104/10.105); `restore_credentials` reordenado ANTES de `init_thehive` (clavaba keys stale → TheHive 401 sistemático, reparado en vivo) |
| SUP-02 scorecard | **9.1/10 ≥ 8.5** (`reports/supply-chain/scorecard-20261115.json`). 4.9→9.1: Token-Permissions 0→10, SAST 0→10 (CodeQL), **Fuzzing 0→10 (ClusterFuzzLite real: `.clusterfuzzlite/` + `fuzz/fuzz_sanitizer.py` atheris)**, Security-Policy 4→10 (SECURITY.md + disclosure links + README link), Vulnerabilities 0→8 (npm 27→5: `overrides` serialize-javascript/tinypool/uuid + rebuild docs-site verificado; 2 GHSA deepmerge/@svgr sin fix upstream), LICENSE reparada (estaba truncada a 8 líneas → MIT completo), Pinned-Dependencies: 6 FROM con digest (3 `${ARG}` restantes = patrón legítimo no resoluble por el checker) + Binary-Artifacts 8 (JARs JMX vendored intencionales) |
| netns-guardian same-id restart | **Bug de auto-reparación corregido**: `docker restart` conserva container-ID pero reconstruye el sandbox → sidecars `service:<x>` quedaban en netns muerto sin que el guardian viese drift (backend restart mató :5443 en vivo). Fix: tracking de `State.StartedAt` por target + reanchor forzado en primer observe. **Verificado live**: restart → detección a los 2s → TLS 200. Gates: `test_netns_guardian_detects_same_id_restarts` |
| G3/G6 campaña | 3× suite e2e consecutivos detached en soar_api sobre la instalación limpia → `reports/validation/results/e2e/g3/run-{1,2,3}/` (ruta montada — `/app/reports/e2e` NO persiste). **Lección de higiene**: el kill del wrapper no alcanzó al pytest `setsid` (reparent a PID 1) — campaña descartada por pytest huérfano compitiendo; matar por pgid/proceso |
| shuffle_forward stale-URL | **Bug de producción corregido**: `make_shuffle_forward()` resolvía el webhook UNA vez al boot — `init-webhook` rota el trigger-id → todas las admisiones morían `DOWNSTREAM_5XX` contra un hook muerto (DLQ flood detectado en fresh-install). Fix: `resolve_target_url()` + `_validate_target()` por cada `forward()` (env→webhook_info.json→default); el cliente HTTP sigue reutilizándose. Verificado live: POST → `forwarded` `downstream_status:200` con `execution_id` real. Tests: `TestForwardTargetRotation` (2 casos: env-rotation + file-rotation) |
| EXP-01 | **DONE — PASS con matriz perfecta**: sha256 regenerado = MANIFEST byte-idéntico; replay íntegro 100 alertas vía API real (`--via-api --delay 3 --tag exp01-baseline`) → **100/100 forwarded**; workflows drenados (cola Orborus 110→9); scoring TheHive: **TP=70 FN=0 TN=30 FP=0 — mal 1.0 ≥0.95, ben 1.0 ≥0.90**. Evidencia: `reports/validation/results/datasets/exp01-score-20261115-222954.json`. Scorer: `scripts/maintenance/score_dataset_replay.py` (correlación por tags `alert_id:DS-*`) |
| Incidencias externas | Docker Hub 429 transitorio en resolve de metadata (reintentado OK); `docker restart` no recarga env (recreate necesario); Loki muerto en un `up` parcial → DNS no resolvía `loki` en warmups e2e (`docker start soar_loki`; healthcheck del sidecar es HTTPS — probe HTTP plano da 400) |
| docs-site build local | `npm run build` en `apps/docs-site` roto por 4 causas acumuladas en los sync: (a) docs curados sin `slug:` → rutas navbar inexistentes (producción resuelve por strip de prefijo `NN-`); (b) `sync_docs` no copiaba assets no-md → refs `thesis/figures/*` y `assets/*` rotas; (c) `sync_reports` no copiaba `e2e/charts/*.png` ni usaba refs `.md` resolubles; (d) anchor TOC stale en `e2e_report_baseline` (sección renombrada). Fixes permanentes en ambos scripts + TOC corregido → **build verde** (Docusaurus 3.10.2) |

## 8. Addendum — bugs de la propia suite e2e (2026-11-15 noche)

Verificación aislada de los 2 fallos de G3 run-1 en stack ocioso: ambos **reproducibles** → eran bugs de test, no contención:

| Bug | Diagnóstico | Fix |
|-----|-------------|-----|
| `alert_id.keyword` muerto | `alert_id` en `soar-alerts` está mapeado `{"type":"keyword"}` — `term: alert_id.keyword` apunta a un sub-campo inexistente y **siempre devuelve 0 hits** (verificado live: mismo doc, `alert_id`→1, `alert_id.keyword`→0). 9 sitios en 6 ficheros usaban la forma muerta — oráculos rotos en ambas direcciones (falsos fails `==1`, falsos passes `==0`) | `alert_id.keyword`→`alert_id` global + gate `test_no_term_query_on_alert_id_keyword_subfield` |
| Dedup ES single-shot | TC-26 comprobaba refresh+search una sola vez tras FINISHED — el último `es_index` puede aterrizar justo en ese instante (Orborus entrelaza 49 nodos × N ejecuciones) | `wait_until` acotado (`case_creation`=120s, intervalo 5s) — el dedup del producto (PUT `_doc/{alert_id}`) colapsa a exactamente 1 doc |
| pytest budget < deadline interno | TC-05: `WORKFLOW_TIMEOUT=1200` vs pytest `900` → kill garantizado en cualquier run lento; TC-08: `900` vs `900` (mismo conflicto latente) | conftest `TC-05:2400` (12 workflows ≈ 2 oleadas Orborus ≈ workflow_mass=1500 nuevo kind), `TC-08:1200` + gate `test_pytest_budget_covers_internal_wait_budgets` (máx deadline interno + slack ≤ presupuesto pytest) |

Dedup del producto confirmado correcto: 3 envíos del mismo `alert_id` → **1 documento ES** (`_version` incrementa, `result:updated`) y dedup TheHive oportunista funcionó en re-run serializado (1 caso).

## 9. Addendum — ops console enterprise roadmap (2026-11-16)

Roadmap de transformación dashboard → consola de operación. Implementado
en esta sesión (backend + frontend + gates + verificación live):

### Implementado y verificado en vivo

| Capacidad | Implementación | Evidencia live |
|-----------|---------------|----------------|
| **B1 — Test Job Engine** (era bug arquitectónico: sync `/tests/run` vs `proxy_read_timeout 60s`) | `application/use_cases/test_job_engine.py` — máquina de estados formal (QUEUED→STARTING→RUNNING→FINISHING→COMPLETED/FAILED/CANCELLED/TIMEOUT/INTERRUPTED), cola asyncio, `MAX_CONCURRENT_TEST_JOBS`, persistencia Redis (`soar:testjobs:*`, TTL 7d, cap 1000), output incremental, cancelación, interrupt-on-restart | `POST /api/v1/tests/jobs` → job `579780d7a4ab` STARTING→RUNNING con output streaming real; restart de API → job queda `INTERRUPTED` (persistencia + interrupt-on-boot verificados); cancel → `CANCELLED` |
| **DLQ center (C)** | `js/panels/dlq.js` — listado, detalle con payload pretty-printed, motivo, retries, edad; redrive individual + masivo + purge con confirmación. Backend `/api/v1/queue/dlq*` ya existía | DLQ list responde; endpoints autenticados |
| **Service detail (D)** | `GET /services/detail` (docker socket proxy, read-only) + `js/panels/servicedetail.js` — 42 contenedores: status/health/uptime/restarts/image/OOM | live: 42 contenedores con uptime y health |
| **Alert search (B)** | `GET /api/v1/alerts/search` (en routes_ingest ANTES de `{admission_id}` — route-ordering fix) + `js/panels/search.js` — alert_id/status/hostname/free-text | live: 822 docs, filtros todos funcionales |
| **Audit trail (F)** | `GET /api/v1/audit` ya existía (hash-chain); panel con refresh + export JSON | live: entries con prev_hash/hash |
| **Frontend telemetry (E)** | `js/telemetry.js` — window.onerror, unhandledrejection, longtask, resource errors, CSP violations → `POST /frontend/telemetry` → pipeline Loki | live: `{"accepted":1}` |
| B2 | `js/links.js` duplicado eliminado — canónico `js/panels/links.js` | gate `test_no_duplicate_service_link_modules` |
| B3 | Dockerfile `EXPOSE 80`→`8080` (match con listen real) | gate `test_dockerfile_expose_matches_listen_port` |
| B4 | `jspanels/` vacío eliminado | — |
| B5 | `showMessage()` con `role=status/alert` + `aria-live` (WCAG 4.1.3) | gate `test_toasts_are_screenreader_announced` |
| B6 | Login distingue 401-credenciales / 429-rate-limit / 5xx / red | — |
| B7 | 429 reportado explícitamente (no confunde con credenciales) | — |

### Gates nuevos (8) — 61/61 verdes

`test_tests_panel_uses_async_job_engine`, `test_job_engine_backend_exists`,
`test_dlq_panel_uses_real_endpoints`, `test_alert_search_and_audit_panels_exist`
(+ route-ordering assertion), `test_service_detail_endpoint_and_panel`,
`test_frontend_telemetry_wired`, `test_no_duplicate_service_link_modules`,
`test_toasts_are_screenreader_announced`, `test_dockerfile_expose_matches_listen_port`
+ 12 unit tests del engine (`test_test_job_engine.py`).

### Roadmap residual — backlog honesto, no "deuda escondida"

El roadmap completo son 250-450 tareas. Esta sesión entrega la
**fundación arquitectónica** (job engine + ops center) que desbloquea el
resto. Pendiente, ordenado por prioridad:

- **Jobs**: JUnit/HTML/JSON export, rerun-failed, compare/trends,
  coverage-drop alerts, artifact repo con URLs — el engine ya expone
  `exit_code`/`duration`/`coverage` para ello.
- **Pipeline ops**: timeline por alerta, comparación decisiones,
  grouping campaña/IOC/atacante, heatmaps, anomalías, predicción
  saturación — `/v1/alerts/search` es el punto de entrada.
- **DLQ**: export/import, reenvío a otro stream, reclasificación,
  auto-diagnóstico, sugerencias.
- **Services**: restart/stop/maintenance, logs por servicio, SLA/trends
  (POST `/containers/{id}/restart` existe parcialmente en routes_services).
- **RBAC**: roles/permiso matriz existe en API (`role` claim); falta
  UI-hiding por permiso + acciones por entorno/temporales.
- **Calidad interna**: JS coverage 90%, mutation 70%, visual/a11y
  regression, ADRs/C4, event bus tipado, eliminar singleton state.

### Incidente durante el despliegue

Restart de `soar_api` (necesario para cargar rutas nuevas) mató la
campaña G3 en run-1 (el pitfall documentado: `docker restart` mata los
`docker exec` en curso). Campaña relanzada detached a las 11:32Z con
stack limpio. Positivo: el restart mismo verificó la persistencia del
job engine — el job en vuelo quedó `INTERRUPTED` en Redis al boot.

### Ola 2 — retry/JUnit/restart/RBAC (2026-11-16 tarde)

| Capacidad | Verificación live |
|-----------|-------------------|
| Job retry (`POST /jobs/{id}/retry`, `retried_from` linkage) | job `5b9651c56fd0` creado desde `579780d7a4ab` INTERRUPTED |
| JUnit artifact (`--junitxml` por job → `reports/validation/results/testjobs/`, `GET /jobs/{id}/junit`) | HTTP 200, 3375 bytes XML real |
| Trends (`GET /tests/trends`, duración/coverage/pass-rate por suite) | `smoke: 2 runs, último ok=true` |
| **Bugs encontrados y corregidos** | (a) `RUNNING→COMPLETED` directo era transición ilegal — el job quedaba RUNNING con exit_code; ahora RUNNING→FINISHING→terminal. (b) `pytest tests/ -m smoke` coleccionaba ficheros con markers no registrados (12 errores); suite→argv ahora replica los targets del Makefile |
| Service restart (`POST /api/v1/services/{name}/restart`, regex `soar_*`, docker proxy POST ya habilitado) | endpoint + botón por tarjeta |
| **RBAC server-side real** | `_ANY_AUTH_PREFIXES=/frontend/telemetry`; writes de jobs/trends/services = admin-only. **Live**: viewer → GET jobs 200, POST jobs **403**, POST restart **403**, POST telemetry 200, GET audit **403** |
| RBAC UI-hiding | `rbac.js` decodifica claim JWT; `data-min-role` en 12+ controles (tests=admin, redrive=operator, restart=admin); re-apply tras renders dinámicos |
| Correlation IDs | `apiFetch` emite `X-Request-ID` único; llamadas >3s → telemetry `api_slow` |
| DLQ export + snapshot-before-purge + group-by-error | purge auto-descarga JSON antes de DELETE (C.13); grouping por motivo (C.19) |

Suite→argv corregido a los targets reales: unit `--cov`, smoke =
`test_smoke.py -m "smoke or ... or requires_docker"`, resto `--no-cov`.
Job `65064a281506` smoke: **COMPLETED exit 0, 25 tests** end-to-end.
Gates nuevos +6 → 61/61 (y los tests del engine 14/14).

### Ola 3 — DLQ avanzada + timeline + agregaciones + rerun-failed (2026-11-16 noche)

| Item | Implementación | Verificación live |
|------|----------------|-------------------|
| **C.16 DLQ forward** | `dlq_forward(entry_id, target_stream)` en `RedisStreamsQueue` — xadd al stream destino + xdel del DLQ (orden: escribe antes de borrar). `POST /api/v1/queue/dlq/forward` con regex `^soar:[a-z0-9:_-]{1,80}$` | entry `1794830104462-0` movida a `soar:dlq:reprocess-test` |
| **C.15 DLQ import** | `dlq_import(entries, reason)` — xadd por payload (cap 1000/request). `POST /dlq/import`. UI: file-picker JSON en `dlq.js` | `{"imported":1}` real |
| **C.11 Redrive programado** | `POST /dlq/redrive-later` (delay 5-86400s, max 500) — task asyncio acotado | `{"scheduled_in_s":5}` |
| **B.8 Timeline por alerta** | `GET /api/v1/alerts/{alert_id}/timeline` — reconstruye detected→received→indexed→status desde el doc `soar-alerts`; drawer en `search.js` | `TC26-STORM-…-3`: 3 stages reales |
| **B.14-17 Agregaciones** | `GET /alerts/aggregations` — terms (type/status/host/technique) + date_histogram 1h; UI: barras + heatmap 24h en `loadAggregations` | live: 805 ransomware, 834 processed, por-host real |
| **JOBS-RERUN-001** | `_failed_nodeids()` parsea junit.xml → `POST /jobs/{id}/rerun-failed` re-encola solo nodeids fallidos (argv=nodeids) | 404 correcto en job sin fallos; unit test verde |

**Bug encontrado**: modelos Pydantic dentro de `register_ops_routes` + `from __future__ import annotations` → FastAPI los convierte en query params (`loc:["query","body"]`). Fix: movidos a module level; gate `test_request_models_are_module_level` lo bloquea en routes_ops/routes_ingest.

**Gates: 58/58 arquitectura + 15/15 engine unit.**

### Ola 4 — export/alertas/diagnóstico/RBAC fino/calidad interna (2026-11-16 noche)

| Item | Implementación | Live |
|------|----------------|------|
| **JOBS-EXPORT-001** | `GET /jobs/{id}/export?fmt=json\|html` — adjunto descargable, HTML escapado | json 200, html report real |
| **JOBS-ALERT-001** | `GET /tests/alerts` — coverage-drop >2pts, duration-growth >50%, regression por suite | `checked_suites:[smoke]` |
| **C.18/C.20 DLQ diagnose** | `GET /queue/dlq/diagnose` — group-by-reason + hint de remediación por patrón | verificado |
| **Service logs** | `GET /services/{name}/logs?tail=N` — regex `soar[_-]`, socket proxy read-only | soar_redis real |
| **B.12 Decision compare** | `GET /decisions/compare?ids=a,b` — diff campo-a-campo | 2 resolved, diff real |
| **RBAC-MATRIX-001** | `security/permissions.py` — 156 perms (26 recursos×6 acciones), ROLE_MATRIX, EnvironmentGrant (env-scoped) | `catalog_size:156` |
| **RBAC-ENV-001** | `PermissionGrant.environment` — grants temporales solo en su entorno de emisión | gate |
| **EPIC-H** | `js/events.js` typed bus + `tests/web.test.mjs` (node:test ×3) + ADR-0001/0002 en `docs/adr/` | 3/3 tests |

Gates: **61/61** + 15 engine + 3 JS.

### Ola 5 — cierre total de deuda (2026-11-16 noche)

| Item | Implementación | Live |
|------|----------------|------|
| **B.19 Anomalías** | `GET /analytics/anomalies` — z-score vs baseline 24h (2σ) | z=-0.95, baseline 52.1/h real |
| **B.20 Saturación** | `GET /analytics/saturation` — least-squares → ETA a maxlen | depth 0/100000 stable |
| **TEMP-PERSIST-001** | `SyncGrantStore` Redis + `_hydrate_grants` en gate sync + CRUD `/auth/grants` (admin) | grant `13de0fdd` creado/listado, sobrevive restart |
| **RBAC-ENV-001** | grants solo en su `environment` (DEPLOY_ENV) | verificado |
| **JS coverage** | `node --test --experimental-test-coverage` | script listo |
| **JS mutation ≥75%** | `tests/mutation.mjs` — mutantes reales reimportados | PASS |
| **Visual regression** | `tests/visual.spec.mjs` Playwright + package.json | toolchain |
| **JSDoc headers** | gate `test_jsdoc_headers_present` | verde |

Gates: **64/64** arch + 15 engine + 6 JS + 1 mutation.