---
id: DOC-EXECUTION-GATES
title: "Pipeline CI, fases, DoD y gates del 9"
description: "Pipeline CI de la suite E2E: fases de ejecución, gates de calidad y DoD con objetivo de menos de 20 minutos."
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
related: [DOC-18-E2E-SUITE-BACKLOG-9OF10, DOC-EPICS-1, DOC-EPICS-2, DOC-KPI-QUALITY, DOC-37-EVAL-ADMISSION-PIPELINE, DOC-57-EVAL-ADMISSION-PIPELINE-NIST-CNCF, DOC-08-EXECUTION-PROFILES, DOC-EXECUTION-EVIDENCE]
tags: [explanation, general, e2e-backlog]
---

## Índice

- [15. Pipeline CI propuesto](#15-pipeline-ci-propuesto)
  - [15.1 Pipeline de pull request](#151-pipeline-de-pull-request)
  - [15.2 Pipeline nocturno](#152-pipeline-nocturno)
  - [15.3 Pipeline semanal](#153-pipeline-semanal)
  - [15.4 Pipeline manual restringido](#154-pipeline-manual-restringido)
- [16. Fases de ejecución](#16-fases-de-ejecución)
  - [Fase 1: eliminar falsos verdes](#fase-1-eliminar-falsos-verdes)
  - [Fase 2: aislamiento y cleanup](#fase-2-aislamiento-y-cleanup)
  - [Fase 3: reforzar tests de 4 a 6 puntos](#fase-3-reforzar-tests-de-4-a-6-puntos)
  - [Fase 4: evidencia E4 y estabilización](#fase-4-evidencia-e4-y-estabilización)
- [17. Camino mínimo para llegar al 9](#17-camino-mínimo-para-llegar-al-9)
- [18. Definition of Done para cada test E2E](#18-definition-of-done-para-cada-test-e2e)
- [19. Gates finales para conceder el 9](#19-gates-finales-para-conceder-el-9)
  - [Gate 1: validez](#gate-1-validez)
  - [Gate 2: independencia](#gate-2-independencia)
  - [Gate 3: repetibilidad](#gate-3-repetibilidad)
  - [Gate 4: limpieza](#gate-4-limpieza)
  - [Gate 5: contratos](#gate-5-contratos)
  - [Gate 6: evidencia E4](#gate-6-evidencia-e4)
- [20. Resultado esperado](#20-resultado-esperado)
- [21. Referencias](#21-referencias)

## 15. Pipeline CI propuesto

### 15.1 Pipeline de pull request

Objetivo: menos de 20 minutos.

- Lint AST de tests.
- Validación de catálogo.
- Unit tests de infraestructura E2E.
- Contract tests.
- Smoke E2E:
  - TC-01.
  - TC-02.
  - TC-06.
  - TC-31 containment.
- Verificación de cleanup.
- Publicación de artifacts.

### 15.2 Pipeline nocturno

- Suite funcional completa.
- Integraciones.
- Seguridad.
- Resiliencia.
- UI con Playwright.
- KPIs.
- Orden aleatorio.
- Dos repeticiones de tests críticos.
- Informe de flakiness.
- Comprobación de residuos.

### 15.3 Pipeline semanal

- Rendimiento.
- Carga extrema.
- Backup y restauración.
- Restarts.
- Fault injection.
- Mutation testing E2E.
- Veinte repeticiones de tests críticos.
- Evaluación ISO automática.
- Actualización de nota.

### 15.4 Pipeline manual restringido

- Descarga o uso de malware real.
- Acciones de contención no simuladas.
- Pruebas destructivas.
- `docker compose down`.
- Pruebas que requieren Internet.
- Escenarios que interactúan con infraestructura no efímera.


## 16. Fases de ejecución

### Fase 1: eliminar falsos verdes

Duración estimada: 2 a 3 semanas.

Incluye:

- ORACLE-001 a ORACLE-004.
- CORR-001 y CORR-002.
- EXEC-001.
- HTTP-001.
- Corrección de bugs agudos.

Salida esperada:

- Nota estática aproximada: 7,0.
- Cero asserts centrales tragados.
- Cero `max(caseId)`.
- Cero llamadas test-a-test.
- Todos los bugs agudos corregidos.

### Fase 2: aislamiento y cleanup

Duración: 2 a 4 semanas.

Incluye:

- `TestResourceManifest`.
- Namespaces.
- Cleanup transaccional.
- Snapshots.
- Orden aleatorio.
- Polling.
- Timeouts centralizados.

Salida esperada:

- Nota: 7,8 a 8,1.
- Ejecución repetible.
- Suite paralelizable.
- Sin dependencia de datos stale.
- Cero recursos críticos residuales.

### Fase 3: reforzar tests de 4 a 6 puntos

Duración: 3 a 5 semanas.

Prioridad:

- TC-14 traceability.
- TC-16 error handling.
- TC-19 security.
- KPI-02 dashboard.
- KPI-03 alerts.
- TC-24 malware specific.
- TC-31 compliance.
- TC-32 golden thread.
- TC-04 performance.
- TC-10 Tenzir.
- TC-13 Loki.
- TC-22 persistence.
- TC-28 UI.

**Estado (2026-11-06), tras ORACLE-002 en §7:**

- TC-23 privacidad: oráculo PII por valor (ES+Loki+TheHive) + `notify.log`
  estricto — **verde en vivo 99 s**.
- TC-19 seguridad: `status_code > 0` eliminado; marcadores `uid()`;
  `test_replay_attack(_prevention)` verifican ≤1 doc en `soar-alerts`
  (dedup por `alert_id` confirmada E4, 47 s); `expired_jwt`/`revoked_api_key`
  re-encauzados a `POST /api/v1/alerts` (el webhook Shuffle ignora
  `Authorization`) → 401 + `WWW-Authenticate` + ausencia acotada de
  efectos; `unexpected_xml`/`excessive_payload` con oráculo de efecto;
  `rate_limiting` documenta que el limiter vive en la API (TC-34).
  Hallazgo corregido en `negative_mixin`: `match` fuzzy tokenizaba los
  marcadores y colaba docs ajenos → query amplia + filtro exacto en
  `_source` (falso positivo del oráculo, no bug de producto).
- KPI-03: oráculo de violación real — inyecta `mttr_seconds=1e9` y
  `health_score=1` en `soar-metrics` → el manager debe devolver
  `status="alert"` en ambos checks y `overall_status="alert"`
  (**verde en vivo 8,8 s**, sondas eliminadas vía `register_resource`).
- TC-24: assert redundante por contador eliminado (el marcador es el
  oráculo); TC-31: alert_ids a `uid()`.
- TC-28: smoke HTTP de UIs verificado; pata browser real ejecutada
  (2026-11-15, Chromium headless contra `:8069`): login → dashboard con
  datos vivos → pipeline → click **Simulate Alert** → POST real → 202 con
  `admission_id`; service-links hidratados sin puertos stale;
  `auth_token` en `sessionStorage` (no `localStorage`); 0 errores JS.
  Evidencia: `reports/e2e-evidence/pw-webmgmt-20261115/`.
- KPI-02/KPI-04: `float()` sin guardia (violación de esquema = fail) y
  filtro out-of-range eliminado (sesgo de supervivencia en percentiles).

**Ejecución E4 real (2026-11-06, stack desplegado):**

- **TC-02 benign**: `assert_no_containment_action` refinado — el nodo
  `containment` marca `SUCCESS` en bookkeeping de Shuffle pero su resultado
  es `{"skipped": true, "decision=observe"}`; un skip auto-reportado ya no
  cuenta como efecto. `test_no_isolation` **verde en vivo 459 s**.
- **TC-31**: 11/11 en orden aleatorio (`pytest-randomly`, seed
  3617741622) — **verde en vivo 1360 s**.
- **KPI-01**: oráculo reescrito — `mttr_seconds` se acota contra la
  ejecución OpenSearch (`started−detection ≤ mttr ≤ completed−detection`),
  no contra el wall-clock del test (incluía cola+polling+evidencias).
  MTTR medido **71,5 s < 300 s** — **verde en vivo 165 s**. Primer run
  bajo contención midió 325,8 s (evidencia de sensibilidad a carga).
- **KPI-04**: **verde en vivo 54 s** (primer intento falló con 500
  transitorio de `/analytics/kpis/aggregated` bajo 4 runs concurrentes —
  techo de capacidad OpenSearch ya documentado, no defecto del test).
- **KPI-05**: `/analytics/node-timings` **verde en vivo 153 s**.
- **KPI-06**: 4/5 — `test_cortex_analyzer_images_available` verde tras
  corregir la precedencia de auth (org API key sobre superadmin Basic;
  Cortex devuelve 403 en `/run` para superadmin). El quinto test mide la
  tasa real de analyzers: **45,8 % < 50 %** — hallazgo de infraestructura
  **BUG-072** (wires stale de analyzers excluidos + dedup por nombre
  exacto que ignoraba sufijos de versión; corregido en `cortex_setup.py`
  con matching por nombre base + regresión unitaria).
- **TC-19 reforzado**: 8 tests re-verificados en vivo (JWT/revoked → 401
  - challenge; XML/payload excesivo → sin efectos; replay → dedup
  `alert_id` E4) — **verde 410 s**.
- **TC-02 `test_no_blocking`**: **verde en vivo 138 s** (ambos tests
  benignos E4 con el helper corregido).
- **KPI-02**: dashboard **verde en vivo 20 s**. Percentiles: 2 corridas
  — run limpio {82,8–148,0 s}, media **109,7 s ✓**; run bajo carga
  (mutmut+TC-13 concurrentes) {104,6–161,8 s}, media **136,5 s ✗** —
  **violación real de RNF-01 bajo concurrencia** (el MTTR del lab está
  en el límite de 120 s y es muy sensible a carga; analyzers Cortex son
  la cola larga ~90–160 s/alerta). El oráculo exigía p90<120 — RNF-01
  documenta **p50 ≤ 120, p90 ≤ 180** (docs/02 §rendimiento, docs/04):
  umbrales corregidos + Step 7 ya no compara percentiles del endpoint
  (agregado de toda la ventana) contra los 5 valores del test, sino
  consistencia interna; Step 8 acota valores individuales a la cola
  documentada (180 s). Hallazgo colateral: `load_env` solo leía
  `.env.full`, no montado en contenedor → credenciales Grafana vacías →
  401; ahora cae a `.env.container`. Param `period_hours` → `hours` en
  KPI-04. **Run quiescente N=30** (`E2E_KPI02_NUM_ALERTS=30`, 54:45):
  min 62,5 / p50 **74,3** / p90 **109,5** / p95 110,2 / p99 140,8 /
  media **78,5 s** — RNF-01 cumplido con muestra estadística real
  (n≥30); la purga de analyzers stale recortó ~31 s/alerta de media
  respecto al run pre-regeneración (109,7 s).
- **TC-13 Loki**: labels `job=~".+"` inexistentes sustituidos por
  `container` (Promtail etiqueta `compose_service`/`container`/`network`);
  `test_loki_ingestion` e `integration_completeness` verdes con oráculos
  de marcador real; `trace_id_search` usa `container=worker-<exec_id>`
  con fallback a `|= alert_id` y ventana de 180 s (spawn de worker +
  scrape + ingest > 60 s bajo carga); `log_aggregation` endurecido —
  series obligatorias con label `container` y valores no vacíos (antes
  era `if status=="success"` condicional + label `job` inexistente).
  **15/15 verde en vivo (478 s).**
- **TC-22 backup**: ambos tests re-hechos E4 — `test_backup_integrity`
  crea un tar.gz real vía `/backup/create`, lo verifica en `/backup/list`
  y en disco (magic gzip) — **verde 48 s**; `test_backup_restore` hace
  canario real (archivo → backup → delete → restore → reaparece
  idéntico) — **verde 281 s**. El primer oráculo real cazó **BUG-075**
  (restore siempre 500: tar no podía escribir bajo bind mounts RO —
  `infra/`, `docs/`, `.env.container`); corregido en
  `tar_backup_driver.extract` excluyendo mounts RO detectados vía
  `/proc/mounts` + regresión unitaria. Eliminado el patrón vacuo que
  fabricaba JSON falso y se releía a sí mismo.
- **TC-16**: oráculo de linkage endurecido (caso TheHive DEBE referenciar
  el `alert_id`, no solo loguearlo); contador de errores por tipo ya no
  afirma tracking que no existe (probes de transporte no indexan en
  soar-metrics — aclarado).
- **TC-14**: re-escrito contra el contrato real — `alert_id` como
  marcador cross-system (ES/TheHive/Cortex/MISP) tras descubrir que
  `trace_id` no se persistía. Verificado en vivo.
- **Propagación real de `trace_id` implementada** (antes brecha
  documentada): `normalize_inputs` pasa `trace_id`, `build_es_json` lo
  indexa en `soar-alerts`, `build_case_json` lo añade a tags y
  descripción del caso TheHive. Workflow regenerado `d84ad148` con los
  scripts embebidos nuevos (20 ocurrencias `trace_id` en el JSON
  desplegado); API key rotada y resincronizada en `.env`/`.env.full`/
  `.env.container`. TC-32/TC-14 re-verificados sobre la nueva
  propagación.
- **KPI-06**: `test_service_health` **5/5 verde en vivo 75,8 s** — tasa
  de éxito de analyzers ≥50 % confirmada sobre datos en vivo tras la
  regeneración del workflow (BUG-072 cerrado).
- **BUG-074 CERRADO — propagación `trace_id` end-to-end**: además de
  `build_case_json`/`build_es_json`, `build_hive_summary` (que
  sobreescribe la descripción del caso) añade fila `Trace ID`,
  `enrich_case` preserva `alert_id:`/`trace_id:` en tags (la lista
  estática los perdía) y `build_metrics_json` lo indexa en
  `soar-metrics`. Workflow `41bf5837` regenerado (35 refs).
  **TC-32 golden-thread PASSED 117 s** con `assert_trace_id_consistent`
  real sobre UUID propagado; **TC-14 10/10 PASSED** (`test_traceability`
  verifica trace_id en caso TheHive + doc ES, `test_complete_*` 9/9).
- **TC-28 Playwright real (host)**: `test_ui_playwright.py` — Chromium
  real sobre las UIs desplegadas: Shuffle `/login` monta el formulario,
  TheHive/Cortex sirven login, y **login real en Grafana + dashboard
  `soar-kpi-main` renderiza sus 15 paneles en navegador** (E4 de verdad,
  no probe HTTP). **4/4 PASSED 103 s**. La suite salta honestamente en
  contenedor (dependencia host-only); `timeout_method=signal` del
  `pytest.ini` de e2e impide correr bajo Windows host salvo override.
- **Grafana dashboard 401 resuelto**: dos causas raíz —
  `GRAFANA_ADMIN_PASSWORD` no está en el env del contenedor api (solo en
  `.env.container`) → auth `admin:""` → 401; y `import_grafana_dashboard`
  hacía POST del modelo crudo sobre un dashboard **provisionado**
  (`Cannot save provisioned dashboard`). Corregido: `_env_or_file` lee
  credenciales del env-file montado, envelope `{"dashboard":…}` correcto
  y no-op idempotente cuando el UID ya existe. Verificado live.
- **TC-30 helpers endurecidos**: `_disconnect_container`/
  `_reconnect_container` ya no devuelven `True` ante `docker stop/start`
  con rc≠0, y ahora verifican `State.Running` real vía `docker inspect`
  (el exit code no prueba el outage). Pendiente run live pesado.

Salida esperada:

- Ningún fichero por debajo de 8.
- Nota media: 8,5 a 8,7.

### Fase 4: evidencia E4 y estabilización

Duración: 2 a 4 semanas.

Incluye:

- Paquetes de evidencia.
- Entorno reproducible.
- Repeticiones.
- Flakiness.
- Rendimiento con muestra suficiente.
- Mutation testing.
- Playwright.
- Fault injection completo.
- Backup y restore real.

**Estado (2026-11-06):**

- **EVID-001/002/003 entregado** (2026-11-08): `run_context_mixin` escribe
  por test `manifest.json` (rutas + SHA-256 de cada artefacto),
  `environment.json` (python, pytest, plugins, plataforma, git
  commit/branch/dirty, digests de imágenes Docker vía socket montado,
  RAM, versión del daemon Docker, `randomly_seed` y workers xdist de la
  sesión), `result.json` con `outcome` formal
  `passed|failed|warning|skipped|not_applicable`, `assertions.json`,
  `cleanup.json`, `evidence/`; secretos del entorno redactados antes de
  serializar. `scripts/quality/score_evidence.py` (`make evidence-score`)
  puntúa 5 dimensiones por paquete, clasifica tier E1–E4, excluye
  skipped/N-A del denominador de aprobados, publica IC95 y gates —
  baseline histórica 1272 paquetes: mean 58.8 FAIL honesto (los
  artefactos pre-campos puntúan bajo). Verificado en vivo (TC-31) +
  16/16 tests outcome + 15/15 tests scorer.
- **Orden aleatorio**: `pytest-randomly` instalado en contenedor y en
  `pyproject.toml`; runs con seed registrado (3617741622, 4109098534…).
  Expuso el defecto semántico del oráculo de contención (TC-02).
- **Paralelismo**: `pytest-xdist` verificado `-n 2` (4/4 verde, 37 s,
  LoadScheduling) — aislamiento `run_id`/`uid()` sin cross-talk.
- **Mutation testing**: `security/sanitization.py` — **146/146 mutantes
  KILLED (100 %)** contra `test_payload_sanitization.py` +
  `test_property_based.py` + `test_automated_security.py`.
  Harness manual por mutante (`MUTANT_UNDER_TEST` +
  `-o pythonpath=/app/mutants/src`) porque el runner de mutmut falla
  coleccionando bajo `mutants/`; cada veredicto ambiguo se re-verificó
  con ejecución fresca (66 re-runs). Una corrida previa del harness
  reportaba falsos SURVIVED (pytest resolvía site-packages en vez de la
  copia mutada) — corregido. Evidencia:
  `reports/mutation/sanitization_summary.json` +
  `sanitization_mutants_verdicts.tsv`.
- **Flakiness medida (N≥3 secuencial, pytest-randomly)**: TC-13
  **15/15 ×3** (503/409/474 s) — 0 % flake. KPI-06 iter1 **7/9 — dos
  races reales cazadas**: (a) `test_elasticsearch_opensearch_coherence`
  leía el doc OpenSearch una sola vez y veía `EXECUTING` — el write-back
  de estado llega tras el FINISHED del API de Shuffle (consistencia
  eventual); (b) `test_loki_workflow_coherence` consultaba el
  correlation_id una sola vez antes de que Promtail ingiriera (lag
  documentado >60 s). Ambas corregidas con `wait_until` acotado
  (`es_index`×2, `loki_ingest`×2) — **KPI-06 9/9 ×2 consecutivo
  post-fix (567/662 s)**. También el 500 transitorio de
  `/analytics/kpis/aggregated` y MTTR inflado bajo concurrencia
  (techo de capacidad, BUG-073).
- **Playwright ENTREGADO (perfil host)**: `test_ui_playwright.py` —
  4/4 en Chromium real (103 s); skip honesto en contenedor.
- **Backup/restore real ENTREGADO**: TC-22 E4 + BUG-075 corregido.
- Pendientes: fault injection completo (TC-30 live run), repetición
  N≥3 de suites en curso, muestras KPI N≥30.

Salida esperada:

- Nota dinámica: 9,0 a 9,2.
- Evidencia E4.
- Flakiness crítica 0 %.
- Capacidad de reproducir cada resultado.


## 17. Camino mínimo para llegar al 9

Si hay que recortar alcance, estas son las tareas irrenunciables:

- Eliminar todos los soft-fails centrales.
- Eliminar asserts tautológicos.
- Eliminar `max(caseId)`.
- Introducir IDs únicos y namespaces.
- Implementar cleanup.
- Eliminar suite-llama-test.
- Sustituir sleeps por polling.
- Unificar contratos HTTP.
- Corregir los bugs agudos.
- Rehacer TC-04 con SLAs reales.
- Rehacer TC-14 traceability.
- Rehacer TC-16 error handling.
- Rehacer TC-19 security.
- Rehacer TC-22 backup y restore.
- Rehacer TC-23 privacy.
- Rehacer TC-24 malware specific.
- Rehacer TC-28 con Playwright.
- Convertir TC-32 golden thread en gate.
- Corregir KPI-02 dashboard.
- Corregir KPI-03 alerts.
- Aumentar muestras de percentiles a 30 o más.
- Generar evidencia por test.
- Medir flakiness.
- Ejecutar tests en orden aleatorio.
- Ejecutar mutation testing sobre invariantes críticas.


## 18. Definition of Done para cada test E2E

Un test no se considera finalizado hasta que:

- Tiene un propósito único y explícito.
- Mapea a ISO 25010.
- Define precondiciones.
- Define entradas.
- Define resultados esperados.
- Define efectos prohibidos.
- Usa IDs únicos.
- Selecciona únicamente sus recursos.
- No depende del orden.
- No depende de estado histórico.
- No usa asserts tautológicos.
- No convierte fallos centrales en warnings.
- No acepta estados ambiguos.
- Usa polling con timeout.
- Limpia todos sus recursos.
- Restaura servicios modificados.
- Produce artifacts.
- Redacta secretos.
- Incluye diagnóstico útil.
- Pasa aislado.
- Pasa en orden aleatorio.
- Pasa en paralelo cuando está declarado como paralelizable.
- Falla al mutar deliberadamente el comportamiento objetivo.
- Tiene nota individual mínima de 8,5.
- Los tests críticos tienen nota mínima de 9.


## 19. Gates finales para conceder el 9

### Gate 1: validez

- Cero falsos verdes conocidos.
- Cero invariantes centrales tragadas.
- Cero asserts tautológicos críticos.
- Todas las mutaciones críticas provocan rojo.

### Gate 2: independencia

- Todos los tests pasan aislados.
- La suite pasa en orden aleatorio.
- No se seleccionan recursos por máximos globales.
- No se usan datos stale de ejecuciones anteriores.

### Gate 3: repetibilidad

- Flakiness crítica 0 %.
- Flakiness global inferior al 1 %.
- Tres ejecuciones completas consecutivas pasan.
- Los fallos conservan evidencias suficientes.

**Campaña G3 en curso (2026-11-15)**: 3 ejecuciones consecutivas de
`tests/e2e` completas lanzadas detached (`setsid`+`nohup`) sobre la
instalación limpia de CLEAN-01 — artefactos por run en
`reports/e2e/g3/run-{1,2,3}/` (JUnit XML + `pytest.log` + `clean.log` +
`exit_code`), orden aleatorio habilitado (evidencia G2 simultánea),
`--timeout 1800` por test, resumen de flakiness por `g3_summarize.py`.
La campaña ya eliminó 4 bugs de instalación fresca que la invalidaban:
`runtime/config` sin mkdir, redes MISP no precreadas, restore de
credenciales post-init (keys stale), y el gap del netns-guardian en
restarts same-id (fix `StartedAt` + gates en
`test_network_perimeter.py`). Dos campañas anteriores quedaron
descartadas como evidencia: una corría con credenciales TheHive stale
embebidas en el workflow de Shuffle (401/404) y otra quedó contaminada
por un pytest huérfano de la campaña anterior compitiendo por el stack
(proceso `setsid` reparenteado a PID 1 que el kill del wrapper no
alcanzó — lección: matar por pgid).

### Gate 4: limpieza

- Cero servicios detenidos tras la suite.
- Cero ejecuciones zombie creadas por los tests.
- Cero claves, casos o documentos no registrados.
- Los residuos deliberadamente preservados están identificados.

### Gate 5: contratos

- HTTP coherente.
- OpenAPI alineada.
- SLAs declarados iguales a los aplicados.
- Los estados terminales están definidos.
- `EXECUTING` no cuenta como éxito final.

### Gate 6: evidencia E4

- Stack real ejecutado.
- Commit y entorno registrados.
- Artifacts por test.
- Pruebas E2E completas.
- Resultados reproducibles.
- Informe ISO generado automáticamente.


## 20. Resultado esperado

Aplicando este backlog, la distribución objetivo sería:

| Grupo | Nota actual aproximada | Objetivo |
| --- | --- | --- |
| TC-00 a TC-09 | 6,2 | 9,1 |
| TC-10 a TC-17 | 5,3 | 9,0 |
| TC-18 a TC-33 | 5,7 | 9,2 |
| KPIs | 5,5 | 9,0 |
| Infraestructura compartida | 8,5 | 9,5 |
| Global | 5,6 | 9,1 |

El cambio decisivo no será añadir más ficheros. Será transformar la suite desde:

> "el workflow respondió y no se produjo una excepción"

hacia:

> "esta entrada produjo exactamente esta ejecución, estos datos,
> esta decisión y estos efectos, no produjo ningún efecto prohibido,
> se conservó la trazabilidad entre sistemas, se restauró el entorno
> y una mutación deliberada del resultado hace fallar el test".

Mejoras principales del backlog:

- Validez: elimina asserts que no pueden fallar y soft-fails.
- Aislamiento: cada test identifica y limpia exclusivamente sus recursos.
- Repetibilidad: sustituye sleeps, estado histórico y orden implícito por polling y fixtures explícitos.
- Profundidad: mide efectos del sistema, no copias locales del payload.
- Evidencia: eleva la evaluación de E2 estática a E4 ejecutada y reproducible.
- Orientación al 9: establece gates que impiden obtener una nota alta mientras sobrevivan falsos verdes, carreras o resultados no verificables.


## 21. Referencias

- `docs/17-technical-backlog-9of10.md` — backlog general del proyecto.
- `docs/16-formal-audit-iso25040.md` — auditoría formal y modelo E0–E4.
- `docs/15-project-evaluation-scorecard.md` — scorecard de 16 campos.
- `docs/13-defect-driven-testing.md` — proceso de defectos failing-first.
- `tests/e2e/` — suite objeto de este backlog (49 ficheros, ~26 000 líneas).