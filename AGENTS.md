# AGENTS.md — SOAR Ransomware Lab

> Guía rápida para agentes automatizados (Devin, Copilot, etc.) que trabajan en este repositorio.

## PROHIBITED GIT OPERATIONS — READ THIS FIRST

**NEVER run any of these commands without explicit user confirmation in the current session:**

- `git reset` (any form: `--hard`, `--soft`, `--mixed`, `HEAD`, `HEAD~1`, etc.)
- `git checkout -- <path>` or `git checkout .` (discards working tree changes)
- `git checkout <branch>` (if there are uncommitted changes — ask first)
- `git stash` (any form: `push`, `drop`, `clear`, `apply`, `pop`)
- `git clean -fd` or `git clean` with any destructive flag
- `git rebase` (rewrites history)
- `git cherry-pick` (can conflict with working tree)
- `git revert` (creates commits without asking)
- `git rm` (removes tracked files)
- `git branch -D` (force delete branch)
- `git push --force` or `git push -f`
- `git commit --amend` (rewrites history)
- `git update-ref` (low-level ref manipulation)

**Why:** The user works for long periods without committing. A single `git reset --hard HEAD`
or `git checkout -- .` destroys weeks of uncommitted work. This has already caused data loss
in this project. The user's working tree is the source of truth, NOT the last commit.

**What to do instead:**
- If you need to inspect the state: use `git status`, `git diff`, `git log`, `git reflog` (read-only)
- If you think a destructive git operation is needed: STOP, explain exactly what you want to
  run and why, and wait for the user to confirm. Do not assume prior approval extends to new
  destructive operations.
- If a script you wrote broke files: fix the specific files with `edit`/`write` tools, do NOT
  use `git checkout` to "restore" them — that discards the user's other unrelated changes too.
- If you accidentally ran a destructive command: tell the user IMMEDIATELY, do not attempt to
  hide or quietly repair it.

## Project overview

Laboratorio SOAR (Security Orchestration, Automation and Response) para respuesta ante ransomware.
Arquitectura hexagonal en Python (FastAPI) + infraestructura Docker Compose con TheHive, Cortex,
Shuffle, MISP, Elasticsearch/OpenSearch, Grafana/Loki/Promtail.

- **Lenguaje**: Python 3.11+
- **Framework**: FastAPI + Pydantic v2
- **Empaquetado**: `pyproject.toml` (setuptools), `src/` layout
- **Tests**: pytest (2233 tests collected, 1905 selected, 328 deselected: unit, integration, atomic, e2e)
- **Make**: `Makefile` raíz delega a `Makefile.win` o `Makefile.linux` según OS

## Repository structure

```
src/soar_lab/ # Código de producción (hexagonal)
 domain/ # Entidades, puertos, servicios de dominio
 application/ # Casos de uso, ports input/output
 auth/ # Re-export de AuthService (fachada)
 common/ # Exceptions, utils compartidos
 config/ # Settings, esquemas, logging
 data/ # Esquemas y utilidades de datos
 db/ # Inicialización de base de datos
 infrastructure/ # Adaptadores: integraciones, persistencia, auth, storage, monitoring
 interfaces/ # API FastAPI, CLI, static
 logging/ # StructuredLogger wrapper
 resilience/ # Circuit breaker, retry, timeout
 security/ # PayloadSanitizer
 simulator/ # Simulador de alertas SIEM
 validation/ # Validadores reutilizables
tests/ # Suite completa (unit, integration, atomic, e2e, contracts, security, architecture, performance, quality, baseline)
infra/docker/ # Docker Compose + config + images personalizadas
scripts/ # Scripts standalone (CANONICAL location): setup, CI, reports, maintenance, quality, debug, safety
 scripts/setup/ # Scripts de setup (ejecutados dentro de Docker, baked en imagen)
docs/ # Documentación técnica (6 documentos principales + api + assets + thesis)
apps/ # apps/api (Dockerfile), apps/docs-site (Docusaurus), apps/web-management
reports/ # Reportes generados (e2e, quality, mutmut, test-review, holistic) — gitignored
runtime/ # Datos en runtime (volumes Docker, data, logs, results, backups) — gitignored
artifacts/ # Artefactos generados (backups, coverage, data, logs, results)
```

## Build & install

```bash
# Instalar en modo desarrollo (entorno completo: dev+test+quality+reports)
make install-dev
# equivalente: pip install -e ".[dev,test,quality,reports]"

# Instalar pre-commit hooks
pre-commit install
```

## Verification commands

```bash
# === Tests ===
make test-unit          # Solo unit tests (en Docker)
make test-integration   # Tests de integración (en Docker)
make test-e2e           # Tests end-to-end (requiere Docker levantado)
make test-coverage      # Tests con cobertura (en Docker)
make test-atomic        # Tests atómicos
make test-performance   # Tests de rendimiento
make test-security      # Tests de seguridad
make test-smoke         # Smoke tests
make test-all           # Todos los tests

# === Linting ===
make lint               # Suite de 31 linters (ruff/black/isort/flake8/mypy + pylint/bandit/vulture/radon/semgrep/yamllint/codespell/checkov/shellcheck/hadolint/actionlint...) -> reports/quality/lint-report.md + docs-lint
make docs-lint          # Linters de docs (markdownlint, lychee, docs_quality) + generación Sphinx
make lint-fix           # Aplicar fixes automáticos (black + isort + ruff)
make deps-lint          # Instalar dependencias de linters

# === Quality ===
make quality            # Suite completa de quality/ (radon, bandit, vulture, etc.)
make mutation           # Mutation testing con mutmut en Docker (on-demand, 60-180 min)
make test-review        # Informe de revisión de tests (7 dimensiones) -> reports/test-review/
make holistic-review    # Holistic Project Radar (5 capas, 16 dims) -> reports/holistic/

# === Docker ===
make up                 # Levantar todo el stack
make down               # Parar el stack
make restart            # Reiniciar el stack
make health             # Healthcheck de todos los servicios
make logs               # Logs de todos los servicios
make logs-service       # Logs de un servicio específico (make logs-service s=api)
make ps                 # Estado de contenedores
make clean              # Limpiar archivos temporales (reports, runtime logs)
make clean-shuffle      # Limpiar ejecuciones stale de Shuffle
make reset              # Reset completo (down + clean + up)
make validate-credentials  # Validar credenciales de servicios

# === Simulación ===
make simulate-malicious  # Enviar alerta maliciosa al workflow
make simulate-benign     # Enviar alerta benigna
make simulate-batch      # Enviar lote de alertas
make simulate            # Enviar alerta (interactivo)
make generate-iocs       # Generar IoCs de prueba
make generate-secrets    # Generar secretos y claves
make metrics             # Generar KPIs y métricas
make init-webhook        # (Re)inicializar webhook de Shuffle

# === Backups ===
make backup              # Crear backup
make backup-obs          # Backup volúmenes del stack de observabilidad (grafana/loki/tempo/prometheus/s3)
make drill-obs           # Restore drill a volúmenes *_drill scratch (RTO ~94s)
make capacity-obs        # Reporte de capacidad: tamaños por volumen + headroom del FS de datos
make restore             # Restaurar backup

# === Dev ===
make install-dev         # Instalar en modo desarrollo
make dev-shell           # Shell interactivo en contenedor API
make dev-debug           # Debug con pdb en contenedor API
make docs-serve          # Servir docs localmente (Docusaurus)
make docs-build          # Build docs (Docusaurus)
```

