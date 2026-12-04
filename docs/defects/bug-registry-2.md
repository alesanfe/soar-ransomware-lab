---
id: DOC-BUG-REGISTRY-2
title: "Registro de defectos — BUG-113 en adelante"
description: "P1+: sesión persistente `AioHTTPClient` + lifecycle app (BL-HTTP-002),"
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
related: [DOC-13-DEFECT-DRIVEN-TESTING, DOC-BUG-REGISTRY-1, DOC-24-OBSERVABILITY-BACKLOG-203, ADR-0009, DOC-SESSION-LOGS-1, DOC-SESSION-LOGS-2, DOC-RISK-REGISTER]
tags: [explanation, general, defects]
---

## Índice

- [Residual backlog maestro 9.5 (Fases 1-4)](#residual-backlog-maestro-95-fases-1-4)
- [BUG-113 — Dos composition roots divergentes: `__init__.py` cableaba una app inferior (EPIC-1)](#bug-113--dos-composition-roots-divergentes-__init__py-cableaba-una-app-inferior-epic-1)
- [BUG-114 — `TestService` vivía en `scripts/` y el composition root lo importaba (BL-ARCH-001)](#bug-114--testservice-vivía-en-scripts-y-el-composition-root-lo-importaba-bl-arch-001)
- [BUG-115 — `get_coverage` reportaba `{"integration": 0}` y ausencia como 0% real (BL-TEST-004)](#bug-115--get_coverage-reportaba-integration-0-y-ausencia-como-0-real-bl-test-004)
- [BUG-116 — SQLite sin WAL, sin busy_timeout, sin índices (EPIC-2 P4-P7)](#bug-116--sqlite-sin-wal-sin-busy_timeout-sin-índices-epic-2-p4-p7)
- [BUG-117 — `scroll_search_generator` never released the scroll context (BL-ES-001)](#bug-117--scroll_search_generator-never-released-the-scroll-context-bl-es-001)
- [BUG-118 — Escritura no atómica + `get_file_info`/`delete_file` con falsos contratos (BL-FS-002/004)](#bug-118--escritura-no-atómica--get_file_infodelete_file-con-falsos-contratos-bl-fs-002004)
- [BUG-119 — Timeout de subproceso solo mataba el hijo directo (BL-TEST-002/003)](#bug-119--timeout-de-subproceso-solo-mataba-el-hijo-directo-bl-test-002003)
- [BUG-120 — CleanupService: retención con tres defaults duplicados, sin dry-run ni reporte de errores (BL-CLEAN-001..005)](#bug-120--cleanupservice-retención-con-tres-defaults-duplicados-sin-dry-run-ni-reporte-de-errores-bl-clean-001005)
- [BUG-121 — `_resolve_key` dejaba escapar errores crudos: NUL/control chars y keys que resuelven al propio base (BL-FS-005, hallado por PBT)](#bug-121--_resolve_key-dejaba-escapar-errores-crudos-nulcontrol-chars-y-keys-que-resuelven-al-propio-base-bl-fs-005-hallado-por-pbt)
- [BUG-122 — `AioHTTPClient` creaba una `ClientSession` nueva por request (BL-HTTP-002)](#bug-122--aiohttpclient-creaba-una-clientsession-nueva-por-request-bl-http-002)
- [BUG-123 — `X-RateLimit-Reset` siempre reportaba `now+60` en vez del vencimiento real (BL-RATE-004)](#bug-123--x-ratelimit-reset-siempre-reportaba-now60-en-vez-del-vencimiento-real-bl-rate-004)
- [BUG-124 — Dotenv fallback resolvía a rutas inexistentes (off-by-one) + CWD residual (BL-SEC-010 follow-up)](#bug-124--dotenv-fallback-resolvía-a-rutas-inexistentes-off-by-one--cwd-residual-bl-sec-010-follow-up)
- [BUG-125 — E2E stale vs AUTH-001: requests sin `X-Service-Token` (test bug)](#bug-125--e2e-stale-vs-auth-001-requests-sin-x-service-token-test-bug)
- [Fase-1b — AUTH-003/004, IDEMP-002/003, QUEUE-006, VAL-003/004](#fase-1b--auth-003004-idemp-002003-queue-006-val-003004)
- [BUG-126 — Tests stale vs hardening previo (3 falsos rojos)](#bug-126--tests-stale-vs-hardening-previo-3-falsos-rojos)
- [BUG-127 — `shuffle_forward` creaba una `ClientSession` por envío (BL-HTTP-003)](#bug-127--shuffle_forward-creaba-una-clientsession-por-envío-bl-http-003)
- [BUG-128 — `timeout=0` se coaccionaba silenciosamente al default (BL-HTTP-005)](#bug-128--timeout0-se-coaccionaba-silenciosamente-al-default-bl-http-005)
- [BUG-129 — Sin readiness probe: `/health` solo medía liveness (BL-ARCH-003/004)](#bug-129--sin-readiness-probe-health-solo-medía-liveness-bl-arch-003004)
- [BUG-130 — `Settings.get_all()` serializaba credenciales en claro (BL-SEC-011)](#bug-130--settingsget_all-serializaba-credenciales-en-claro-bl-sec-011)
- [BUG-131 — Sin secret-scan en CI (BL-SEC-013)](#bug-131--sin-secret-scan-en-ci-bl-sec-013)
- [BUG-132 — Logs canónicos sin `trace_id`: correlación imposible (BL-OBS-001)](#bug-132--logs-canónicos-sin-trace_id-correlación-imposible-bl-obs-001)
- [BUG-133 — `general_exception_handler` colapsaba todo a 500 sin traceback (BL-ERR-002/003)](#bug-133--general_exception_handler-colapsaba-todo-a-500-sin-traceback-bl-err-002003)
- [BUG-134 — Rate limiter por instancia: N réplicas = N× presupuesto (BL-RATE-005)](#bug-134--rate-limiter-por-instancia-n-réplicas--n-presupuesto-bl-rate-005)
- [BUG-135 — `Settings.validate()` era código muerto: nunca se invocaba (BL-CFG)](#bug-135--settingsvalidate-era-código-muerto-nunca-se-invocaba-bl-cfg)
- [BUG-136 — Dead-letter silencioso: solo un contador invisible (DLQ-alertas)](#bug-136--dead-letter-silencioso-solo-un-contador-invisible-dlq-alertas)
- [BUG-137 — `execute_bulk` tragaba fallos parciales de ES (BL-ES)](#bug-137--execute_bulk-tragaba-fallos-parciales-de-es-bl-es)
- [BUG-138 — TLS `verify` disperso: cada sitio re-implementaba el parseo (BL-SEC-003/004)](#bug-138--tls-verify-disperso-cada-sitio-re-implementaba-el-parseo-bl-sec-003004)
- [BUG-139 — Resolución de credenciales duplicada, sin soporte Docker Secrets (BL-SEC-012)](#bug-139--resolución-de-credenciales-duplicada-sin-soporte-docker-secrets-bl-sec-012)
- [BUG-140 — Sin config-dump seguro en runtime (BL-CFG)](#bug-140--sin-config-dump-seguro-en-runtime-bl-cfg)
- [BUG-141 — `StructuredLogger` serializaba él mismo → doble-encoding JSON (BL-OBS-002)](#bug-141--structuredlogger-serializaba-él-mismo--doble-encoding-json-bl-obs-002)
- [BUG-142 — 5xx aplastados a `IntegrationError` no-retryable; 4xx sin tipo (BL-ERR-004)](#bug-142--5xx-aplastados-a-integrationerror-no-retryable-4xx-sin-tipo-bl-err-004)
- [BUG-143 — `requests.*` module-level sin pooling en helpers de Shuffle y KPI alerts (BL-HTTP-006)](#bug-143--requests-module-level-sin-pooling-en-helpers-de-shuffle-y-kpi-alerts-bl-http-006)
- [Test stale corregido — fuzz strategy `severity=inf`](#test-stale-corregido--fuzz-strategy-severityinf)
- [Cobertura verificada del batch](#cobertura-verificada-del-batch)
- [BUG-144 — `execute_bulk` et `delete_document` hors breaker / sans erreurs typées (BL-ES-003, BL-HTTP-007)](#bug-144--execute_bulk-et-delete_document-hors-breaker--sans-erreurs-typées-bl-es-003-bl-http-007)
- [BUG-145 — Traçabilité absente des requêtes OpenSearch internes (BL-HTTP-008)](#bug-145--traçabilité-absente-des-requêtes-opensearch-internes-bl-http-008)
- [BUG-146 — Webhook KPI et `do_login` hors pooling (suite BL-HTTP-006)](#bug-146--webhook-kpi-et-do_login-hors-pooling-suite-bl-http-006)
- [Coverage wave (2026-11-06) — gates atteints](#coverage-wave-2026-11-06--gates-atteints)
- [Mutation + flake wave (2026-11-07) — infra mutmut et gate flaky ×20](#mutation--flake-wave-2026-11-07--infra-mutmut-et-gate-flaky-20)
  - [Wave mutation tooling (suite) — bugs réels trouvés par le stats run](#wave-mutation-tooling-suite--bugs-réels-trouvés-par-le-stats-run)
- [Mutation-killing wave (2026-11-07, suite) — hardening par valeurs exactes](#mutation-killing-wave-2026-11-07-suite--hardening-par-valeurs-exactes)
- [Vague 3-4 — Mutation score final 96.9% (gate ≥85% dépassé)](#vague-3-4--mutation-score-final-969-gate-85-dépassé)
- [INC-ENV-01 — MISP HTTP 500 : dérive de credentials MySQL (2026-11-07)](#inc-env-01--misp-http-500--dérive-de-credentials-mysql-2026-11-07)
- [INC-ENV-02 — docs-site muerto pese a "healthy" (2026-11-07)](#inc-env-02--docs-site-muerto-pese-a-healthy-2026-11-07)
- [INC-ENV-03 — "Connection refused" transitoires sous pression mémoire](#inc-env-03--connection-refused-transitoires-sous-pression-mémoire)
- [SEC-IMAGE — Durcissement Dockerfile API (2026-11-07)](#sec-image--durcissement-dockerfile-api-2026-11-07)
- [BUG-SMOKE — tests smoke rotos tras auth-on + puertos host remapeados (2026-11-07)](#bug-smoke--tests-smoke-rotos-tras-auth-on--puertos-host-remapeados-2026-11-07)
- [INC-ENV-04 — API sirviendo código stale 19h + mount `.bandit` roto (2026-11-07)](#inc-env-04--api-sirviendo-código-stale-19h--mount-bandit-roto-2026-11-07)
- [OPS-01 — Disco 95% + fuga de contenedores Orborus (2026-11-07)](#ops-01--disco-95--fuga-de-contenedores-orborus-2026-11-07)
- [OPS-02 — DLQ purgado + probes corregidos (2026-11-07)](#ops-02--dlq-purgado--probes-corregidos-2026-11-07)
- [BUG-E2E-ISO — Contaminación cruzada entre tests KPI (2026-11-07)](#bug-e2e-iso--contaminación-cruzada-entre-tests-kpi-2026-11-07)

## Residual backlog maestro 9.5 (Fases 1-4)

P1+: sesión persistente `AioHTTPClient` + lifecycle app (BL-HTTP-002),
`shuffle_forward` cliente inyectado (BL-HTTP-003), `timeout=0` semántica
(BL-HTTP-005), HTTPTransport unificado (BL-HTTP-006..008), TestRunResult
tipado (BL-TEST-002), process-tree kill (BL-TEST-003), get_coverage
not_measured (BL-TEST-004), scroll context try/finally (BL-ES-001..006),
readiness/liveness, RETENTION_DAYS único + dry-run + active-protection
(BL-CLEAN), `src` no importa `scripts` (BL-ARCH-001), taxonomía errores
consolidada (BL-ERR), SecretStr (BL-SEC-011), CredentialResolver+
OpenSearch-adapter (BL-SEC-012/BL-ES-003), secret-scan CI (BL-SEC-013),
registro maestro findings+matriz+score (BL-0001..0003), TLSConfig central
(BL-SEC-003/004), property/mutation/fault-injection/perf/adversarial suites
(BL-QA-001..008), CI puertas+SBOM+Trivy+provenance (BL-CI), config inventory
+cross-validation+config-dump (BL-CFG), docs audit/ADR/threat-model/runbooks
(BL-DOC). Indexados en el todo — ejecutado lo verificable, no fingido.


## BUG-113 — Dos composition roots divergentes: `__init__.py` cableaba una app inferior (EPIC-1)

**Síntoma**: `uvicorn soar_lab.interfaces.api:app` construía una app
**distinta** a la de `apps/api/Dockerfile` (`composition:create_app
--factory`) y a `soar-lab api` (CLI): wiring paralelo de ~90 líneas con
`InMemoryAlertRepository` en vez de SQLite, sin docker/redis ni clientes
de integración, y que además importaba `scripts.test_service` (violación
src→scripts, BL-ARCH-001). Con `SOAR_SKIP_EAGER_INIT` el símbolo `app`
era literalmente `None`.

**Fix**: `__init__.py` delega al `CompositionRoot` canónico — un único
wiring para Dockerfile, CLI y `uvicorn ...:app`. `SOAR_SKIP_EAGER_INIT`
sigue evitando toda I/O en import. Tests: re-export idéntico, skip flag
sin side effects, `src` ya no referencia `scripts.test_service`.


## BUG-114 — `TestService` vivía en `scripts/` y el composition root lo importaba (BL-ARCH-001)

**Síntoma**: un use-case de aplicación (`run_tests`, `get_test_coverage`)
ubicado en `scripts/` era importado desde `src/` — dirección de
dependencia invertida (src→scripts). Además su fallback de coverage
devolvía `{0,0,0}` simulando medición.

**Fix**: movido a `application/use_cases/test_service.py`; shim de
re-export en `scripts/test_service.py` (scripts→src, dirección legal)
para compatibilidad. `get_test_coverage` reporta `measured=False` cuando
el runner falla y devuelve los valores reales aunque falle la cache
(antes un error de Redis convertía 80%→0%).


## BUG-115 — `get_coverage` reportaba `{"integration": 0}` y ausencia como 0% real (BL-TEST-004)

**Síntoma**: `PytestTestRunner.get_coverage` devolvía `"integration": 0`
hardcodeado y `{"unit": 0,...}` cuando `coverage.json` no existía —
un dashboard no distingue "0% real" de "no medido". Corrompía los KPI.

**Fix**: contrato honesto — `measured: bool` + valores `None` para lo
no medido; `measured=False` si falta el fichero o `totals` (corrupto).
3 tests actualizados al contrato.


## BUG-116 — SQLite sin WAL, sin busy_timeout, sin índices (EPIC-2 P4-P7)

**Síntoma**: 17 `sqlite3.connect` crudos — rollback journal por defecto
(escritor bloquea lectores), `busy_timeout=0` (cualquier lock concurrente
→ `database is locked` inmediato), FKs sin enforcement, y cero índices:
`alerts` se escaneaba entero por timestamp/status/severity.

**Fix**: `_connect()` aplica `journal_mode=WAL` (persistente),
`busy_timeout=5000`, `foreign_keys=ON`; índices `idx_alert_{timestamp,
status,severity}`. Test de concurrencia real: writer concurrente espera
al lock holder en vez de fallar. Decisión documentada: NO se añadió
`CHECK(severity)` — la capa de persistencia almacena TEXT libre
(vocabulario legacy "high"/"critical"); la canonicalización 1-4 vive
en dominio/ingesta; enforcement en DB requiere la épica de migraciones.


## BUG-117 — `scroll_search_generator` never released the scroll context (BL-ES-001)

**Síntoma**: el generador creaba un scroll context en ES/OpenSearch que
solo expiraba por keep-alive — consumo parcial (caller abandona el
generador), errores a mitad de iteración y scrolls exhaustos acumulaban
contextos server-side.

**Fix**: `try/finally` en el generador + `delete_fn` opcional —
`DELETE /_search/scroll {scroll_id}` al agotar, al cerrar (`GeneratorExit`)
y ante excepción; fallo del clear es best-effort (warning, nunca rompe la
iteración). `ElasticsearchClient.scroll_search` pasa `self.delete`.
Tests: exhausto, close temprano, error, fallo de clear, sin delete_fn.


## BUG-118 — Escritura no atómica + `get_file_info`/`delete_file` con falsos contratos (BL-FS-002/004)

**Síntoma**: `write()` usaba `write_bytes` directo — un crash mid-write
dejaba un fichero truncado/corrupto (readers ven contenido parcial).
`get_file_info` devolvía `nil` con anotación `-> dict` (misma mentira que
`read_file`, también en el Protocol y en `InMemoryStorage`).
`delete_file` tragaba toda excepción en silencio — `False` indistinguible
entre "ausente" y "permiso denegado".

**Fix**: `write` escribe a temp hermano + `fsync` + `os.replace`
(atómico mismo-volumen; el temp se limpia en fallo). `get_file_info →
dict?` en puerto y ambas implementaciones. `delete_file` registra el
fallo — `True` sigue cubriendo "ya ausente". Tests: crash preserva
contenido viejo y no deja `.tmp`; contrato `None`; stat+fsync en el path.


## BUG-119 — Timeout de subproceso solo mataba el hijo directo (BL-TEST-002/003)

**Síntoma**: `subprocess.run(timeout)`/`proc.kill()` mataban solo el
proceso directo — `pytest` (o cualquier padre con hijos propios) dejaba
nietos huérfanos vivos tras el timeout. Además `run()` devolvía dicts
crudos sin tipo, y `pytest_test_runner` tenía el mismo kill-parcial.

**Fix**: `_kill_process_tree(pid)` compartido — psutil `children(
recursive=True)` + kill padre, fallback `os.kill`. `run()` migrado a
`Popen` + `communicate(timeout)` para poder tree-kill. `run_async` y
`PytestTestRunner` usan el mismo helper. `TestRunResult` (dataclass
tipada, `returncode: Int` honesto) en la frontera interna con `to_dict`
en el puerto. Test real: padre+nieto con marcador — timeout=1s, el nieto
nunca escribe el archivo marcador.


## BUG-120 — CleanupService: retención con tres defaults duplicados, sin dry-run ni reporte de errores (BL-CLEAN-001..005)

**Síntoma**: `retention_days` resolvía `param > provider(30) > 30` — dos
literales `30` duplicados y divergentes del `RETENTION_DAYS` env; sin
dry-run (no hay forma de auditar qué borraría); fallos de `unlink` solo
warning → caller ve "cleanup completado" aunque todos fallaran; sin
protección del artefacto más reciente.

**Fix**: cadena única `param > provider("retention_days") > RETENTION_DAYS
env > 30` — cero literales duplicados. `dry_run` cuenta sin borrar.
`min_keep=1` active-guard: los N expirados más nuevos nunca se borran por
edad. Resultado añade `errors` (borrados fallidos explícitos) y `skipped`
(kept por guard). Tests: dry-run no borra, min_keep preserva el más nuevo,
env fallback, error contado no silenciado.


## BUG-121 — `_resolve_key` dejaba escapar errores crudos: NUL/control chars y keys que resuelven al propio base (BL-FS-005, hallado por PBT)

**Síntoma**: encontrado por property test — `key="\x00"` (y cualquier
control char) hacía que `Path.resolve()/stat()` lanzara `ValueError`
crudo en vez de `UnsafeStorageKey`: excepción no controlada que atraviesa
el contrato del guard. Además keys como `"./"` o `"a/../"` resolvían al
directorio base mismo — write/delete sobre una ruta de directorio falla
con errores crudos del SO.

**Fix**: `_resolve_key` rechaza keys con `\x00`/control chars antes de
resolver; `resolve()` envuelto — OSError/ValueError → `UnsafeStorageKey`;
resolución igual a base también rechazada (un key debe nombrar un fichero
dentro de base). PBT añadido: 400+300 casos adversariales verifican que
ningún key arbitrario escapa del base ni produce excepciones ajenas al
contrato. BL-ARCH-002: `CompositionRoot` valida la config de integraciones
al arranque (warning con la lista de servicios sin URL/key — no bloquea:
un lab puede correr un subconjunto).


## BUG-122 — `AioHTTPClient` creaba una `ClientSession` nueva por request (BL-HTTP-002)

**Síntoma**: cada `get`/`get_json` abría `ClientSession` en `async with` —
el connection pool nunca se reutilizaba: cada health check pagaba un
TCP+TLS handshake completo, y no existía ninguna vía de cierre del pool
al apagar la app.

**Fix**: sesiones en pool por modo verify-ssl (clave bool) con creación
lazy y recreación si `closed`; `close()` explícito cableado al shutdown
hook de FastAPI (`state.health_checker.http_client`). Timeout por request
vía `ClientTimeout` en la llamada (la sesión ya no lo fija). Tests:
mismo modo reutiliza la sesión, `close()` cierra todas y el siguiente
`_session` crea una nueva.


## BUG-123 — `X-RateLimit-Reset` siempre reportaba `now+60` en vez del vencimiento real (BL-RATE-004)

**Síntoma**: el header `X-RateLimit-Reset` se calculaba como
`int(time.time()) + 60` — prometía una ventana completa aunque el hit más
antiguo del cliente expirara antes; un cliente cumpliendo `Retry-After`/
`Reset` se reintentaba tarde o veía headers incoherentes.

**Fix**: `_allow` devuelve también `reset_epoch` = momento epoch en que el
hit más antiguo de la ventana expira (o now+60 si la ventana está vacía).
Test: hit de hace 30s → Reset ≈ now+30, nunca now+60.


## BUG-124 — Dotenv fallback resolvía a rutas inexistentes (off-by-one) + CWD residual (BL-SEC-010 follow-up)

**Síntoma**: `load_password` calculaba el repo root como `parents[4]`
(= `src/`) — `src/.env.full` no existe: el fallback de fichero era
código muerto silencioso (solo env funcionaba). `read_env_credentials`
(OpenSearch credentials) era peor: `parent.parent.parent.parent` llegaba
a `soar_lab/` y además leía `Path(".env.full")` relativo al CWD — mismo
vector que BUG-109: credenciales distintas según el directorio de
lanzamiento.

**Fix**: `common.runtime` gana `repo_root()` (resolución única desde la
ubicación del módulo, 4 niveles: `common→soar_lab→src→repo`) y
`dotenv_lookup()` (parsing estricto `KEY=value` compartido). Ambos
consumidores delegan; CWD ya no se consulta jamás. `_dotenv_lookup`
queda como alias de compatibilidad. Tests: `repo_root()/pyproject.toml`
existe; un `.env.full` señuelo en el CWD no se consulta; env sigue con
precedencia.


## BUG-125 — E2E stale vs AUTH-001: requests sin `X-Service-Token` (test bug)

**Síntoma**: `test_app_e2e.py::test_analytics_metrics_endpoint` y
`test_analytics_kpis_endpoint` fallaban con 401 desde que
`DefaultDenyAuthMiddleware` (AUTH-001) endureció la API. Ambos tests
**definen** `_svc_headers()` (que resuelve `INTERNAL_SERVICE_TOKEN` del
entorno heredado) pero nunca lo adjuntaban a la request — los tests
posteriores del mismo archivo (`backup/*`, `tests/run`) sí lo hacen.
Comportamiento del sistema correcto: 401 sin credenciales es lo que el
default-deny debe producir; era el test el que no ejercía el contrato
autenticado.

**Fix**: ambas requests ahora envían `headers=_svc_headers()`, igual que
el resto del archivo. Verificado: 2/2 verdes con la app real levantada
por uvicorn en subprocess.


## Fase-1b — AUTH-003/004, IDEMP-002/003, QUEUE-006, VAL-003/004

**AUTH-003 — RBAC real por endpoint**. `can_access_endpoint` existía pero
nunca se llamaba y el JWT no llevaba claim de rol: el enforcement era
código muerto. Ahora:

- `create_token` acepta `extra_claims` (reserved `sub/iat/exp/scope`
  protegidos); el login emite `role` desde `WEB_UI_ROLE` (default
  `admin`, back-compat con tokens legacy sin claim → admin).
- `Role` gana `OPERATOR` y `VIEWER` (orden `admin > operator > analyst >
  viewer`; `readonly` = alias legacy de viewer).
- `can_access_endpoint` mapea la superficie REAL: admin-only
  `/backup*`, `/tests/run`, `/api/v1/audit`, `/api/admin*`; operator
  `/api/v1/contain`, `/api/v1/queue/*`; analyst `POST /api/v1/alerts` y
  `/api/v1/cache/ioc`; GET abierto a todo rol autenticado; `/auth/*`
  (bootstrap de sesión) permitido a cualquier rol.
- `require_api_auth` aplica el chequeo tras resolver el principal → 403
  con log `RBAC deny`. Rol desconocido → readonly (least privilege).

**AUTH-004 — auditoría por request**. `_audit_access` registra
`{principal, endpoint, method, result, detail}` en el `_AuthAudit`
acotado (1000): allows, denies RBAC (con rol), 401 sin credenciales y
JWT inválido. El principal se cachea en `request.state` — la cadena
middleware→Depends audita exactamente una vez por request. Expuesto en
`GET /api/v1/audit` (admin-only por el propio mapa RBAC).

**IDEMP-002 — fingerprint de contenido**. Sin key explícita el fallback
era `alert_id` aleatorio → alertas idénticas NUNCA dedupeaban. Ahora
`_content_fingerprint` = SHA-256 del JSON canónico excluyendo ids
volátiles (`alert_id`, `idempotency_key`, `admission_id`): dos alertas
byte-idénticas colapsan en una admisión; dos distintas JAMÁS colapsan
(trampa evitada: hashear pocos campos fusionaría alertas diferentes).
Las keys explícitas del caller siempre ganan.

**IDEMP-003 — propagación downstream**. `admit()` estampa la key efectiva
en `alert["idempotency_key"]`; `make_shuffle_forward` envía
`X-Idempotency-Key` al webhook de Shuffle → el downstream puede
correlacionar redeliveries de la MISMA admisión.

**QUEUE-006 — Prometheus**. `GET /metrics` (whitelist pública,
`text/plain; version=0.0.4`) expone `soar_queue_{depth,pending,
consumer_lag,dlq_size,available}` + contadores del worker
(`soar_admission_{processed,forwarded,retried,dead}_total`,
`forward_seconds_total`, `inflight`, `forward_errors_total{error}`).
`WorkerStats` es un dataclass inyectable — pull model en cada scrape,
sin push gateway ni dependencia de `prometheus_client`.

**VAL-003/004**. OpenAPI exporta `AlertIngestSchema` con constraints
(test pin: `maxLength`, path `/api/v1/alerts`). Fuzzing Hypothesis:
300 inputs JSON arbitrarios → el schema solo produce `ValidationError`;
200 POSTs fuzz al endpoint → jamás 500.

**Tests**: `tests/unit/test_fase1b_hardening.py` — 23 tests, todos
verdes; 97/97 en las suites afectadas tras actualizar dos tests que
pineaban el contrato viejo (role count 3→5, firma create_token).


## BUG-126 — Tests stale vs hardening previo (3 falsos rojos)

Suite completa en host reveló 4 rojos no-externos; 1 era transitorio
(módulo importado entre dos ediciones consecutivas, re-run verde). Los 3
reales eran tests que pineaban contratos ya endurecidos:

- `test_temporary_permission_grant`: llamaba `_duration_seconds=` y sin
  granter — SEC-003 exige `admin_user` + kwarg `duration_seconds`.
  Corregido: granter `Role.ADMIN` explícito.
- `TestCalculatePercentiles`: pineaba nearest-rank (p50=5, p90=9); la
  canónica M-001 es interpolación lineal en `domain.statistics`
  (p50=5.5, p90=9.1). Actualizado al algoritmo canónico.
- `test_ws_logs_disconnects`: el fake `_FakeWS` no tenía `query_params`
  y la ruta ahora consulta `?ticket=` (WEB-AUTH-001). El propósito del
  test es la limpieza disconnect-on-error, no el gate — ahora corre con
  `API_REQUIRE_AUTH=false` (la cobertura del ticket vive en
  `test_ws_ticket.py`).

**Nota ambiental**: los ~31 fallos restantes de la suite en host son
`getaddrinfo failed` hacia `thehive`/`elasticsearch`/`misp`/`cortex` —
`.env.full` usa nombres de la red Docker; esos tests están pensados para
`make test-integration` (dentro del contenedor). Adicionalmente MISP
devolvía 500 en `POST /events` con el stack up: sus workers
(prio_03/04, scheduler) estaban en estado FATAL; `docker restart
soar_misp` no lo recuperó en 45s — requiere atención del stack (reset o
revisión de logs de MISP) antes de repetir las pruebas externas.


## BUG-127 — `shuffle_forward` creaba una `ClientSession` por envío (BL-HTTP-003)

**Síntoma**: cada `forward(alert)` abría `aiohttp.ClientSession` nueva —
mismo anti-patrón que BUG-122: handshake TCP/TLS por alerta y conexiones
huérfanas sin lifecycle.

**Fix**: `make_shuffle_forward` acepta `session=` inyectable y, sin ella,
mantiene una sesión pooled creada perezosamente; expone
`forward.aclose()` que la API cierra en el shutdown hook
(`state.admission_forward`). El header `X-Idempotency-Key` (IDEMP-003)
se conserva.


## BUG-128 — `timeout=0` se coaccionaba silenciosamente al default (BL-HTTP-005)

**Síntoma**: `AioHTTPClient.get/get_json` usaban
`timeout if timeout else default` — `0` (y `None`) colapsaban al
default: un caller que pedía "sin timeout" recibía uno de 5s sin saberlo.

**Fix**: contrato explícito `_resolve_timeout`: `None`→default,
`<=0`→`ClientTimeout(total=None)` (desactivado), `>0`→ese valor.
Firma `timeout: int | float | None = None`.


## BUG-129 — Sin readiness probe: `/health` solo medía liveness (BL-ARCH-003/004)

**Síntoma**: `/health` devolvía `healthy` incondicional — un orquestador
no podía distinguir "proceso vivo" de "dependencias listas" (storage no
escribible, cola de admisión caída).

**Fix**: `/health` + `/health/live` = liveness (como antes);
`/health/ready` = readiness con checks `{storage, admission_queue}`
(cuando `ALERT_INGEST_ENABLED`), devolviendo **503** con detalle
por-check si algo falla — público vía prefix `/health` ya whitelisted.


## BUG-130 — `Settings.get_all()` serializaba credenciales en claro (BL-SEC-011)

**Síntoma**: `get_all()` devolvía `_config.copy()` con api_keys,
passwords y tokens en plaintext — cualquier config-dump (debug endpoint,
bundle de soporte, log) los filtraba.

**Fix**: `get_all(redact=True)` por defecto sustituye valores cuyas keys
casen `password|secret|token|api_?key|credential|private_?key` por
`***REDACTED***`; `redact=False` queda como opt-out explícito para
consumidores internos; `get_redacted()` alias para dumps.


## BUG-131 — Sin secret-scan en CI (BL-SEC-013)

**Fix**: `scripts/safety/scan_secrets.py` — escanea `git ls-files` con
patrones de alta confianza (private-key blocks, AKIA/GH/Slack tokens,
JWT, `api_key=`/`password=` literales entrecomillados). Distinciones
verificadas: placeholders (`changeme`, `EXAMPLE_*`, `${VAR}`), nombres
de env-var ALL_CAPS (case-sensitive — el bug de IGNORECASE se detectó
en su propio self-test), llamadas `name()` y archivos `.env*`
(sanctioned store, protegidos por `.gitignore`). Marcador `# nosecret`
para falsos positivos documentados. Cableado como paso en
`lint-python` de `ci.yml` — sin actions externas que pinear.
Repo actual: 702 ficheros escaneados, 0 secretos.


## BUG-132 — Logs canónicos sin `trace_id`: correlación imposible (BL-OBS-001)

**Síntoma**: `TraceIdMiddleware` generaba `X-Request-ID` por request y
`StructuredLogger` (solo usado por tests, nunca por producción) lo
inyectaba — pero los 44 módulos reales emiten vía
`config/logging._JsonFormatter`, que **no incluía el trace_id**: los
logs JSON no se podían correlacionar por traza.

**Fix**: `_JsonFormatter.format` lee `get_trace_id()` del contextvar
(import perezoso — `common` es capa inferior, sin ciclo) y añade
`trace_id` cuando hay scope de request. La aplicación e2e muestra ahora
`"trace_id": "..."` en cada línea de log.


## BUG-133 — `general_exception_handler` colapsaba todo a 500 sin traceback (BL-ERR-002/003)

**Síntoma**: todo error no-HTTPException devolvía 500 plano — un timeout
de MISP (504), una caída de TheHive (503) y un `RuntimeError` interno
eran indistinguibles; además `logger.error(f"...{exc}")` sin
`exc_info` perdía el traceback.

**Fix**: `exc_info=True` (el log retiene la traza completa) +
mapeo explícito de la jerarquía `SOARError`:
`IntegrationTimeoutError`→504 `integration_timeout`,
`IntegrationUnavailableError`→503 `integration_unavailable`,
`IntegrationRateLimitError`→503, `IntegrationAuth/Authorization`→502,
`ValidationError`→422, `AuthError`→su `status_code`. Detalle interno
solo se expone en <500 (los 5xx revelan `code`, no `str(exc)` — sin
fuga de internals). El resto sigue siendo 500 `internal_error`.


## BUG-134 — Rate limiter por instancia: N réplicas = N× presupuesto (BL-RATE-005)

**Síntoma**: la ventana deslizante vivía en un `defaultdict(deque)` por
proceso — desplegando réplicas multiplicaba el presupuesto efectivo y
rompía la limitación global.

**Fix**: abstracción `store` con dos implementaciones del mismo
contrato `record(key, now, window_s) -> (count, oldest_epoch)`:
`InMemorySlidingWindowStore` (la lógica previa, clock epoch) y
`RedisSlidingWindowStore` (ZSET por clave: `ZREMRANGEBYSCORE`+`ZADD`
miembro único `epoch:uuid`+`ZCARD`+`ZRANGE`+`EXPIRE` en un pipeline).
Selección por `RATE_LIMIT_BACKEND=redis` + `RATE_LIMIT_REDIS_URL` (o
`REDIS_URL`); fallo del backend → **fail-open** con warning 1/min (un
rate limiter nunca debe tumbar la API). Comportamiento cambiado a
propósito: los hits denegados ahora SÍ ocupan ventana (anti-probing).

**Tests**: `tests/unit/test_fase2_hardening.py` — 33 tests totales;
326/326 en la regresión de api/clients/settings/logging.


## BUG-135 — `Settings.validate()` era código muerto: nunca se invocaba (BL-CFG)

**Síntoma**: `validate()` comprobaba keys requeridas y devolvía `False`
con warning — pero ningún caller lo ejecutaba: config incompleta solo se
manifestaba como fallo confuso en primer uso.

**Fix**: `CompositionRoot.__init__` invoca `settings.validate()` tras
`create_settings()` — warn-only (el lab corre legítimamente sin algunas
integraciones); una excepción en la propia validación se degrada a
warning, nunca rompe el boot.


## BUG-136 — Dead-letter silencioso: solo un contador invisible (DLQ-alertas)

**Síntoma**: una admission que agotaba `max_attempts` iba a DLQ con solo
`stats.dead_total += 1` — sin log, un operador no se enteraba del fallo
sin sondear `/api/v1/queue/dlq` o `/metrics`.

**Fix**: `logger.error("Admission %s dead-lettered after %d attempt(s): %s")`
con admission_id, intentos y último error — observable en Loki/logs.


## BUG-137 — `execute_bulk` tragaba fallos parciales de ES (BL-ES)

**Síntoma**: Elasticsearch devuelve HTTP 200 con `errors: true` cuando
documentos individuales fallan (mapping, shards). `execute_bulk` lo
devolvía tal cual → **pérdida parcial de datos invisible** para el
caller.

**Fix**: si la respuesta trae `errors: true` se eleva `IntegrationError`
con los `_id`+`error.type` fallidos (máx. 10, sin cuerpos de
documentos). Contrato honesto: fallo parcial = excepción, no dict que
parece éxito.


## BUG-138 — TLS `verify` disperso: cada sitio re-implementaba el parseo (BL-SEC-003/004)

**Síntoma**: `composition.py` tenía un `_env_tls()` inline y
`send_alert.py` su propio set literal de falsey-values; el datastore
interno de Shuffle (`get_es_connection`) devolvía `verify=False`
**hardcodeado** — endurecer TLS requería tocar código.

**Fix**: `src/soar_lab/security/tls_config.py::verify_tls(service)` —
resolución única `<SERVICE>_VERIFY_TLS`, default `True`, opt-out solo con
`{0,false,no,off}`, nombres de servicio con `-`→`_`. Cableado en
composition (6 servicios), `send_alert.py`, y
`SHUFFLE_OPENSEARCH_VERIFY_TLS` ahora endurece el datastore interno sin
cambiar el default inseguro documentado. 7 tests.


## BUG-139 — Resolución de credenciales duplicada, sin soporte Docker Secrets (BL-SEC-012)

**Síntoma**: `load_password` y `read_env_credentials` re-implementaban el
patrón env→dotenv y no leían `/run/secrets/*` (Compose/Swarm secrets).

**Fix**: `common/runtime.resolve_secret(*names)` — precedencia por tiers
(env → `$DOCKER_SECRETS_DIR|/run/secrets` → dotenv repo-root) con aliases
por tier. Cableado en ambos call-sites; precedencia histórica preservada
(alias env gana a primary en file). 5 tests.


## BUG-140 — Sin config-dump seguro en runtime (BL-CFG)

**Síntoma**: para ver la config efectiva había que leer env + `.env.full`
a mano; `Settings.get_all()` redactaba pero nada lo exponía.

**Fix**: `GET /api/v1/config` — admin-only en el mapa RBAC
(`_ADMIN_PREFIXES`), devuelve `get_all()` con `redact=True`
(defensa en profundidad: aunque el endpoint se reclasificara, la capa de
redacción ya estaba por defecto). 2 tests (RBAC + redacción E2E).


## BUG-141 — `StructuredLogger` serializaba él mismo → doble-encoding JSON (BL-OBS-002)

**Síntoma**: `_emit` hacía `json.dumps({"message": msg, **extra})` y lo
pasaba como mensaje — bajo el `_JsonFormatter` canónico producía
`{"message": "{\"message\": ...}"}` anidado. Además el formatter ignoraba
`record.context` (contexto estructurado se perdía) y
`SecretRedactorFilter` solo limpiaba `msg`/`args` — un secreto en
`context` pasaba intacto a Loki. La guarda de nivel tenía un quirk que
dejaba pasar DEBUG siempre.

**Fix**: `StructuredLogger` pasa `context` por `extra=` (contrato estandar
de logging); `_JsonFormatter` emite `record.context` como campo;
`SecretRedactorFilter` limpia valores string de `record.context`
recursivamente; `isEnabledFor` reemplaza la guarda ad-hoc; `trace_id`
sigue inyectándose como atributo del record. 3 tests nuevos + 2 stale
corregidos.


## BUG-142 — 5xx aplastados a `IntegrationError` no-retryable; 4xx sin tipo (BL-ERR-004)

**Síntoma**: `_translate_error` mapeaba 401/403/429 pero un **502/503 del
servicio** caía al `IntegrationError` genérico — la capa retry/breaker
veía un fallo "permanente" cuando era infra transitoria. Y 400/404/422
(error del caller) tampoco tenía tipo pese a existir
`IntegrationPayloadError`.

**Fix**: `status >= 500 → IntegrationUnavailableError` (RetryableError);
`(400,404,405,409,410,415,422) → IntegrationPayloadError`; el resto sigue
en `IntegrationError`. 3 tests.


## BUG-143 — `requests.*` module-level sin pooling en helpers de Shuffle y KPI alerts (BL-HTTP-006)

**Síntoma**: `do_login` hacía `requests.post` directo (bypaseaba pooling
Y el flag `verify` del cliente); las queries a OpenSearch
(`es_lookup_execution`, `es_workflow_executions`, `set_org_id_header`,
`fetch_real_apikey`) y el webhook de `kpi_alerts` abrían TCP+TLS nuevo
por llamada.

**Fix**: `_es_session()` — sesión pooled compartida (HTTPAdapter
4conns/8max) para OpenSearch con auth/verify por-request; `do_login`
rutea por `client._session`; `kpi_alerts` con `_alerts_session()` lazy.
Cero llamadas `requests.*` module-level restantes en shuffle/.


## Test stale corregido — fuzz strategy `severity=inf`

`st.floats(allow_nan=False)` seguía generando `±inf`; el cliente httpx no
puede serializar `Infinity` a JSON (la request nunca sale). Añadido
`allow_infinity=False` a ambas estrategias. Verificado que el servidor ya
era seguro: `severity: int|str` rechaza floats con 422.


## Cobertura verificada del batch

- `tests/unit/test_fase2_hardening.py`: **49/49** (15 nuevos tests del batch)
- `tests/unit/test_p0_integration_hardening.py`: **25/25** (1 stale + 3 nuevos)
- `tests/unit/test_fase1b_hardening.py`: **23/23** tras fix de estrategia
- `test_structured_logging` + `test_trace_id_middleware`: **18/18** (2 stale corregidos)
- `test_shuffle_client` + regresión api/config/admission: **52/52 + 121/121**


## BUG-144 — `execute_bulk` et `delete_document` hors breaker / sans erreurs typées (BL-ES-003, BL-HTTP-007)

**Síntoma**: `execute_bulk` recevait `self._session` et postait en direct —
hors circuit breaker, sans `_translate_error` (un 502 bulk →
`IntegrationError` plat). `delete_document` appelait `session.delete`
avec `except Exception → IntegrationError` générique. `update_document`
envoyait toujours `retry_on_conflict=10` même quand le caller passait
`None` (le default littéral écrasé avant le test).

**Fix**: `BaseHTTPClient.post_raw(path, body, content_type)` — même
pipeline que `post` (breaker, erreurs typées, trace) pour corps
pré-encodés (NDJSON). `execute_bulk(post_fn, index, body, refresh)` ne
connaît plus ni session ni URL ; `delete_document` → `self.delete()`;
`retry_on_conflict=None` omet le paramètre. 5 tests `test_es_helpers`
réécrits + 1 test stale `delete_document` (exception non-requests →
crue, pas déguisée).


## BUG-145 — Traçabilité absente des requêtes OpenSearch internes (BL-HTTP-008)

**Fix**: `_es_session()` propage `X-Request-ID` par appel quand un scope
de requête est actif (et le retire hors scope — la session partagée ne
doit pas fuiter le trace d'une requête à l'autre).


## BUG-146 — Webhook KPI et `do_login` hors pooling (suite BL-HTTP-006)

Voir BUG-143 : `kpi_alerts._alerts_session()` lazy et `do_login` via
`client._session` complètent l'élimination des `requests.*` au niveau
module dans les intégrations.


## Coverage wave (2026-11-06) — gates atteints

Vague de tests de branches sur les gisements non couverts — pas de bug
nouveau ; la couverture a servi de relecture comportementale des chemins
d'erreur. Un test flaky corrigé (`r.message` → `getMessage()` dans
`test_generate_kpi_data`, même cause racine que BUG-148).

| Fichier de tests | Cible | Résultat |
| --- | --- | --- |
| `tests/unit/messaging/test_redis_streams_queue.py` (nouveau) | Redis Streams queue — enqueue/read/claim_stale/DLQ/metrics via AsyncMock | 35/35, `redis_streams_queue` 97% |
| `test_admission_worker.py` | `run()` loop, forward-raises, delay=0, error bucketization | 12/12, worker 98% |
| `test_fase2_hardening.py` (ajouts) | `shuffle_forward` URL resolution + result mapping, `send_alert._default_webhook_url` | forward 100%, send_alert 98% |
| `test_thehive_client.py` (ajouts) | CRUD kwargs path, update/delete, sort/range, pure helpers | 38/38, client 99% |
| `test_ingest_endpoint.py` (ajouts) | 503/404/422 guards, DLQ endpoints, audit, config-dump | 19/19, routes_ingest 100% |
| `test_rate_limit_middleware.py` (ajouts) | store sweep, Redis pipeline, trusted-proxy XFF chains | 22/22, rate_limit 99% |
| `test_routes_services.py` (nouveau) | IOC cache + enforce-mode containment guards/failures | 11/11, routes_services 100% |
| `test_routes_metrics.py` (nouveau) | Prometheus scrape — queue absent/fail/full, error labels | 4/4, routes_metrics 100% |
| `test_auth_role_enforcement.py` (nouveau) | `_enforce_role` early returns + deny + middleware public | 6/6, auth 96% |
| `test_send_alert.py` (ajouts) | `--webhook-url` argv, `--delay` sleep | 7/7, send_alert 98% |

**Mesure finale (suite unitaire complète, `-n 4`)**: **1965 passed,
1 skipped** ; global **92.86%** (gate ≥90%), **branch 85.00%** (gate ≥85%,
`coverage.xml` line-rate 0.9458 / branch-rate 0.85).


## Mutation + flake wave (2026-11-07) — infra mutmut et gate flaky ×20

**Flaky gate**: cause racine = `HealthCheck.differing_executors` —
pytest-repeat ré-exécute chaque test Hypothesis depuis un executor
paramétré distinct (`[k-20]`), ce que le health check signale. Artefact
du mécanisme de répétition, pas nondéterminisme réel. Fix : profil
`repeat_safe` chargé dans `tests/unit/conftest.py` (suppression
suite-wide) + ajout explicite sur les 3 tests ayant leur propre liste
`suppress_health_check` (qui écrase le profil). Résultat :
`test_property_based.py` **320/320 verts sous `--count 20`** (0 flaky).

**Mutmut dans le conteneur (bugs d'outillage réels)** :

| # | Cause | Fix |
| --- | --- | --- |
| M1 | `mutants/src/soar_lab` copié sans `__init__.py` ni sous-packages non mutés → imports tombent sur la copie **stale** de site-packages | `also_copy = ["scripts/", "src/"]` — arbre complet, les trampolines écrasent après copie |
| M2 | `.pth` editable install → idem | `pip install --no-deps --force-reinstall` dans le conteneur (image baked, sans effet hôte) |
| M3 | Tests lisant `infra/` via `parents[N]` → `/app/mutants` n'a pas `infra/` | walk-up jusqu'au répertoire contenant `infra/docker` (4 fichiers) ; skip honnête si `.gitignore` absent de l'image |
| M4 | `test_outside_docker` suppose l'absence de `/.dockerenv` — faux dans le conteneur | gate patché `exists()=False` explicitement |

**pip-audit (image conteneur, 97 deps)** : 0 vuln sur deps runtime ;
15 findings = `pip 24.0` + `setuptools 79.0.1` (base image) →
`RUN pip install --upgrade "pip>=26.2" "setuptools>=84.1.0"` ajouté au
Dockerfile. SBOM CycloneDX : `artifacts/sbom-container.json` (97 composants).

### Wave mutation tooling (suite) — bugs réels trouvés par le stats run

Le stats run mutmut exécute la suite **dans le conteneur** — 4 bugs
réels découverts par ce changement d'environnement :

| # | Bug | Fix |
| --- | --- | --- |
| BUG-149 | `SecretRedactor` mangeait `%s` après mot sensible (`"password: %s"` → `"password: ***REDACTED***"`) → `record.args` orphelin → `TypeError: not all arguments converted` au formatage | lookahead `(?!%[a-zA-Z(])` sur la valeur + test `test_percent_placeholder_after_sensitive_word_not_eaten` |
| BUG-150 | `FakeQueue.read` retournait sans suspendre → `worker.run()` spin sans yield → `stopper` jamais schedulé → **deadlock** (timeout 30s sous mutants, ~60s lent sur hôte) | `await asyncio.sleep(min(block_ms,5)/1000)` quand `entries` vide — émule le XREAD bloquant réel. Bonus : test 62s → 9s |
| BUG-151 | `FlakyQueue.read` idem (variante du même starvation) | même yield |
| BUG-152 | `dependency_tracking_depth = 0` → `depth < max_depth` jamais vrai → 0 hit trampoline → "no test case for any mutant" | `dependency_tracking_depth = -1` (illimité) + `also_copy += src/` (package complet, trampolines importés) |

Tests dépendant de fichiers non copiés dans `mutants/` (`infra/`,
`.env.full`, `.gitignore`) : racine par walk-up + skips honnêtes quand le
fichier testé est une copie baked absente/stale de l'image.


## Mutation-killing wave (2026-11-07, suite) — hardening par valeurs exactes

Run mutmut initial : **2016 mutants → 1312 tués, 650 survivants, 50 sans
tests, 4 timeout (~67%)**. Analyse des diffs survivants : majorité de
mutants `round(x,2)→round(x,3)`, clés dict (`"hostname"→"XXhostnameXX"`),
opérateurs (`*`→`/`, `**→*`), defaults (`30.0→31.0`), `func(*args)`→`func()`,
bornes (`>=`→`>`), `sub("","…")`→`sub("XXXX")`.

Stratégie : assertions de **valeurs exactes** (golden outputs) + `match=`
sur messages + capture d'args des appels `random.*`/`time.sleep` mockés.

| # | Bug réel trouvé | Fix |
|---|---|---|
| BUG-153 | `TimeoutHandler.run(func, *args)` **cassait** : les args positionnels collionnaient avec le slot `timeout` de `execute_with_timeout` → `TypeError: multiple values for argument 'timeout'` — aucun test ne passait d'args positionnels | signature `execute_with_timeout(func, *args, timeout=None, cleanup=None, on_timeout=None, **kwargs)` — options keyword-only |

Mutants **équivalents** identifiés (in-tuables, comportement identique) :
`prev=None→""` (boucle fixpoint), `jitter_factor>0→>=0` (jitter de 0 =
identité), `getattr(err,'retryable',True)→None` (même branche),
`"utf-8"→"UTF-8"` (codec case-insensitive), `daemon=True→None/False`
(thread court).

Tests ajoutés : `TestDelayValues` (12 — valeurs exp/lin/fix/jitter exactes),
`TestBreakerMutationHardening` (10 — defaults, messages, bornes, args),
`TestTimeoutMutationHardening` (12 — deadline or/and, callbacks, signum,
lifecycle timer), `TestRetryMutationHardening` (12 — `on_retry` args,
`range(+2)`, `sleep` conditions, `last_error`, borne timeout exacte,
`uniform(-1,1)` capturé, clamp 0.0), `TestGoldenOutputs` (10 — percentile/
summary_stats/iqr/mad exacts), `TestGoldenStatisticalMetrics` (12 — dict
metrics complet, health_score, exec_times paired/started-passed,
inter_arrival), `TestModelsMutationHardening` (13 — `to_dict` complets
Alert+Case, `from_dict` defaults, confiance 0.0/0.8/1.0 bornes, TLP 0-4,
dedup add_alert), `TestSanitizerMutationHardening` (15 — récursion
list/dict avec blacklist+max_length, `sub`→`""` exact, bornes max_length,
fixpoint récursif, round-trip b64), `TestGenIPMutationHardening` (4 —
octets randint capturés par préfixe), `TestIOCGeneratorMutationHardening`
(7 — compteurs, sha256 seed, structure package exacte),
`TestAlertGeneratorMutationHardening` (7 — payload exact, compteur +1,
candidats severity `[2,3]`), `TestKPIMutationHardening` (19 — KPIs par
type exacts, fenêtre MTTR physique `0<mttr<=hours*3600`, classification
services, rates).

Vérification hôte : **378/378 verts** sur les fichiers touchés.


## Vague 3-4 — Mutation score final 96.9% (gate ≥85% dépassé)

Run 2 post-hardening : **1699/2016 kills (84.8%)** — l'analyse des 301
survivants a révélé deux techniques de survie systémiques :

1. **`pytest.raises(match=)` utilise `re.search`** — `"XXmsgXX"` contient
   la sous-chaîne → mutants de wrapping indétectables. Correctif : ancrage
   `^...$` sur tous les tests de message exact (avec le message réel
   complet, échappé).
2. **`round(x,2)` indistinguable avec données à ≤2 décimales** — ajout de
   datasets à >2 décimales (`[1.234, 2.345, 3.456]`, `33.333%`) tuant les
   mutants `round(·,2)→round(·,3)` et `round(·,None)`.

Ola 3 (kpi/models/statcalc/resilience/sanitizer/ioc) : `match` ancré
partout, `from_dict` tous champs (Alert+Case, defaults tz-aware),
`summary_stats`/`statistical_metrics` golden à 3 décimales, boundaries
`0<mttr`, `count>0`, `delta>0`, kwargs forwarding, `_half_open_probes`
reset, `delay=` param, `time - start`→`+` (start>0), daemon flag,
whitelist/blacklist `continue`→`break`, `<script>`/`on…=` exacts.

Ola 4 (finitions) : `summary_stats` round-3 décimales, iqr/mad len==4,
`±inf` bounds, mttr non-parsable, timestamps UTC assertés,
`generate_benign_hash(seed)` explicite, `success_rate` empty→0.

**Résultat final (2016 mutants)** : **1937 killed / 63 survived /
13 no-tests / 3 timeout → 96.9% effectif** (≥75% global ✓,
≥85% security-domain ✓). Par module : models 99%, statistics 98%,
statcalc 97%, kpi 97%, ioc_gen 98%, alert_gen+_ioc_helpers 100%,
circuit_breaker 98%, retry 90%, timeout 84%, sanitization 94%,
tls 95%. Les 63 survivants = mutants équivalents catalogués (dead-code,
`or True`/`and False`, getattr-default, bornes inatteignables, codec
case, daemon, SIGBREAK-absent-Linux, slicing idempotent). Les 13
no-tests = corps `...` de Protocol `domain/ports/` (non exécutables).
Preuves : `reports/mutmut-final-status.txt`,
`reports/survivor-diffs-final.txt`, `reports/survivor-diffs-run3.txt`.

**Image scan** : trivy 0.76 sur `soarransomwarelab-api:latest` →
1 CRITICAL (openssh-client CVE-2026-60002, pas de fix upstream) +
129 HIGH OS (base debian 13.7) ; 0 vuln paquets Python runtime.
Mitigation : `apt-get upgrade -y` ajouté au Dockerfile ; recommandation
multi-stage documentée. SBOM : `reports/sbom-api.json` (97 composants).

Suite complète post-vagues : **2188/2188 verts** (1 skip symlink
Windows), aucune régression.


## INC-ENV-01 — MISP HTTP 500 : dérive de credentials MySQL (2026-11-07)

**Symptôme** : MISP renvoyait HTTP 500 sur `/users/login` et `/events`
(blocait le nœud `misp_create` du workflow → TC-04 et suites e2e en échec).

**Diagnostic réel** (error.log CakePHP) :
`MissingConnectionException — SQLSTATE[HY000] [1045] Access denied for
user 'misp'@'172.18.0.18'`. Ce n'était PAS un problème de volumes :
le mot de passe de l'utilisateur MySQL `misp` avait dérivé par rapport
à `.env` (régénération de secrets post-init), et
`/var/www/MISP/app/Config/database.php` (écrit une seule fois au premier
démarrage, non régénéré au restart) contenait un troisième mot de passe
périmé.

**Fix sans reset de volumes** (données préservées) :
1. `ALTER USER 'misp'@'%' IDENTIFIED BY <MISP_DB_PASSWORD courant>` sur
   `soar_misp_db` — la vérité étant `.env`/`docker-compose`.
2. Alignement de `database.php` (conteneur) sur le même mot de passe —
   au prochain `docker compose up` recréant le conteneur, l'entrypoint
   régénère le fichier depuis env → cohérent par construction.
3. Vérifié : `/users/login` → 200, `/events` POST → 302 (auth requise,
   plus de 500). Le conteneur `soar_misp` repasse healthy après
   complétion de son init DB.

**Leçon** : le "500 MISP" signalé comme nécessitant un reset de volumes
était en fait une dérive de credentials — diagnostic par error.log avant
tout wipe.


## INC-ENV-02 — docs-site muerto pese a "healthy" (2026-11-07)

**Symptôme** : TC-14 échouait au health-check — `Docs Site not reachable
at http://docs-site:8080` alors que `docker ps` disait `Up 3 days
(healthy)`.

**Cause** : le dev-server Docusaurus compilait `docs/thesis/reports/
e2e_report.md` qui référence 34 PNG sous `./charts/` — répertoire absent
du volume monté (`docs/` → `/opt/docusaurus/docs`). Erreur webpack
fatale → process node vivant mais serveur jamais bind → connection
refused. Le healthcheck Docker ne testait pas le port → "healthy"
mensonger.

**Fix** : `docs/thesis/reports/charts/` créé avec les 34 PNG depuis
`reports/e2e/charts/` ; restart → compile OK, port 8080 répond.


## INC-ENV-03 — "Connection refused" transitoires sous pression mémoire

TC-11 (`OSError: Cannot allocate memory`), TC-17 (TheHive timeout),
TC-27/28/30 + KPI-01..06 (Cortex refused) : le WSL2 Docker Desktop
(16 GB, swap 3.4/4 GB) était saturé — le churn webpack de docs-site
- la pile complète + les exécutions Shuffle. Les services étaient vivants
(vérifié après coup : cortex 200×3, thehive 200). Retenu comme cause
environnementale ; risque résiduel : relancer les suites sans charge
parallèle supplémentaire.


## SEC-IMAGE — Durcissement Dockerfile API (2026-11-07)

`docker.io` → `docker-cli` + `--no-install-recommends` (supprime daemon,
containerd, runc, iptables, git, openssh-client) + **multi-stage**
(toolchain gcc/g++/libpq-dev cantonnée au stage builder) + pip/setuptools
récent copié dans le préfixe runtime (dist-infos périmés supprimés).

Trivy : **1 CRITICAL + 128 HIGH → 0 CRITICAL + 76 HIGH** ; le seul
"fixable" restant = faux positif SBOM (`pip/_vendor/bom.cdx.json` déclare
`setuptools 70.3.0` absent du vendoring réel). Tout le reste = paquets
Debian 13.7 sans correctif publié. `reports/trivy-api-v4.json`.


## BUG-SMOKE — tests smoke rotos tras auth-on + puertos host remapeados (2026-11-07)

`tests/integration/test_smoke.py` fallaba 6/25 desde el host:
- `test_api_analytics_{kpis,metrics}` → 401: las llamadas no enviaban
  `_svc_headers()` (inconsistente con `test_api_backup_list_endpoint`).
  Fix: añadidos headers.
- `test_{thehive,cortex,opensearch_dashboards,elasticsearch}` →
  Connection refused: `_get_host_url` modo host pasaba los puertos
  **internos** (9000/9001/9201/5601) pero el compose publica
  8100/8101/8200/8202. Fix: `host_port_map` en `_get_host_url` +
  `test_elasticsearch_disk_watermark` usaba URL hardcodeada → ahora
  pasa por `_get_host_url`.
- `test_loki_ready` → refused: Loki no publica puerto al host.
  Fix: en modo host verifica `docker inspect` running en vez de HTTP.

Resultado: **24/25** — el fallo restante es un finding real:
`test_elasticsearch_disk_watermark` detecta disco al **94%** (C: del
host, 899/953 GB). Reclamable: ~28 GB Docker (2383 contenedores parados
de workers Orborus, volúmenes, build cache) — `docker system prune`
pendiente de confirmación de usuario por ser destructivo.


## INC-ENV-04 — API sirviendo código stale 19h + mount `.bandit` roto (2026-11-07)

`soar_api` corría uvicorn sin `--reload` desde hacía 19h → los endpoints
`/api/v1/queue/*`, dedup y backpressure existían en `src/` pero no en el
proceso (OpenAPI live solo mostraba `/api/v1/alerts{,/{id}}`).

`docker restart soar_api` falló: el bind-mount `./.bandit:/app/.bandit`
(fichero) perdió su source al renombrarse a `bandit.yaml` → Docker creó
un directorio vacío `.bandit/` en el host y el contenedor quedó parado.
Workaround: borrar el dir y restaurar `.bandit` como copia de
`bandit.yaml`. Tras restart: endpoints queue visibles, dedup live
verificado (2×POST mismo `idempotency_key` → mismo `admission_id`),
`/api/v1/queue/metrics` → `{depth:605, dlq:121, lag:0, pending:0}`.

Lección: medir latencias **dentro** de la red docker — el port-proxy de
Docker Desktop distorsiona (P95 6.3 s host vs 174 ms interno, mismo burst).


## OPS-01 — Disco 95% + fuga de contenedores Orborus (2026-11-07)

**Síntoma**: `test_elasticsearch_disk_watermark` (smoke) falla honesto —
C: al 95% (899/953 GB). `docker system df`: 2383 contenedores parados.

**Causa raíz**: Orborus 2.2.1 con `CLEANUP: true` sigue fugando workers
de analyzers en ejecuciones con crash/timeout — acumulación histórica de
~2370 contenedores efímeros (10.7 GB) + volúmenes anónimos + build cache.

**Acciones**:
- `docker container prune -f` → **10.69 GB**; `builder prune` → **5.04 GB**;
  `image prune` → 0.29 GB. Total **~16 GB** liberados DENTRO del VHDX
  (`docker_data.vhdx`, 87 GB): el fichero no encoge hasta compactar
  (`wsl --shutdown` + `Optimize-VHD` — requiere parar el stack, pendiente).
- `make clean-containers` añadido a ambos Makefiles (`container prune
  --filter until=1h`) e integrado en la cadena `make test-e2e`
  (clean-shuffle + clean-thehive + clean-containers) — prevención de
  la fuga en cada preparación e2e.
- Logging ya acotado (10m×3) en compose — sin cambio necesario.

**Pendiente usuario**: compactar VHDX (downtime) y/o liberar espacio
no-Docker de C: (la mayor parte de los 899 GB no es Docker).


## OPS-02 — DLQ purgado + probes corregidos (2026-11-07)

Las 120 entradas DLQ eran íntegramente probes sintéticos de las pruebas
de carga (`perf-probe-*`, `perf-in-*`, `single-*`) con payloads incompletos
(sin `alert_type`/`src_ip`/`hash` → Shuffle 500 correcto ×4 → dead-letter).
Validado `DELETE /api/v1/queue/dlq` → `{"purged":120}`, `dlq_size: 0`.
`scripts/perf/admission_load.py` ahora envía payloads completos de
workflow para ejercer el pipeline entero en vez de dead-letterear.


## BUG-E2E-ISO — Contaminación cruzada entre tests KPI (2026-11-07)

**Síntoma**: `TC-KPI-04/test_mttr_percentiles` pasó en el rerun-3 original
(14:52) y falló en retry (15:11): `assert p99 > p95` con
P95=P99=Max=3000.00.

**Causa raíz (dos bugs de test)**:

1. *Aislamiento*: TC-KPI-03 inyecta 10 docs `mttr_seconds=3000` +
   `health_score=1` para forzar alertas. El teardown solo borra ES si
   `E2E_PRESERVE_REPORT_DATA=false` (default **true**) → las probes se
   quedaron en `soar-metrics` y distorsionaron la población MTTR de
   KPI-04 (17 docs probe, incluidos 2×1e9 de runs previos).
2. *Estadística*: `p99 > p95` estricto es incorrecto — los percentiles
   son monótonos NO decrecientes; valores empatados en la cola producen
   legítimamente `p99 == p95`.

**Fix**: KPI-03 recoge `probe_doc_ids` y los borra explícitamente tras
las aserciones (`delete_document` + `indices.refresh`) — las probes son
entradas de oráculo, no "report data". KPI-04 usa `>=` monótono +
`p99 <= max` + `max > p50` (no-degeneración). Purga manual de los 17
docs contaminantes (`service.keyword=kpi03-probe`).

**Lección**: cualquier test que inyecte datos sintéticos en índices
compartidos debe borrarlos en el propio cuerpo del test — el flag
preserve-report-data existe para evidencia de workflows, no para
fixtures de oráculo.