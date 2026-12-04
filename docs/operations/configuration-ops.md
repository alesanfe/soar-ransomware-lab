---
id: DOC-CONFIGURATION-OPS
title: "Configuration — operational reference, env files & ports"
description: "Extraído de `operations/configuration.md` (cola del documento). Índice en `configuration.md`."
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
related: [DOC-01-GETTING-STARTED, DOC-02-ARCHITECTURE, DOC-04-OPERATIONS, DOC-CONFIGURATION, DOC-ANNEX-CONFIGURATION, DOC-INFRASTRUCTURE, DOC-MANAGEMENT, DOC-BACKUP-RESTORE]
tags: [explanation, general, operations]
---

## Índice

- [Archivos de entorno y sincronía de credenciales](#archivos-de-entorno-y-sincronía-de-credenciales)
- [Scripts de automatización](#scripts-de-automatización)
- [Arquitectura de integraciones](#arquitectura-de-integraciones)
- [Validación de tests](#validación-de-tests)
- [Checklist de verificación post-`make up`](#checklist-de-verificación-post-make-up)
- [Directorio de trabajo y contexto Docker](#directorio-de-trabajo-y-contexto-docker)
- [Herramientas de calidad y CI](#herramientas-de-calidad-y-ci)
- [Troubleshooting](#troubleshooting)
- [Workers no se conectan a soar_net](#workers-no-se-conectan-a-soar_net)
- [App TheHive no funciona](#app-thehive-no-funciona)
- [Workflow se queda en "Step is still running"](#workflow-se-queda-en-step-is-still-running)
- [Mantenimiento](#mantenimiento)
- [Backups](#backups)
  - [Crear un backup](#crear-un-backup)
  - [Listar backups](#listar-backups)
  - [Restaurar un backup](#restaurar-un-backup)
  - [Consideraciones de persistencia](#consideraciones-de-persistencia)
- [Actualizaciones](#actualizaciones)
- [Monitoreo](#monitoreo)
- [Puertos y URLs](#puertos-y-urls)
  - [1. Resumen](#1-resumen)
  - [2. Tabla de servicios](#2-tabla-de-servicios)
  - [3. Endpoints de la Lab API](#3-endpoints-de-la-lab-api)
  - [4. Notas de acceso](#4-notas-de-acceso)
  - [5. Validación rápida](#5-validación-rápida)
  - [6. Referencias](#6-referencias)

## Archivos de entorno y sincronía de credenciales

| Archivo | Propósito | ¿Se versiona? | Notas |
| --------- | ----------- | --------------- | ------- |
| `.env.example` | Plantilla con marcadores y valores por defecto saneados | Sí | No contiene secretos reales; se usa como base para `make generate-secrets`. |
| `.env.full` | Archivo efectivo de configuración del stack | No (`.gitignore`) | Generado con `make generate-secrets`. Los comandos `docker compose` manuales lo cargan con `--env-file .env.full`. |
| `.env` | Copia local generada por `make up` desde `.env.full` | No (`.gitignore`) | El Makefile usa `--env-file .env` (no `.env.full` directamente). Se genera en el paso [3/19] del `make up` con paths absolutos resueltos. |
| `docker/.env` | **No se usa** en el proyecto | Depende | Si existiera, podría ser leído por `docker compose` al ejecutarse sin `--env-file`. Los ejemplos manuales incluyen siempre `--env-file .env.full` para evitar confusiones. |

**Sincronía de la API key de Shuffle:**

- `init_shuffle_webhook.py` crea el usuario admin y la API key de Shuffle y la indexa en OpenSearch (`users_<org>`).
- Tras `make reset` se genera una nueva API key, por lo que `SHUFFLE_DEFAULT_APIKEY` de `.env.full` puede quedar desactualizada.
- El `ShuffleClient` implementa `_fetch_real_apikey` para leer la clave actual desde OpenSearch en runtime (self-heal).
- Para evitar inconsistencias, se recomienda actualizar `SHUFFLE_DEFAULT_APIKEY` en `.env.full` tras cada `make reset` (o verificar que los tests usan el self-heal).
- El archivo `reports/validation/results/webhook_info.json` generado por `init_shuffle_webhook.py` contiene:
  - `webhook_url`: URL interna Docker (`<http://shuffle-backend:5001/api/v1/hooks/...`>) para uso desde contenedores.
  - `webhook_url_host`: URL accesible desde el host (`<http://localhost:5001/api/v1/hooks/...`>) para pruebas manuales externas.

## Scripts de automatización

Los scripts de inicialización y workflow están en:

- `scripts/setup/` — inicialización de secretos, certificados, servicios y webhooks.
- `scripts/maintenance/` — limpieza y mantenimiento de ejecuciones de Shuffle.

Scripts principales:

- `scripts/setup/generate_secrets.py` — Genera contraseñas y tokens.
- `scripts/setup/init_shuffle_webhook.py` — Crea/actualiza el workflow de ransomware y el webhook.
- `scripts/setup/init_thehive.py` — Inicializa índices y usuario admin de TheHive.
- `scripts/setup/reset_cortex.py` — Reinicia índice y admin de Cortex.
- `scripts/setup/preserve_credentials.py` / `restore_credentials.py` — Guardan/restauran credenciales tras `make reset`.
- `scripts/maintenance/clean_shuffle_executions.py` — Limpia ejecuciones stale de Shuffle.

> Muchos scripts de inicialización se ejecutan automáticamente durante `make up`; solo es necesario ejecutarlos manualmente
> para recuperación o diagnóstico.

## Arquitectura de integraciones

**Flujo de Trabajo Típico:**

```text
 (SIEM) → Shuffle (SOAR) → TheHive (Case Management)
 ↓
 Cortex (Analysis)
 ↓
 MISP (Threat Intelligence)
 ↓
 Elasticsearch (Logging)
```

**Ejemplo de Workflow de Respuesta a Ransomware:**

```text
[Trigger] Webhook
 ↓
[Action] Consultar MISP para verificar reputación de IP/hash
 ↓
[Condition] Si es malicioso:
 ↓
[Action] Analizar con VirusTotal (Cortex)
 ↓
[Action] Crear caso en TheHive
 ↓
[Action] Indexar en Elasticsearch
 ↓
[Action] Notificar analistas por email
```

**Integraciones Configuradas:**

1. **SIEM → Shuffle**: Webhook para alertas de seguridad en tiempo real
2. **Shuffle → MISP**: Consulta de IoCs para enriquecimiento de amenazas
3. **Shuffle → Cortex**: Análisis de malware y observables
4. **Shuffle → TheHive**: Creación de casos y alertas
5. **TheHive → Shuffle**: Notificaciones de eventos vía webhook
6. **Shuffle → Elasticsearch**: Indexación de incidentes para análisis

**Estado Actual de Integraciones:**

| Integración | Componentes | Modo | Estado | Notas |
| --- | --- | --- | --- | --- |
| Shuffle → TheHive | Shuffle workflow, TheHive API | Creación/actualización de casos | **Implementada** | `THEHIVE_API_KEY` en `.env.full`; app descargada en Shuffle |
| Shuffle → Cortex | Shuffle workflow, Cortex API | Ejecución de analyzers | **Implementada** | `CORTEX_API_KEY`; analyzers con API key externa son opcionales |
| Shuffle → MISP | Shuffle workflow, MISP API | Enriquecimiento y registro de IoCs | **Implementada** | `MISP_API_KEY`; sincronización bidireccional puede requerir ajuste manual |
| Shuffle → Elasticsearch | Shuffle workflow, ES API | Indexado de métricas e incidentes | **Implementada** | Índice `soar-metrics` |
| TheHive → Shuffle | TheHive webhook a Shuffle | Notificación de eventos de caso | **Implementada** | Configurar webhook en `application.conf` / UI |
| Lab API → Elasticsearch / TheHive / Cortex / MISP | API endpoints, clientes Python | Consulta de estado y KPIs | **Implementada** | Clientes en `src/soar_lab/infrastructure/integrations/` |
| Contención de endpoints | Shuffle workflow, scripts `notify.sh` | Simulada | **Simulada** | No hay agente EDR real; se registran notificaciones y métricas |
| MFA / SSO | Keycloak + oauth2-proxy (overlay opt-in) | Web-management y Shuffle tras proxy OIDC | **Implementada (opt-in)** | `docker-compose.sso.yml` — ver §7.9; la API sigue usando JWT HS256 |
| WAF / mTLS / segmentación real | Nginx | No operativo | **Planificado / No verificado** | Nginx es proxy inverso con certificado autofirmado |
| Alta disponibilidad | Docker Compose | No operativo | **Planificado** | Despliegue single-host |

## Validación de tests

**Requisitos:**

- Python `>=3.11` (`pyproject.toml` declara `requires-python = ">=3.11"`).
- pytest con los extras de test (`pip install -e ".[test]"` o `make deps-test`).

**Recolectar casos sin ejecutarlos:**

```bash
python -m pytest --collect-only -q
```

Salida típica (2026-08-21, Windows, Python 3.11.9, pytest 9.0.3):

```text
6481 items / 677 deselected / 5804 selected
```

**Conteos separados:**

- `collected`: total de ítems de prueba encontrados (incluye parametrizaciones).
- `deselected`: ítems filtrados por `-m` (por ejemplo, marcador `slow`).
- `selected`: ítems que finalmente ejecutará pytest.
- `skipped`: pruebas que llaman a `pytest.skip` en runtime por falta de requisitos (Docker, servicios externos, variables no configuradas, ejecución dentro del contenedor).
- `xfail`: fallos esperados; no se usan masivamente en el repo actual pero pueden aparecer en pruebas experimentales.

**Comandos útiles:**

```bash
# Saltar tests lentos
python -m pytest -m "not slow"

# Solo tests que requieren Docker
python -m pytest -m requires_docker

# Solo tests que requieren servicios externos
python -m pytest -m requires_external

# Ejecutar suite completa con cobertura
make test-coverage
```

**Notas sobre plataforma:**

- En Windows ejecutar E2E e integración con Docker Desktop activo y el repo disponible (sin WSL bind mounts problemáticos).
- Algunos tests de Docker se saltan si no se detecta `/var/run/docker.sock` o si se ejecutan dentro del contenedor `soar_api` sin acceso al repo.
- Los conteos exactos dependen del entorno y del estado de `tests/baseline/tests_inventory.json`.

## Checklist de verificación post-`make up`

Tras ejecutar `make up` (o el equivalente `docker compose -f ... up -d`), desde la raíz del repositorio:

1. **Estado de los contenedores**
 ```bash
 docker compose ps
 ```
 Todos los servicios deben mostrar `healthy` o `up` (sin `unhealthy`).

2. **Healthcheck de Nginx**
 ```bash
 curl -k -I <https://soar.local/nginx-health>
 ```
 Debe devolver `HTTP/2 200` o `200 OK`.

3. **Healthcheck de la Lab API**
 ```bash
 curl -sf <http://localhost:8000/health> | python -m json.tool
 ```

4. **Grafana**
 ```bash
 curl -sf <https://localhost:8084/api/health>
 ```

5. **Network Watcher**
 ```bash
 curl -sf <http://localhost:15130/health>
 ```

6. **Logs de inicialización**
 ```bash
 docker logs -f --tail 100 soar_api
 ```
 Buscar mensajes de "Application startup complete" y ausencia de errores de conexión a Elasticsearch o Redis.

7. **Credenciales generadas**
 Verificar que `.env.full` no contiene placeholders `CHANGEME`/`CHANGE_ME` tras `make generate-secrets`:
 ```bash
 grep -iE "CHANGEME|CHANGE_ME|123456|admin/admin" .env.full || echo "OK"
 ```

8. **Acceso a Shuffle UI**
  - URL: `<http://localhost:8081`>
  - Usuario: `${SHUFFLE_DEFAULT_USERNAME:-admin}`
  - Contraseña: `${SHUFFLE_DEFAULT_PASSWORD}` (valor de `.env.full`)

9. **Prueba end-to-end mínima**
 ```bash
 python -m pytest tests/e2e/TC-01 -v
 ```
 (requiere Docker y los servicios levantados).

## Directorio de trabajo y contexto Docker

- **Raíz del repositorio**: `make up`, `make generate-secrets`, `make test-all` y `docker compose ...` deben ejecutarse desde la raíz del repositorio, donde se encuentran `.env.full`, `Makefile`, `pyproject.toml` y `infra/docker/compose/`.
- **Rutas relativas**: los `Dockerfile` y `docker-compose*.yml` usan rutas relativas a la raíz (por ejemplo `../../../artifacts`, `../config`, `runtime/config/promtail-config.yml`). Si se ejecutan desde otro directorio, los volúmenes y bind mounts fallarán.
- **Renderizado de configs**: `scripts/setup/render_configs.py` lee templates de `infra/docker/config/templates/*.template` y escribe los ficheros renderizados en `runtime/config/` antes de `docker compose up`.
- **Configuración efectiva**: para depurar variables y volúmenes sin levantar contenedores, usar:
 ```bash
 docker compose --env-file .env.full -f infra/docker/compose/docker-compose.yml \
 -f infra/docker/compose/docker-compose.core.yml config | less
 ```

## Herramientas de calidad y CI

El entorno de desarrollo usa **Python 3.11+**. Las herramientas y sus versiones se declaran en `pyproject.toml` y se ejecutan en `.github/workflows/ci.yml`:

- **Black** (`>=23.0.0`, `line-length = 100`)
- **isort** (`>=5.12.0`, perfil `black`)
- **flake8** (`>=6.0.0`, dos pasos en CI)
- **mypy** (`>=1.0.0`, `python_version = "3.11"`)
- **pytest** (`>=7.0.0`, con `pytest-asyncio`, `pytest-cov`, `pytest-mock`, `pytest-timeout`)
- **pre-commit** (`>=3.0.0`)

Para ejecutar localmente:

```bash
# Instalar entorno de desarrollo
pip install -e ".[dev]"

# Formatear y ordenar imports
black src/soar_lab
isort src/soar_lab

# Lint
flake8 src/soar_lab --count --select=E9,F63,F7,F82 --show-source --statistics
flake8 src/soar_lab --count --exit-zero --max-complexity=10 --max-line-length=100 --statistics

# Type check
mypy src/soar_lab --ignore-missing-imports

# Tests unitarios con cobertura
pytest tests/unit/ -v --cov=src/soar_lab --cov-report=xml
```

> `make lint` y `make test-all` ejecutan estos pasos agrupados según la plataforma (Linux/macOS/WSL vs Windows).

## Troubleshooting

## Workers no se conectan a soar_net

Si los workers de Shuffle no se conectan a la red Docker correcta, las ejecuciones de workflows fallarán. Verificar que
el network-watcher esté funcionando correctamente:

```bash
docker logs soar_network_watcher
```

## App TheHive no funciona

Si la app de TheHive no funciona en Shuffle, puede ser un problema de autenticación o configuración. Verificar que la
app esté descargada y autenticada correctamente. Revisar la API key y URL de TheHive.

## Workflow se queda en "Step is still running"

Este error indica que un worker no está ejecutando el paso del workflow. Puede ser un problema de networking o de
autenticación de apps. Verificar que el worker esté en la red correcta y que las apps estén autenticadas correctamente.

## Mantenimiento

## Backups

El módulo de backups del laboratorio está implementado por tres componentes principales:

- `src/soar_lab/application/use_cases/backup_service.py`: orquesta la creación, listado y restauración de backups.
- `src/soar_lab/infrastructure/filesystem_storage.py`: provee acceso al sistema de archivos, localiza el
 directorio de backups y guarda metadatos.
- `src/soar_lab/infrastructure/tar_backup_driver.py`: encapsula los comandos `tar` para comprimir y extraer.

### Crear un backup

```bash
make backup
```

Equivalente directo por API:

```bash
curl -sf -X POST <http://localhost:8000/backup/create> \
 -H "Content-Type: application/json" \
 -d '{"backup_name":"manual-backup.tar.gz"}'
```

El servicio `BackupService.create` genera un archivo `soar_backup_YYYYMMDD_HHMMSS.tar.gz` (el parámetro
`backup_name` se valida, pero el nombre final lleva timestamp). `FilesystemStorage` obtiene la ruta desde la
variable `BACKUP_DIR` (por defecto `runtime/backups` dentro de `BASE_DIR`) y `TarBackupDriver` empaqueta el
contenido de `BASE_DIR` excluyendo:

```text
__pycache__ *.pyc .git node_modules htmlcov .pytest_cache coverage.xml
.coverage artifacts *.tar.gz venv env .env .mypy_cache .tox dist build
.eggs *.egg-info
```

Además, se escribe un archivo `<backup>.metadata.json` con el usuario, timestamp y tamaño.

### Listar backups

```bash
curl -sf <http://localhost:8000/backup/list> | python3 -m json.tool
```

`BackupService.list_backups` usa `FilesystemStorage` para leer `BACKUP_DIR` y devuelve nombre, tamaño en MB y
fecha de modificación.

### Restaurar un backup

```bash
make restore BACKUP=soar_backup_YYYYMMDD_HHMMSS.tar.gz
```

Equivalente directo por API:

```bash
curl -sf -X POST <http://localhost:8000/backup/restore> \
 -H "Content-Type: application/json" \
 -d '{"backup_name":"soar_backup_YYYYMMDD_HHMMSS.tar.gz"}'
```

`BackupService.restore` localiza el archivo en `BACKUP_DIR`, `TarBackupDriver.extract` lo descomprime en
`BASE_DIR` con `--skip-old-files` para no sobrescriber versiones más recientes, y `FilesystemStorage` registra
la operación en `restore_operations.log`.

### Consideraciones de persistencia

- `BACKUP_DIR` se configura en `.env.full`; el valor por defecto es `runtime/backups` relativo a `BASE_DIR`.
- El directorio `runtime/backups` debe persistir fuera del contenedor (bind mount de `artifacts` en Compose) o
 sincronizarse con el host para que los backups sobrevivan a `docker compose down -v`.
- El backup de archivos **no** incluye los volúmenes Docker de datos de Elasticsearch, MISP, TheHive,
 Cortex o Grafana. Para esos datos usar snapshots de volumen o los mecanismos nativos de cada servicio.
- `BACKUP_RETENTION_DAYS` define la política de retención; limpiar archivos antiguos periódicamente o programar un
 job externo que use `find runtime/backups -name 'soar_backup_*.tar.gz' -mtime +$BACKUP_RETENTION_DAYS -delete`.
- `.env.full` no se elimina durante `make reset`, pero mantener una copia adicional fuera del repositorio como
 salvaguarda.

## Actualizaciones

Mantener las imágenes Docker actualizadas:

```bash
docker compose pull
docker compose up -d
```

## Monitoreo

Verificar el estado de servicios regularmente:

```bash
docker ps
docker logs soar_thehive
docker logs soar_cortex
docker logs soar_shuffle_backend
```

## Puertos y URLs

### 1. Resumen

Este documento es la fuente de verdad para los puertos, nombres de contenedor y URLs de acceso del laboratorio. Los valores por defecto se definen en `.env.example` y se pueden sobrescribir en `.env.full`.

Dominio local canónico: `soar.local` → `127.0.0.1` (añadir al archivo hosts, ver [Guía de usuario](../01-getting-started.md)).

---

### 2. Tabla de servicios

| Servicio | Host / Puerto por defecto | Puerto contenedor | Protocolo | URL canónica | Acceso vía Nginx | Nombre de contenedor (`COMPOSE_PROJECT_NAME=soar`) | Notas |
| --------------------------- | ---------------------------- | ------------------- | ----------- | ------------------------------------------- | ------------------ | ---------------------------------------------------- | ------- |
| Nginx (proxy inverso) | `80` / `443` | `80` / `443` | HTTP/HTTPS | `<https://soar.local`> | — | `soar_nginx` | Redirige 80→443. Termina TLS con `soar.local.crt`. |
| Web Management | `${WEB_UI_PORT:-8085}` | `80` | HTTP | `<http://localhost:8085`> | `/` | `soar_web_management` | SPA servida también en raíz por Nginx. |
| Docs Site (Docusaurus) | `${DOCS_PORT:-8086}` | `8080` | HTTP | `<http://localhost:8086`> | No | `soar_docs_site` | SPA con rutas absolutas; acceso directo. |
| Lab API (FastAPI) | `${API_PORT:-8000}` | `8000` | HTTP | `<http://localhost:8000`> / `<https://soar.local/api/`> | `/api/` | `soar_api` | También accesible directo; Nginx añade headers CORS. |
| Shuffle UI | `${SHUFFLE_UI_PORT:-8081}` | `80` | HTTP | `<http://localhost:8081`> | No | `soar_shuffle_frontend` | React SPA; no soporta subpath. |
| Shuffle Backend | `${SHUFFLE_API_PORT:-5001}` | `5001` | HTTP | `<http://localhost:5001`> | `/shuffle-api/` | `soar_shuffle_backend` | Webhook de Shuffle apunta al contenedor `shuffle-backend:5001`. |
| Orborus | — | `5000` | HTTP | — | No | `soar_orborus` | Sin puerto host; ejecuta workers dentro de Docker. |
| Network Watcher | `${NETWORK_WATCHER_PORT:-15130}` | `8080` | HTTP | `<http://localhost:15130`> | No | `soar_network_watcher` | Conecta workers de Shuffle a `soar_net`. |
| Tenzir Node | `15160` / `15140` | `5160` / `1514` | HTTP/Syslog | `<http://localhost:15160`> | No | `soar_tenzir_node` | `15160` API, `15140` ingest syslog. |
| TheHive | `${THEHIVE_HTTP_PORT:-8100}` | `9000` | HTTP | `<http://localhost:8100`> | `/thehive/` | `soar_thehive` | Acceso directo recomendado para validación inicial. |
| Cortex | `${CORTEX_HTTP_PORT:-8101}` | `9001` | HTTP | `<http://localhost:8101`> | `/cortex/` | `soar_cortex` | `/cortex/analyzers` desde Nginx. |
| Elasticsearch | `${ELASTICSEARCH_PORT:-8200}` | `9200` | HTTP | `<http://localhost:8200`> | No | `soar_elasticsearch` | Usado por TheHive, Cortex, Shuffle y Grafana. |
| OpenSearch (alternativo) | `${OPENSEARCH_PORT:-8201}` | `9200` | HTTP | `<http://localhost:8201`> | No | `soar_opensearch` | Compose `docker-compose.opensearch.yml`; no se despliega por defecto. |
| MISP | `${MISP_PORT:-8083}` | `80` | HTTP/HTTPS | `<http://localhost:8083`> | No | `soar_misp` | MISP no soporta subpath proxy. |
| MISP DB | — | `3306` | SQL | — | No | `soar_misp_db` | MariaDB 10.11; solo red interna. |
| Redis | `${REDIS_PORT:-6379}` | `6379` | Redis | `redis://localhost:6379` | No | `soar_redis` | Requiere `REDIS_PASSWORD` si está configurada. |
| Grafana | `${GRAFANA_PORT:-8084}` | `3000` | HTTPS | `<https://localhost:8084`> | No | `soar_grafana` | Data source Elasticsearch configurado vía provisioning. |
| Grafana DB (PostgreSQL) | — | `5432` | SQL | — | No | `soar_grafana_db` | Solo `logging_net`. |
| Loki | — | `3100` | HTTP | — | No | `soar_loki` | Solo red interna (`logging_net`). |
| Promtail | — | — | HTTP | — | No | `soar_promtail` | Descubre contenedores por socket Docker. |

---

### 3. Endpoints de la Lab API

La API FastAPI expone los siguientes puertos de entrada principales. Todos se acceden bajo `<http://localhost:8000`> (directo) o `<https://soar.local/api/`> (vía Nginx), salvo indicación contraria.

| Método | Ruta | Descripción | Dependencias |
| -------- | ------ | ------------- | -------------- |
| `POST` | `/auth/login` | Login y generación de JWT | `JWT_SECRET_KEY` |
| `POST` | `/auth/verify` | Verificación de token JWT | `JWT_SECRET_KEY` |
| `GET` | `/health` | Healthcheck de la API | `config_provider` |
| `GET` | `/analytics/metrics` | Métricas del sistema | `SystemMetricsDriver` |
| `GET` | `/analytics/kpis` | KPIs calculados (MTTR, etc.) | `AnalyticsService` / ES |
| `GET` | `/analytics/kpis/aggregated` | KPIs agregados de `soar-metrics` | Elasticsearch |
| `POST` | `/backup/create` | Crear backup `.tar.gz` | `BackupService`, `TarBackupDriver` |
| `POST` | `/backup/restore` | Restaurar backup | `BackupService`, `TarBackupDriver` |
| `GET` | `/backup/list` | Listar backups disponibles | `BackupService` |
| `POST` | `/tests/run` | Ejecutar suite de tests vía `PytestTestRunner` | `pytest`, `.env.full` |
| `GET` | `/services/status` | Estado de todos los servicios SOAR | `HealthService` |
| `GET` | `/soar/thehive/cases` | Listar casos de TheHive | `TheHiveClient` |
| `GET` | `/soar/thehive/health` | Healthcheck de TheHive | `TheHiveClient` |
| `GET` | `/soar/cortex/analyzers` | Listar analyzers de Cortex | `CortexClient` |
| `GET` | `/soar/cortex/health` | Healthcheck de Cortex | `CortexClient` |
| `GET` | `/soar/misp/attributes` | Buscar atributos en MISP | `MISPClient` |
| `GET` | `/soar/misp/health` | Healthcheck de MISP | `MISPClient` |

> **Nota:** La ingestión real de alertas no pasa por la Lab API, sino por el webhook de Shuffle creado por `init_shuffle_webhook.py`.

### 4. Notas de acceso

- **Nginx** es el punto de entrada recomendado para `<https://soar.local`>. Expone:
  - `/` → Web Management
  - `/api/` → Lab API
  - `/thehive/` → TheHive
  - `/cortex/` → Cortex
  - `/shuffle-api/` → Shuffle Backend
  - `/nginx-health` → healthcheck de Nginx
- **Swagger / OpenAPI de la Lab API**:
  - Directo (recomendado): `<http://localhost:8000/docs`> y `<http://localhost:8000/openapi.json`>.
  - Vía Nginx: `<https://soar.local/api/docs`> y `<https://soar.local/api/openapi.json`>.
  - Nota: `<https://soar.local:8000/docs`> **no es válido** porque Nginx solo escucha en `80` y `443`. El acceso directo usa `localhost:8000`; el acceso por dominio usa `<https://soar.local/api/docs`>.
  - Si los assets estáticos de Swagger no cargan por subpath, usar la URL directa `<http://localhost:8000/docs`> o configurar `root_path` en FastAPI.
- **Acceso directo** es necesario para servicios con SPA/assets absolutos o seguridad que no soporta subpath:
  - Shuffle UI (`8081`). Nota: Nginx **no expone** `/shuffle/`; el frontend de Shuffle no soporta subdirectorio sin recompilar. Usa siempre el puerto directo `<http://localhost:8081`>.
  - MISP (`8083`)
  - Grafana (`8084`)
  - Web Management (`8085`, aunque también está en `/`)
  - Docs Site (`8086`)
  - TheHive (`8100`)
  - Cortex (`8101`)
  - Elasticsearch (`8200`)
- Los **puertos sin mapeo host** solo son alcanzables desde contenedores dentro de `soar_net` o `logging_net`.

---

### 5. Validación rápida

```bash
# Desde el host
curl -k <https://soar.local/nginx-health>
curl <http://localhost:8000/health>
curl <https://localhost:8084/api/health>

# Desde otro contenedor (por ejemplo, el propio API)
docker exec -it soar_api sh -c 'wget -qO- <http://elasticsearch:9200/_cluster/health'>
```

---

### 6. Referencias

- [Guía de instalación](../01-getting-started.md)
- [Arquitectura de red y Docker](../02-architecture.md)
- `../infra/docker/config/nginx/nginx.conf`
- `../.env.example`