## Code conventions

- **Line length**: 100 caracteres (black + flake8)
- **Imports**: isort con profile black
- **Tipado**: mypy con `--ignore-missing-imports`
- **Arquitectura**: hexagonal — el dominio NO depende de infraestructura ni frameworks
- **Composition root**: `src/soar_lab/interfaces/api/composition.py`
- **Tests**: usar `pytest` con fixtures, mocks para servicios externos
- **No dejar scripts `_*.py` sueltos en la raíz** — usar `scripts/debug/` si es necesario

## Documentation structure

La documentación técnica vive en `docs/` con 6 documentos principales:
- `01-getting-started.md` — Instalación, requisitos y guía rápida
- `02-architecture.md` — Arquitectura hexagonal, Docker, código, seguridad
- `03-api-and-integrations.md` — API REST, endpoints e integraciones
- `04-operations.md` — Configuración, infraestructura, backups, troubleshooting
- `05-testing.md` — Estrategia de pruebas y suite
- `06-project-management.md` — Objetivos, plan, riesgos, auditorías
- `glossary.md` — Glosario central
- `index.md` — Índice de documentación

Cada documento principal sigue esta estructura de 6 secciones:
1. Resumen (1.1 Objetivo, 1.2 Contexto)
2. Alcance (2.1 Qué cubre, 2.2 Límites, 2.3 Dependencias)
3. Contenido principal (3.x adaptado a cada doc)
4. Validación (4.1 Verificación, 4.2 Criterios de aceptación, 4.3 Evidencias)
5. Problemas y consideraciones (5.1 Limitaciones, 5.2 Riesgos, 5.3 Recomendaciones)
6. Referencias

La tesis (TFM) vive en `docs/thesis/`. Sus archivos markdown son la fuente de verdad del documento académico; las modificaciones deben limitarse a correcciones de estilo, reducción de patrones de texto IA y ajustes editoriales, sin alterar el contenido técnico ni los resultados experimentales.

## Environment

- `.env.full` contiene las variables reales (NO subir al repo, está en `.gitignore`)
- `.env.example` documenta las variables necesarias
- `.env.testing` para entorno de tests
- Nunca commitear secretos, API keys o contraseñas

## CI/CD

- `.github/workflows/ci.yml` — lint, tests, validación de compose
- `.github/workflows/vale.yml` — linting de documentación
- `.github/ISSUE_TEMPLATE/` — plantillas para issues (bug, feature, EDT)

## Common pitfalls

