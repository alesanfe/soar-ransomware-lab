---
id: DOC-INFRASTRUCTURE
title: "Iniciar todo el stack (incluye logging)"
description: "Este documento describe la organización de la infraestructura como código del SOAR Ransomware Lab, incluyendo la estructura de `infra/`, el uso de los archivos Docker Compose, la ubicación de configuraciones y scripts."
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
related: [DOC-OBSERVABILITY, DOC-02-ARCHITECTURE, DOC-01-GETTING-STARTED, DOC-CONFIGURATION, DOC-README, DOC-04-OPERATIONS, DOC-CONFIGURATION-OPS, DOC-ANNEX-CONFIGURATION]
tags: [explanation, general, operations]
---

## Índice

- [Infraestructura](#infraestructura)
  - [1. Resumen](#1-resumen)
  - [Objetivo](#objetivo)
  - [Contexto](#contexto)
  - [2. Estructura de `infra/`](#2-estructura-de-infra)
  - [3. Archivos Docker Compose](#3-archivos-docker-compose)
  - [Comandos de uso](#comandos-de-uso)
  - [Perfiles de despliegue](#perfiles-de-despliegue)
  - [4. Redes y puertos](#4-redes-y-puertos)
    - [Redes Docker](#redes-docker)
    - [Puertos de acceso](#puertos-de-acceso)
    - [Nginx como gateway SSL](#nginx-como-gateway-ssl)
  - [Diagramas de arquitectura](#diagramas-de-arquitectura)
  - [Diagrama de contexto](#diagrama-de-contexto)
  - [Diagrama de contenedores Docker](#diagrama-de-contenedores-docker)
  - [Flujo de alerta end-to-end](#flujo-de-alerta-end-to-end)
  - [Volúmenes, healthchecks y DNS interno](#volúmenes-healthchecks-y-dns-interno)
  - [Volúmenes](#volúmenes)
  - [Healthchecks](#healthchecks)
  - [Consideraciones de arranque - contraseñas y dependencias](#consideraciones-de-arranque---contraseñas-y-dependencias)
  - [DNS interno y resolución de nombres](#dns-interno-y-resolución-de-nombres)
  - [Orborus, Cortex analyzers y Network Watcher](#orborus-cortex-analyzers-y-network-watcher)
  - [Orborus](#orborus)
  - [Cortex analyzers](#cortex-analyzers)
  - [Network Watcher](#network-watcher)
  - [Verificación post-arranque](#verificación-post-arranque)
  - [5. Configuraciones centralizadas](#5-configuraciones-centralizadas)
  - [6. Dockerfiles personalizados](#6-dockerfiles-personalizados)
  - [7. Scripts útiles](#7-scripts-útiles)
  - [8. Referencias](#8-referencias)
- [Migración a OpenSearch](#migración-a-opensearch)
  - [Resumen](#resumen)
  - [Alcance](#alcance)
  - [Objetivo](#objetivo-1)
  - [Estado actual](#estado-actual)
  - [Arquitectura objetivo](#arquitectura-objetivo)
  - [Pasos de migración](#pasos-de-migración)
  - [Fase 1: Preparación (backup)](#fase-1-preparación-backup)
  - [Fase 2: Actualizar componentes](#fase-2-actualizar-componentes)
  - [Fase 3: Migración de datos](#fase-3-migración-de-datos)
  - [Fase 4: Validación](#fase-4-validación)
  - [Fase 5: Ajustes](#fase-5-ajustes)
  - [Riesgos identificados](#riesgos-identificados)
  - [Decisión pendiente](#decisión-pendiente)
  - [Recomendación](#recomendación)
  - [Primer paso sugerido](#primer-paso-sugerido)
  - [Plan de rollback](#plan-de-rollback)
  - [Decisiones sobre métricas de Grafana](#decisiones-sobre-métricas-de-grafana)
  - [Referencias](#referencias)

## Infraestructura

### 1. Resumen

### Objetivo

Este documento describe la organización de la infraestructura como código del SOAR Ransomware Lab, incluyendo la estructura de `infra/`, el uso de los archivos Docker Compose, la ubicación de configuraciones y scripts.

### Contexto

La infraestructura del laboratorio se gestiona mediante Docker Compose. Tras la refactorización hacia arquitectura hexagonal, la carpeta `infra/` se ha reorganizado para separar claramente configuraciones, imágenes Docker personalizadas y archivos compose.

---

### 2. Estructura de `infra/`

```text
infra/
├── docker/ # Infraestructura Docker
│ ├── compose/ # Archivos Docker Compose
│ │ ├── docker-compose.yml # Orquestador principal (redes, volúmenes, Elasticsearch)
│ │ ├── docker-compose.core.yml # Redis, TheHive, Cortex, Shuffle
│ │ ├── docker-compose.misp.yml # MISP threat intelligence
│ │ ├── docker-compose.opensearch.yml # Stack OpenSearch adicional
│ │ ├── docker-compose.api.yml # API, docs-site, web-management, nginx
│ │ └── logging/ # Loki, Promtail, Grafana
│ │ └── docker-compose.logging.yml
│ ├── config/ # Configuraciones centralizadas
│ │ ├── nginx/ # nginx.conf y certificados SSL
│ │ └── templates/ # Plantillas (.template) de Cortex, TheHive, Grafana, Promtail
│ ├── cortex-analyzers/ # Analyzers personalizados de Cortex
│ └── images/ # Dockerfiles personalizados
│   ├── cortex/
│   │ └── Dockerfile # Imagen de Cortex con dependencias Python
│   └── orborus/
│     └── Dockerfile # Imagen personalizada de Orborus
```

---

### 3. Archivos Docker Compose

### Comandos de uso

El despliegue recomendado utiliza el `Makefile`:

```bash
# Iniciar todo el stack (incluye logging)
make up

# Detener todo el stack
make down

# Reiniciar
make down && make up
```

Para despliegue manual, los archivos deben especificarse en orden:

```bash
docker compose \
 --env-file .env.full \
 -f infra/docker/compose/docker-compose.yml \
 -f infra/docker/compose/docker-compose.core.yml \
 -f infra/docker/compose/docker-compose.misp.yml \
 -f infra/docker/compose/docker-compose.opensearch.yml \
 -f infra/docker/compose/docker-compose.api.yml \
 -f infra/docker/compose/logging/docker-compose.logging.yml \
 up -d
```

### Perfiles de despliegue

| Compose file | Propósito | Servicios principales |
| --- | --- | --- |
| `infra/docker/compose/docker-compose.yml` | Orquestador base | Redes, volúmenes, `elasticsearch` |
| `infra/docker/compose/docker-compose.core.yml` | Core SOAR | `redis`, `thehive`, `cortex`, `shuffle-frontend`, `shuffle-backend`, `orborus`, `network-watcher`, `tenzir-node` |
| `infra/docker/compose/docker-compose.misp.yml` | Inteligencia de amenazas | `misp-db`, `misp-modules`, `misp` |
| `infra/docker/compose/docker-compose.api.yml` | API y aplicaciones | `api`, `docs-site`, `web-management`, `nginx` |
| `infra/docker/compose/logging/docker-compose.logging.yml` | Observabilidad | `grafana-db`, `grafana`, `loki`, `promtail` |
| `infra/docker/compose/docker-compose.opensearch.yml` | OpenSearch adicional (no se despliega por defecto) | `opensearch`, `opensearch-dashboards` |

---

### 4. Redes y puertos

#### Redes Docker

El laboratorio define varias redes internas para segmentar el tráfico. Aunque el proyecto no usa el campo `profiles:` de Docker Compose, algunas redes y servicios solo se activan si se incluyen los archivos compose correspondientes. `make up` los incluye todos por defecto.

| Red | CIDR | Tipo | Servicios principales | Propósito |
| --- | --- | --- | --- | --- |
| `soar_net` | `10.100.0.0/16` | bridge | Todos los servicios salvo `grafana-db` | Red principal del laboratorio |
| `logging_net` | `172.23.0.0/16` | bridge | `grafana-db`, `grafana`, `loki`, `promtail`, `nginx` | Observabilidad (declarada en `docker-compose.yml` y referenciada en `logging/docker-compose.logging.yml`) |
| `ti_net` | `172.22.0.0/16` | `internal: true` | `elasticsearch`, `redis`, `api`, `shuffle-backend`, `shuffle-frontend` | Inteligencia de amenazas (sin salida a Internet) |
| `bridge` | — | `external: true` | Ninguno directamente | Red por defecto de Docker; declarada por compatibilidad |

`Promtail` está en `soar_net` y `logging_net` para descubrir todos los contenedores y enviar logs a Loki.
Grafana se conecta a `logging_net` y `soar_net` para poder consultar `elasticsearch:9200` y Loki.

> **Nota sobre `ti_net`:** al ser `internal: true`, los contenedores en esta red no tienen salida a Internet. Solo se comunican entre sí y con `soar_net` a través de contenedores que están en ambas.
> **Nota sobre `logging_net`:** `docker-compose.logging.yml` la declara como `external: true` para permitir ejecuciones parciales, pero en un despliegue completo con `make up` la red se crea en el compose base (`docker-compose.yml`).

#### Puertos de acceso

| Servicio | Puerto host | Acceso directo | Vía Nginx (`<https://soar.local`>) |
| ---------- | ------------- | ---------------- | ----------------------------------- |
| Nginx HTTP→HTTPS | 80 | `<http://localhost`> | — |
| Nginx HTTPS | 443 | `<https://localhost`> | — |
| Web Management | 8085 | `<http://localhost:8085`> | `/` |
| Lab API | 8000 | `<http://localhost:8000`> (Swagger en `<http://localhost:8000/docs`>) | `/api/` — Swagger vía Nginx: `<https://soar.local/api/docs`> y `<https://soar.local/api/openapi.json`>. No usar `<https://soar.local:8000/docs`> (Nginx no escucha en 8000). |
| Shuffle UI | 8081 | `<http://localhost:8081`> | No soportado (SPA con rutas absolutas) |
| MISP | 8083 | `<http://localhost:8083`> | No soportado |
| Grafana | 8084 | `<https://localhost:8084`> | No soportado |
| Docs Site | 8086 | `<http://localhost:8086`> | No soportado |
| TheHive | 8100 | `<http://localhost:8100`> | `/thehive/` |
| Cortex | 8101 | `<http://localhost:8101`> | `/cortex/` |
| Elasticsearch | 8200 | `<http://localhost:8200`> | No expuesto |
| OpenSearch Dashboards | 8202 | `<https://localhost:8202`> | No soportado |

#### Nginx como gateway SSL

Nginx escucha en `80` y `443` y actúa como proxy inverso. Los certificados SSL se encuentran en
`infra/docker/config/nginx/ssl/`:

- `soar.local.crt` — Certificado autofirmado.
- `soar.local.key` — Clave privada.

Para evitar advertencias de seguridad en el navegador, importar `soar.local.crt` como autoridad de confianza.
Nginx redirige HTTP a HTTPS y, bajo `443`, enruta los siguientes subpaths:

| Subpath | Backend | Notas |
| --- | --- | --- |
| `/` | `web-management:80` | SPA principal del panel de operación |
| `/api/` | `soar_api:8000` | API REST/SOAR; añade headers CORS |
| `/thehive/` | `soar_thehive:9000` | Proxy con reescritura de path |
| `/cortex/` | `soar_cortex:9001` | Proxy con reescritura de path |
| `/shuffle-api/` | `shuffle-backend:5001` | Endpoint de webhooks y API de Shuffle |
| `/nginx-health` | — | Healthcheck de Nginx |

Servicios con SPA o assets absolutos **no se sirven por subpath** y requieren acceso directo: Shuffle UI (`8081`), MISP (`8083`), Grafana (`8084`), Docs Site (`8086`) Dashboard (`8202`).

> Requisito DNS: el dominio `soar.local` debe resolverse a `127.0.0.1`. En Windows, editar `C:\Windows\System32\drivers\etc\hosts` como administrador.

**Configuración clave de Nginx:**

- Archivo canónico: `infra/docker/config/nginx/nginx.conf`.
- `server_name` por defecto: `soar.local`.
- Redirige HTTP (`80`) a HTTPS (`443`).
- Proxing de WebSockets: el bloque de `/api/` incluye `proxy_set_header Upgrade $http_upgrade;` y `proxy_set_header Connection "upgrade";` para `/ws/logs`.

**Validación básica:**

```bash
# Validar sintaxis del nginx.conf dentro del contenedor
docker exec soar_nginx nginx -t

# Verificar que el puerto 443 responde en soar.local
curl -k -I <https://soar.local/nginx-health>
```

> **Nota:** Nginx es un proxy inverso con terminación TLS, no un WAF completo. Protecciones adicionales (rate limiting avanzado, WAF, mTLS) están fuera del alcance de este despliegue de laboratorio y deben considerarse como trabajo futuro.

### Diagramas de arquitectura

Los siguientes diagramas Mermaid resumen el contexto, los contenedores Docker y el flujo de una alerta.

### Diagrama de contexto

```mermaid
C4Context
title Sistema de Contexto - SOAR Ransomware Lab
Person(operador, "Operador / Analista")
System(soar, "SOAR Ransomware Lab", "Orquesta detección, análisis y contención simulada de ransomware")
System_Ext(siem, "SIEM / EDR")
System_Ext(thehive, "TheHive", "Gestión de casos")
System_Ext(cortex, "Cortex", "Análisis de IoC")
System_Ext(misp, "MISP", "Inteligencia de amenazas")
System_Ext(shuffle, "Shuffle", "Workflows SOAR")
System_Ext(es, "Elasticsearch", "Almacén de eventos y métricas")
System_Ext(grafana, "Grafana / Loki", "Observabilidad")

Rel(operador, soar, "Accede vía navegador", "HTTPS / Web Management")
Rel(siem, soar, "Envía alertas", "HTTP/REST")
Rel(soar, thehive, "Crea y actualiza casos", "HTTP/REST")
Rel(soar, cortex, "Ejecuta analyzers", "HTTP/REST")
Rel(soar, misp, "Enriquece IoCs", "HTTP/REST")
Rel(soar, shuffle, "Dispara workflows y recibe métricas", "HTTP/REST + WebSocket")
Rel(soar, es, "Lee / escribe eventos y KPIs", "HTTP/REST")
Rel(operador, grafana, "Consulta dashboards", "HTTP")
```

### Diagrama de contenedores Docker

```mermaid
graph TB
 subgraph host["Host / Docker Desktop"]
 operator["Operador / Navegador"]
 end

 subgraph nginx_net["Nginx / Edge"]
 nginx["nginx\n:80 / :443"]
 end

 subgraph soar_net["soar_net"]
 api["soar_api\nLab API :8000"]
 webmgmt["web-management\n:8085"]
 shuffle_fe["shuffle-frontend\n:8081"]
 shuffle_be["shuffle-backend\n:5001"]
 thehive["soar_thehive\n:9000"]
 cortex["soar_cortex\n:9001"]
 misp["misp\n:8083"]
 redis["redis\n:6379"]
 nw["network-watcher"]
 sim["simulate_alerts"]
 end

 subgraph ti_net["ti_net"]
 es["elasticsearch\n:9200"]
 end

 subgraph logging_net["logging_net"]
 grafana["grafana\n:8084"]
 loki["loki"]
 promtail["promtail"]
 end

 end

 operator -->|"<https://soar.local"|> nginx
 nginx -->|"/"| webmgmt
 nginx -->|"/api/"| api
 nginx -->|"/thehive/"| thehive
 nginx -->|"/cortex/"| cortex
 nginx -->|"/shuffle-api/"| shuffle_be
 operator -->|":8081 directo"| shuffle_fe
 operator -->|":8083 directo"| misp
 operator -->|":8084 directo"| grafana
 operator -->|":8086 directo"| docs_site
 api --> es
 api --> thehive
 api --> cortex
 api --> misp
 api --> shuffle_be
 shuffle_be --> redis
 sim -->|"webhook"| shuffle_be
 promtail -->|"logs"| loki
 grafana -->|"queries"| loki
 grafana -->|"queries"| es
```

### Flujo de alerta end-to-end

```mermaid
sequenceDiagram
 participant Sim as Simulador /
 participant Shuffle as Shuffle webhook
 participant Backend as Shuffle backend
 participant TheHive as TheHive
 participant Cortex as Cortex
 participant MISP as MISP
 participant ES as Elasticsearch
 participant API as Lab API

 Sim->>Shuffle: POST /api/v1/hooks/{workflow_id}
 Shuffle->>Backend: Reenvía payload de alerta
 Backend->>TheHive: POST /api/v1/case
 TheHive-->>Backend: _id / number
 Backend->>Cortex: POST /api/analyzer/run
 Cortex-->>Backend: resultados (score/veredicto)
 Backend->>MISP: POST /events/add (IoC)
 MISP-->>Backend: eventId
 alt score >= DECISION_SCORE_THRESHOLD or veredicto malicioso
 Backend->>Backend: Acción de contención simulada
 Backend->>TheHive: PATCH /api/v1/case (New → InProgress)
 else score < umbral and benigno
 Backend->>TheHive: PATCH /api/v1/case (FalsePositive)
 end
 Backend->>ES: Indexa métricas KPI (@timestamp, mttr_seconds, ...)
 API->>ES: GET /analytics/kpis/aggregated
 API->>TheHive: GET /soar/thehive/cases
 API->>Cortex: GET /soar/cortex/jobs
 API->>MISP: GET /soar/misp/events
```

### Volúmenes, healthchecks y DNS interno

### Volúmenes

El stack usa una combinación de **volúmenes nombrados de Docker** y **bind mounts** bajo `${ARTIFACTS_DIR:-../../../artifacts}`. Los principales son:

| Volumen (named) | Ruta en contenedor | Servicio principal | Notas |
| ----------------- | -------------------- | -------------------- | ------- |
| `es_data` | `/usr/share/elasticsearch/data` | `elasticsearch` | Bind mount por defecto |
| `thehive_files` | `/opt/thp/thehive/files` | `thehive` | — |
| `cortex_data` | `/var/lib/cortex` | `cortex` | — |
| `shuffle_apps` | `/shuffle-apps` | `shuffle-backend` | Apps descargadas de la App Exchange |
| `shuffle_files` | `/shuffle-files` | `shuffle-backend` | — |
| `redis_data` | `/data` | `redis` | — |
| `nginx_logs` | `/var/log/nginx` | `nginx` | — |
| `misp_db` | `/var/lib/mysql` | `misp-db` | **Volumen Docker normal** (sin bind mount) para evitar `Permission denied` en Windows |
| `misp_files` | `/var/www/MISP/app/files` | `misp` | — |
| `misp_logs` | `/var/www/MISP/app/tmp/logs` | `misp` | — |
| `grafana_db_data` | `/var/lib/postgresql/data` | `grafana-db` | — |
| `grafana_data` | `/var/lib/grafana` | `grafana` | — |
| `loki_data` | `/var/lib/loki` | `loki` | — |

> `docker compose down -v` elimina los volúmenes Docker normales, **pero no** borra los archivos de un bind mount local. Para una limpieza completa en Windows con `misp_db` antiguo como bind mount, revisar manualmente `runtime/data/misp/db/`.

### Healthchecks

La mayoría de servicios definen `healthcheck` en Compose. Casos especiales:

- **Loki**: imagen mínima `grafana/loki` sin `curl`/`wget`/`sh`; **no tiene healthcheck** configurado.
- **docs-site**: healthcheck **deshabilitado** temporalmente por un problema de configuración de Docusaurus.
- **shuffle-backend**: usa `healthcheck: disable: true` y expone su propio endpoint de status.
- **shuffle-frontend**: `curl -fsS <http://localhost:80`>.
- **orborus**: `nc -z shuffle-backend 5001`.
- **network-watcher**: `python -c "import urllib.request; urllib.request.urlopen('<http://localhost:8080/health'>)"`.
- **api**: `python -c "import urllib.request; urllib.request.urlopen('<http://localhost:8000/health'>)"`.
- **thehive/cortex**: `curl` a sus respectivos endpoints de status.

```bash
# Ver estado de salud de todos los contenedores
docker compose ps

# Ver detalle de un healthcheck fallido
docker inspect --format='{{.State.Health.Status}}' soar_<servicio>
```

### Consideraciones de arranque - contraseñas y dependencias

- **Duración del arranque:** tras `make up`, el manager puede requerir 3-5 minutos para aceptar autenticación API.

### DNS interno y resolución de nombres

- Docker embebido proporciona el resolver `127.0.0.11` dentro de cada contenedor.
- Los servicios en `soar_net` se resuelven directamente por nombre (`elasticsearch`, `redis`, `thehive`, `cortex`, `misp`, `shuffle-backend`, `api`, etc.).
- `network-watcher` inyecta en `/etc/hosts` de los workers las IPs reales de `shuffle-backend`, `elasticsearch`, `thehive` y `misp`.
- Si un contenedor no está en la misma red, no se resolverá por nombre. Ejemplo: `grafana` necesita estar en `soar_net` **y** `logging_net` para consultar `elasticsearch:9200`.

### Orborus, Cortex analyzers y Network Watcher

### Orborus

- Sin puerto host expuesto; escucha internamente en `5000` dentro de `soar_net`.
- Monta `/var/run/docker.sock` para crear contenedores de workers de Shuffle.
- Variable `SHUFFLE_ORBORUS_EXECUTION_CONCURRENCY: "5"` limita la concurrencia y evita timeouts bajo carga (TC-03).
- Depende de `elasticsearch` y `shuffle-backend` en estado `service_started`.
- Healthcheck: `nc -z shuffle-backend 5001`.

### Cortex analyzers

- `cortex` se construye desde `infra/docker/images/cortex/Dockerfile` e incluye `cortexutils`.
- Ejecuta analyzers como contenedores Docker adicionales; por ello monta `/var/run/docker.sock`.
- Los analyzers necesitan acceso a `soar_net` y a servicios como `thehive`, `misp`, `elasticsearch`.
- `network-watcher` conecta automáticamente los workers de Shuffle (y por tanto los analyzers invocados desde workflows) a `soar_net` e inyecta hosts.

### Network Watcher

- Imagen/entrypoint: `src/soar_lab/infrastructure/network_watcher/network_watcher.py`.
- Puerto host `15130` mapeado al contenedor `8080`.
- Funciones principales:
 1. Conectar workers de Shuffle a `soar_net`.
 2. Inyectar `/etc/hosts` con IPs reales de `shuffle-backend`, `elasticsearch`, `thehive`, `misp`.
 3. Reescribir `/etc/resolv.conf` a `127.0.0.11`.
- Operación, logs y recuperación manual en [sección 3.9 Network watcher](observability.md#network-watcher).

### Verificación post-arranque

Después de `make up` (o el comando `docker compose` equivalente), ejecutar desde la raíz del repositorio:

```bash
# Estado general del stack
make health
# o
docker compose ps

# Healthchecks de borde
curl -k <https://soar.local/nginx-health>
curl -k <https://soar.local/api/health>
curl <http://localhost:8000/health>
curl <https://localhost:8084/api/health>

# Swagger / OpenAPI de la Lab API
curl -k <https://soar.local/api/openapi.json> | head -c 200
curl -k <https://soar.local/api/docs>

# Validar credenciales sincronizadas
make validate-credentials

# Webhook de Shuffle
cat reports/validation/results/webhook_info.json | python -m json.tool

# Comprobar que los logs llegan a Loki
curl <https://localhost:8084/api/datasources>

# Ver actividad del network-watcher
docker logs -f soar_network_watcher
```

Si `docker compose ps` muestra contenedores `unhealthy`:

1. Consultar logs del servicio: `docker logs <contenedor>`.
2. Revisar dependencias `depends_on` (p. ej. `elasticsearch` debe estar `healthy`).
3. Para workers de Shuffle que no resuelven nombres, reiniciar `soar_network_watcher` y luego el worker.

### 5. Configuraciones centralizadas

Todas las configuraciones de servicios Docker se han centralizado en `infra/docker/config/`:

- `nginx/` — Configuración de Nginx y certificados SSL (`nginx.conf`, `ssl/`)
- `templates/` — Plantillas de configuración (`cortex.conf.template`, `thehive.conf.template`, `grafana-datasources.yml.template`, `promtail-config.yml.template`)

Los archivos Docker Compose montan estas configuraciones mediante rutas relativas:

```yaml
volumes:
  - ../config/nginx/nginx.conf:/etc/nginx/nginx.conf:ro
  - ../config/cortex.conf:/etc/cortex/application.conf:ro
  - ../config/thehive.conf:/etc/thehive/application.conf:ro
```

---

### 6. Dockerfiles personalizados

Las imágenes Docker personalizadas se encuentran en varios puntos del repositorio:

- `infra/docker/images/cortex/Dockerfile` — Extiende la imagen oficial de TheHive Cortex (`thehiveproject/cortex:3.2.0-1`) para instalar dependencias Python (`cortexutils`) necesarias para analyzers.
- `src/soar_lab/infrastructure/network_watcher/Dockerfile` — Imagen ligera basada en `python:3.11-alpine` para el `network-watcher`. Instala `socat` y la librería `docker==7.1.0`.
- `apps/api/Dockerfile` — Imagen `python:3.11-slim` que instala el paquete `soar-lab` con dependencias de test, copia `src/`, `tests/` y los documentos estáticos de la aplicación (`api-docs.html` y la carpeta `docs/` desde el componente `apps/api`), y ejecuta la API con `uvicorn` (`soar_lab.interfaces.api.composition:create_app`).
- `apps/docs-site/Dockerfile` — Imagen Node.js basada en `node:lts-alpine` para servir Docusaurus en modo desarrollo (`npm run start`) en el puerto `8080` (mapeado a `8086` en host).
- `apps/web-management/Dockerfile` — Imagen `nginx:1.25-alpine` que sirve los archivos estáticos `index.html`, `styles.css`, `script.js` y `nginx.conf`.

Referencias en compose:

```yaml
services:
 cortex:
 build:
 context: ../images/cortex
 dockerfile: Dockerfile
```

> **Nota:** `network-watcher` se construye desde `src/soar_lab/infrastructure/network_watcher/` (no desde `infra/docker/images/`), ya que su código forma parte del paquete Python. `apps/api` también contiene su propio Dockerfile y se despliega desde `infra/docker/compose/docker-compose.api.yml`.

---

### 7. Scripts útiles

- `tests/runners/run_e2e_tests.sh` — Ejecuta un test E2E dentro del contenedor `soar_api`.
- `src/soar_lab/infrastructure/network_watcher/` — Código Python para conectar dinámicamente workers de Shuffle a `soar_net`.
- `src/soar_lab/simulator/simulate_alerts.py` — Simulador de alertas SIEM para pruebas.
- `scripts/setup/` — Generación de certificados (`gen_certs.sh`) y secretos (`generate_secrets.py`).
- `scripts/setup/init_shuffle_webhook.py` — Inicialización del webhook de ransomware en Shuffle.
- `scripts/maintenance/` — Limpieza de volúmenes, backups y ejecuciones stale de Shuffle.

---

### 8. Referencias

- [Arquitectura Docker](../02-architecture.md)
- [Arquitectura general](../02-architecture.md)
- [Guía de usuario](../01-getting-started.md)
- [Manual de configuración](configuration.md#configuración)
- [README principal](../README.md)

## Migración a OpenSearch

### Resumen

Este documento describe el plan para migrar los servicios del SOAR Ransomware Lab (TheHive, Cortex y las métricas
`soar-metrics`) de Elasticsearch 7.10.2 a OpenSearch 2.10.0 en un entorno de producción. Se incluye el estado actual
del stack, la arquitectura objetivo, las fases de migración, los riesgos identificados, el plan de rollback y las
decisiones pendientes relativas a las métricas de Grafana.

### Alcance

- **Qué cubre**: Plan de migración de Elasticsearch 7.10.2 a OpenSearch 2.10.0 para TheHive, Cortex, la API del
 laboratorio y las métricas `soar-metrics`. Incluye fases de preparación, actualización de componentes, migración de
 datos, validación y ajustes, así como riesgos, recomendaciones, plan de rollback y decisiones sobre los dashboards
 de Grafana.
- **Límites**: No cubre la migración de Shuffle (ya usa OpenSearch 2.10.0) ni de MISP (no depende de Elasticsearch).
 No detalla procedimientos operativos de despliegue en producción fuera del laboratorio ni la configuración detallada
 de OpenSearch Dashboards más allá del reemplazo del dashboard heredado.
- **Dependencias**:
  - `infra/docker/compose/docker-compose.yml` y `infra/docker/compose/docker-compose.core.yml`
  - `.env.full` (variables de entorno del stack)
  - Imágenes `opensearchproject/opensearch:2.10.0`, `opensearchproject/opensearch-dashboards:2.10.0`,
 `strangebee/thehive:5.4.0` (o `thehiveproject/thehive:4.1`) y `strangebee/cortex:3.1.7`
  - Tests de integración y E2E (`tests/integration/test_shuffle_integration.py`, `tests/e2e/`)
  - Dashboards de Grafana (`infra/docker/compose/logging/kpi-dashboard.json`)

### Objetivo

Migrar TheHive, Cortex y las métricas del SOAR Ransomware Lab de Elasticsearch 7.10.2 a OpenSearch 2.10.0.
Shuffle ya usa OpenSearch; el objetivo es consolidar el resto de servicios que permanecen en Elasticsearch.

### Estado actual

> **Situación real (noviembre 2026):** Shuffle ya usa OpenSearch 2.10.0 como backend (`SHUFFLE_OPENSEARCH_URL=<http://opensearch:9200`>).
> **TheHive ya migró a 5.7.8-1 (TH-001) con almacenamiento embebido** — quedó fuera del perímetro de este plan.
> Cortex 3.2.0 permanece en Elasticsearch 7.10.2 (librería `elastic4play` incompatible con OpenSearch 2.x).
> La API del laboratorio y las métricas `soar-metrics` también usan Elasticsearch 7.10.2.

| Servicio | Imagen actual | Estado |
| --------------- | -------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------- |
| Elasticsearch | `docker.elastic.co/elasticsearch/elasticsearch:7.10.2` | Activo para Cortex, API y `soar-metrics`; Shuffle ya migrado a OpenSearch; TheHive usa storage embebido |
| Dashboard heredado de Elasticsearch | Imagen original del dashboard de Elasticsearch 7.10.2 (consultar histórico) | No desplegado en el stack actual; dependiente de ES si se usara |
| TheHive | `strangebee/thehive:5.7.8-1` | NO compatible con OpenSearch 2.x |
| Shuffle | `ghcr.io/shuffle/shuffle-backend:2.2.1` | Compatible con OpenSearch; ya apunta a OpenSearch 2.10.0 (`SHUFFLE_OPENSEARCH_URL`) |
| MISP | `ghcr.io/misp/misp-docker/misp-core:v2.5.44` | No depende de ES |

### Arquitectura objetivo

| Servicio | Imagen objetivo | Notas |
| ----------------------- | ----------------------------------------------------------- | ------------------------------------------ |
| OpenSearch | `opensearchproject/opensearch:2.10.0` | Reemplaza Elasticsearch |
| OpenSearch Dashboards | `opensearchproject/opensearch-dashboards:2.10.0` | Reemplaza el dashboard heredado de Elasticsearch |
| TheHive | `strangebee/thehive:5.7.8-1` (ya migrado, TH-001) | Storage embebido JanusGraph/Lucene — fuera del perímetro ES/OS |
| Cortex | `strangebee/cortex:3.1.7` | Necesita TheHive 4/5 |
| Shuffle | Se mantiene | Apunta a OpenSearch |
| MISP | Se mantiene | - |

### Pasos de migración

### Fase 1: Preparación (backup)

1. Detener todos los contenedores
2. Backup de volúmenes (`es_data`, `thehive_files`, `cortex_data`)
3. Snapshot de índices Elasticsearch en path de backup
4. Guardar configuraciones de `.env.full`

### Fase 2: Actualizar componentes

1. Reemplazar `infra/docker/compose/docker-compose.yml`:
  - `elasticsearch:7.10.2` → `opensearch:2.10.0`
  - Ajustar variables de entorno de OpenSearch
  - Cambiar puerto/paths si es necesario
  - Ajustar healthcheck
2. Reemplazar `infra/docker/compose/docker-compose.core.yml`:
  - ~~`thehive:3.5.2-1` → `thehive:5.4.0`~~ — **ejecutado**: `thehive:5.7.8-1` con storage embebido (TH-001), sin ES/OpenSearch
  - Cortex permanece en ES 7.10.2 (sin cambio en esta fase)
3. Reemplazar el dashboard heredado de Elasticsearch 7.10.2 por OpenSearch Dashboards.
4. Shuffle ya está configurado para OpenSearch (`SHUFFLE_OPENSEARCH_URL=<http://opensearch:9200`>);
 no requiere cambios adicionales en este paso.

### Fase 3: Migración de datos

Opción A - Snapshot/Restore (recomendada si es viable):

1. Crear snapshot en Elasticsearch 7.10.2
2. Montar snapshot en OpenSearch 2.10.0
3. Restaurar índices

Opción B - Reindexación:

1. Iniciar OpenSearch vacío
2. Usar Logstash con input Elasticsearch y output OpenSearch
3. Reindexar datos relevantes

Opción C - Fresh deploy (para lab nuevo):

1. No migrar datos
2. Reconfigurar Shuffle/TheHive desde cero

### Fase 4: Validación

1. Health check OpenSearch: `GET /_cluster/health`
2. Health check Shuffle: `GET /api/v1/health`
3. TheHive 4/5 se conecta a OpenSearch
4. Tests de integración: `pytest tests/integration/test_shuffle_integration.py`
5. Tests E2E: `pytest tests/e2e/`

### Fase 5: Ajustes

1. Actualizar datasources de Grafana (la URL puede seguir siendo `opensearch:9200`)
2. Reemplazar los dashboards heredados por los de OpenSearch Dashboards
3. Documentar nuevas URLs y credenciales
4. Actualizar `nginx` si redirige al dashboard heredado de Elasticsearch

### Riesgos identificados

| Riesgo | Impacto | Mitigación |
| ----------------------------------------------------------------------------------------- | --------- | ---------------------------------- |
| ~~TheHive 3.5.2 → 4/5 requiere migración de base de datos~~ — resuelto en TH-001 (fresh start, storage embebido) | — | Ejecutado |
| Cortex con OpenSearch 2.x puede requerir `compatibility.override_main_response_version` | Medio | Probar con TheHive 4/5 |
| Los dashboards heredados no migran automáticamente | Medio | Recrear en OpenSearch Dashboards |
| Elasticsearch 7.10.2 → OpenSearch 2.10.0 snapshot puede fallar | Medio | Usar reindexación como fallback |

### Decisión pendiente

Para migrar a OpenSearch en producción es necesario:

1. ~~Actualizar TheHive 3.5.2 a TheHive 4/5~~ — **ejecutado**: TheHive 5.7.8-1 con storage embebido (TH-001), no requiere ni ES ni OpenSearch
2. Reemplazar el dashboard heredado de Elasticsearch por OpenSearch Dashboards
3. Migrar/resetear datos (Cortex y métricas `soar-*` siguen en ES 7.10.2)

### Recomendación

Para un entorno de producción real, la migración a OpenSearch es la solución correcta y gratuita. Sin embargo, requiere
un esfuerzo de migración significativo y no puede hacerse en un solo paso sin validar cada componente.

### Primer paso sugerido

Realizar una migración por fases, empezando por un entorno de staging donde:

1. Se reemplace Elasticsearch por OpenSearch 2.10.0
2. Se valide que Shuffle funciona correctamente
3. Se integre TheHive 4/5 con OpenSearch

### Plan de rollback

| Paso | Acción | Comando / Referencia |
| ------ | ----------------------------------------------------------------------------------- | ------------------------------------------------------------------------- |
| 1 | Detener stack migrado | `docker compose -f infra/docker/compose/docker-compose.yml -f ... down` |
| 2 | Restaurar volúmenes desde backup (`es_data`, `thehive_files`, `cortex_data`) | `docker volume rm ...` y recrear desde snapshot o `tar` |
| 3 | Restaurar `.env.full` y compose files originales | `git checkout -- .env.full infra/docker/compose/*.yml` |
| 4 | Levantar stack original con Elasticsearch 7.10.2 | `make up` |
| 5 | Verificar healthchecks (`GET /_cluster/health`, TheHive `/api/v1/status/public`, `/health`) | `curl` / `docker ps` |
| 6 | Re-ejecutar `pytest tests/e2e/` y `tests/integration/test_shuffle_integration.py` | `pytest` |

> **Nota:** Conservar siempre los backups de volúmenes y snapshots antes de iniciar la migración. El rollback completo
> es viable si los volúmenes originales no se eliminaron (`docker compose down -v` sin backup implica pérdida de datos).

### Decisiones sobre métricas de Grafana

- **Datasource actual:** Grafana apunta a `elasticsearch:9200` con índice `soar-metrics` (). En
 OpenSearch, el datasource debe seguir apuntando al mismo nombre de servicio (`opensearch:9200`) tras levantar el
 contenedor reemplazado.
- **Mapping `soar-metrics`:** el mapping vigente (`mttr_seconds` float, `@timestamp` date) se replica en OpenSearch
 mediante `init_shuffle_webhook.py` o script equivalente.
- **Dashboards:** `infra/docker/compose/logging/kpi-dashboard.json` usa consultas Elasticsearch DSL compatibles con
 OpenSearch 2.x; no requieren cambios sintácticos, solo actualizar el datasource UID si se regenera.
- **Decisiones pendientes:**
 1. Si se usa `compatibility.override_main_response_version` en OpenSearch para TheHive/Cortex, documentar el flag en
 `docker-compose.yml`.
 2. Evaluar si se reemplaza Grafana datasource por `grafana-opensearch-datasource` plugin para soportar funciones
 avanzadas; esto es opcional.

### Referencias

- [OpenSearch Documentation](https://opensearch.org/docs/latest/) — Documentación oficial de OpenSearch 2.x.
- [OpenSearch Dashboards](https://opensearch.org/docs/latest/dashboards/index/) — Guía de OpenSearch Dashboards.
- [TheHive 5.x Documentation](https://docs.thehive.pl/) — Documentación de TheHive 5 (Strangebee).
- [Cortex Documentation](https://docs.thehive.pl/cortex/) — Documentación de Cortex (Strangebee).
- [Shuffle Documentation](https://shuffler.io/docs) — Documentación de Shuffle SOAR.
- `infra/docker/compose/docker-compose.yml` — Definición del stack principal (Elasticsearch/OpenSearch).
- `infra/docker/compose/docker-compose.core.yml` — Definición de TheHive y Cortex.
- `infra/docker/compose/logging/kpi-dashboard.json` — Dashboard de KPIs de Grafana.
- [Elasticsearch to OpenSearch Migration Guide](https://opensearch.org/docs/latest/migrate-data/index/) — Guía
 oficial de migración de Elasticsearch a OpenSearch.