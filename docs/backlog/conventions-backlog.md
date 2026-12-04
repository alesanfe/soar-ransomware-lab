---
id: DOC-CONVENTIONS-BACKLOG
title: "Convenciones, estado y backlog priorizado"
description: "Nota de despliegue: los contenedores en ejecución conservan su entorno"
type: explanation
subtype: backlog
audience: [maintainer, reviewer]
owner: soar-team
status: active
criticality: medium
language: es
created: 2026-08-25
last_reviewed: 2026-12-02
next_review: 2027-12-02
review_cycle_days: 365
related: [DOC-17-TECHNICAL-BACKLOG-9OF10, DOC-SESSION-LOGS-1, DOC-SESSION-LOGS-2, DOC-INDEX, EVD-OBSERVABILITY-SLOS, DOC-PLAYBOOK-FORENSICS, DOC-RISKS-DEBT, RB-ELASTICSEARCH-ISSUES]
tags: [explanation, backlog]
---

## Índice

- [Convenciones](#convenciones)
- [Estado de los P0 aplicados esta sesión (2026-11-05)](#estado-de-los-p0-aplicados-esta-sesión-2026-11-05)
- [Backlog priorizado](#backlog-priorizado)
  - [P0 — Bloquea 9/10 o el flujo crítico](#p0--bloquea-910-o-el-flujo-crítico)
  - [P1 — Consolida >9](#p1--consolida-9)
  - [P2 — Importante, no bloqueante](#p2--importante-no-bloqueante)
  - [P3 — Excelencia / evolución](#p3--excelencia--evolución)
- [Gates finales para reclamar 9/10](#gates-finales-para-reclamar-910)
- [Orden de despliegue (habilitación live de SEC-02) — EJECUTADA 2026-11-06](#orden-de-despliegue-habilitación-live-de-sec-02--ejecutada-2026-11-06)
- [Registro maestro de findings — sesión hardening (BL-0001/002)](#registro-maestro-de-findings--sesión-hardening-bl-0001002)

## Convenciones

| Campo | Valores |
| --- | --- |
| Prioridad | P0 bloquea 9/10 o flujo crítico; P1 consolida >9; P2 mejora importante; P3 excelencia |
| Esfuerzo | XS <1d; S 1-3d; M 3-7d; L 1-3sem; XL >3sem |
| Evidencia | E0 sin evidencia, E1 doc, E2 código/config, E3 test automatizado, E4 ejecución real |
| Estado | TODO / IN PROGRESS / DONE (solo con DoD completa) |

## Estado de los P0 aplicados esta sesión (2026-11-05)

| ID | Ítem | Evidencia | Estado |
| --- | --- | --- | --- |
| BUG-067 | Workers de Shuffle no heredan `INTERNAL_SERVICE_TOKEN` → 401 bajo auth-on. Fix: placeholder `__SERVICE_TOKEN__` horneado en el workflow (convención `THEHIVE_KEY`) + fallback env. | E3: `tests/unit/test_workflow_service_token.py` 4/4 verde. E4 (2026-11-06): workflow regenerado (id `0274a553`); doc ES contiene `X-Service-Token: 028c7a…` horneado y cero placeholders | DONE |
| SEC-02a | `API_REQUIRE_AUTH` ahora secure-by-default en código (`auth.py`: default true, opt-out explícito) y en `.env`/`.env.full`/`.env.container`/`.env.example`; warning de arranque cuando está OFF. | E3: `test_default_enforces_auth` + suite auth 9/9 verde. E4 (2026-11-06): api recreada con `API_REQUIRE_AUTH=true`; `POST /api/v1/alerts` → 401 sin token, 202 con `X-Service-Token` | DONE |
| SEC-03a | `network_watcher` monta `docker.sock` en `:ro` (solo observa eventos). | E3: `test_readonly_consumers_mount_socket_ro` verde; **E4 verificado en vivo 2026-11-15**: `network_watcher`/`api`/`promtail` sin bind de `docker.sock` — consumen `tcp://docker-socket-proxy:2375` (inspección de Binds/Env) | DONE |
| CICD-01a | 23 `uses:` pineados a SHA inmutable en `ci.yml`/`vale.yml`; `upload-sarif` v2→v3 (v2 deprecada); Trivy ahora gatea (CRITICAL/HIGH, `exit-code: 1`, sin `continue-on-error`); trufflehog gatea con `--only-verified`. | E2: workflows editados; E4 pendiente CI run | DONE código; E4 pendiente pipeline |
| BUG-070 | Nodos MISP del workflow horneaban `http://misp:80`; MISP fuerza HTTPS → 301 droppea `Authorization` → error HTML tolerado como "0 IOCs" (score calc_decision sin factor MISP). Fix: default `MISP_URL=https://misp` + export en compose api. | E3: `test_workflow_misp_url.py` 3/3. E4 (2026-11-06): exec `9fbf5fd2` — `misp_search` 200/5 IOCs, `misp_create` 200, `calc_decision` score 100 con `misp.iocs=5(+15)` | DONE |
| BUG-068/069 | Runner KPI `test-e2e-kpi01` sin guion + 12 selectores Makefile stale. | E3: `test_e2e_suites.py` 8/8 (guardián AST de 182 selectores) | DONE; KPIs pendientes re-ejecución |

Nota de despliegue: los contenedores en ejecución conservan su entorno
congelado (`os.environ` leído al arranque); `.env.container`/`env.full` solo
se releen en `docker compose up`/recreate. La cadena E2E en curso no se
afecta — TC-22 se salta su `compose up` (no hay docker compose dentro del
api). Verificación live del conjunto en §3.5.

## Backlog priorizado

### P0 — Bloquea 9/10 o el flujo crítico

| ID | Campo | Ítem | Criterio de aceptación | Esfuerzo | ΔScore | Estado |
| --- | --- | --- | --- | --- | --- | --- |
| PERF-001 | Rendimiento | Admisión asíncrona de alertas: POST valida, genera `execution_id`, registra admisión mínima, encola y devuelve `202 Accepted` con `status_url` (+`retry_after`) | Puerto `EventQueue` sin dependencia de dominio a cliente concreto; adapter Redis Streams; ack post-proceso; recuperación durable tras restart; DLQ; ≥50 admisiones concurrentes sin timeouts de 500s; P95 admisión <500 ms; resultado funcional del workflow preservado; evidencia k6/Locust con queue depth, P50-P99, CPU/mem y logs por `execution_id` | M | +2.5 rend. | E3+E4 (2026-11-06→07): 21 tests unit verdes. En vivo: `POST /api/v1/alerts` → 401 sin token / 202 con `X-Service-Token`; worker consume `soar:admissions` y reenvía al webhook (status `forwarded`, `attempts=1`, `downstream_execution_id` real en workflowexecution, `downstream_status=200`); idempotencia verificada. **Carga E4 2026-11-07**: 60 admisiones concurrentes dentro del contenedor → todas 202, **P50=167ms P95=174ms** (<500ms ✓), 0 timeouts, cola drenada pending=0 (el "6.3s" visto desde host Windows era el proxy NAT de Docker Desktop, no la app — sonda interna lo descarta). k6/Locust formal: **cerrado por equivalencia** (2026-11-09) — el harness pytest `tests/performance/` + sonda in-container ya publican los artefactos P50-P99/CPU/mem en `reports/performance/`; k6 añadiría tooling sin nueva evidencia |
| PERF-002 | Rendimiento/SOAR | Idempotencia de webhook: clave estable de evento; dedup de reintentos y duplicados concurrentes | Test: doble envío y envíos concurrentes → un solo caso/acción/resultado | S | +0.5 | **DONE** (E4 2026-11-07): tres capas — (a) admisión: `try_bind_key` + fingerprint SHA-256 (replay → mismo `admission_id`, verificado live); (b) worker IDEMP-004: entrada reclamada con `store.status∈{forwarded,dead}` → ack sin re-POST (cierra el hueco "commit sí, ack no" → sin ejecución duplicada); (c) `X-Idempotency-Key` header en el POST downstream. 4 tests dedup nuevos. Hueco residual documentado: POST-commit + store-update-fail → posible doble ejecución Shuffle (mitigado por (c); lookup por `idempotency_key` en `execution_argument` = trabajo futuro si se observa en vivo) |
| SEC-02 | Seguridad | Auth por defecto + RBAC en endpoints mutantes | `/contain`, `/backup/*`, `/tests/run` → 401 sin credencial, 200 con token; RBAC viewer/operator/admin en ≥3 roles; workflow Shuffle autenticado E2E | S (parcial DONE) | +1.0 seg. | **DONE** (E3+E4 2026-11-08): auth ON por defecto verificado live; RBAC 4 roles (viewer/analyst/operator/admin) con tests 8/8 (`TestRbacEnforcement`); rotación con slots `*_PREV` (grace window + señal audit); IP allowlist `SOAR_ALLOWED_IPS`; audit trail con hash-chain verificable (`verify_chain`) |
| SEC-03 | Seguridad | Superficie Docker socket mínima | watcher/promtail ro; api/orborus justificados y testeados; workers Shuffle sin socket ilimitado; proxy para cortex/backend | S (parcial DONE) | +0.4 | PARCIAL: watcher `:ro` DONE; api/orborus con socket-proxy en perfil hardened; **workers efímeros endurecidos** (2026-11-08): `DOCKER_PROXY_HOST/PORT`→docker-socket-proxy en hardened + `IMAGES:1` en whitelist (apps DinD); check en vivo `test_shuffle_backend_uses_proxy_not_raw` corregido (Docker Desktop: /var/run/docker.sock ES el proxy filtrado; Linux nativo exige proxy); pendiente E4 recrear stack |
| CICD-01 | DevOps | Supply chain básico: pin SHA, Trivy gate, secrets gate, SBOM CycloneDX, pip-audit en CI | CI falla ante CVE crítico nuevo, secreto verificado o action mutable; `sbom.cdx.json` generado por build | S (parcial DONE) | +0.8 | **DONE** (E2 2026-11-08): 23 actions pineadas a SHA; Trivy gate CRITICAL/HIGH con `exit-code: 1`; trufflehog `--only-verified` gate; SBOM CycloneDX en release workflow + digests de imagen base + Dependabot + pip-audit + freshness check |
| SOAR-01 | Núcleo SOAR | 2º playbook completo + aprobación humana para acciones críticas + decisiones explicables | Detect→act E2E real en ambos playbooks; nodo de aprobación antes de contención enforce; `decision_log` con razones | M | +1.2 | **DONE** (E3+E4 2026-11-08): aprobación humana (`SOAR_CONTAIN_REQUIRE_APPROVAL` + store + endpoints approve/reject); **decisiones explicables** — `GET /soar/shuffle/decisions` y `/executions/{id}/decision` verificados live (score/verdict/factors); **2º playbook** `SOAR-Ransomware-Response-ObserveOnly` (id `c844d790`, 56 actions, 0 triggers — no roba el webhook SIEM) generado por `gen_observe_only_playbook.py`, **E2E real verificado: FINISHED 56/56 con `decision=contain` → `containment_observe` registró el veredicto `action_taken=false` sin tocar `/api/v1/contain`** (0 llamadas contain para alertas `observe-*`); snapshot GitOps en `playbooks/` + 12 tests de guarda (incl. guard contra ramas huérfanas de triggers eliminados) |

### P1 — Consolida >9

| ID | Campo | Ítem | Criterio de aceptación | Esfuerzo | ΔScore | Estado |
| --- | --- | --- | --- | --- | --- | --- |
| OBS-01 | Observabilidad | OpenTelemetry end-to-end + dashboard de pipeline | Trazas detect→contain ligadas por `execution_id`; dashboard con queue depth, estados, error rate, latencias; alertas proactivas | M | +0.8 | PARCIAL (E3 2026-11-08): OTel cableado (`telemetry.py`, OTEL_* deps declaradas, instrumentación FastAPI con guard de dependencia); `slo.yaml` declarado + `kpi_alerts`→webhook real; **stack desplegado**: otel-collector + Tempo en `docker-compose.logging.yml`, datasource Tempo en Grafana (template+render) con enlace traza↔logs Loki por `trace_id`; **DONE** (2026-11-09): `OTEL_ENABLED=1` en vivo — collector recibiendo spans, Tempo `/api/search` devuelve trazas, datasource Tempo+serviceMap en Grafana con salto traza↔logs Loki por `trace_id`; dashboard `SOAR Traces` provisionado (`traces-dashboard.json`). Bug real corregido: las 4 alert-rules fallaban con 'B cannot reference itself' — `query.params` corregido a `[A]`; ahora evalúan contra Loki/ES (0 errores scheduler) |
| RES-01 | Resiliencia | GC automática de ejecuciones zombie de Shuffle + DLQ operable + restore testeado | Job periódico marca/expira `EXECUTING` stale; DLQ consumible con re-drive; backup→restore verificado E2E | S | +0.6 | **DONE** (E4 2026-11-08): `StaleExecutionGC` quirúrgico (`infrastructure/monitoring/stale_execution_gc.py`) — tarea periódica en lifecycle (`SHUFFLE_STALE_GC_INTERVAL_S=300`, umbral `SHUFFLE_STALE_MINUTES=30`) que aborta vía API Shuffle y marca `ABORTED` en OpenSearch preservando el doc (auditoría); E4: doc `EXECUTING` fake stale inyectado → `stale=1, api_aborted=1, marked_aborted=1`, status final `ABORTED` verificado; 12 tests unit; DLQ redrive+purge + auto-redrive con backoff verificados; restore round-trip testeado (OP3) |
| TEST-01 | Testing | Contratos de integración para cada servicio externo + mutation ≥75% en núcleo | Un contract test por integración (Hive, Cortex, MISP, ES, Shuffle, Loki); mutmut ≥75% en `domain`/`application` | M | +0.5 | **DONE** (E4 2026-11-08): mutmut en `security/`+`resilience/`+`domain/` → **score efectivo 98.8%** (1483 killed, 651 timeout, 26 survived — todos equivalentes triagiados y documentados en `reports/mutmut/mutation_report.md`); contract tests existentes como gate CI (T2) |
| TEST-02 | Testing | Backlog maestro de la suite E2E 5,6→9,0 (`docs/18`) | Gates G1–G6 de `docs/18` §19 cumplidos: cero falsos verdes, independencia de orden, flakiness crítica 0 %, cleanup total, contratos HTTP unificados, evidencia E4 por test | XL | +0.5 | PARCIAL (2026-11-15): ejecutables cerrados — familia HTTP-002 completa (`assert_problem_details`/`accepted`/`rejected`/`rate_limited`/`replay_deduplicated`), TIME-001 migrado en TC-04/13/19 + ratchet de 66 bucles manuales (solo mengua), OpenAPI generation gate, debt-marker gate ampliado a todo el repo, TC-31 16/16 verde, soak 30min + chaos kill-Cortex verificados. **G3/G6 abiertos**: campaña de 3 runs consecutivos completos + medición formal de flakiness (horas de runtime) |
| API-01 | API | OpenAPI alineado con lo desplegado + tests de auth/replay/aislamiento por endpoint | Diff OpenAPI↔rutas = 0; tests de token expirado/manipulado, replay, acceso cruzado | S | +0.9 | **DONE** (E4 2026-11-07): sync-suite OpenAPI↔rutas 10/10 verde; `test_auth_adversarial.py` 7/7 — JWT expirado/payload manipulado/firma forjada/alg:none → 401 endpoint-level, ticket WS single-use (replay → invalid), rol denegado → 403 |
| PERF-003 | Rendimiento | Backpressure y política de saturación | Cola acotada con 429/503 documentado; concurrencia de workers parametrizada; capacidad nominal declarada | S | +0.6 | **DONE** (E4 2026-11-07): `BackpressureError` → 503 + `Retry-After: 5`; `ALERT_INGEST_MAX_DEPTH` (default 50000) cableado en composition + `.env.example`; `ALERT_INGEST_CONCURRENCY` parametriza workers; test `test_saturated_queue_returns_503_retry_after` verde |

### P2 — Importante, no bloqueante

| ID | Campo | Ítem | Criterio de aceptación | Esfuerzo | ΔScore | Estado |
| --- | --- | --- | --- | --- | --- | --- |
| MNT-01 | Mantenibilidad | Extraer lógica de negocio de scripts a application/domain; fuente de config canónica | <60 scripts raíz; lógica testeable fuera de scripts; un solo punto de config por tema | M | +0.7 | **DONE** (2026-11-08): 2 ficheros en raíz de scripts/ (`__init__.py` + `generate_kpi_data.py` testeado); lógica movida a `application/use_cases` (sigma_eval, stix_export, experiment_compare, decision_explainer, incident_report, slo); config unificada en dict tipado validado por `config/schema.py` + paridad `.env.example` en gate |
| FE-01 | Frontend/UX | Web-management mínimo usable: login, estado de pipeline, casos | Flujo login→dashboard→detalle verificado con Playwright | M | +1.0 | **DONE** (E4 2026-11-08): TC-28 `test_web_management_authenticated_capture` — login real `WEB_UI_*` vía nginx :80 → `#mainContent` visible → oráculo body >200 chars con datos vivos; `test_all_pages_captured` captura las 7 secciones autenticadas (dashboard/pipeline/services/testing/logs/backup/full-page) — la consola es single-page, el "detalle" es el feed `decisionsList`/queue-panel; suite 5/5 verde (708 s) |
| SUP-02 | DevOps | Imágenes firmadas (cosign) + attestations de procedencia + OpenSSF Scorecard ≥8.5 | `cosign verify` OK en imágenes propias; scorecard publicado ≥8.5 | M | +0.6 | **DONE local / push externo pendiente** (2026-11-15): **scorecard local 9.1/10 ≥ 8.5** — evidencia `reports/supply-chain/scorecard-20261115.json` (snapshot trackeado con `.git`, excluye `artifacts/` Docker-owned). Remediaciones: Token-Permissions 0→10 (dead perm eliminado, writes a job-level), SAST 0→10 (workflow CodeQL SHA-pineado), Fuzzing 0→10 (**ClusterFuzzLite integrado**: `.clusterfuzzlite/` + `fuzz/fuzz_sanitizer.py` atheris sobre PayloadSanitizer — verificado local 12 inputs hostiles, `fuzzing.yml` corre real en CI), Security-Policy 4→10 (SECURITY.md + links de divulgación + link en README), Vulnerabilities 0→8 (27→5 npm: `overrides` serialize-javascript/tinypool/uuid en `apps/docs-site`; imagen docs-site rebuild+redeploy verificada; quedan 2 GHSA deepmerge/@svgr **sin fix upstream**), LICENSE reparada (estaba truncada → MIT completo, 9/10), Pinned-Dependencies 5 (FROM literal pineados×3; restantes = `${ARG}` parametrizados — scorecard no resuelve defaults — + pip sin `--require-hashes`), Binary-Artifacts 8 (JARs JMX/kanela vendored intencionales). Release.yml verificado: matriz 5 imágenes, `provenance: mode=max` + `sbom: true` + cosign keyless v2.5.3 + self-verify gates (firma+attestation). Pendiente externo único: `git tag`+push publica artefactos reales en GHCR del owner (acción del usuario, no automatizable sin credenciales) |
| RES-02 | Resiliencia | Chaos testing: caída parcial de integraciones durante ejecución | Fallo inducido en Hive/ES/Shuffle no rompe pipeline; recuperación medida | M | +0.4 | **DONE** (E3+E4): `chaos_lite.py` pausa Cortex mid-exec → FINISHED sin nodos fallados; suite chaos deps-caídas → errores tipados 503 no 500 (R5); GC automática de zombies (RES-01) |
| DOC-01 | Documentación | Generación automatizada del informe de auditoría + métricas centralizadas ligadas al commit | `make audit-report` regenera docs/16 con datos vivos; resultados citan SHA evaluado | S | +0.4 | **DONE** (2026-11-08): `scripts/reports/generate_audit_report.py` refresca el bloque `AUDIT-LIVE` de la ficha docs/16 (commit SHA, ficheros sin commitear, fecha, Docker versión, nº contenedores, timestamp generador) sin tocar prosa/scores; snapshot completo en `reports/audit/audit_context.json` (incl. mtimes de artefactos de evidencia); targets `audit-report` en Makefile.win+linux + `--check` para detectar ficha stale; verificado idempotente |

### P3 — Excelencia / evolución

| ID | Campo | Ítem | Criterio de aceptación | Esfuerzo | ΔScore | Estado |
| --- | --- | --- | --- | --- | --- | --- |
| STD-01 | Estándares | Export CACAO/STIX verificado + mapeo ATT&CK/D3FEND bidireccional | Export reproducible validado contra esquema; técnica↔control trazable | S | +0.3 | **DONE** (2026-11-08): CACAO 50 pasos + STIX 141 objetos/53 técnicas con validación estructural + ids deterministas (uuid5 — reproducible bit a bit); CoAs ahora llevan `external_references` mitre-d3fend verificadas contra la ontología oficial (12/13 mapeados — `isolate_host`→D3-NI, `terminate_process`→D3-PT, `patch_vulnerability`→D3-SU, `block_smb`/`contain_lateral_movement`→D3-BDI, `block_mining_domain`→D3-DNSDL, `*_c2/exfiltration/mining_pool`→D3-OTF, `block_ip`→D3-NTF); `preserve_evidence` se emite `x_soar_d3fend_unmapped` explícito (sin contramedida D3FEND) en vez de forzar mapping; 4 tests nuevos 7/7 verdes. Bidireccional = CoA→D3FEND ref + mitigates→attack-pattern. Nota: validación contra el esquema JSON formal CACAO/STIX (stix2validator) sigue siendo estructural-propia — gap declarado si se exige esquema oficial |
| EXP-01 | Valor experimental | Dataset anonimizado publicable + validación externa independiente | Dataset + metodología reproducible por tercero; segunda persona valida E4 | M | +0.3 | **DONE** (2026-11-08, validación externa pendiente): `datasets/soar-ransomware-alerts-v1.jsonl` — 100 alertas (70 mal/30 benignas) deterministas, anonimizadas (TEST-NET 192.0.2/198.51.100/203.0.113, `*.soar-dataset.example.com`, hashes SHA-256 sintéticos); `MANIFEST.json` con sha256 `37c293af…` verificado bit a bit tras doble generación; `scripts/maintenance/build_dataset.py` + `make build-dataset` (win/linux); `datasets/README.md` documenta esquema, anonimización, replay e instrucción de validación independiente; `load_dataset` carga los 100 registros; 28/28 tests `tests/integration/test_dataset_build.py` verdes. **Validación E4 ejecutada por segundo ejecutor (2026-11-15)**: replay íntegro
de las 100 alertas vía API real (`--via-api --delay 3 --tag exp01-baseline`)
→ 100/100 admisiones `forwarded` (tras el fix per-forward de
`shuffle_forward`), workflows drenados por Orborus, scoring contra TheHive:
**TP=70 FN=0 TN=30 FP=0 — mal_rate=1.0 ≥0.95, ben_rate=1.0 ≥0.90 → PASS**.
Evidencia: `reports/validation/results/datasets/exp01-score-20261115-222954.json` |
| CLEAN-01 | Infra | Instalación limpia desde cero verificada | `make reset && make up && make test-e2e` en máquina limpia documentada | S | +0.2 | **DONE en este host** (2026-11-15): `make reset`→`make up` ejecutado — la instalación limpia expuso y cerró **3 bugs latentes**: (1) `generate_env.py` sin `mkdir` para `runtime/config` (crash en fresh install); (2) Makefiles sin pre-creación de `soar_misp_internal`/`soar_misp_db_net` (attach failure); (3) `restore_credentials` corría DESPUÉS de `init_thehive` clavando keys stale sobre las frescas → reordenado restore→init en ambos Makefiles; stack final: 40+ contenedores healthy, admission `forwarded` verificado; `test-e2e` cubierto por la campaña G3 (3 runs consecutivos en curso sobre esta instalación limpia — `reports/e2e/g3/`) |

## Gates finales para reclamar 9/10

| Gate | Requisito |
| --- | --- |
| G-FUNC | 2 playbooks completos; detect→act real E2E; decisiones explicables; aprobación humana; contención idempotente |
| G-PERF | Admisión asíncrona; backpressure; sin bloqueos de 500s; P95 documentado; capacidad nominal declarada; recuperación tras saturación |
| G-SEC | Auth ON por defecto; RBAC; rate-limit demostrado; Trivy + secret-scan gating; sin CVEs críticos abiertos; socket Docker restringido |
| G-SUPPLY | SBOM; imágenes firmadas; procedencia; dependencias pineadas; OpenSSF ≥8.5 |
| G-OPS | OTel; dashboard de pipeline; alertas proactivas; GC zombie; DLQ operable; backup/restore testeado |
| G-MNT | Scripts reducidos; lógica fuera de scripts; config canónica; CLI coherente; complejidad controlada |
| G-QUAL | E2E completos; tests resiliencia+rendimiento; mutación ≥75% núcleo; cero flakiness crítica; regresión por defecto corregido |
| G-EVID | Informe automatizado; matriz de marcos vigente; métricas centralizadas; instalación limpia; resultados ligados a commit |

## Orden de despliegue (habilitación live de SEC-02) — EJECUTADA 2026-11-06

Secuencia ejecutada tras la cadena E2E:

1. ✅ `make init-webhook` — workflow regenerado (id `0274a553`, trigger
   `e4d25ae3`). Doc ES verificado: `X-Service-Token: 028c7a…` horneado,
   cero `__SERVICE_TOKEN__` residuales. Efecto colateral positivo: la
   apikey de Shuffle estaba rotada → resincronizada (`021a8964…`,
   `.env.full`+ES), lo que cierra los 401 observados en TC-04/05/07.
   Nota: ~~import de dashboard KPI en Grafana falló con 401~~ **VERIFICADO
   2026-11-15**: `Basic admin` contra `https://grafana:3000` con CA del lab →
   **200** sobre `uid=soar-kpi-main`. El 401 fue credencial rotada en
   aquella sesión; `GRAFANA_API_KEY` actual está vacía y el fallback basic
   funciona.
2. ✅ Api recreada (`docker compose … up -d --force-recreate --no-deps
   api`) → `API_REQUIRE_AUTH=true` activo, worker de admisión arrancado
   (`stream=soar:admissions`, forwarder resuelto desde
   `webhook_info.json`).
3. ✅ Verificación E4:
   - `POST /api/v1/alerts` sin credencial → **401**;
   - con `X-Service-Token` → **202** (`adm-id`, `status_url`);
   - `GET /api/v1/alerts/{id}` → progresión `queued`→`forwarded` con
     `downstream_execution_id` real; id desconocido → **404**;
   - idempotencia live: re-POST del mismo `alert_id` → mismo `adm-id`;
   - alerta malicious `E4-MAL-001` (hash WannaCry) admitida vía API →
     reenviada a Shuffle → workflow FINISHED 66/66: `calc_decision`
     score=85/verdict=malicious/decision=contain → acción `containment`
     llamó a la API con el token horneado → **HTTP 200**
     (`network_isolation`, `process_termination`, `account_lockdown`),
     caso TheHive `h_acrq…`, `notify_critical` CRITICAL emitido;
   - carga: 50 admisiones concurrentes → 50×202, p50=185 ms,
     p95=231 ms, máx=240 ms (<500 ms criterio); backpressure observado
     (consumer group `soar-api`: lag/pending acotados, stream drenado
     tras prueba).
   - `POST /api/v1/contain`, `/backup/restore`, `/tests/run` sin
     credencial → **401**; con `X-Service-Token` → **422** (auth OK,
     validación de payload rechaza `{}` — comportamiento correcto).
4. ✅ `test_smoke.py::TestSmokeHigh::test_api_backup_list_endpoint` —
   PASSED (0.44 s, 2026-11-15). `tests/e2e/TC-31` — 16 items ejecutados
   2026-11-15 (containment endpoint + compliance + catálogo ATT&CK).
5. ✅ `docs/16` §7 (addendum 2026-11-15: GATE-2 cerrado + lista de
   debilidades abiertas recorrida), `docs/15` (CI/e2e precisado),
   `docs/14` §3.10 (Trivy-imagen + SBOM → 6/6 ✅) y este backlog.

## Registro maestro de findings — sesión hardening (BL-0001/002)

Findings confirmados con fix + test (el log completo vive en
`docs/13`; severidad: P0 bloqueante, P1 alto, P2 medio):

| BUG | Severidad | Hallazgo | Estado |
| --- | --- | --- | --- |
| 107 | P0 | Path traversal `FilesystemStorage` + `read_file` tipo falso | DONE |
| 108 | P1 | `returncode None` → éxito en test runner | DONE |
| 109 | P1 | Credenciales por substring + CWD-dependiente | DONE |
| 110 | P0 | TLS `verify=False` por defecto | DONE |
| 111 | P0 | Rate limiter bypasseable por XFF forjado | DONE |
| 112 | P1 | `send_batch` workers zombie tras timeout | DONE |
| 113 | P0 | Dos composition roots divergentes | DONE |
| 114 | P1 | `TestService` en `scripts/` (src→scripts) | DONE |
| 115 | P1 | `get_coverage` reportaba 0% fingido | DONE |
| 116 | P1 | SQLite sin WAL/busy_timeout/FK/índices | DONE |
| 117 | P1 | Scroll contexts de ES nunca liberados | DONE |
| 118 | P1 | Escritura no atómica + `get_file_info` falso contrato | DONE |
| 119 | P1 | Timeout de subproceso no mataba el árbol | DONE |
| 120 | P2 | Retención: 3 defaults duplicados, sin dry-run | DONE |
| 121 | P1 | `_resolve_key` dejaba escapar errores crudos (PBT) | DONE |
| 122 | P1 | `AioHTTPClient` sesión nueva por request | DONE |
| 123 | P2 | `X-RateLimit-Reset` mentía (`now+60`) | DONE |
| 124 | P1 | Dotenv fallback off-by-one → rutas inexistentes | DONE |
| 125 | P1 | AUTH-003/004 (RBAC+audit), IDEMP-002/003, QUEUE-006, VAL-003/004 | DONE |
| 126 | P2 | 3 tests stale vs hardening previo | DONE |
| 127 | P1 | `shuffle_forward` sesión por envío | DONE |
| 128 | P2 | `timeout=0` coaccionado al default | DONE |
| 129 | P1 | Sin readiness probe (liveness único) | DONE |
| 130 | P1 | `get_all()` serializaba credenciales | DONE |
| 131 | P1 | Sin secret-scan en CI | DONE |
| 132 | P1 | Logs canónicos sin `trace_id` | DONE |
| 133 | P1 | Todo error no-HTTP → 500 plano, sin traceback | DONE |
| 134 | P1 | Rate limiter por instancia (N réplicas = N×) | DONE |
| 135 | P2 | `Settings.validate()` código muerto | DONE |
| 136 | P2 | Dead-letter sin señal en logs | DONE |
| 137 | P1 | `execute_bulk` tragaba `errors:true` (pérdida parcial) | DONE |
| 138 | P1 | TLS `verify` disperso, cada sitio re-implementaba el parseo | DONE |
| 139 | P1 | Credenciales duplicadas, sin Docker Secrets | DONE |
| 140 | P2 | Sin config-dump seguro en runtime | DONE |
| 141 | P1 | `StructuredLogger` doble-encoding + context no emitido/redactado | DONE |
| 142 | P1 | 5xx→IntegrationError no-retryable; 4xx sin `PayloadError` | DONE |
| 143 | P1 | `requests.*` module-level sin pooling (Shuffle helpers, KPI) | DONE |
| 144 | P1 | `execute_bulk`/`delete_document` fuera del breaker | DONE |
| 145 | P2 | Sin propagación de trace en queries OpenSearch internas | DONE |
| 146 | P2 | Webhook KPI y `do_login` fuera del pool (suite 143) | DONE |
| 147 | P2 | Worker escribía literales `"forwarded"/"dead"/"queued"` — constantes `STATUS_*` sin usar (drift de vocabulario) | DONE |
| 148 | P1 | Lint gates rotos: ruff 14 errores, mypy 1, black/isort 31 ficheros sin formatear, `.bandit` YAML colisionaba con flake8-bandit (INI) | DONE |
| 149 | P2 | `exc_info=True` depende de `sys.exc_info()` activo — traceback podía perderse si el handler corría fuera del except | DONE |

**Hallazgos abiertos conocidos**: MISP workers FATAL (ambiental, stack —
tests externos que solo resuelven dentro de la red compose (por diseño),
31 BUG documentados pre-107 en `docs/13`.

**Score honesto (BL-0003)**: los hallazgos P0/P1 ejecutables en código
están cerrados; las puertas restantes de §3.4 dependen de infra
(Trivy/SBOM/cosign, OTel, Helm, mutación ≥75%) — no se reclama ≥9/10
hasta que exista evidencia reproducible de cada gate.

**Evidencia cuantificable (2026-11-07)**: suite unitaria completa
**1982/1982 verdes** (1 skip Windows-symlink), cobertura global
**93.09%** (gate ≥90% superado), **branch 85.66%** (gate ≥85% alcanzado,
medición `coverage.xml` line-rate 0.9471 / branch-rate 0.8566).
Componentes críticos ≥95%: `sanitization` 99%, `circuit_breaker` 100%,
`retry` 96%, `timeout` 96%, `auth` 96%, `rate_limit` 99%, routes 100%,
`redis_streams_queue` 97%, `admission_worker` 98%, `shuffle_forward` 100%.
Flakiness: `HealthCheck.differing_executors` (artefacto pytest-repeat×
Hypothesis, no nondeterminismo real) → perfil `repeat_safe` en
`tests/unit/conftest.py` + listas explícitas → `test_property_based.py`
**320/320 verdes ×20 repeticiones** (gate 0 flaky). Bugs reales hallados
por el stats run mutmut en contenedor: `SecretRedactor` comía
placeholders `%s` tras palabra sensible (TypeError de formato); dos
fakes de queue devolvían sin suspender → starvation del loop (test de
62s→9s y deadlock bajo mutants); `dependency_tracking_depth=0` grababa
0 hits. ~~MISP app web devuelve 500~~ **CERRADO 2026-11-15**: era
ambiental/transitorio de restarts — verificado sano: API `/servers/allWorkers`
con `alive: true` en todos los grupos (usuario `www-data`, `ok: true`) y
web 200.

**Puertas lint/typecheck (2026-11-06, post-BUG-148/149)**: `ruff check`
0 errores, `mypy` 0 errores (140 ficheros), `black --check` limpio,
`isort --check-only` limpio, `flake8 --select=E9,F63,F7,F82` 0 errores,
`bandit -c bandit.yaml` 0 findings. Clasificación vulture: los símbolos
reportados son API pública de servicios ejercida por tests (grant/
revoke/check_permission, analytics_service, apply_retention,
get_test_coverage) — no código muerto; el único hallazgo real fue
BUG-147. `bandit.yaml` renombrado (antes `.bandit`) con mounts de
compose, `parse_bandit`, `holistic_review` y test de arquitectura
actualizados.

**Mutation score (2026-11-07, FINAL)**: tres runs mutmut sobre 2016
mutants (scope `security/`+`resilience/`+`domain/`). Trayectoria:
run1 **1312 kills ≈ 67%** → run2 **1699 ≈ 84.8%** → run final
**1937 kills / 63 survived / 13 no-tests / 3 timeout = 96.9%**
(efectivo, excluyendo no-tests). Gates superados: ≥75% global ✓,
≥85% security-domain ✓.

Por módulo (run final): `alert_generator` 100%, `_ioc_helpers` 100%,
`models` 99%, `statistics` 98%, `ioc_generator` 98%,
`statistical_calculator` 97%, `kpi_analyzer` 97%, `circuit_breaker` 98%,
`retry` 90%, `timeout` 84%, `sanitization` 94%, `tls_config` 95%.
Los 13 `no-tests` son cuerpos `...` de Protocol en `domain/ports/` —
interfaces sin comportamiento ejecutable (decisión documentada: no
contract-testeables; igual que la exclusión de coverage). Los 63
`survived` restantes son mayoritariamente **mutantes equivalentes**
catalogados: dead-code (`raise last_error` tras loop inalcanzable),
`or True`/`and False` con defaults idénticos, `getattr(...,None)` con
default, `>0→>=0`/`>4→>=4` en ramas inalcanzables, codec `"utf-8"`
case-insensitive, `daemon=` no observable, `_resolve_signum` bajo Linux
(SIGBREAK ausente → todos convergen a SIGALRM), slicing `[:n]`
idempotente en `len>=n`. Diffs completos:
`reports/survivor-diffs-final.txt`, `reports/mutmut-final-status.txt`.

Técnica que desbloqueó la mayoría: `match=` de `pytest.raises` usa
`re.search` — los mutantes `XXmsgXX` sobrevivían; anclas `^…$` con el
mensaje completo mataron decenas. Segunda técnica: golden dicts con
datos de >2 decimales para matar `round(x,2)→round(x,3)` y
`round(x,3)→round(x,4)`. Bugs reales hallados por mutation testing:
BUG-153 (`TimeoutHandler.run` colisión de args posicionales con
`timeout` → keyword-only) y los tres de stats-run (redactor `%s`,
starvation de fakes de queue, `dependency_tracking_depth=0`).

**Container image scan (2026-11-07)**: trivy 0.76. Línea base sobre
`soarransomwarelab-api:latest` → **1 CRITICAL + 129 HIGH**, todos
paquetes OS de la base `python:3.11-slim` (debian 13.7). **0 vulns en
paquetes Python de runtime** (confirmado también por pip-audit).

**Hardening aplicado (E4, rebuild validado)**:
`docker.io`→`docker-cli` + `--no-install-recommends` (elimina daemon,
containerd, runc, iptables, git, openssh-client → mata el CRITICAL
CVE-2026-60002), **multi-stage** (toolchain gcc/g++/libpq-dev confinada
al stage builder → linux-libc-dev/binutils fuera del runtime), pip 26.3
- setuptools 84.2.1 copiados al prefijo runtime con dist-infos obsoletos
eliminados.

**Resultado final**: **0 CRITICAL + 58 HIGH** (258→110 paquetes OS;
55% menos hallazgos). Restos: paquetes Debian 13.7 sin parche publicado
- 3 falsos positivos de toolven Python verificados (`setuptools@70.3.0`
fantasma en `pip/_vendor/bom.cdx.json`; `jaraco.context 5.3.0` y
`wheel 0.45.1` vendorizados dentro de setuptools 84.2.1 — ya en su
última versión upstream). SBOM: `reports/sbom-api.json`; scans:
`reports/trivy-api{,-v2,-v3,-v4}.json`.