- **FastAPI + `from __future__ import annotations`**: los request models (Pydantic) deben definirse a nivel de módulo. Una clase `XxxRequest(BaseModel)` definida dentro de `register_*()` es irresoluble por `get_type_hints` y FastAPI la convierte silenciosamente en **query param** (error `loc:["query","body"]` al llamar). Gate: `test_request_models_are_module_level` en `tests/architecture/test_frontend_stack.py`.
- **Docker Desktop en Windows**: puertos 2976-3075, 5600-5699, 55000-55099 reservados por Hyper-V
- **Elasticsearch single-node**: estado `yellow` es normal (no puede asignar réplicas)
- **Shuffle webhook**: tras `make reset`, regenerar con `make init-webhook`
- **Shuffle stale executions**: los workflows interrumpidos (test failures, restarts) dejan ejecuciones en `EXECUTING` en OpenSearch que saturan el Orborus (max 10 workers). Limpiar con `make clean-shuffle` antes de tests E2E. `make test-e2e` ya lo hace automáticamente. Script: `scripts/maintenance/clean_shuffle_executions.py`
- **TheHive 5 (TH-001)**: la imagen es `strangebee/thehive` con almacenamiento embebido (JanusGraph/BerkeleyJE + Lucene) — **no usa Elasticsearch** ni el índice `the_hive_17`. La API es `/api/v1` (Query API `POST /api/v1/query` con `_name: listCase`/`filter`/`page` para listados); las entidades devuelven `_id`/`number` (el cliente aliasa a `id`/`caseId` para compat). Estados de caso válidos: `New`, `InProgress`, `TruePositive`, `FalsePositive`, `Indeterminate`, `Duplicated`, `Other` — **`Open`/`Resolved` NO existen en TH5**. Estados de task: `Waiting`/`InProgress`/`Completed`/`Cancel` (`Cancelled` es inválido). Health sin auth: `/api/v1/status/public` (`/api/v1/status` y `/api/status` requieren auth).
- **TheHive API key**: el bootstrap crea org `soar` + usuario `analyst@soar.local` (org-admin) — la key del superadmin `admin@thehive.local` NO puede crear casos en TH5. `init_thehive.py` es idempotente: renueva la key solo si la actual no valida y la escribe a `runtime/results/thehive_api_key.txt` (montado) + `.env`/`.env.full`/`.env.container`. Tras `make reset`, ejecutar `python scripts/setup/init_thehive.py` desde host (no hay target `make init-thehive`).
- **Shuffle workflow scripts**: los scripts embebidos (`scripts/setup/shuffle_workflow/scripts/*.py`) se incrustan en la definición del workflow en tiempo de setup — tras editarlos hay que re-ejecutar `make init-webhook` para que el workflow en vivo los recoja. Placeholders `__THEHIVE_INT__`/`__THEHIVE_KEY__` se sustituyen en `workflow_actions.py` — todo `load()` de un script que llame a TheHive necesita sus `.replace()`.
- **MISP TLS (MISP-001)**: el stack usa PKI interna — CA propia en `infra/docker/config/certs/` generada por `scripts/setup/gen_certs.sh` (`make certs`). El cert de MISP tiene SANs `misp`/`localhost`/`127.0.0.1` y la CA se monta en `soar_api` (`/app/certs/ca.crt`); `health_check.py` verifica contra ella. En Windows, Schannel puede reportar `CERT_TRUST_REVOCATION_STATUS_UNKNOWN` con CAs internas offline — es benigno (verificar con OpenSSL o desde dentro del docker). Ojo: `-subj "/C=..."` de openssl necesita `MSYS_NO_PATHCONV=1` en Git Bash.
- **Cortex analyzers**: requieren Docker-in-Docker, configurar `runners: ["docker"]` en cortex.conf
- **Cortex Robtex analyzer (DEPRECATED)**: Robtex_IP_Query_1_0 fallaba siempre (100%) porque Cloudflare bloquea el User-Agent `python-requests/2.x`. **Solución adoptada**: se ha reemplazado Robtex por **DShield_lookup_1_0** (SANS ISC IP reputation, free, sin API key) para IP lookup y **Mnemonic_pDNS_Public_3_0** (passive DNS público, free) para reverse PDNS. Ambos funcionan correctamente sin parches. Los analyzers de Robtex están en `_SKIP_DYNAMIC_NAMES` para que no se cableen automáticamente en el workflow. Los Dockerfiles parcheados de `infra/docker/cortex-analyzers/robtex-*-patched/` se eliminaron (código muerto sin pin de digest — finding de supply-chain).
- **Cortex GoogleDNS empty data**: GoogleDNS_resolve_1_0_0 fallaba cuando el workflow enviaba `data=""` (dominio vacío). **Solución**: el simulador ahora SIEMPRE incluye un campo `domain` válido (de TC-33 C2 infrastructure) en cada alerta, y `build_es_json.py` ahora indexa el campo `domain` en `soar-alerts`.
- **Script paths en contenedor**: los scripts están en `/app/scripts/` dentro del contenedor. `scripts/` está bind-mounted en `docker-compose.api.yml` (igual que `src/` y `tests/`), así que el host es la fuente de verdad — el `COPY scripts ./scripts` del Dockerfile solo aplica cuando el contenedor se recrea sin compose o desde imagen limpia. El Makefile usa `docker exec soar_api python /app/scripts/setup/<script>.py`.
- **`docker restart <container>` mata los `docker exec` en curso**: los tests E2E corren DENTRO de `soar_api` vía exec — reiniciar el API (VAL-002, cambios de middleware) aborta cualquier pytest en vuelo. Relanzarlos tras el restart.
- **Scripts canonical location**: `scripts/` en la raíz es la ubicación canónica. NO añadir scripts a `src/soar_lab/` — usar `scripts/` en la raíz.
- **webhook_info.json**: `init_shuffle_webhook.py` lo guarda en `/app/reports/validation/results/webhook_info.json`. Los tests E2E lo buscan allí
- **webhook_info.json workflow_id**: `init_shuffle_webhook` crea un workflow NUEVO por ejecución — si el fichero se edita a mano (bind-mount RO), el par `trigger_id`/`workflow_id` puede quedar inconsistente: el hook enruta a un workflow distinto del registrado y TODOS los tests que pollean `workflow_id` hacen timeout. El init ahora verifica round-trip (GET workflow 200 + fichero coincide). Síntoma: ejecuciones FINISHED en OpenSearch pero tests "no ven" nada.
- **Loki**: puede tardar 30-60s en estar ready después de `make up`. HTTP 503 en `/ready` es normal durante el arranque
- **conftest.py**: usa `load_dotenv(override=True)` para que `.env.full` tenga prioridad sobre `os.environ`. Esto es correcto porque `init_thehive.py` y `reset_cortex.py` actualizan `.env.full` con las keys frescas
- **Hardened + nginx**: el edge `nginx` necesita `cap_add: [NET_BIND_SERVICE, CHOWN, SETUID, SETGID]` bajo `cap_drop: [ALL]` — bindea :80/:443 y su entrypoint hace `chown`/`setgid`. `web-management` y `docs-site` escuchan en :8080 y corren `user: "101:101"` con `cap_drop: [ALL]` SIN `cap_add` (uid único, sin privilegios, tmpfs `mode=1777` para pid/cache). NO re-añadir caps a estos dos — entrarían en conflicto con su postura capless.
- **OpenSearch red tras crash**: si el backend muere mid-flush, un índice puede quedar con shard primaria corrupta (`ALLOCATION_FAILED` → cluster red → TODOS los e2e fallan en setup). Diagnóstico: `GET _cat/shards?h=index,shard,prirep,state,unassigned.reason`. Índices prescindibles (p.ej. `notifications-000001`) se pueden borrar y el backend los recrea.
- **E2E largos desde host**: lanzar pytest detached dentro del contenedor (`docker exec -d soar_api sh -c "... > /tmp/run.log 2>&1"`) y hacer `tail` del log — un `docker exec` interactivo muere si se corta la sesión shell del host.
- **JUnit E2E debe ir a ruta montada**: `/app/reports/junit/` NO está montado — desaparece en cada recreate de `soar_api`. Emitir `--junitxml=/app/reports/validation/results/junit/<nombre>.xml` (montado a `reports/validation/results/junit/` en host).
- **TheHive + ES endurecido**: Elasticsearch es HTTPS+xpack (`elastic`/`ELASTIC_PASSWORD`). TheHive conecta vía `index.search` generado por el entrypoint (`TH_ELASTICSEARCH_*`) + bloque SSL del `thehive.conf` renderizado apuntando a `/opt/certs/lab-cacerts.jks` (montado desde `infra/docker/config/certs/` — JKS con 162 CAs + soarlab-ca, password `changeit`). Síntoma de rotura: `JanusGraphException: Could not call index` + 401 en todos los logins.
- **Redis es TLS-only**: `--port 0 --tls-port 6379` — clientes en claro reciben `Connection reset by peer`. Los tests deben usar `tests.e2e.helpers.redis_tls.redis_kwargs()` (rediss + `/app/certs/ca.crt`, SAN `redis`).
- **Load test locust permanente**: hay un generador de alertas locust activo (~1 ejecución/min, `source: webhook`) — las "ejecuciones fantasma" en OpenSearch son suyas, no un bug. Antes de medir, distinguir entre ejecuciones de test y ambientales por `started_at`/`alert_id`.
- **`.bandit` stale mount (RESUELTO)**: el api ya se recreó montando `bandit.yaml` — el workaround quedó obsoleto y el fichero `.bandit` se eliminó. Si reaparece un directorio `.bandit/` tras un `docker restart` viejo, es seguro borrarlo.
- **API código stale tras restart largo**: uvicorn corre SIN `--reload`; el bind-mount de `src/` no recarga el proceso. Un `soar_api` up 19h sirve código viejo (rutas `/api/v1/queue/*` ausentes aunque existan en source). Tras cambios en `src/`, hacer `docker restart soar_api` para activarlos
- **Latencia desde host Windows**: medir `POST /api/v1/alerts` concurrente desde el host atraviesa el port-proxy de Docker Desktop (P95 ~6.3s para 60 conc). Dentro del contenedor (`docker exec soar_api`) el mismo burst da P95 ~174ms. Medir siempre dentro de la red docker para evidencia de rendimiento
- **E2E en host Windows**: `tests/e2e/pytest.ini` fija `timeout_method = signal` — rompe pytest-timeout en Windows (sin SIGALRM). Correr tests e2e dentro del contenedor (`docker exec soar_api pytest tests/e2e/...`) salvo la suite Playwright (`tests/e2e/TC-28/test_ui_playwright.py`), que es host-only y se ejecuta con `-c pytest.ini -m "requires_docker or not requires_docker" --no-cov` (el pytest.ini raíz des-selecciona `requires_docker` y exige coverage 80 %).
- **Eventual consistency**: los docs de OpenSearch (`workflowexecution-000001`) alcanzan `FINISHED` DESPUÉS de que la API de Shuffle lo reporte, y Promtail tarda >60 s en ingerir bajo carga. Nunca asserts de estado con una sola lectura — usar `self.wait_until` con `self.timeout("es_index")`/`("loki_ingest")`.
- **Payload del webhook Shuffle**: debe ser PLANO (campos top-level: `severity`, `alert_id`, `hostname`, `src_ip`, `hash`, `domain`, `correlation_id`, `trace_id` — como `build_alert_payload` en `tests/e2e/base/service_mixins.py`). Un payload anidado `{"alert":{...}}` es rechazado por `normalize_inputs` ("REJECTED: missing webhook severity") y deja la ejecución zombie en `EXECUTING` con 0 resultados hasta timeout.
- **Grafana dashboard provisioning version-gating**: el provisioner ignora ficheros cuyo `"version"` es ≤ al guardado en la DB de Grafana — editar un dashboard JSON sin bump de versión NO se re-importa aunque el fichero montado esté actualizado (el /api/dashboards sirve la versión vieja de DB). **Vía canónica: `make grafana-reload`** (`scripts/maintenance/grafana_dashboards_deploy.py` — sella `version=<epoch>` monotónico, valida y recrea con el set completo de compose files).
- **Grafana webhook contact point sin headers custom (10.3.4)**: `settings.headers` provisionado se guarda pero el sender NO lo aplica al wire (feature de versiones posteriores) — el receptor SOAR recibía 401. Usar `authorization_scheme`/`authorization_credentials` → envía `Authorization: Service-Token <token>`, aceptado por `_service_token_scope` como equivalente a `X-Service-Token`.
- **Orborus auto-aprovisiona `tenzir-node`**: si `SHUFFLE_SKIP_PIPELINES` no es `true`, Orborus crea y recrea (~30s tras cada `docker rm`) un contenedor `tenzir-node` con `tenzir/tenzir:main`, `--mode=dev` (sin auth), `restart=always` y `tenzir-network` — API insegura expuesta en `0.0.0.0:5160`. Incluso `SHUFFLE_PIPELINE_URL` vacío cae al default `http://tenzir-node:5160`. El nodo gestionado es `soar_tenzir_node` (server+TLS+token); el workflow lo alcanza por el alias `tenzir-node` en `soar_net`. Mantener `SHUFFLE_SKIP_PIPELINES=true`.
- **Recrear `soar_api` siempre con el set completo de compose files**: un `docker compose -f <subset> up -d api` recrea el contenedor SIN el overlay hardened → vuelve a uid=root + `/var/run/docker.sock:rw` + sin `DOCKER_HOST` ni `api-egress-guard`. Usar `make up`/`make restart` o los 7 `-f` del Makefile. Verificar tras recrear: `docker exec soar_api id -u` debe dar `1000`.
- **`api-egress-guard` queda huérfano tras recrear el api**: `network_mode: service:api` se resuelve a un container-ID en tiempo de creación — si `soar_api` se recrea, el guard sigue apuntando al netns muerto y las reglas `EGRESS_GUARD` se pierden en silencio (egress abierto). Tras cualquier recreate del api: `docker rm -f soar_api_egress_guard && <DC> up -d api-egress-guard`, y verificar `docker inspect soar_api_egress_guard --format '{{.HostConfig.NetworkMode}}'` contra el ID actual del api.
- **`docker restart` del target TAMBIÉN mata a los sidecars `service:<x>`**: el restart conserva el container-ID (el guardian no ve "drift" de ancla) pero reconstruye el sandbox — el sidecar queda en un netns muerto aunque `HostConfig.NetworkMode` siga diciendo `container:<mismo-id>` (verificado 2026-11-15: restart de `soar_shuffle_backend` dejó `:5443` muerto con backend healthy). `netns-guardian` (`scripts/maintenance/netns_guardian.sh`) trackea `State.StartedAt` del target y re-ancla en cada restart o cambio de ID — si falla, `docker restart soar_shuffle_backend_tls soar_shuffle_backend_ingress_guard`.
- **`make reset` no recarga `webhook_info.json` ni credenciales embebidas en Shuffle**: `init_thehive` regenera la key pero el workflow de Shuffle la lleva HORNEADA (`__THEHIVE_KEY__`) desde `init-webhook` — hay que re-ejecutar `init_shuffle_webhook.py` tras cualquier key nueva o los nodos `thehive_*` dan 401. El restore de credenciales (backup) debe correr ANTES de `init_thehive` o sobreescribe la key fresca con la vieja (orden fijado en ambos Makefiles — gate `test_makefile_restores_credentials_before_thehive_init`).
- **`webhook_info.json` puede ser read-only desde el contenedor**: el bind-mount de `reports/validation/results/` puede quedar owned por el host (init no puede escribirlo) — actualizarlo desde el HOST o asegurarse de que `init_shuffle_webhook.py` lo escribe tras cada regen (los tests leen `webhook_url`/`trigger_id` de ahí). `webhook_url_host` usa `localhost:$SHUFFLE_API_PORT` (host `5001`→contenedor TLS `5443`) — no es plaintext, es el puerto publicado del sidecar.
- **Contenedores muertos rompen DNS en los warmup de e2e**: si un test hace warmup contra `loki`/`shuffle-backend` y el contenedor está `Exited`, el DNS Docker no resuelve (`NameResolution`/`[NETWORK] TCP connectivity` en el failure domain) — revisar `docker ps -a` antes de culpar al test. Loki tarda 30-60s extra tras `healthy` en responder `/ready` (su healthcheck es HTTPS — probes HTTP planos reciben 400).
- **Health gate tolerante a olas de Docker Desktop**: Docker Desktop/WSL2 reconcilia contenedores en ráfagas (varios servicios "connection refused" 1-6 min, disco host >95% lo agrava). `_check_with_warmup_retries` acepta `E2E_HEALTH_ATTEMPTS` (def 10) y `E2E_HEALTH_PAUSE_S` (def 8) — subirlos ante tormentas (`E2E_HEALTH_ATTEMPTS=30`). Tras un recreate del api, su propia red saliente puede tardar ~400s en funcionar aunque docker lo marque healthy.
- **Render URL format**: `GET /render/d-solo/<dashboard_uid>?panelId=N` — el prefijo `uid/` en el path (`d-solo/uid/<uid>`) solo funciona para algunos dashboards y produce "Dashboard not found"/"Panel not found" en otros. TC-35 usa el formato canónico.
- **Loki labels**: los logs de contenedores se indexan con label `compose_service` (no `container_name`) — las queries LogQL de tests deben usar `{compose_service="api"}`.
- **`$__rate_interval` no se sustituye en render**: los macros de intervalo (`[$__rate_interval]`, `$__interval`) quedan literales cuando el renderer/abckend datasource no tiene contexto de panel → Loki devuelve `parse error ... not a valid duration` → `ds/query` 400 → panel colgado 60s. En dashboards provisionados usar rangos fijos (`[1m]`, `[5m]`).
- **Var en `.env` ≠ var en el contenedor**: `make up` interpola `${VAR}` desde `.env` SOLO donde el compose la declara en `environment:`. Cinco vars del pipeline de firma (`SECRETS_SERVICE_TOKEN`, `ALERT_SIGNING_KEY`, `ALERT_SIGNING_KEY_ID`, `CALLBACK_HMAC_KEY`, `CALLBACK_HMAC_KEY_ID`) estaban en `.env` pero ausentes del env del api → el forwarder emitía envelopes SIN bloque `security`, `normalize_inputs` rechazaba TODO (`REJECTED: signature: missing security envelope`, D16 fail-closed) y `/api/v1/secrets/*` devolvía 401 al token embebido del workflow → cero casos TheHive, cero docs `soar-alerts`, cero métricas con ejecuciones FINISHED (skip limpio en cascada — el peor modo de fallo: verde por fuera, vacío por dentro). Síntoma canónico: workflow FINISHED con todos los nodos `SKIPPED_INPUT_REJECTED`. Verificar con `docker exec soar_api env | grep -c "ALERT_SIGNING\\|SECRETS_SERVICE\\|CALLBACK_HMAC"` (debe dar 5).
- **Posts e2e directos al webhook deben firmar**: `submit_alert`/`signed_webhook_envelope`/`post_signed_webhook` en `tests/e2e/base/service_mixins.py` envuelven el payload en el sobre CONTRACT-003 + `security` (HMAC-002) — espejo de `shuffle_forward.forward()`. Un `requests.post(webhook_url, json=payload)` crudo llega sin `security` → rechazado antes de validar contenido. Los tests de rechazo/abuso se quedan crudos a propósito (unsigned→rejected preserva su aserción).
- **Tempo backend en Grafana 10.3.4 solo soporta `queryType: 'traceId'`** en QueryData (`pkg/tsdb/tempo/tempo.go`) — `search`/`traceql`/`traceqlSearch`/`serviceMap` devuelven `unsupported query type` (500). El search UI va por CallResource (Explore). Para un panel "recent traces" usar el datasource `tempo-json` (marcusolsson-json) → `tempo:3200/api/search`.
- **marcusolsson-json-datasource: el campo de path es `urlPath`, no `url`**: `query.url` se ignora en proxy mode → fetch al root del datasource (404 → "No data"). Modelo real: `{method, urlPath, queryParams, fields:[{jsonPath,language:'jsonpath',name,type}]}`. Además es frontend-only: `POST /api/ds/query` devuelve "Plugin unavailable" — se valida vía render, no vía backend.
- **Grafana renderer clustered env names**: los válidos son `RENDERING_CLUSTERING_MODE`/`RENDERING_CLUSTERING_MAX_CONCURRENCY`/`RENDERING_CLUSTERING_TIMEOUT` (NO `RENDERING_CLUSTERED_*`). Verificar en el log del sidecar (`maxConcurrency`,`timeout`) — los defaults silencian typos. El renderer se degrada tras ~25 renders secuenciales; clustering + subir límites CPU/mem lo estabiliza.
- **Escribir dashboards JSON desde Windows**: `open(f,'w')` sin encoding usa cp1252 → caracteres como `—`/`É` corrompen el UTF-8 del fichero (json válido pero títulos mojibake o fichero no-decodificable). Siempre `encoding='utf-8'` + `ensure_ascii=False` en json.dump.
- **Servicio swarm `127-0-0-1` (bug corregido)**: con `SHUFFLE_WARM_APPS=true` + worker image previa a patch `0006`, cualquier error TCP al warm-app invocaba `findAppInfo→deploySwarmService` sin chequear el modo → creaba un servicio swarm `127-0-0-1` (3 réplicas `http_1.4.0`, crash-loop ~10 s/task, publica `*:33334`). Si reaparece (`docker service ls`), el worker image está desactualizada — rebuild via `make build-worker`. Fix: `0006-swarm-redeploy-guard.patch` — redeploy solo cuando `SHUFFLE_SWARM_CONFIG=run|swarm`.
- **`workflowexecution-*` rollover ISM — usar SIEMPRE el alias `workflowexecution`**: el índice rota (`-000001`→`-000002`→…) y los literales hardcodeados dejan de ver ejecuciones nuevas. Además el template de Shuffle no mapea `execution_argument` → cada índice nuevo puede traer mapping `text`+`.keyword` en vez de `keyword` puro, rompiendo wildcards term-level. Queries robustas: `bool.should` sobre `execution_argument` + `execution_argument.keyword`. `configure_es.py` parcha el template a `keyword` para próximos rollovers.
- **Bind-mounts relativos en compose**: las rutas relativas se resuelven contra el directorio del PRIMER `-f`, no contra el fichero que las declara. En `logging/docker-compose.logging.yml` los configs viven en `../config/` (→ `infra/docker/config/`), no `../../config/`. Si el source no existe, Docker crea un DIRECTORIO fantasma en el host — borrarlo y corregir la ruta.
- **`SHUFFLE_DEFAULT_APIKEY` queda horneada en el env de `shuffle-backend`**: el contenedor la recibe como variable de entorno al crearse — editar `.env` no la actualiza. Si la key rota (reset, `update_env_from_webhook.py`), recrear el backend con `docker compose ... up -d shuffle-backend`. Síntoma de key stale: el webhook sigue admitiendo (valida contra su propia config) pero las llamadas internas de housekeeping y `clean_shuffle_executions.py` devuelven 401 silencioso — los aborts no se aplican y las ejecuciones EXECUTING stale se acumulan.
- **Cortex `GET /api/analyzer` está paginado** (10 por defecto): un worker "desaparecido" puede estar en la página 2. Para comprobar presencia usar `POST /api/analyzer/_search` con `{"query": {}, "range": "all"}` o resolver por `workerDefinitionId`.
- **Cortex analyzers con required-config no credencial** (p.ej. `FileInfo_8_0` exige `manalyze_enable`, boolean con `defaultValue: false`): el filtro de "free analyzers" de `setup_analyzers_and_iocs.py` los descartaba → el worker nunca se instalaba y los tests que lo invocan por `workerDefinitionId` daban 404. `FORCE_INSTALL_IDS` en el script fuerza su instalación con los defaults declarados. Si falta un analyzer tras reset: `POST /api/organization/analyzer/{definition_id}` con `name` + `configuration` incluyendo los required items.
- **Runner detached para suites largas**: `docker exec -d` puede morir silenciosamente en Windows; el patrón fiable es `docker exec soar_api sh -c "nohup sh runner.sh > /tmp/log 2>&1 &"` — el exec retorna al instante y el proceso queda desvinculado del ciclo de vida del exec. Ojo: un proceso cuyo stdout/stderr apunta a un pipe muerto (p.ej. `| head` que ya terminó) recibe SIGPIPE al escribir — redirigir siempre a fichero.
- **`SHUFFLE_DEFAULT_APIKEY` puede quedar stale** tras reset/regeneración: el webhook sigue funcionando (la auth va en la URL del hook) pero `GET /api/v1/workflows` devuelve 401 → `clean_shuffle_executions.py` solo puede hacer la mitad ES-directa del cleanup. La key fresca se obtiene desde la UI de Shuffle o el bootstrap.
- **Workflow def cacheada por el backend**: Shuffle cachea la definición del workflow en memoria — parchear el doc en OpenSearch (`workflow`/`workflow_revisions`) NO afecta a ejecuciones nuevas hasta `docker restart soar_shuffle_backend`. Síntoma: el script embebido actualizado no corre (campos nuevos ausentes del result). Además, el `PUT /api/v1/workflows/{id}` del API rechaza el objeto persistido (HTTP 400) → parchear directamente en OpenSearch es la vía que funciona.
- **`docker restart` no re-interpola vars de compose**: `API_DOCS_ENABLED=true` en `.env` solo entra al proceso vía `docker compose -p soar ... --env-file .env up -d api` (recreate). Ojo: `-p` debe ser `soar` — un project name erróneo crea contenedores duplicados `soarransomwarelab_*` que además chocan en puertos publicados.
- **Dynamic Cortex wiring ignora dataType** (bug corregido): `cortex_setup.py` cableaba analyzers `"file" in dtypes → dataType:hash` → FileInfo/Yara/Msg_Parser/QrDecode/PDFPreview fallaban ~300 jobs cada uno ("File parameter is missing") y Virusshare igual por su nodo dedicado aunque esté en `_SKIP_DYNAMIC_NAMES` → TC-KPI-06 success-rate 41% < 50%. Fix: file-only analyzers se omiten (los payloads no llevan file observable) y la selección Virusshare respeta el skip list. Tras cualquier cambio: `make init-webhook` (rota SHUFFLE_DEFAULT_APIKEY → resincronizar `.env`/`.env.container` + recreate api). Residual: analyzers de dominio (RDAP) disparan con `domain=""` en alertas sin dominio — las condiciones de branch de Shuffle 2.2.1 nunca evalúan true, no se puede gatear.
- **Warmapp orphans (bug corregido)**: los `warmapp-*` no llevan labels → el zombiecheck de orborus los ignoraba (patch 0004 cambió `baseString` a `__NO_MATCH__`) → workers force-killed/abortados dejaban warmapps vivos sin límite. Fix: orborus `0009-warmapp-orphan-sweep.patch` — reapa `warmapp-*` cuyo `worker-<execid>` ya no existe. Si acumulan `docker ps -a --filter name=warmapp`, rebuild de la imagen orborus.
- **MISP seeds de IOCs**: `tests/e2e` verifica que los IOCs "conocidos-maliciosos" existen en MISP — los siembra `scripts/setup/setup_analyzers_and_iocs.py` (evento `SOAR Lab - Ransomware IOCs (malicious)`), NO el workflow (`misp_create` solo escribe sha256+ip-dst). Si se añade un tipo de IOC a `ioc_samples.json`, hay que añadir su atributo al seeder (faltó `mail`/`email-src` → fallaba group_3).
- **MISP es HTTPS-only**: `localhost:8083` habla TLS con cert self-signed — HTTP plano recibe nginx `400` (sin redirect). Clientes/probes host-side deben usar `https://` (y `verify_ssl=False` o contexto no verificado).
- **`docs-site` bajo hardened**: necesita `read_only:true` + tmpfs en `/opt/docusaurus/.docusaurus` y `/opt/docusaurus/node_modules/.cache` (el dev server Docusaurus escribe cache al arrancar — sin tmpfs muere con `ENOENT mkdir`). Además `limits.memory` debe ser ≥2G (webpack dev compile supera 512M → SIGKILL/OOM en rutas pesadas; las páginas flapean `ERR_EMPTY_RESPONSE`). La imagen debe reconstruirse para aplicar el pin `node:22-alpine` — `node:lts` (v26) rompe Docusaurus 3.10 con `ENOENT mkdir '.docusaurus'`.
- **Imágenes stale tras cambiar Dockerfile**: `docker compose up` NO reconstruye — si el Dockerfile cambia (p.ej. pin de versión), hay que `docker build`/`make build-*` explícito o el contenedor corre la imagen antigua indefinidamente (docs-site corrió Node 26 con el pin a 22 ya commiteado).
- **`volumes: !reset` con lista no-vacía descarta las entradas**: en overlays hardened, `volumes: !reset` seguido de una lista deja el servicio SIN ningún mount (`Mounts: []` en inspect). Para reemplazar con una lista concreta usar `!override` + la lista completa. Y todo mount añadido al compose base debe re-declararse en el bloque `!override` del overlay hardened (ya mordió 3 veces: truststore cortex, ca-bundle api, playbooks/apps api).
- **`REQUESTS_CA_BUNDLE` pisa `session.verify`**: cuando `session.verify` se fija a nivel de Session y la request no lleva `verify=` explícito, `requests.merge_environment_settings` resuelve `verify=None` → gana el env `REQUESTS_CA_BUNDLE`. Si ese path no existe en el contenedor, TODA llamada HTTPS muere con `OSError: invalid path` aunque `session.verify` apunte a un CA válido. El bundle combinado (certifi+lab CA) vive en `infra/docker/config/certs/ca-bundle.crt` y se monta en `/app/certs/ca-bundle.crt`.
- **Puertos Windows reservados 8135-8334**: los binds `8200`/`8201`/`8202` caían dentro → `docker ps` muestra el mapping pero no publica nada. Host ports: ES=19200, OpenSearch=19201, Dashboards=19202.
- **OpenSearch 2.10 no admite `OPENSEARCH_INITIAL_ADMIN_PASSWORD`** (llegó en 2.12): el password de admin se fija montando `config/opensearch-security/internal_users.yml` con bcrypt generado por `hash.sh` de la imagen + `DISABLE_INSTALL_DEMO_CONFIG=true`.
- **Elastic4play (Cortex) usa `search.user`, no `search.username`**: la key equivocada se traga en silencio → `security_exception: missing authentication credentials`. Keys SSL de JanusGraph en TheHive: `db.janusgraph.index.search.ssl.{enabled,truststore.location,storepassword}` — el `index.search` top-level se ignora (el entrypoint lo anida bajo `db.janusgraph`).
- **PKCS#12 RC2-40 no lo soporta la JRE de TheHive** ("Bad key used during decryption"): usar JKS con `changeit`. Para Cortex, montar el `cacerts` JVM completo + lab CA importada (162 certs) — un truststore solo-CA rompe TLS público en descargas de analyzers.
- **Restarts de servicios**: `docker start` tarda minutos en quedar healthy (JVM de Cortex, MISP el más lento — `misp_restart`=600 s en `tests/e2e/base/timeouts.py`). Ventanas de 60 s son insuficientes.
- **Healthchecks `localhost` vs IPv6**: en imágenes alpine donde el servidor bindea solo IPv4 (`0.0.0.0:PORT`), `wget/curl http://localhost:PORT` falla con "connection refused" porque `localhost` resuelve a `::1` — el contenedor queda `unhealthy` aunque sirva tráfico real. Usar `127.0.0.1` explícito en el healthcheck (bug real en docs-site estático).
- **Healthcheck de sidecar TLS debe probar LA CADENA, no el proceso**: `shuffle-backend-tls` comparte el netns del backend — un probe a `:5001` mide el Go sano aunque nginx (que expone `:5443` TLS) esté muerto. El probe correcto es `https://127.0.0.1:5443/api/v1/health` (listener + upstream en un solo disparo — gate `test_shuffle_tls_sidecar_healthchecks_the_tls_chain`).
- **JWT de web-management vive en `sessionStorage`** (no `localStorage`): el token muere con la pestaña — un XSS no puede replayarlo desde una sesión posterior; CSP `script-src 'self'` acota el residual XSS-in-tab (gate `test_jwt_lives_in_sessionstorage_not_localstorage`). El camino httpOnly-cookie exige emisión + CSRF en el backend — no implementado por coste/riesgo en un lab loopback.
- **Endpoint Simulate**: `POST /api/v1/alerts/simulate` (`{alert_type: malicious|benign}`) genera vía `AlertGenerator` del dominio y admite por el MISMO pipeline validado (`AlertIngestSchema`+`admit()`) — es lo que usa el botón ⚡ del panel Pipeline de web-management; no es un bypass.
- **Coverage gate en tests parciales**: el `pytest.ini` raíz inyecta `--cov` con `fail_under=80` — cualquier corrida de un solo fichero (lint, oráculo) falla por cobertura aunque los tests pasen. Usar `make e2e-lint` o añadir `--no-cov` a corridas parciales (convención ya usada en el Makefile).
- **Analyzer residue (DinD)**: los analyzers de Cortex dejan contenedores `exited` con nombres aleatorios que nunca se auto-eliminan (`container prune until=1h` no los alcanza bajo carga continua). Orborus patch `0010-analyzer-residue-sweep` los reapa por namespace de imagen (`thehive-project/*`, `cortexneurons/*`) en cada zombiecheck.
- **Self-match en queries LogQL de errores (BUG-GRAF-13/14)**: Loki/Promtail loguean el *texto literal* de las queries → un `|~ "(?i)error|exception|traceback"` sin filtro de dominio se matchea a sí mismo (medido: 2982 hits de `loki` vs 0 de `api` en 30m, 92% ruido). Toda query de errores/logs debe excluir el stack de observabilidad con `compose_service!~"loki|grafana.*|prometheus|cadvisor|tempo|otel-collector|promtail"` o usar la variable `$service` del dashboard logs. Guardas: `scripts/quality/validate_dashboards.py` (estático) + TC-35 `test_error_query_excludes_observability_stack` (E2E).
- **Dashboard legacy eliminado (GRAF-011/012)**: `grafana-dashboard-soar-kpis.json` (formato export, nunca se provisionaba) fue borrado — la fuente única de verdad de cada dashboard es `infra/docker/compose/logging/<nombre>-dashboard.json`. TC-KPI-02 usa `kpi-dashboard.json` como fallback de import.
- **Alert rules con contrato operativo**: toda regla en `alert-rules.yml` lleva `labels.severity` (critical/warning/info), `labels.team: soar-ops` y `annotations.runbook` → `docs/20-observability-runbooks.md#RB-NN`. Cuidado YAML: un `summary:` que empiece por `>` rompe el parse (entrecomillar).
- **ES disk watermark**: el filesystem de datos de Elasticsearch se observó al ~94% usado (6% libre) cuando era bind-mount de C: — migrado a named volume `soar_es_data` → el exporter mide el **disco Docker** (~92% libre); el host C: puede seguir lleno por causas ajenas (VHDX sin compactar — ver docs/20 RB-08). Panel "ES disk / heap pressure" en `soar-saturation`.
- **Named volume vs bind-merge bug**: si un volumen se define en DOS `-f` files, compose MERGEA los atributos — un `driver_opts: {type: none, o: bind}` del file base sobrevive aunque el file de logging solo diga `driver: local` → el volumen SIGUE siendo bind-mount silenciosamente. Verificar con `docker compose ... config`. Las defs canónicas de volúmenes de observabilidad viven SOLO en `logging/docker-compose.logging.yml`.
- **SeaweedFS S3 (GRAF-D5)**: `chrislusf/seaweedfs` server all-in-one en `soar_s3` — los listeners bindean loopback por defecto: hacen falta `-ip=s3 -ip.bind=0.0.0.0`. `-s3.autoCreateBucket` NO basta (Loki/Tempo LISTan antes del primer PUT → `NoSuchBucket`): el one-shot `s3-init` crea buckets vía `echo 's3.bucket.create -name X' | weed shell -master=s3:9333`. Credenciales en `infra/docker/config/seaweedfs/iam.config.json` + env `S3_ACCESS_KEY`/`S3_SECRET_KEY`. Healthcheck: `wget http://127.0.0.1:9333/cluster/status` + `nc -z 8333` (el root S3 devuelve 403/404 a anónimo aunque esté sano).
- **Loki 2.9 `common.storage` = UN solo backend**: `filesystem`+`s3` simultáneos → `too many storage configs` crash. Y `compactor.delete_request_store_bucket_name` no existe — el bucket de delete-requests sale de `common.storage.s3.bucketnames`.
- **grafana-datasources.yml canónico**: la fuente es `infra/docker/config/templates/grafana-datasources.yml.template` → render `runtime/config/grafana-datasources.yml` (lo que monta compose). Un `infra/docker/compose/logging/grafana-datasources.yml` generado por `generate_env.py`/`rotate_secrets.py` era archivo MUERTO (nunca montado, drift silencioso) — rutas corregidas; si reaparece, borrarlo.
- **Grafana TLS**: `https://soar.local:8444` (nginx → grafana:3000) y **directo `https://localhost:8084`** — grafana sirve HTTPS con `certs/grafana.{crt,key}` (GRAF-D10). Si caduca/regenera: firmar CSR nuevo con `ca.key` — NO regenerar la CA.
- **TLS interno observabilidad (GRAF-D10)**: loki/tempo/prometheus/grafana sirven HTTPS con certs de `infra/docker/config/certs/{svc}.{crt,key}` (CN=<svc>, SANs <svc>/`soar_<svc>`/localhost/127.0.0.1). La CA PEM va embebida literal en `grafana-datasources.yml.template` (`secureJsonData.tlsCACert` — no admite path). Rotar la CA = regenerar los 4 certs + soar.local + actualizar el PEM del template. Healthchecks usan `wget --no-check-certificate` (busybox no pinna CA; la verificación real la hacen los consumidores). `soar_api` health checks pinna `/app/certs/ca.crt` vía `health_check_ssl_config` (`requests.verify` acepta path — `http_client.VerifySSL = bool | str`). Residual en claro: OTLP gRPC :4317, ES/OS, api:8000. curl del HOST falla (Schannel sin la CA) — es esperado, verificar desde contenedores.
- **SeaweedFS replicación (GRAF-D5+)**: `s3` (master+vol rack1+filer+gw) + `s3-vol2` (vol rack2) con `-master.defaultReplication=010`. `weed volume -max=0` = modo standby (0 vols); usa `-max=64`. Backfill de vols antiguos: `volume.configure.replication -collectionPattern="*" -replication=010` + `lock; volume.fix.replication -apply; unlock` (el flag `-volumeId` no reconfigura placement). Si `s3-vol2` cae, escrituras nuevas **fallan** (010 exige la otra réplica — RB-14).
- **OpenSearch era bind-mount → timeouts**: `opensearch_data` vivía en C: → `net/http: timeout awaiting response headers` al persistir ejecuciones de Shuffle. Migrado a `soar_opensearch_data` named → 0 timeouts en bursts verificados. Si reaparecen 5xx de persistencia, comprobar primero el tipo de volumen antes de tocar retries.
- **Promtail positions**: root FS read-only (hardened) → `positions.filename: /tmp/positions.yaml` vive en tmpfs. Sin él, errores `/var/log/.positions.yaml: read-only file system`.
- **Legacy bind dirs**: archivados a `runtime/backups/legacy/*.tar.gz` vía `scripts/maintenance/archive_legacy_data.py` — `runtime/data/` solo conserva bind-mounts VIVOS (api, cortex, misp, redis, shuffle, thehive, grafana_db).
- **VHDX compact**: `scripts/maintenance/compact_vhdx.ps1 [-AutoStop]` — rechaza si Docker/WSL activo; admin shell requerido.
- **`script_fields` painless en OpenSearch**: `doc['completed_at'].size()==0` NO basta — un campo presente-a-cero devuelve `value=0` → guard completo `size()==0 || value<=0`. El panel exec-by-exec (soar-logs p10) mapea `-1`→"running".
- **`$__interval` sí se interpola en render** (a diferencia de `$__rate_interval`) — resuelto client-side antes del dispatch. Y `${__from:date:seconds}`/`${__to:date:seconds}` SÍ se interpolan dentro de `urlPath` del JSON datasource (la tabla de trazas respeta el rango global).

