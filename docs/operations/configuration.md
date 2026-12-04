---
id: DOC-CONFIGURATION
title: "Opción A: a través del Makefile (recomendado)"
description: "Este manual explica paso a paso cómo configurar el laboratorio SOAR completo para respuesta automatizada ante incidentes"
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
related: [DOC-PLAYBOOK-FORENSICS, DOC-CONFIGURATION-OPS, DOC-MANAGEMENT, DOC-OBSERVABILITY, DOC-INFRASTRUCTURE, DOC-04-OPERATIONS, DOC-ANNEX-CONFIGURATION, DOC-BACKUP-RESTORE]
tags: [explanation, general, operations]
---

## Índice

- [Configuración](#configuración)
  - [Requisitos previos](#requisitos-previos)
  - [Componentes del laboratorio](#componentes-del-laboratorio)
  - [Fases de configuración](#fases-de-configuración)
  - [Proceso de configuración](#proceso-de-configuración)
  - [Paso 1: requisitos previos](#paso-1-requisitos-previos)
  - [Configuración de resolución de nombres (`soar.local`)](#configuración-de-resolución-de-nombres-soarlocal)
  - [Paso 2: despliegue del stack core](#paso-2-despliegue-del-stack-core)
  - [Catálogo de variables de entorno](#catálogo-de-variables-de-entorno)
    - [Proyecto y puertos](#proyecto-y-puertos)
    - [Elasticsearch y OpenSearch](#elasticsearch-y-opensearch)
    - [TheHive y Cortex](#thehive-y-cortex)
    - [Shuffle](#shuffle)
    - [Bases de datos y caché](#bases-de-datos-y-caché)
    - [MISP](#misp)
    - [Grafana](#grafana)
    - [Web Management y Lab API](#web-management-y-lab-api)
    - [Tokens de simulación y notificaciones](#tokens-de-simulación-y-notificaciones)
    - [Playbook, analyzers y rate limiting](#playbook-analyzers-y-rate-limiting)
    - [Logging, backups y opciones de desarrollo](#logging-backups-y-opciones-de-desarrollo)
    - [Límites de recursos de Docker](#límites-de-recursos-de-docker)
    - [Imágenes y URLs externas](#imágenes-y-urls-externas)
  - [Paso 3: configuración de Elasticsearch](#paso-3-configuración-de-elasticsearch)
  - [Paso 4: configuración de TheHive](#paso-4-configuración-de-thehive)
  - [Paso 5: configuración de Cortex](#paso-5-configuración-de-cortex)
  - [Paso 6: configuración de Shuffle](#paso-6-configuración-de-shuffle)
  - [Paso 7: registro de apps en Shuffle](#paso-7-registro-de-apps-en-shuffle)
  - [Paso 8: creación de workflows](#paso-8-creación-de-workflows)
  - [Paso 9: configuración de MISP](#paso-9-configuración-de-misp)
  - [Paso 10: pruebas end-to-end](#paso-10-pruebas-end-to-end)
  - [Verificación de configuración](#verificación-de-configuración)
  - [Resumen de URLs de acceso](#resumen-de-urls-de-acceso)

## Configuración

Este manual explica paso a paso cómo configurar el laboratorio SOAR completo para respuesta automatizada ante incidentes
de ransomware.

El laboratorio SOAR integra múltiples herramientas (Shuffle, TheHive, Cortex, MISP, Elasticsearch) para orquestar
respuestas automatizadas a incidentes de seguridad. Este manual guía el proceso completo de configuración desde los
requisitos previos hasta las pruebas end-to-end.

Este manual cubre:

- Requisitos previos de hardware y software
- Despliegue del stack core con Docker Compose
- Configuración de Elasticsearch, TheHive, Cortex, Shuffle y MISP
- Registro de apps en Shuffle
- Creación de workflows
- Pruebas end-to-end
- Troubleshooting de problemas comunes
- Referencias y proyectos de investigación

Este manual no cubre:

- Estrategias de seguridad avanzadas (ver docs/02-architecture.md)
- Arquitectura detallada del sistema (ver docs/02-architecture.md)
- Planificación del proyecto (ver docs/06-project-management.md)
- Gestión de riesgos (ver docs/06-project-management.md)
- Detalle del playbook E2E (ver [3.13 Playbook ransomware E2E](playbook-forensics.md#playbook-ransomware-e2e))

Este manual depende de:

- Documentación de arquitectura (`docs/02-architecture.md`)
- Estructura del código y mapeo puertos/adaptadores (`docs/02-architecture.md`)
- Composition Root (`docs/02-architecture.md`)
- Documentación de Docker (`docs/02-architecture.md`)
- Guía de usuario (`docs/01-getting-started.md`)
- Especificación de APIs (`docs/03-api-and-integrations.md`)
- Tabla canónica de puertos y URLs ([3.3 Puertos y URLs](configuration-ops.md#puertos-y-urls))
- Manual de la CLI ([3.5 Manual CLI](management.md#manual-cli))
- Manual del Network Watcher ([3.9 Network watcher](observability.md#network-watcher))
- Guía de infraestructura ([3.2 Infraestructura](infrastructure.md#infraestructura))
- Suite de pruebas (`docs/05-testing.md`)
- Tests unitarios (`docs/05-testing.md`)
- Tests E2E (`docs/05-testing.md`)

### Requisitos previos

### Componentes del laboratorio

- **Shuffle**: Plataforma de automatización SOAR.
- **TheHive**: Gestión de casos e incidentes.
- **Cortex**: Motor de análisis de observables.
- **MISP**: Plataforma de threat intelligence.
- **Elasticsearch**: Motor de búsqueda y almacenamiento compartido.
- **Redis**: Cache/cola para Shuffle y API.
- **MariaDB**: Base de datos de MISP.
- **PostgreSQL**: Base de datos de Grafana (`grafana-db`).
- **Nginx**: Reverse proxy y terminación TLS (`<https://soar.local`>).
- **Loki + Promtail + Grafana**: Stack de observabilidad centralizado.
- **Network Watcher**: Reconexión dinámica de workers de Shuffle.
- **Orborus**: Ejecutor de contenedores de analizadores Cortex/Shuffle.

### Fases de configuración

1. **Requisitos Previos**: Verificación de hardware y software
2. **Despliegue del Stack Core**: Inicialización de contenedores
3. **Configuración de Servicios**: Elasticsearch, TheHive, Cortex, Shuffle
4. **Registro de Apps**: Integración de servicios con Shuffle
5. **Creación de Workflows**: Definición de flujos de automatización
6. **Configuración de SIEM y MISP**: Integración SIEM y threat intelligence
7. **Pruebas End-to-End**: Validación de integraciones

### Proceso de configuración

Esta sección describe los pasos detallados para configurar el laboratorio SOAR completo.

### Paso 1: requisitos previos

**Hardware:**

- **RAM**: 16GB+ (mínimo 8GB)
- **CPU**: 4 cores+ (mínimo 2 cores)
- **Disco**: 50GB+ SSD

**Software:**

- **Docker Engine**: 20.10+
- **Docker Compose**: 2.0+
- **Python**: 3.11+
- **Git**: para clonar el repositorio

**Verificar Instalación:**

```bash
docker --version
docker compose --version
python --version
```

### Configuración de resolución de nombres (`soar.local`)

Nginx expone la entrada principal en `<https://soar.local`>. Antes de iniciar el stack, añade la línea
`127.0.0.1 soar.local` al archivo `hosts` del sistema operativo:

- **Windows**: `C:\Windows\System32\drivers\etc\hosts`
- **Linux / macOS**: `/etc/hosts`

En Windows se requieren privilegios de administrador para editar el archivo; elijo un editor con
permisos elevados. Si no se configura el `hosts`, accede directamente a los servicios por `<http://localhost:<puerto>>`.

### Paso 2: despliegue del stack core

**1. Clonar el Repositorio:**

```bash
git clone <https://github.com/alesanfe/soar-ransomware-lab.git>
cd soar-ransomware-lab
```

**2. Configurar Variables de Entorno:**

El archivo canónico es `.env.full`. Se genera automáticamente a partir de `.env.example` (plantilla saneada con marcadores de relleno) y reemplaza todos los secretos por valores aleatorios. Puedes generarlo de tres formas equivalentes:

```bash
# Opción A: a través del Makefile (recomendado)
make generate-secrets

# Opción B: script Python directo
python scripts/setup/generate_env.py

# Opción C: CLI nativa del proyecto (tras `pip install -e .`)
soar-lab generate-secrets --env > .env.full
```

Todas producen una plantilla `.env` lista para copiar a `.env.full` como archivo canónico de despliegue. `make generate-secrets` es la opción más habitual porque no requiere tener el entorno Python instalado en el host.

Tras generarlo, revisa `.env.full` y ajusta los valores no secretos (puertos, hosts, perfiles) antes del despliegue. Los secretos generados nunca deben versionarse: `.env.full` y `.env` están en `.gitignore`.

> **Nota sobre secretos válidos:**
> - Las contraseñas de las bases de datos (MariaDB/PostgreSQL) **no deben contener `@` ni `!`** para evitar problemas de escaping en URLs de conexión.
> - requiere una contraseña de alta complejidad: mayúsculas, minúsculas, números y un carácter especial permitido como `.` o `-` (p. ej. `MyP4ss.word`). No usar `@` ni `!`.

### Catálogo de variables de entorno

A continuación se listan las variables del archivo `.env.full` (catálogo derivado de `.env.example`), indicando propósito, obligatoriedad, ejemplo/valor por defecto y consumidor. Todos los valores canónicos residen en `.env.full`; `.env.example` es solo una plantilla.

#### Proyecto y puertos

| Variable | Propósito | Obligatoriedad | Ejemplo / Valor por defecto | Consumidor |
| ---------- | ----------- | ---------------- | ----------------------------- | ------------ |
| `COMPOSE_PROJECT_NAME` | Nombre del proyecto Docker Compose | Sí (default: `soar`) | `soar` | Docker Compose |
| `THEHIVE_HTTP_PORT` | Puerto HTTP de TheHive | Sí (default: 8100) | `8100` | Docker Compose / TheHive |
| `CORTEX_HTTP_PORT` | Puerto HTTP de Cortex | Sí (default: 8101) | `8101` | Docker Compose / Cortex |
| `SHUFFLE_UI_PORT` | Puerto del frontend de Shuffle | Sí (default: 8081) | `8081` | Docker Compose / Shuffle |
| `SHUFFLE_API_PORT` | Puerto del backend de Shuffle | Sí (default: 5001) | `5001` | Docker Compose / Shuffle |
| `ELASTICSEARCH_PORT` | Puerto de Elasticsearch | Sí (default: 8200) | `8200` | Docker Compose / Elasticsearch |
| `OPENSEARCH_PORT` | Puerto de OpenSearch (migración) | Sí (default: 8201) | `8201` | Docker Compose / OpenSearch |
| `OPENSEARCH_DASHBOARDS_PORT` | Puerto de OpenSearch Dashboards | Sí (default: 8202) | `8202` | Docker Compose / OpenSearch |
| `REDIS_PORT` | Puerto de Redis | Sí (default: 6379) | `6379` | Docker Compose / Redis |
| `HTTP_PORT` | Puerto HTTP de Nginx | Sí (default: 80) | `80` | Docker Compose / Nginx |
| `WEB_UI_PORT` | Puerto del Web Management | Sí (default: 8085) | `8085` | Docker Compose / Web Management |
| `API_PORT` | Puerto de la Lab API | Sí (default: 8000) | `8000` | Docker Compose / Lab API |
| `DOCS_PORT` | Puerto del docs-site de Docusaurus | Sí (default: 8086) | `8086` | Docker Compose / Docs site |
| `MISP_PORT` | Puerto de MISP | Sí (default: 8083) | `8083` | Docker Compose / MISP |
| `GRAFANA_PORT` | Puerto de Grafana | Sí (default: 8084) | `8084` | Docker Compose / Grafana |

#### Elasticsearch y OpenSearch

| Variable | Propósito | Obligatoriedad | Ejemplo / Valor por defecto | Consumidor |
| ---------- | ----------- | ---------------- | ----------------------------- | ------------ |
| `ELASTIC_USERNAME` | Usuario de Elasticsearch | Sí (default: `elastic`) | `elastic` | Elasticsearch |
| `ELASTIC_PASSWORD` | Contraseña de Elasticsearch | Sí (generado) | `<ELASTIC_PASSWORD>` | Elasticsearch |
| `ELASTIC_SECURITY_ENABLED` | Habilitar seguridad de Elasticsearch | Sí (default: `false`) | `false` | Elasticsearch |
| `ES_JAVA_OPTS` | Opciones de memoria de la JVM de Elasticsearch | Sí (default: `-Xms2g -Xmx2g`) | `-Xms2g -Xmx2g` | Elasticsearch |
| `OPENSEARCH_USERNAME` | Usuario de OpenSearch | Sí (default: `admin`) | `admin` | OpenSearch |
| `OPENSEARCH_PASSWORD` | Contraseña de OpenSearch | Sí (generado) | `<OPENSEARCH_PASSWORD>` | OpenSearch |
| `OPENSEARCH_SECURITY_ENABLED` | Habilitar seguridad de OpenSearch | Sí (default: `false`) | `false` | OpenSearch |

#### TheHive y Cortex

| Variable | Propósito | Obligatoriedad | Ejemplo / Valor por defecto | Consumidor |
| ---------- | ----------- | ---------------- | ----------------------------- | ------------ |
| `THEHIVE_SECRET` | Secret de TheHive | Sí (generado) | `<THEHIVE_SECRET>` | TheHive |
| `THEHIVE_API_KEY` | API key de TheHive | Sí (generado) | `<THEHIVE_API_KEY>` | TheHive / Lab API |
| `CORTEX_SECRET` | Secret de Cortex | Sí (generado) | `<CORTEX_SECRET>` | Cortex |
| `CORTEX_API_KEY` | API key de Cortex | Sí (generado) | `<CORTEX_API_KEY>` | Cortex / Lab API |

#### Shuffle

| Variable | Propósito | Obligatoriedad | Ejemplo / Valor por defecto | Consumidor |
| ---------- | ----------- | ---------------- | ----------------------------- | ------------ |
| `SHUFFLE_DEFAULT_USERNAME` | Usuario administrador de Shuffle | Sí (default: `admin`) | `admin` | Shuffle |
| `SHUFFLE_DEFAULT_PASSWORD` | Contraseña admin de Shuffle | Sí (generado) | `<SHUFFLE_DEFAULT_PASSWORD>` | Shuffle |
| `SHUFFLE_DEFAULT_APIKEY` | API key por defecto de Shuffle | Sí (generado; rota en cada despliegue) | `<SHUFFLE_DEFAULT_APIKEY>` | Shuffle / Lab API |
| `SHUFFLE_ORG_ID` | Identificador de organización de Shuffle | Sí (default: `soar-lab-org-default`) | `soar-lab-org-default` | Shuffle |
| `SHUFFLE_ENV_NAME` | Nombre del entorno de Shuffle | Sí (default: `Shuffle`) | `Shuffle` | Shuffle |
| `DOCKER_API_VERSION` | Versión de la API de Docker para Orborus | Sí (default: `1.45`) | `1.45` | Shuffle / Orborus |

#### Bases de datos y caché

| Variable | Propósito | Obligatoriedad | Ejemplo / Valor por defecto | Consumidor |
| ---------- | ----------- | ---------------- | ----------------------------- | ------------ |
| `POSTGRES_USER` | Usuario de PostgreSQL (TheHive DB) | Sí (default: `thehive`) | `thehive` | PostgreSQL |
| `POSTGRES_PASSWORD` | Contraseña de PostgreSQL | Sí (generado) | `<POSTGRES_PASSWORD>` | PostgreSQL |
| `POSTGRES_DB` | Base de datos de PostgreSQL | Sí (default: `thehive`) | `thehive` | PostgreSQL |
| `REDIS_PASSWORD` | Contraseña de Redis | Sí (generado) | `<REDIS_PASSWORD>` | Redis |

#### MISP

| Variable | Propósito | Obligatoriedad | Ejemplo / Valor por defecto | Consumidor |
| ---------- | ----------- | ---------------- | ----------------------------- | ------------ |
| `MISP_HOSTNAME` | Hostname de MISP | Sí (default: `localhost`) | `localhost` | MISP |
| `MISP_DB_ROOT_PASSWORD` | Contraseña root de MariaDB de MISP | Sí (generado) | `<MISP_DB_ROOT_PASSWORD>` | MISP DB |
| `MISP_DB_NAME` | Nombre de la BD de MISP | Sí (default: `misp`) | `misp` | MISP DB |
| `MISP_DB_USER` | Usuario de la BD de MISP | Sí (default: `misp`) | `misp` | MISP DB |
| `MISP_DB_PASSWORD` | Contraseña de la BD de MISP | Sí (generado) | `<MISP_DB_PASSWORD>` | MISP DB |
| `MISP_ADMIN_EMAIL` | Email del admin de MISP | Sí (default: `admin@soar.local`) | `admin@soar.local` | MISP |
| `MISP_ADMIN_PASSWORD` | Contraseña del admin de MISP | Sí (generado) | `<MISP_ADMIN_PASSWORD>` | MISP |
| `MISP_ADMIN_ORG` | Organización admin de MISP | Sí (default: `SOAR Lab`) | `SOAR Lab` | MISP |
| `MISP_EMAIL` | Email de contacto de MISP | Sí (default: `noreply@soar.local`) | `noreply@soar.local` | MISP |
| `MISP_CONTACT` | Email de contacto del administrador | Sí (default: `admin@soar.local`) | `admin@soar.local` | MISP |
| `MISP_ENCRYPTION_KEY` | Clave de cifrado de MISP | Sí (generado) | `<MISP_ENCRYPTION_KEY>` | MISP |
| `MISP_SALT` | Salt de MISP | Sí (generado) | `<MISP_SALT>` | MISP |
| `MISP_API_KEY` | API key de MISP | Sí (generado) | `<MISP_API_KEY>` | MISP / Lab API |

#### Grafana

| Variable | Propósito | Obligatoriedad | Ejemplo / Valor por defecto | Consumidor |
| ---------- | ----------- | ---------------- | ----------------------------- | ------------ |
| `GRAFANA_ADMIN_USER` | Usuario administrador de Grafana | Sí (default: `admin`) | `admin` | Grafana |
| `GRAFANA_ADMIN_PASSWORD` | Contraseña admin de Grafana | Sí (generado) | `<GRAFANA_ADMIN_PASSWORD>` | Grafana |
| `GRAFANA_DATABASE_HOST` | Host de la BD de Grafana | Sí (default: `grafana-db`) | `grafana-db` | Grafana |
| `GRAFANA_DATABASE_NAME` | Nombre de la BD de Grafana | Sí (default: `grafana`) | `grafana` | Grafana |
| `GRAFANA_DATABASE_USER` | Usuario de la BD de Grafana | Sí (default: `grafana`) | `grafana` | Grafana |
| `GRAFANA_DATABASE_PASSWORD` | Contraseña de la BD de Grafana | Sí (generado) | `<GRAFANA_DATABASE_PASSWORD>` | Grafana |

#### Web Management y Lab API

| Variable | Propósito | Obligatoriedad | Ejemplo / Valor por defecto | Consumidor |
| ---------- | ----------- | ---------------- | ----------------------------- | ------------ |
| `WEB_UI_USER` | Usuario del Web Management | Sí (default: `admin`) | `admin` | Web Management |
| `WEB_UI_PASSWORD` | Contraseña del Web Management | Sí (generado) | `<WEB_UI_PASSWORD>` | Web Management |
| `API_LOG_LEVEL` | Nivel de log de la Lab API | Sí (default: `INFO`) | `INFO` | Lab API |
| `API_AUTH_SECRET` | Secreto legacy de firma de tokens | Sí (generado; **legacy**) | `<API_AUTH_SECRET>` | Lab API (fallback) |
| `JWT_SECRET_KEY` | Secreto preferente de firma de tokens JWT | Sí (generado) | `<JWT_SECRET_KEY>` | Lab API |
| `JWT_EXPIRATION_MINUTES` | Tiempo de expiración del token JWT | Sí (default: 60) | `60` | Lab API |
| `JWT_ALGORITHM` | Algoritmo de firma JWT | Sí (default: `HS256`) | `HS256` | Lab API |
| `CORS_ORIGINS` | Orígenes permitidos para CORS | Sí (default: lista de localhost) | `<http://localhost:8085,...`> | Lab API |

> **Resolución de nombres duplicados:** La Lab API prioriza `JWT_SECRET_KEY`; `API_AUTH_SECRET` actúa como fallback legacy. No se usan `JWT_SECRET` ni `AUTH_SECRET_KEY`; si aparecen en documentación antigua, deben sustituirse por `JWT_SECRET_KEY` y `API_AUTH_SECRET` respectivamente.

#### Tokens de simulación y notificaciones

| Variable | Propósito | Obligatoriedad | Ejemplo / Valor por defecto | Consumidor |
| ---------- | ----------- | ---------------- | ----------------------------- | ------------ |
| `SIEM_WEBHOOK_TOKEN` | Token para el webhook de simulación SIEM | Sí (generado) | `<SIEM_WEBHOOK_TOKEN>` | Simulación / Shuffle |
| `EDR_SIM_TOKEN` | Token de simulación EDR | Sí (generado) | `<EDR_SIM_TOKEN>` | Simulación / Lab API |
| `FIREWALL_SIM_TOKEN` | Token de simulación de firewall | Sí (generado) | `<FIREWALL_SIM_TOKEN>` | Simulación / Lab API |
| `SMTP_HOST` | Servidor SMTP para notificaciones | No (default: `localhost`) | `localhost` | Lab API (notificaciones) |
| `SMTP_PORT` | Puerto SMTP | No (default: 25) | `25` | Lab API (notificaciones) |
| `SMTP_USER` | Usuario SMTP | No (default: vacío) | *(vacío)* | Lab API (notificaciones) |
| `SMTP_PASSWORD` | Contraseña SMTP | No (default: vacío) | *(vacío)* | Lab API (notificaciones) |

#### Playbook, analyzers y rate limiting

| Variable | Propósito | Obligatoriedad | Ejemplo / Valor por defecto | Consumidor |
| ---------- | ----------- | ---------------- | ----------------------------- | ------------ |
| `DECISION_SCORE_THRESHOLD` | Umbral de puntuación para decisiones del playbook | Sí (default: 80) | `80` | Lab API / Playbook |
| `WEBHOOK_RATE_LIMIT` | Límite de peticiones por minuto al webhook | Sí (default: 60) | `60` | Lab API / Shuffle |
| `WEBHOOK_PAYLOAD_MAX_SIZE` | Tamaño máximo del payload del webhook | Sí (default: 65536) | `65536` | Lab API / Shuffle |
| `MAX_CONCURRENT_ANALYZERS` | Analizadores concurrentes de Cortex | Sí (default: 3) | `3` | Cortex / Lab API |
| `ANALYZER_TIMEOUT` | Timeout de analizadores Cortex | Sí (default: 30) | `30` | Cortex |
| `ANALYZER_RETRIES` | Reintentos de analizadores Cortex | Sí (default: 1) | `1` | Cortex |

#### Logging, backups y opciones de desarrollo

| Variable | Propósito | Obligatoriedad | Ejemplo / Valor por defecto | Consumidor |
| ---------- | ----------- | ---------------- | ----------------------------- | ------------ |
| `LOG_LEVEL` | Nivel de log global | Sí (default: `INFO`) | `INFO` | Logging |
| `LOG_FORMAT` | Formato de log (`json` o `text`) | Sí (default: `json`) | `json` | Logging |
| `LOG_DIR` | Directorio de logs; vacío = consola | No (default: vacío) | *(vacío)* | Logging |
| `BACKUP_ENABLED` | Habilitar backups automáticos | Sí (default: `true`) | `true` | Backup |
| `BACKUP_SCHEDULE` | Cron de backups | Sí (default: `0 2 * * *`) | `0 2 * * *` | Backup |
| `BACKUP_RETENTION_DAYS` | Días de retención de backups | Sí (default: 30) | `30` | Backup |
| `BACKUP_ENCRYPTION` | Cifrar backups | Sí (default: `true`) | `true` | Backup |
| `BACKUP_COMPRESSION` | Comprimir backups | Sí (default: `true`) | `true` | Backup |
| `DEBUG_MODE` | Modo debug de la Lab API | No (default: `false`) | `false` | Lab API |
| `VERBOSE_LOGGING` | Logging verbose | No (default: `false`) | `false` | Logging |
| `HOT_RELOAD` | Recarga en caliente de la Lab API | No (default: `false`) | `false` | Lab API |

#### Límites de recursos de Docker

#### Imágenes y URLs externas

| Variable | Propósito | Obligatoriedad | Ejemplo / Valor por defecto | Consumidor |
| ---------- | ----------- | ---------------- | ----------------------------- | ------------ |
| `SHUFFLE_FRONTEND_IMAGE` | Imagen del frontend de Shuffle | Sí (default: `ghcr.io/shuffle/shuffle-frontend:2.2.1`) | `ghcr.io/shuffle/shuffle-frontend:2.2.1` | Docker Compose / Shuffle |
| `SHUFFLE_BACKEND_IMAGE` | Imagen del backend de Shuffle | Sí (default: `ghcr.io/shuffle/shuffle-backend:2.2.1`) | `ghcr.io/shuffle/shuffle-backend:2.2.1` | Docker Compose / Shuffle |
| `ORBORUS_IMAGE` | Imagen de Orborus | Sí (default: `ghcr.io/shuffle/shuffle-orborus:2.2.1-patched`) | `ghcr.io/shuffle/shuffle-orborus:2.2.1-patched` | Docker Compose / Orborus |
| `OUTER_HOSTNAME` | Hostname externo para URLs | Sí (default: `localhost`) | `localhost` | Lab API / Shuffle |
| `SHUFFLE_APP_DOWNLOAD_LOCATION` | URL de descarga de apps de Shuffle | Sí (default: URL GitHub) | `<https://github.com/shuffle/python-apps`> | Shuffle |

> **Nota:** `SOAR_LOCAL_HOST` no aparece en `.env.example`; el host canónico por defecto es `soar.local` y se configura en `infra/docker/config/nginx/nginx.conf`. Si se desea cambiar, edita dicho archivo y el `hosts` del sistema.

> Recuerda: `.env.full` y `.env` están en `.gitignore` y no deben publicarse. Para regenerar secretos, ejecuta `make generate-secrets`, `python scripts/setup/generate_env.py` o `soar-lab generate-secrets --env` según tu preferencia, revisa `.env.full` y vuelve a desplegar.

**3. Desplegar el Stack Completo:**

```bash
make up
```

Este comando despliega: Elasticsearch, Redis, TheHive, Cortex, Shuffle (frontend + backend + orborus), Network-watcher,
Tenzir Node, MISP, API FastAPI, docs-site, web-management, Nginx y el stack de observabilidad (Grafana, Loki,
Promtail, PostgreSQL).

> El orden y la disponibilidad de cada perfil dependen de `COMPOSE_FILE` y los perfiles definidos en `.env.full`.
> El stack mínimo se puede iniciar con `make up` (Makefile / Makefile.win).

**4. Verificar Estado de Servicios:**

```bash
docker ps
```

![Contenedores Docker healthy](assets/images/docker/ps-healthy.png)

### Paso 3: configuración de Elasticsearch

**1. Verificar Elasticsearch esté Healthy:**

```bash
curl -u elastic:<ELASTIC_PASSWORD> <http://localhost:8200/_cluster/health>
```

**2. Crear Índices Iniciales:**
Elasticsearch crea automáticamente los índices cuando Shuffle inicia, pero puedes verificar:

```bash
curl -u elastic:<ELASTIC_PASSWORD> <http://localhost:8200/_cat/indices?v>
```

### Paso 4: configuración de TheHive

**1. Acceder a TheHive:**
URL: <https://soar.local/thehive/> o <http://localhost:8100/>

![Login de TheHive](assets/images/thehive/login.png)

**2. Credenciales de Admin:**

El usuario administrador se crea automáticamente durante el despliegue con `init_thehive.py`:

- Usuario: `admin`
- Contraseña: generada por `init_thehive.py` (consultar los logs del contenedor `soar_api` o `.env.full` si el script la guarda)
- API key: `THEHIVE_API_KEY` en `.env.full`

![Creación de admin en TheHive](assets/images/thehive/create-admin.png)

**3. Crear Organización:**

1. Ir a **Admin** > **Organizations**
2. Click en **New Organization**
3. Nombre: `SOAR Lab`
4. Descripción: `Laboratorio SOAR para ransomware`

**4. Generar API key:**

1. Ir a tu perfil (click en tu nombre)
2. Click en **API keys**
3. Click en **Create a new API key**
4. Copiar la API key (¡solo se muestra una vez!)

![API key de TheHive](assets/images/thehive/apikey.png)

**IMPORTANTE**: Guardar esta API key, se necesitará para configurar Shuffle.

**5. Configurar Webhook en TheHive:**

1. Editar `application.conf` de TheHive:

```bash
docker exec -it soar_thehive bash
vi /etc/thehive/application.conf
```

2. Agregar configuración de webhook:

```hocon
webhook {
 url = "<http://shuffle-backend:5001/api/v1/hooks/<workflow_id>>"
}
```

3. Configurar notificaciones en TheHive: Ir a **Admin** > **Webhooks**, crear nuevo webhook apuntando a Shuffle,
 seleccionar eventos (Case created, Alert created, Case updated).

![Actualización de base de datos de TheHive](assets/images/thehive/update-database.png)

4. Reiniciar TheHive:

```bash
docker restart soar_thehive
```

### Paso 5: configuración de Cortex

**Sitio Oficial**: [Cortex Project](https://github.com/TheHive-Project/Cortex)
**Documentación**: [Cortex Documentation](https://docs.strangebee.com/cortex/)
**GitHub**: [TheHive-Project/Cortex](https://github.com/TheHive-Project/Cortex)

**1. Acceder a Cortex:**
Similar a TheHive, el primer paso es acceder a la interfaz web de Cortex para realizar la configuración inicial.
URL: <https://soar.local/cortex/> o <http://localhost:8101/>

![Login de Cortex](assets/images/cortex/login.png)

**2. Credenciales de Admin:**

El usuario administrador se crea automáticamente durante el despliegue con `reset_cortex.py`:

- Usuario: `admin`
- Contraseña: generada por `reset_cortex.py` (consultar los logs del contenedor `soar_api` o `.env.full` si el script la guarda)
- API key: `CORTEX_API_KEY` en `.env.full`

![Creación de admin en Cortex](assets/images/cortex/create-admin.png)

![Actualización de base de datos de Cortex](assets/images/cortex/update-database.png)

**3. Crear Organización:**

1. Ir a **Organizations**
2. Click en **New Organization**
3. Nombre: `SOAR Lab`
4. Descripción: `Laboratorio SOAR para ransomware`

**4. Configurar Analyzers:**

1. Ir a **Organization** > **Analyzers**
2. Verificar que analyzers como `VirusTotal_3`, `MISP_Search`, `IPInfo` estén habilitados

**5. Generar API key:**

1. Ir a tu perfil
2. Click en **API keys**
3. Click en **Create a new API key**
4. Copiar la API key

**6. Configurar Analyzers Adicionales:**
Analyzers recomendados:

- Shodan (para IPs y puertos abiertos)

- Hybrid Analysis (para análisis de malware)

- AlienVault OTX (para threat intelligence)

- Have I Been Pwned (para credenciales comprometidas)
  - Requiere API key de HIBP
  - Verifica si emails/contraseñas han sido comprometidos
  - Referencia: [Have I Been Pwned](https://haveibeenpwned.com/)

**Configuración de Analyzers:**

1. Ir a **Organization** > **Analyzers**
2. Buscar el analyzer deseado
3. Click en **Enable**
4. Configurar la API key requerida
5. Click en **Test** para verificar conexión

**Referencia**: [Cortex Analyzers Documentation](https://docs.strangebee.com/cortex/analyzer-tutorial/)

### Paso 6: configuración de Shuffle

**Sitio Oficial**: [Shuffle SOAR](https://shuffler.io/)
**Documentación**: [Shuffle Documentation](https://shuffler.io/docs)
**GitHub**: [Shuffle/Shuffle](https://github.com/Shuffle/Shuffle)
**Apps**: [Shuffle/openapi-apps](https://github.com/Shuffle/openapi-apps)

Shuffle es la plataforma de automatización de orquestación SOAR del laboratorio. Permite crear workflows que conectan
diferentes servicios y automatizan la respuesta a incidentes. Esta sección configura Shuffle y sus componentes
principales.

**1. Acceder a Shuffle:**
El primer paso es acceder a la interfaz web de Shuffle para realizar la configuración inicial del usuario y
organización.
URL: <http://localhost:8081/>

![Login de Shuffle](assets/images/shuffle/login.png)

**2. Crear Usuario Admin:**
Si es el primer acceso a Shuffle, debes crear un usuario administrador. Las credenciales predeterminadas se pueden
modificar en el archivo `.env.full` antes del despliegue.

Si es el primer acceso:

- Usuario: `admin`
- Contraseña: `<SHUFFLE_DEFAULT_PASSWORD>` (configurado en .env.full)

**CAPTURA:** Screenshot de la página de login de Shuffle con credenciales ingresadas.

**3. Crear Organización:**
Las organizaciones en Shuffle permiten agrupar workflows, apps y configuraciones. Crear una organización específica para
el laboratorio SOAR facilita la gestión de los workflows de ransomware.

1. Ir a **Organizations**
2. Click en **New Organization**
3. Nombre: `SOAR Lab`
4. Descripción: `Laboratorio SOAR para ransomware`

**CAPTURA:** Screenshot del formulario de creación de organización en Shuffle.

**4. Verificar Networking de Workers:**
El network-watcher es un servicio que conecta automáticamente los workers de Shuffle a la red Docker `soar_net`.
Esto es crucial para que los workers puedan comunicarse con otros servicios del laboratorio. Verificar que esté
funcionando correctamente:

```bash
docker network inspect soar_net
```

**CAPTURA:** Screenshot de la salida de
`docker network inspect soar_net` mostrando los contenedores conectados.

**5. Generar API key:**
La API key de Shuffle es necesaria para autenticar requests a la API de Shuffle, especialmente para ejecutar workflows
vía webhook. Esta clave debe guardarse de forma segura.

1. Ir a tu perfil
2. Click en **API keys**
3. Click en **Create new API key**
4. Nombre: `SOAR Lab Key`
5. Copiar la API key

**CAPTURA:** Screenshot de la sección de API keys en Shuffle.

### Paso 7: registro de apps en Shuffle

Shuffle utiliza apps para conectarse con diferentes servicios. Esta sección configura las apps de TheHive, Cortex, MISP
y Elasticsearch para que Shuffle pueda interactuar con estos servicios.

**1. Registrar App TheHive:**
TheHive es una de las apps principales que Shuffle utilizará para crear casos y alertas. Debe descargarse y configurarse
con las credenciales generadas anteriormente.

1. Ir a **Apps** en Shuffle
2. Buscar **TheHive** en el buscador
3. Click en **TheHive** app
4. Click en **Download/Install**

**CAPTURA:** Screenshot de la página de TheHive app en Shuffle mostrando el botón Download/Install.

**2. Configurar Autenticación TheHive:**
Una vez descargada la app, debes configurar la autenticación con la API key y URL de TheHive generadas anteriormente.

1. Después de descargar, click en **Authentication**
2. Configurar:
  - **apikey**: [Pegar la API key de TheHive generada anteriormente]
  - **url**: `<http://thehive:9000`>
3. Click en **Save**
4. Click en **Test** para verificar conexión

**CAPTURA:** Screenshot del formulario de autenticación de TheHive en Shuffle mostrando los campos configurados.

**CAPTURA:** Screenshot del resultado del test de conexión mostrando "Success".

**3. Registrar App Cortex:**
Similar a TheHive, Cortex debe registrarse para que Shuffle pueda ejecutar analyzers y obtener resultados de análisis.

1. Ir a **Apps**
2. Buscar **Cortex**
3. Click en **Download/Install**
4. Click en **Authentication**
5. Configurar:
  - **apikey**: [Pegar la API key de Cortex generada anteriormente]
  - **url**: `<http://cortex:9001`>
6. Click en **Save**
7. Click en **Test**

**CAPTURA:** Screenshot del formulario de autenticación de Cortex en Shuffle.

**4. Registrar App MISP:**
MISP es la plataforma de threat intelligence del laboratorio. Registrar esta app permite a Shuffle consultar IoCs y
crear eventos en MISP.

1. Ir a **Apps**
2. Buscar **MISP**
3. Click en **Download/Install**
4. Click en **Authentication**
5. Configurar:
  - **apikey**: [API key de MISP]
  - **url**: `<http://misp`>
6. Click en **Save**
7. Click en **Test**

**CAPTURA:** Screenshot del formulario de autenticación de MISP en Shuffle.

**Integración Adicional MISP - Shuffle:**

**¿Por qué integrar MISP con Shuffle?**

- MISP es una plataforma de threat intelligence para compartir IoCs
- Shuffle puede consultar MISP para enriquecer alertas con información de amenazas
- Permite crear eventos en MISP desde workflows de Shuffle

**Configuración de Synchronization en MISP:**

1. Acceder a MISP: <http://localhost:8083>
2. Ir a **Event Actions** > **Automation**
3. Crear nuevo automation rule para enviar eventos a Shuffle:
  - **Trigger**: Cuando se crea un evento
  - **Action**: POST a webhook de Shuffle
  - **Format**: JSON con datos del evento

**Acciones MISP disponibles en Shuffle:**

- **search_attributes**: Buscar IoCs en MISP (IPs, dominios, hashes, emails)
- **create_event**: Crear evento en MISP desde Shuffle
- **add_attribute**: Añadir atributo a un evento existente
- **get_event**: Obtener detalles de un evento

**Caso de uso:**

1. detecta una IP sospechosa
2. Shuffle recibe la alerta vía webhook
3. Shuffle consulta MISP con la IP
4. MISP devuelve información de amenazas asociadas
5. Shuffle decide si crear caso en TheHive basándose en la reputación

**Referencia**: [MISP Documentation](https://www.misp-project.org/documentation/)

**5. Registrar App Elasticsearch:**
Elasticsearch se utiliza para indexar datos de incidentes y ejecuciones (índices `soar-alerts` y `soar-metrics`).
Registrar esta app permite a Shuffle indexar alertas y métricas en Elasticsearch. El backend interno de Shuffle
utiliza OpenSearch, no Elasticsearch.

1. Ir a **Apps**
2. Buscar **Elasticsearch**
3. Click en **Download/Install**
4. Click en **Authentication**
5. Configurar:
  - **username**: `elastic`
  - **password**: [Contraseña de Elasticsearch de .env.full]
  - **url**: `<http://elasticsearch:9200`>
6. Click en **Save**
7. Click en **Test**

**CAPTURA:** Screenshot del formulario de autenticación de Elasticsearch en Shuffle.

### Paso 8: creación de workflows

Los workflows en Shuffle definen la lógica de automatización para responder a incidentes. Esta sección crea un workflow
de respuesta a ransomware que integra TheHive, Cortex y Elasticsearch.

**1. Crear Workflow de Respuesta a Ransomware:**
El primer paso es crear un nuevo workflow en Shuffle que orquestará la respuesta automatizada a incidentes de
ransomware.

1. Ir a **Workflows** en Shuffle
2. Click en **New Workflow**
3. Nombre: `Ransomware Response`
4. Descripción: `Workflow automatizado para respuesta a incidentes de ransomware`

**CAPTURA:** Screenshot del formulario de creación de workflow en Shuffle.

**2. Configurar Trigger Webhook:**
El trigger webhook permite que el workflow se inicie cuando se reciba una solicitud HTTP externa, como una alerta de
 o cualquier otro sistema.

1. En el panel izquierdo, buscar **Triggers**
2. Arrastrar **Webhook** al canvas
3. Click en el trigger webhook
4. Nombre: `Ransomware Alert`
5. Guardar

**CAPTURA:** Screenshot del canvas de workflow mostrando el trigger webhook.

**3. Agregar Acción: Crear Caso en TheHive:**
Esta acción crea un caso en TheHive cuando el workflow se ejecuta, permitiendo documentar y gestionar el incidente de
ransomware.

1. En el panel izquierdo, buscar **TheHive** app
2. Arrastrar acción **create_case** al canvas
3. Conectar el webhook a la acción
4. Configurar la acción:
  - **title**: `$exec.alert_id` - Ransomware Detection
  - **description**: `$exec.description`
  - **severity**: `$exec.severity`
  - **tags**: `ransomware,automated`
  - **tlp**: 2 (Amber)
  - **pap**: 2 (Amber)

**CAPTURA:** Screenshot de la configuración de la acción create_case de TheHive.

**4. Agregar Acción: Analizar IoCs con Cortex:**
Esta acción utiliza Cortex para analizar observables (como hashes) con analyzers como VirusTotal, proporcionando
información adicional sobre el malware.

1. Buscar **Cortex** app
2. Arrastrar acción **run_analyzer** al canvas
3. Conectar la acción anterior a esta
4. Configurar:
  - **analyzer**: `VirusTotal_3`
  - **data**: `$exec.hash`
  - **datatype**: `hash`

**CAPTURA:** Screenshot de la configuración de la acción run_analyzer de Cortex.

**5. Agregar Acción: Indexar en Elasticsearch:**
Esta acción indexa los datos del incidente en Elasticsearch para su posterior análisis y consulta.

1. Buscar **Elasticsearch** app
2. Arrastrar acción **create_index** al canvas
3. Conectar la acción anterior a esta
4. Configurar:
  - **index**: `ransomware-alerts`
  - **document**: JSON con todos los datos del incidente

**CAPTURA:** Screenshot de la configuración de la acción create_index de Elasticsearch.

**6. Guardar y Activar Workflow:**
Una vez configuradas todas las acciones, es necesario guardar el workflow y activarlo para que el webhook esté
disponible para recibir solicitudes.

1. Click en **Save** (icono de disquete)
2. Click en **Start** para activar el webhook

**CAPTURA:** Screenshot del workflow completo mostrando todas las acciones conectadas.

**7. Obtener URL del Webhook:**
La URL del webhook es necesaria para que sistemas externos puedan enviar alertas al workflow.

1. Click en el trigger webhook
2. Copiar la **Webhook URL**

**CAPTURA:** Screenshot mostrando la Webhook URL del trigger.

### Paso 9: configuración de MISP

**Sitio Oficial**: [MISP Project](https://www.misp-project.org/)
**Documentación**: [MISP Documentation](https://www.misp-project.org/documentation/)
**GitHub**: [MISP/MISP](https://github.com/MISP/MISP)

MISP es la plataforma de threat intelligence del laboratorio. Permite compartir y consultar IoCs para enriquecer la
respuesta a incidentes. Esta sección configura MISP para su integración con Shuffle.

**1. Acceder a MISP:**
El primer paso es acceder a la interfaz web de MISP para realizar la configuración inicial.
URL: <http://localhost:8083/>

*MISP login no tiene captura disponible*

**2. Credenciales de Admin:**
El usuario administrador se configura durante el despliegue desde `.env.full`:

- Usuario: `admin@soar.local`
- Contraseña: `<MISP_ADMIN_PASSWORD>`
- Cambiar contraseña al primer login

**CAPTURA:** Screenshot del formulario de cambio de contraseña de MISP.

**3. Generar Auth Key:**
La Auth Key es necesaria para que Shuffle pueda autenticarse con MISP y realizar acciones como consultar IoCs y crear
eventos. Esta clave debe guardarse de forma segura.

1. Ir a **Event Actions** > **Automation**
2. Click en **New Auth Key**
3. Copiar el Auth Key

**CAPTURA:** Screenshot de la sección de Auth Keys en MISP.

### Paso 10: pruebas end-to-end

Esta sección verifica que toda la integración del laboratorio SOAR esté funcionando correctamente. Se realizan pruebas
para asegurar que los workflows se ejecuten y que los servicios se comuniquen adecuadamente.

**1. Enviar Alerta de Prueba:**
El script Python envía una alerta de prueba al webhook de Shuffle para iniciar el workflow de respuesta a ransomware.

Usar el script Python:

```bash
python src/soar_lab/simulator/simulate_alerts.py --type malicious --single
```

**CAPTURA:** Screenshot de la salida del script mostrando el webhook enviado y el worker creado en soar_net.

**2. Verificar Ejecución en Shuffle:**
Después de enviar la alerta de prueba, es importante verificar que el workflow se haya ejecutado correctamente en
Shuffle.

1. Ir a **Workflows** en Shuffle
2. Click en el workflow `Ransomware Response`
3. Click en **Executions**
4. Ver la ejecución más reciente

**CAPTURA:** Screenshot de la ejecución del workflow mostrando el estado y resultados.

**3. Verificar Caso en TheHive:**
Es importante verificar que el workflow haya creado correctamente el caso en TheHive con los datos de la alerta.

1. Ir a TheHive en <http://localhost:8100>
2. Verificar que se creó el caso

![Dashboard de TheHive con caso creado](assets/images/thehive/dashboard.png)

**4. Verificar Análisis en Cortex:**
Verifica que el workflow haya ejecutado el analyzer en Cortex y que los resultados estén disponibles.

1. Ir a Cortex en <http://localhost:8101>
2. Verificar el análisis del hash

![Dashboard de Cortex con análisis](assets/images/cortex/dashboard.png)

**5. Verificar Datos en Elasticsearch:**
Finalmente, verifica que los datos del incidente se hayan indexado correctamente en Elasticsearch para su posterior
análisis.

```bash
curl -u elastic:<ELASTIC_PASSWORD> <http://localhost:8200/ransomware-alerts/_search>
```

**CAPTURA:** Screenshot de la respuesta de Elasticsearch mostrando los datos indexados.

### Verificación de configuración

### Resumen de URLs de acceso

Esta tabla resume todas las URLs de acceso a los servicios del laboratorio SOAR, incluyendo rutas de navegación
específicas y credenciales.

**Web Management UI**: `<http://localhost:8085`> (acceso directo) o `<https://soar.local`> a través de Nginx.

| Servicio | URL directa | Vía Nginx `<https://soar.local`> | Credenciales | Notas |
| ---------- | ------------- | ------------------------------- | -------------- | ------- |
| **Web Management** | `<http://localhost:8085/`> | `/` | `WEB_UI_USER` / `WEB_UI_PASSWORD` | SPA principal del panel de operación |
| **Lab API** | `<http://localhost:8000/`> | `/api/` | JWT Bearer (`/auth/login`) | `/docs` y `/openapi.json` |
| **Shuffle UI** | `<http://localhost:8081/`> | No soportado | `SHUFFLE_DEFAULT_USERNAME` / `SHUFFLE_DEFAULT_PASSWORD` | SPA con rutas absolutas; acceso directo obligatorio |
| **Shuffle API** | `<http://localhost:5001/`> | `/shuffle-api/` | `SHUFFLE_DEFAULT_APIKEY` | Base URL interna: `<http://shuffle-backend:5001`> |
| **TheHive** | `<http://localhost:8100/`> | `/thehive/` | admin / contraseña generada por `init_thehive.py` (ver logs) | API key: `THEHIVE_API_KEY` |
| **Cortex** | `<http://localhost:8101/`> | `/cortex/` | admin / contraseña generada por `reset_cortex.py` (ver logs) | API key: `CORTEX_API_KEY` |
| **MISP** | `<http://localhost:8083/`> | No soportado | `MISP_ADMIN_EMAIL` / `MISP_ADMIN_PASSWORD` | Acceso directo obligatorio |
| **Grafana** | `<https://localhost:8084/`> | No soportado | admin / `GRAFANA_ADMIN_PASSWORD` | Datasource Elasticsearch en `soar-metrics` |
| **Docs Site** | `<http://localhost:8086/`> | No soportado | - | Docusaurus / docs-site |
| **Elasticsearch** | `<http://localhost:8200/`> | No expuesto | `elastic` / `ELASTIC_PASSWORD` | Interno `<http://elasticsearch:9200`> |
| **Nginx Health** | - | `/nginx-health` | - | Healthcheck del proxy |

> Los valores `admin`, `elastic` y los nombres de servicio se toman de `.env.example`. Todos los secretos se generan ejecutando
> `make generate-secrets` (`scripts/setup/generate_env.py`). Revisar `.env.full` para las credenciales vigentes.