---
id: DOC-OBSERVABILITY
title: "o"
description: "El laboratorio centraliza logs de todos los contenedores Docker en **Loki** mediante **Promtail**, y los visualiza en **Grafana** (`<https://localhost:8084`>). Además, la API de gestión expone un endpoint WebSocket (`/ws/logs`) para…"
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
related: [DOC-INFRASTRUCTURE, DOC-04-OPERATIONS, DOC-CONFIGURATION, DOC-CONFIGURATION-OPS, DOC-ANNEX-CONFIGURATION, DOC-MANAGEMENT, DOC-BACKUP-RESTORE, DOC-TROUBLESHOOTING]
tags: [explanation, general, operations]
---

## Índice

- [Logging y observabilidad](#logging-y-observabilidad)
  - [1. Resumen](#1-resumen)
  - [2. Stack de logging centralizado](#2-stack-de-logging-centralizado)
  - [3. Configuración de Promtail](#3-configuración-de-promtail)
  - [4. Grafana y dashboards](#4-grafana-y-dashboards)
  - [5. KPIs y fuente de verdad de métricas](#5-kpis-y-fuente-de-verdad-de-métricas)
  - [6. WebSockets de la API](#6-websockets-de-la-api)
  - [Autenticación, acceso y reconexión](#autenticación-acceso-y-reconexión)
  - [7. Visualizaciones reproducibles](#7-visualizaciones-reproducibles)
  - [Grafana — dashboard KPI](#grafana--dashboard-kpi)
  - [Grafana — logs con Loki](#grafana--logs-con-loki)
  - [Elasticsearch — verificar métricas directamente](#elasticsearch--verificar-métricas-directamente)
  - [CSV offline](#csv-offline)
  - [8. Diagnóstico](#8-diagnóstico)
  - [9. Referencias](#9-referencias)
- [Network watcher](#network-watcher)
  - [1. Resumen](#1-resumen-1)
  - [2. Arquitectura y funcionamiento](#2-arquitectura-y-funcionamiento)
  - [3. Configuración](#3-configuración)
  - [4. Healthcheck y endpoints](#4-healthcheck-y-endpoints)
  - [5. Logs y diagnóstico](#5-logs-y-diagnóstico)
  - [6. Recuperación manual](#6-recuperación-manual)
  - [7. Referencias](#7-referencias)
- [Quality checks](#quality-checks)
  - [Quick start](#quick-start)
  - [Generating coverage data](#generating-coverage-data)
  - [Structure](#structure)
  - [Metrics measured](#metrics-measured)
  - [Quality score](#quality-score)
  - [Running checks as pytest tests](#running-checks-as-pytest-tests)
  - [Test descriptions](#test-descriptions)
  - [Thresholds](#thresholds)
  - [Reports](#reports)
  - [CI/CD integration](#cicd-integration)
  - [Tools used](#tools-used)

## Logging y observabilidad

### 1. Resumen

El laboratorio centraliza logs de todos los contenedores Docker en **Loki** mediante **Promtail**, y los visualiza en **Grafana** (`<https://localhost:8084`>). Además, la API de gestión expone un endpoint WebSocket (`/ws/logs`) para streaming de logs en tiempo real.

---

### 2. Stack de logging centralizado

Servicios definidos en `infra/docker/compose/logging/docker-compose.logging.yml`:

| Servicio | Imagen | Puerto host | Redes | Función |
| ---------- | -------- | ------------- | ------- | --------- |
| Promtail | `grafana/promtail:2.9.9` | — | `soar_net`, `logging_net` | Descubre contenedores Docker y envía logs a Loki |
| Loki | `grafana/loki:2.9.10` | — | `logging_net` | Almacena y consulta logs |
| Grafana | `grafana/grafana:10.3.4` | `${GRAFANA_PORT:-8084}:3000` | `logging_net`, `soar_net` | Visualización de logs y KPIs |
| Grafana DB | `postgres:14-alpine` | — | `logging_net` | Base de datos de Grafana |

Levantar el stack:

```bash
make up
# o
docker compose -f infra/docker/compose/logging/docker-compose.logging.yml up -d
```

> **Nota:** Loki es una imagen mínima que no incluye `wget`, `curl` ni `bash`. No se le configura healthcheck ni se monta configuración externa: usa la configuración por defecto de la imagen.

---

### 3. Configuración de Promtail

Promtail se configura mediante un volume mount desde `runtime/config/promtail-config.yml` (generado por `scripts/setup/render_configs.py` desde `infra/docker/config/templates/promtail-config.yml.template`):

- Template origen: `infra/docker/config/templates/promtail-config.yml.template`
- Destino renderizado: `runtime/config/promtail-config.yml`
- Destino en el contenedor: `/etc/promtail/config.yml`

Promtail monta el socket Docker para descubrir dinámicamente los contenedores:

```yaml
volumes:
  - /var/run/docker.sock:/var/run/docker.sock:ro
```

```bash
# Ver logs de Promtail
docker logs -f soar_promtail
```

---

### 4. Grafana y dashboards

- URL: `<https://localhost:8084`>
- Credenciales por defecto: `admin` / `${GRAFANA_ADMIN_PASSWORD}` (sobrescribir en `.env.full`).
- Data source Elasticsearch se provisiona automáticamente en `/etc/grafana/provisioning/datasources/grafana-datasources.yml`.
- Dashboards provisionados desde `/etc/grafana/provisioning/dashboards/grafana-kpi-dashboard.yml`.

La contraseña del data source de Elasticsearch debe coincidir con `ELASTIC_PASSWORD` definido en `.env.full`.

```bash
# Probar datasource
curl -u admin:${GRAFANA_ADMIN_PASSWORD} <https://localhost:8084/api/datasources>
```

---

### 5. KPIs y fuente de verdad de métricas

Los indicadores del laboratorio fluyen de los siguientes componentes:

- **Generación**: `src/soar_lab/application/use_cases/analytics_service.py` y `src/soar_lab/domain/services/kpi_analyzer.py` calculan MTTR, detecciones y percentiles P50/P90 a partir de alertas y resultados de tests.
- **Persistencia primaria**: índice `soar-metrics` en Elasticsearch. Mapping:
  - `mttr_seconds` → `float`
  - `@timestamp` → `date`
  - `detected`, `contained`, `severity`, `test_id`, etc.
- **Inicialización**: `scripts/setup/init_shuffle_webhook.py` crea el índice con el mapping correcto si no existe.
- **Exportación CSV**: `runtime/results/kpis.csv` generado por `AnalyticsService`; útil para análisis offline y para el TFM.
- **Visualización**: dashboard de Grafana `kpi-dashboard.json` consulta `soar-metrics` (`${DS_ELASTICSEARCH}`) y muestra MTTR, volumen de alertas y cumplimiento de umbrales.
- **Umbrales actuales**: p50 ≤ 120 s, p90 ≤ 180 s para el playbook E2E.
- **Fuente de verdad**: en caso de discrepancia, prevalece el **índice `soar-metrics` en Elasticsearch**; el CSV y Grafana son vistas derivadas.

### 6. WebSockets de la API

```javascript
const socket = new WebSocket('ws://localhost:8000/ws/logs');
socket.onmessage = (event) => {
 const logEntry = JSON.parse(event.data);
 console.log(logEntry);
};
```

Si el `log_reader` no está disponible, el endpoint envía entradas simuladas cada segundo.

### Autenticación, acceso y reconexión

- El endpoint no requiere token en la apertura del socket en la implementación actual; se asume que la API está protegida por la red interna o por Nginx.
- URLs correctas:
  - Directo: `ws://localhost:8000/ws/logs`
  - Vía Nginx: `wss://soar.local/api/ws/logs` (Nginx añade `Upgrade` y `Connection`).
- Si se usa `<https://soar.local`>, `script.js` cambia a `wss:` y usa `soar.local` como host. Si se accede directo a `<http://localhost:8000`>, usa `ws:`.
- El SPA `web-management` no implementa reconexión automática. Si el socket se cierra, el usuario debe volver a pulsar *Start Live Logs*; alternativamente se puede recargar la página.
- En producción se recomienda implementar: validación de `Origin`, límite de conexiones por IP, autenticación en el handshake y reconexión con backoff exponencial.

---

### 7. Visualizaciones reproducibles

Para reproducir las visualizaciones principales sin depender de capturas de pantalla:

### Grafana — dashboard KPI

1. Acceder a `<https://localhost:8084`>.
2. Seleccionar el dashboard provisionado `SOAR Ransomware KPI`.
3. El panel *MTTR* usa la consulta ES:
 ```json
 {"query":{"match_all":{}},"aggs":{"avg_mttr":{"avg":{"field":"mttr_seconds"}}}}
 ```
4. El panel *Alertas por día* agrupa `@timestamp` y `severity`.
5. Los umbrales visualizados son `P50 ≤ 120 s` y `P90 ≤ 180 s`.

### Grafana — logs con Loki

1. Crear un panel con datasource Loki.
2. Ejemplo de consulta LogQL para ver logs de la API:
 ```logql
 {container_name="/soar_api"}
 ```
3. Filtrar por nivel:
 ```logql
 {container_name="/soar_api"} |= "ERROR"
 ```

### Elasticsearch — verificar métricas directamente

```bash
# Número de documentos en soar-metrics
curl -s -u "elastic:${ELASTIC_PASSWORD}" \
 "<http://localhost:8200/soar-metrics/_count">

# Promedio de mttr_seconds
curl -s -u "elastic:${ELASTIC_PASSWORD}" \
 -H "Content-Type: application/json" \
 -X POST "<http://localhost:8200/soar-metrics/_search?size=0"> \
 -d '{"aggs":{"avg_mttr":{"avg":{"field":"mttr_seconds"}}}}'
```

### CSV offline

El archivo `runtime/results/kpis.csv` se regenera al ejecutar tests de rendimiento o análisis y puede importarse en cualquier hoja de cálculo.

---

### 8. Diagnóstico

| Síntoma | Causa probable | Solución |
| --------- | ---------------- | ---------- |
| Grafana no muestra datos de Elasticsearch | Contraseña del data source no coincide con `ELASTIC_PASSWORD` | Revisar `ELASTIC_PASSWORD` en `.env.full`, regenerar con `make generate-secrets` y reiniciar Grafana |
| Grafana no resuelve `elasticsearch` | Grafana solo está en `logging_net` | Verifica que `docker-compose.logging.yml` incluya `soar_net` en el servicio `grafana` |
| Promtail no envía logs | No puede leer el socket Docker | Verifica que el volumen `/var/run/docker.sock` esté montado y Promtail tenga permisos |
| WebSocket se desconecta inmediatamente | `connection_manager` no inyectado en el app state | Reinicia el contenedor `soar_api` |

Comandos útiles:

```bash
# Logs de todos los servicios SOAR filtrados por contenedor en Loki
open <https://localhost:8084/explore?orgId=1&left=%7B%22datasource%22:%22loki%22%7D>

# Logs de un contenedor específico
docker logs -f soar_shuffle_backend

# Estado del stack de logging
docker compose -f infra/docker/compose/logging/docker-compose.logging.yml ps
```

---

### 9. Referencias

- `../infra/docker/compose/logging/docker-compose.logging.yml`
- `../infra/docker/config/templates/promtail-config.yml.template` (template; renderizado a `runtime/config/promtail-config.yml` por `scripts/setup/render_configs.py`)
- `../infra/docker/config/templates/grafana-datasources.yml.template` (template; renderizado a `runtime/config/grafana-datasources.yml` por `scripts/setup/render_configs.py`)
- `../src/soar_lab/infrastructure/websocket_manager.py`
- `../src/soar_lab/interfaces/api/main.py`

## Network watcher

### 1. Resumen

El `network-watcher` es un contenedor auxiliar que conecta automáticamente los workers y contenedores de aplicaciones de Shuffle a la red Docker `soar_net`. Esto permite que los pasos de los workflows resuelvan los nombres internos de los servicios SOAR (`shuffle-backend`, `elasticsearch`, `thehive`, `misp`, etc.).

---

### 2. Arquitectura y funcionamiento

El watcher escucha eventos Docker `container create` y `container start`, filtra los contenedores cuyo nombre comienza por `worker-`, `HTTP_` o contiene `_act_`, y realiza tres acciones:

1. **Conecta el contenedor a `soar_net`** (salvo que use `network_mode: container:...`).
2. **Inyecta entradas `/etc/hosts`** con las IPs reales de `shuffle-backend`, `elasticsearch`, `thehive` y `misp`.
3. **Reescribe `/etc/resolv.conf`** para usar el resolver embebido de Docker (`127.0.0.11`).
4. (Opcional) **Configura un forward de socket Docker** mediante `socat` para que los workers puedan arrancar contenedores de apps si es necesario.

Código fuente: `src/soar_lab/infrastructure/network_watcher/network_watcher.py`

Definición en Compose: `infra/docker/compose/docker-compose.core.yml`

| Parámetro | Valor por defecto | Descripción |
| ----------- | ------------------- | ------------- |
| Puerto host | `${NETWORK_WATCHER_PORT:-15130}` | Mapeado a `8080` del contenedor |
| Red | `soar_net` | Red objetivo a la que conectar workers |
| `INJECT_HOSTS` | `shuffle-backend,elasticsearch,thehive,misp` | Hosts inyectados en `/etc/hosts` |
| `DOCKER_PROXY_HOST` | `host.docker.internal` | Destino del forward del socket Docker |
| `DOCKER_PROXY_PORT` | `2375` | Puerto del proxy TCP Docker |

---

### 3. Configuración

El servicio se levanta como parte del stack core:

```bash
make up
# o manualmente
docker compose -f infra/docker/compose/docker-compose.core.yml up -d network-watcher
```

Compose monta el socket Docker en modo solo lectura:

```yaml
volumes:
  - /var/run/docker.sock:/var/run/docker.sock:ro
```

> El watcher no puede ver la red desde fuera del host sin acceso al socket Docker.

---

### 4. Healthcheck y endpoints

El contenedor expone un servidor HTTP en `0.0.0.0:8080` con dos endpoints:

- `GET /health` → `{"status": "ok", "network": "soar_net"}` (o `503` si la red no existe).
- `GET /api/connections?limit=100&ip=x.x.x.x` → lista de contenedores conectados a `soar_net`.
- `GET /api/connections/<id>` → detalle de una conexión.

Desde el host:

```bash
curl <http://localhost:15130/health>
curl "<http://localhost:15130/api/connections?limit=10">
```

---

### 5. Logs y diagnóstico

```bash
docker logs -f soar_network_watcher
```

Mensajes esperados:

```text
[watcher] Watching -> soar_net
[watcher] +net worker_... -> soar_net
[watcher] hosts injected into worker_...: ['shuffle-backend', 'elasticsearch', 'thehive', 'misp']
[watcher] resolv.conf fixed in worker_...
```

Síntomas de fallo:

- `docker.errors.NotFound: network soar_net` → no se creó la red; ejecuta `make up` o `docker network create soar_net`.
- `no IPs found for hosts injection` → los contenedores de destino no están en `soar_net`; revisa el estado de `thehive`, `misp`, etc.
- `socat binary not found` → la imagen base del watcher no incluye `socat`; el forward del socket se omite.

---

### 6. Recuperación manual

Si un worker de Shuffle no puede resolver `shuffle-backend` o `elasticsearch`:

```bash
# 1. Verificar que el watcher está corriendo
docker ps --filter name=soar_network_watcher

# 2. Reiniciar el watcher
docker restart soar_network_watcher

# 3. Forzar reconexión de un worker
WORKER_ID=$(docker ps -q --filter name=worker- | head -1)
docker network connect soar_net $WORKER_ID
docker restart $WORKER_ID

# 4. Inyectar hosts manualmente
docker exec -u root $WORKER_ID sh -c 'echo "$(getent hosts soar_shuffle_backend | awk "{print \$1}") shuffle-backend" >> /etc/hosts'
```

Si la red se ha perdido, recrear el stack completo es la opción más segura:

```bash
make down
make up
```

---

### 7. Referencias

- `../src/soar_lab/infrastructure/network_watcher/network_watcher.py`
- `../infra/docker/compose/docker-compose.core.yml`
- [Tabla de puertos y URLs](infrastructure.md#puertos-de-acceso)

## Quality checks

This directory centralizes all code quality checks, metrics, thresholds, and reports
for the SOAR Ransomware Lab project.

### Quick start

```bash
# Run all quality checks (fast + slow)
python scripts/quality/run_quality_checks.py

# Run only fast checks (skip mutation, pylint, mypy, coverage)
python scripts/quality/run_quality_checks.py --report-only

# Analyze a single file
python scripts/quality/run_quality_checks.py --file src/soar_lab/domain/services/kpi_analyzer.py

# Run only one category
python scripts/quality/run_quality_checks.py --only complexity
python scripts/quality/run_quality_checks.py --only security
python scripts/quality/run_quality_checks.py --only coverage
python scripts/quality/run_quality_checks.py --only typing

# Write reports to a custom directory
python scripts/quality/run_quality_checks.py --output-dir reports/quality
```

### Generating coverage data

Coverage requires a `coverage.xml` file. Generate it by running the unit tests with coverage:

```bash
# Run unit tests with coverage (generates reports/coverage/coverage.xml)
python -m pytest tests/ -m "unit" --cov=src/soar_lab --cov-report=xml:reports/coverage/coverage.xml

# Then run quality checks — coverage will be picked up automatically
python scripts/quality/run_quality_checks.py
```

Without coverage data, the coverage category shows "Not measured" and does not
contribute to the score (its 20% weight is lost, capping the maximum score at 80).

### Structure

```text
tests/quality/               # pytest test files for each quality dimension
├── test_architecture_rules.py # Hexagonal architecture (AST-based)
├── test_complexity_project.py # Cyclomatic complexity (radon cc)
├── test_coverage_quality.py   # Test coverage (coverage.py XML)
├── test_dead_code.py          # Dead code detection (vulture)
├── test_dependencies.py       # Layer rules + circular imports (AST)
├── test_dependency_security.py # Dependency vulnerabilities (pip-audit)
├── test_docstring_coverage.py # Docstring coverage (interrogate)
├── test_halstead_metrics.py   # Halstead metrics (radon hal)
├── test_maintainability.py    # Maintainability Index (radon mi)
├── test_mutation_quality.py   # Mutation testing (mutmut)
├── test_quality_score.py      # Score calculation unit tests
├── test_security.py           # Security analysis (bandit)
├── test_style_quality.py      # Linting (ruff)
└── test_type_quality.py       # Static typing (mypy)

scripts/quality/              # Parsers and tools for each quality tool
├── parse_radon.py             # cc, mi, hal, raw
├── parse_ruff.py              # linting + format
├── parse_bandit.py            # security
├── parse_vulture.py           # dead code
├── parse_pylint.py            # deep analysis
├── parse_coverage.py          # coverage XML
├── parse_mutmut.py            # mutation testing
├── calculate_quality_score.py # score 0-100 weighted
└── generate_report.py         # JSON + Markdown generation

reports/quality/              # Generated reports (JSON + Markdown, gitignored)
├── quality-summary.md         # Human-readable summary (all 15 categories)
├── quality-summary.json       # Machine-readable JSON with all metrics
├── complexity-report.json     # Detailed complexity data
├── maintainability-report.json # Detailed maintainability data
├── security-report.json       # Bandit security findings
├── dependency-audit.json      # pip-audit vulnerabilities
└── architecture-report.json   # import-linter violations
```

### Metrics measured

| Category | Tool | What it measures | Scored? |
| ---------- | ------ | ----------------- | --------- |
| Complexity | radon cc | Cyclomatic complexity per function/file/project | Yes (15%) |
| Maintainability | radon mi | Maintainability Index per file | Yes (20%) |
| Coverage | coverage.py | Line and branch coverage | Yes (20%) |
| Linting | ruff | Style, imports, bug prevention | Yes (15%) |
| Typing | mypy | Static type errors | Yes (10%) |
| Security | bandit | Security issues in source code | Yes (10%) |
| Documentation | interrogate | Docstring coverage | Yes (5%) |
| Architecture | import-linter + AST | Layer violations, circular deps | Yes (5%) |
| Halstead | radon hal | Volume, difficulty, effort, estimated bugs | No |
| Raw metrics | radon raw | LOC, LLOC, SLOC, comment ratio | No |
| Mutation | mutmut | Mutation score (test quality) | No |
| Deep analysis | pylint | Code smells, refactors, conventions | No |
| Dead code | vulture | Unused code, unreachable code | No |
| Dependencies | pip-audit | Vulnerable dependencies | No |
| Secrets | detect-secrets | Hardcoded secrets/credentials | No |

> **Note on mutation testing**: mutmut requires Linux (uses `fork`). On Windows,
> run it inside the Docker container with `make mutation` (requires `make up` first).
> Estimated time: 60-180 min. Results are written to `reports/mutmut/`.

### Quality score

The runner calculates a global score (0-100) from 8 of the 15 measured categories.
The remaining 7 (halstead, raw, mutation, pylint, dead_code, dependency_audit, secrets)
are measured and reported but do not contribute to the weighted score.

The weighting of the 8 scored categories:

| Category | Weight |
| ---------- | -------- |
| Maintainability | 20% |
| Coverage | 20% |
| Complexity | 15% |
| Linting | 15% |
| Typing | 10% |
| Security | 10% |
| Documentation | 5% |
| Architecture | 5% |

Classification:

| Score | Status |
| ------- | -------- |
| 90-100 | Excellent |
| 80-89 | Good |
| 70-79 | Acceptable |
| 60-69 | Medium risk |
| 50-59 | High risk |
| 0-49 | Critical |

### Running checks as pytest tests

Each quality dimension has a pytest test file in `tests/quality/`.
The tests provide more granular checks than the runner and can be run individually:

```bash
# Run all quality tests
pytest tests/quality/ -v

# Run only complexity tests
pytest tests/quality/test_complexity_project.py -v

# Run with the quality marker
pytest -m quality -v

# Run a specific test class
pytest tests/quality/test_security.py::TestSecurity -v
```

### Test descriptions

| Test file | Tests | What it checks |
| ----------- | ------- | --------------- |
| `test_architecture_rules.py` | 1 | Domain layer must not import infrastructure/interfaces |
| `test_complexity_project.py` | 6 | No function > max complexity, no D/E/F grades, avg below threshold, top 10, per-file avg |
| `test_coverage_quality.py` | 4 | XML exists, global coverage >= threshold, worst files, files below 75% |
| `test_dead_code.py` | 2 | No high-confidence dead code, report all items |
| `test_dependencies.py` | 6 | import-linter, domain→infra, domain→interfaces, app→interfaces, app→infra, circular imports |
| `test_dependency_security.py` | 4 | No critical vulns, grouped by package, fix availability, count below threshold |
| `test_docstring_coverage.py` | 3 | Coverage >= 80%, missing docstrings reported, valid summary |
| `test_halstead_metrics.py` | 3 | Metrics collected, totals positive, top 10 by effort |
| `test_maintainability.py` | 3 | Files above min MI, avg above threshold, worst 10 |
| `test_mutation_quality.py` | 4 | mutmut installed, configured, score >= threshold, status report |
| `test_quality_score.py` | 3 | Score with good/bad metrics, weights sum to 1.0 |
| `test_security.py` | 3 | No HIGH severity, issues reported, B105 hardcoded passwords |
| `test_style_quality.py` | 6 | No ruff errors, by rule, by file, format check, no unused imports, no undefined names |
| `test_type_quality.py` | 4 | mypy count below threshold, by type, by file, undefined names |

### Thresholds

Thresholds are configurable via YAML files in `scripts/quality/thresholds/`:

| File | Key thresholds |
| ------ | --------------- |
| `complexity_thresholds.yaml` | max_complexity_per_function: 20, fail_grades: [D,E,F] |
| `coverage_thresholds.yaml` | min_global_coverage: 85, min_file_coverage: 75, min_critical_module_coverage: 90 |
| `maintainability_thresholds.yaml` | min_mi_per_file: 50, min_mi_global: 65 |
| `mutation_thresholds.yaml` | min_mutation_score_global: 70, min_mutation_score_critical: 80 |
| `security_thresholds.yaml` | fail_bandit_severity: [HIGH], fail_on_secrets: true, allowed_bandit_skips: [B404, B603] |
| `documentation_thresholds.yaml` | min_docstring_coverage_global: 80, min_docstring_coverage_public: 90 |

To tighten or relax a threshold, edit the corresponding YAML file.

### Reports

After running `run_quality_checks.py`, reports are generated in `reports/quality/`:

| Report | Format | Content |
| -------- | -------- | --------- |
| `quality-summary.md` | Markdown | Human-readable summary with all 15 categories, tables, and recommendations |
| `quality-summary.json` | JSON | Machine-readable with all metrics and score |
| `complexity-report.json` | JSON | Grade distribution, hotspots, per-file data |
| `maintainability-report.json` | JSON | MI per file, worst files, aggregate stats |
| `security-report.json` | JSON | Bandit issues with severity, confidence, location |
| `dependency-audit.json` | JSON | pip-audit vulnerabilities with fix versions |
| `architecture-report.json` | JSON | import-linter violations and output |

The Markdown report includes:
- Global score with status per category (Excellent/Good/Acceptable/Critical)
- Top 10 most complex functions with line numbers and grades
- Top 10 least maintainable files with MI scores
- Coverage with worst files and line counts
- Security issues detail (ID, severity, confidence, file, line)
- Dead code items with confidence levels
- Vulnerable packages grouped by package with fix versions
- Pylint score, top modules, most frequent issue types, top errors/warnings
- Halstead metrics (volume, difficulty, effort, estimated bugs)
- Raw code metrics (LOC, LLOC, SLOC, comment ratio)
- Actionable recommendations derived from actual metrics

### CI/CD integration

The runner exits with code 0 if score >= 70, 1 otherwise. Add to CI:

```yaml
- name: Run tests with coverage
  run: pytest tests/ -m "unit" --cov=src/soar_lab --cov-report=xml:reports/coverage/coverage.xml

- name: Quality checks
  run: python scripts/quality/run_quality_checks.py
```

For fast checks only (no coverage, mypy, pylint, mutation):

```yaml
- name: Quality checks (fast)
  run: python scripts/quality/run_quality_checks.py --report-only
```

### Tools used

| Tool | Purpose |
| ------ | --------- |
| [radon](https://radon.readthedocs.io/) | Complexity, MI, Halstead, raw metrics |
| [ruff](https://docs.astral.sh/ruff/) | Linting and formatting |
| [pylint](https://pylint.readthedocs.io/) | Deep code analysis |
| [mypy](https://mypy.readthedocs.io/) | Static type checking |
| [coverage.py](https://coverage.readthedocs.io/) | Test coverage |
| [mutmut](https://mutmut.readthedocs.io/) | Mutation testing |
| [interrogate](https://interrogate.readthedocs.io/) | Docstring coverage |
| [vulture](https://github.com/jendrikseipp/vulture) | Dead code detection |
| [bandit](https://bandit.readthedocs.io/) | Security analysis |
| [pip-audit](https://github.com/pypa/pip-audit) | Dependency vulnerabilities |
| [import-linter](https://import-linter.readthedocs.io/) | Architecture rules |
| [detect-secrets](https://github.com/Yelp/detect-secrets) | Secret detection |