- **Ghost dirs de bind-mounts fallidos**: si `docker compose up` referencia una ruta que no existe, Docker crea un **directorio vacío** en el destino (y a veces en el source). Esto pasó en `infra/docker/compose/config/` (dirs vacíos `prometheus.yml/` etc. tras un mount con path mal resuelto — los configs reales viven en `infra/docker/config/`). Síntoma: `not a directory` o `is a directory` al montar. Borrar los dirs fantasma y corregir el path — nunca `git checkout` para "restaurar".
- **MSYS grep no ve CR fiablemente**: `grep -lU $'\r'` da falsos positivos y `LC_ALL=C grep -q $'\x0d'` falsos negativos (modo texto elimina CR). Para detectar CRLF usar `od -An -tx1 file | grep -qw 0d` (así lo hace `scripts/ci/validate_observability_configs.sh`).
- **cAdvisor**: `scrape_timeout` debe ser ≤ `scrape_interval` (promtool falla; cadvisor usa 60s/30s). En v0.49 `accelerator` NO es válido en `-disable_metrics` (listas válidas: `percpu,sched,tcp,udp,diskIO,hugetlb,referenced_memory,cpu_topology,resctrl,advtcp,process`).
- **Loki labels**: los streams llevan `compose_service`/`container`, NO `container_name`. Alertas del API: `{compose_service="api"} |= "grafana_alert=1"`.
- **Grafana rules API devuelve títulos, no uids**: `/api/prometheus/grafana/api/v1/rules` indexa por `title` (ej. `ISCM watchdog (always firing)`), no por `uid` (`obs_iscm_watchdog`).
- **Imágenes compose con `${VAR:-img:tag}`**: los validadores deben resolver el default del env-var antes de docker-run/checks de pinning (`image_of` en el script CI).
- **cygpath para docker en Git-Bash**: `docker compose -f` y `--env-file` con rutas `/c/...` fallan (`C:\c\Users`); pasar por `cygpath -m`. Los `-v` de `docker run` sí convierten bien solos.
- **Config validators por imagen** (flags nativos reales): prometheus `promtool check config|web-config`, loki `-verify-config`, tempo `-config.verify=true`, promtail `-check-syntax`, otelcol `validate --config`, blackbox `--config.check`. Todo cableado en `scripts/ci/validate_observability_configs.sh`.
- **`cap_drop: ALL` rompe el bypass DAC de root**: promtail necesita `cap_add: [DAC_OVERRIDE]` para leer docker.sock (`srw-rw----` del daemon, uid 1001 en Docker Desktop). Sin ella: `docker_sd` EACCES → ingest parado (alerta `soar_loki_ingest_stalled` funciona — lo cazó en vivo). Igual para s3-vol2 (`SETUID/GID` por su-exec).
- **`internal: true` en TODAS las redes de un servicio mata `ports:`**: Docker descarta silenciosamente los port-bindings si el contenedor solo está en redes internas (sin gateway no hay DNAT host→contenedor — `NetworkSettings.Ports` queda `{}` mientras `docker ps` y `HostConfig.PortBindings` siguen mostrando el mapping). Por eso existe `publish_net` (no-interna, `enable_ip_masquerade: false` → publica inbound sin reabrir egress NAT en Linux real; en Docker Desktop vpnkit sí NATea, limitación de plataforma). Todo servicio con `ports:` debe unirse a `publish_net` o a otra red no-interna — gate: `test_every_published_service_has_noninternal_net`. Sidecars `network_mode: service:x` (p.ej. `shuffle_backend_tls` que expone :5443 TLS) NO llevan `publish_net` propia — heredan el netns del principal. Tras `docker compose up` parcial, los sidecars pueden quedar en `Created` — arrancarlos con `docker start`.
- **Reglas Loki que consultan loki se auto-matchean**: el propio query queda logueado por loki (`component=querier|frontend` o `caller=metrics|engine|roundtrip.go`/`msg="executing query"`) y contiene la regex → perma-firing. Toda regla con `|~` sobre `compose_service=~".*loki.*"` necesita `!~` excluyendo esos callers (mismo bug que RB-06).
- **Alertas sobre métricas con labels necesitan `sum()`**: `increase(metric[largo])` devuelve una serie por label; `resolved`/`other` valen 0 siempre → `lt 1` perma-true. Usar `sum(increase(...))` (bug real en `obs_alert_channel_silent`).
- **Credenciales OpenSearch siempre con jerarquía `SHUFFLE_OPENSEARCH_*`→`OPENSEARCH_*`**: el contenedor api solo exporta `SHUFFLE_OPENSEARCH_URL/USERNAME/PASSWORD`; código o scripts que lean solo `OPENSEARCH_*` envían requests sin auth → 401 periódicos (caso real: `backfill_node_timings.py` en el loop del GC cada 300s).
- **Compose project = `soar`, nunca `-p soar-ransomware-lab`**: un project name distinto crea un stack paralelo de duplicados (`soar-ransomware-lab_*`) en vez de operar sobre los contenedores vivos `soar_*`.
- **`status` en `workflowexecution-*` es keyword plano**: `term status.keyword` y aggs sobre `.keyword` devuelven vacío **silencioso** (era text+keyword en el índice flat ya eliminado). Patrón canónico: OR-bool `status`/`status.keyword` (`clean_shuffle_executions._status_filter`).
- **Diagnosticar 401s en OpenSearch**: `_cluster/settings` transient con `http.tracer.include:"*"` + `logger.org.opensearch.http.HttpTracer:TRACE` loggea método+URI+IP origen por request; `logger.org.opensearch.security.filter/http/auth:DEBUG` para la cadena de auth. Restaurar con `null` en cada clave.

## Observability stack checklist (GRAF-043)

Al tocar dashboards/alertas/datasources del stack Grafana:

1. **Editar** `infra/docker/compose/logging/*-dashboard.json` y añadir `description` a cada panel nuevo — el bump de `"version"` lo hace el deploy (el provisioner es version-gated).
2. **Queries de logs** deben llevar el filtro de dominio canónico `compose_service!~"loki|grafana.*|prometheus|cadvisor|tempo|otel-collector|promtail"` (o la variable `$service` — no introducir regex duplicadas nuevas).
3. **Deploy canónico**: `make grafana-reload` — epoch-bump + `validate_dashboards.py` (0 violations) + recreate. Equivale a los pasos 3/5 manuales.
4. **Reglas nuevas**: `labels.severity` + `labels.team: soar-ops` + `annotations.runbook` apuntando a `docs/20-observability-runbooks.md`.
5. **E2E**: `pytest tests/e2e/TC-35` (17 tests: render de TODOS los paneles, targets, ES exporter, reglas, anti-self-match, p99, descripciones).
6. **Criterio de panel nuevo** (GRAF-DoD): cada panel debe responder una pregunta operativa concreta — no añadir paneles por volumen.

### SLOs del pipeline (GRAF-061)

| Señal | SLO lab | Alerta asociada |
|-------|---------|-----------------|
| Error log rate (app, dominio filtrado) | < 20 líneas/5m | `soar_high_error_log_rate` |
| DLQ depth | 0 mensajes | `soar_dlq_not_empty` |
| Stream consumer lag | < 50 msgs sostenido | `soar_stream_lag_high` |
| ES cluster health | green | `es_cluster_red` |
| Span latency p99 (spanmetrics) | < 1 s | panel sat-20 (sin alerta: lab) |
| Loki ingest | > 0 con servicios vivos | `soar_loki_ingest_stalled` |

- **FastAPI + `from __future__ import annotations`**: request-body models defined INSIDE route-registration functions become query params (`loc:["query","body"]`). Keep Pydantic models at module level — gated by `test_request_models_are_module_level`.
- **Playwright visual spec**: use `waitUntil:'load'` (never `networkidle` — the console polls every 5s) and wait for `#loginScreen[hidden]` before screenshots. `tour_done` is set in the init script so the guided tour never leaks into baselines. `/auth/verify` is rate-limited (30/min) — burst runs of the spec can show "API degraded" on the login card; wait a minute and re-run only the failed tests.
- **web-management CSP-safe charts**: `script-src 'self'` forbids CDN chart libs — `js/charts.js` renders hand-rolled SVG (sparkline/distBars/scoreHistogram/scoreBreakdown/mitreHeatmap/healthRing). Score-factor strings mix formats: `factor(+60)`, `factor(60)`, `factor +10` — the parser requires parens OR an explicit sign so `T1486` doesn't fake +1486.
- **Frontend asset caching**: fixed-name `js|css` must be `Cache-Control: no-cache` (ETag revalidation) — immutable 1y caching froze the UI at first-seen version and hid new panels. Only images/fonts may stay immutable.
