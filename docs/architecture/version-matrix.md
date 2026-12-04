---
id: DOC-VERSION-MATRIX
title: "Version Matrix"
description: "Esta matriz resume las versiones canónicas de las dependencias, imágenes Docker y herramientas utilizadas en el repositorio. La fuente de verdad sigue siendo `pyproject.toml`, los archivos `docker-compose*.yml` y `.github/workflows/ci.yml`."
type: reference
subtype: report
audience: [reviewer]
owner: soar-team
status: active
criticality: low
language: es
created: 2026-08-25
last_reviewed: 2026-12-02
next_review: 2028-12-01
review_cycle_days: 730
related: [DOC-04-OPERATIONS, DOC-01-GETTING-STARTED, DOC-03-API-AND-INTEGRATIONS, DOC-GLOSSARY, DOC-02-ARCHITECTURE, DOC-SYSTEM-OVERVIEW, DOC-COMPONENTS, DOC-CODE-STRUCTURE]
tags: [reference, report, architecture]
---

## Índice

- [Matriz de versiones](#matriz-de-versiones)
  - [Proyecto](#proyecto)
  - [Dependencias principales (Python)](#dependencias-principales-python)
  - [Calidad de código y tests](#calidad-de-código-y-tests)
  - [Imágenes Docker](#imágenes-docker)
  - [Core / SOAR](#core--soar)
  - [Bases de datos e índices](#bases-de-datos-e-índices)
  - [Logging y observabilidad](#logging-y-observabilidad)
  - [MISP](#misp)
  - [CI/CD y runners](#cicd-y-runners)
  - [Notas de coherencia](#notas-de-coherencia)
  - [4. Validación](#4-validación)
  - [Verificación](#verificación)
  - [Criterios de aceptación](#criterios-de-aceptación)
  - [Evidencias](#evidencias)
  - [5. Problemas](#5-problemas)
  - [Limitaciones](#limitaciones)
  - [Riesgos o incidencias](#riesgos-o-incidencias)
  - [Recomendaciones / troubleshooting](#recomendaciones--troubleshooting)
  - [6. Referencias](#6-referencias)

## Matriz de versiones

Esta matriz resume las versiones canónicas de las dependencias, imágenes Docker y herramientas utilizadas en el repositorio. La fuente de verdad sigue siendo `pyproject.toml`, los archivos `docker-compose*.yml` y `.github/workflows/ci.yml`.

### Proyecto

| Componente | Versión / Requisito | Fuente |
| ------------ | --------------------- | -------- |
| `soar-lab` (proyecto) | `1.4.0` | `pyproject.toml` |
| Python | `>=3.11` | `pyproject.toml` |
| Node.js (docs-site) | `>=18.0` | `apps/docs-site/package.json` |
| Docusaurus | `^3.0.0` | `apps/docs-site/package.json` |
| React | `^18.2.0` | `apps/docs-site/package.json` |

### Dependencias principales (Python)

| Paquete | Versión mínima | Fuente |
| --------- | ---------------- | -------- |
| FastAPI | `>=0.100.0` | `pyproject.toml` |
| Uvicorn | `>=0.23.0` | `pyproject.toml` |
| Pydantic | `>=2.0.0` | `pyproject.toml` |
| Redis (cliente) | `>=4.0.0` | `pyproject.toml` |
| Docker SDK | `>=6.0.0` | `pyproject.toml` |
| psutil | `>=5.9.0` | `pyproject.toml` |

### Calidad de código y tests

| Herramienta | Versión / Configuración | Fuente |
| ------------- | ------------------------- | -------- |
| pytest | `>=7.0.0` | `pyproject.toml` (`[tool.pytest.ini_options]`) |
| pytest-cov | `>=4.0.0` | `pyproject.toml` |
| pytest-asyncio | `>=0.21.0` | `pyproject.toml` |
| Black | `>=23.0.0` / longitud `100` / `py311` | `pyproject.toml`, `.pre-commit-config.yaml` |
| isort | `>=5.12.0` / perfil `black` | `pyproject.toml`, `.pre-commit-config.yaml` |
| flake8 | `>=6.0.0` / `max-line-length=100` | `pyproject.toml`, `.pre-commit-config.yaml` |
| mypy | `>=1.0.0` / `python_version=3.11` | `pyproject.toml` |
| pre-commit | `>=3.0.0` | `pyproject.toml` |
| ShellCheck | (versión del runner) | `.github/workflows/ci.yml` |

### Imágenes Docker

### Core / SOAR

| Servicio | Imagen | Fuente |
| ---------- | -------- | -------- |
| Redis | `redis:7-alpine` | `infra/docker/compose/docker-compose.core.yml` |
| TheHive | `strangebee/thehive:5.7.8-1` | `infra/docker/compose/docker-compose.core.yml` |
| Shuffle Frontend | `ghcr.io/shuffle/shuffle-frontend:2.2.1` | `infra/docker/compose/docker-compose.core.yml` |
| Shuffle Backend | `ghcr.io/shuffle/shuffle-backend:2.2.1` | `infra/docker/compose/docker-compose.core.yml` |
| Shuffle Orborus | `ghcr.io/shuffle/shuffle-orborus:2.2.1-patched` | `infra/docker/compose/docker-compose.core.yml` |
| Tenzir Node | `tenzir/tenzir:v6.8.1` | `infra/docker/compose/docker-compose.core.yml` |
| Nginx | `nginx:1.25-alpine` | `infra/docker/compose/docker-compose.api.yml` |

### Bases de datos e índices

| Servicio | Imagen | Fuente |
| ---------- | -------- | -------- |
| Elasticsearch | `docker.elastic.co/elasticsearch/elasticsearch:7.10.2` | `infra/docker/compose/docker-compose.yml` |
| OpenSearch | `opensearchproject/opensearch:2.10.0` | `infra/docker/compose/docker-compose.opensearch.yml` |
| OpenSearch Dashboards | `opensearchproject/opensearch-dashboards:2.10.0` | `infra/docker/compose/docker-compose.opensearch.yml` |
| Grafana DB (Postgres) | `postgres:14-alpine` | `infra/docker/compose/logging/docker-compose.logging.yml` |

### Logging y observabilidad

| Servicio | Imagen | Fuente |
| ---------- | -------- | -------- |
| Grafana | `grafana/grafana:10.3.4` | `infra/docker/compose/logging/docker-compose.logging.yml` |
| Loki | `grafana/loki:2.9.10` | `infra/docker/compose/logging/docker-compose.logging.yml` |
| Promtail | `grafana/promtail:2.9.9` | `infra/docker/compose/logging/docker-compose.logging.yml` |

### MISP

| Servicio | Imagen | Fuente |
| ---------- | -------- | -------- |
| MISP DB | `mariadb:10.11` | `infra/docker/compose/docker-compose.misp.yml` |
| MISP Core | `ghcr.io/misp/misp-docker/misp-core:v2.5.44` | `infra/docker/compose/docker-compose.misp.yml` |
| MISP Modules | `ghcr.io/misp/misp-docker/misp-modules:v3.0.9` | `infra/docker/compose/docker-compose.misp.yml` |

### CI/CD y runners

| Componente | Versión | Fuente |
| ------------ | --------- | -------- |
| GitHub Actions runner | `ubuntu-latest` | `.github/workflows/ci.yml` |
| Python CI | `3.11` | `.github/workflows/ci.yml` |
| Node.js CI | `20` | `.github/workflows/ci.yml` |
| Trivy | `master` (`aquasecurity/trivy-action`) | `.github/workflows/ci.yml` |

### Notas de coherencia

- El proyecto requiere **Python 3.11+** en `pyproject.toml` y en `.github/workflows/ci.yml`.
- `apps/docs-site/package.json` declara `node>=18.0`, mientras que CI usa `node-version: '20'`; ambas son compatibles.
- `tenzir/tenzir:v6.8.1` está fijada a una etiqueta de versión; para mayor reproducibilidad se recomienda fijar a un digest SHA en producción.
- Las imágenes `misp-core:v2.5.44` y `misp-modules:v3.0.9` están fijadas a etiquetas de versión; para mayor reproducibilidad se recomienda fijar a un digest SHA.
- Las versiones de Shuffle (`2.2.1`) y TheHive (`5.7.8-1`) coinciden con las variables documentadas en `docs/03-api-and-integrations.md` y este documento (sección 3.10).

---

### 4. Validación

### Verificación

La validación se realiza mediante tests automatizados, health checks y verificación manual del stack.

### Criterios de aceptación

- Todos los servicios críticos responden a health checks
- Los tests unitarios y de integración pasan sin errores
- El composition root cablea correctamente las dependencias

### Evidencias

- Resultados de `pytest` en CI
- `docker ps` mostrando servicios healthy
- Reportes de cobertura en `runtime/coverage/`

---

### 5. Problemas

### Limitaciones

- Algunos componentes requieren Docker-in-Docker para funcionar completamente
- Elasticsearch single-node: estado `yellow` es normal

### Riesgos o incidencias

- Dependencia de imágenes Docker externas para servicios core
- Fragmentación de configuración entre múltiples archivos Compose

### Recomendaciones / troubleshooting

- Usar `make health` tras `make up` para verificar el stack
- Revisar `make logs` si un servicio no responde
- Consultar [04-operations.md](../04-operations.md) para troubleshooting detallado

---

### 6. Referencias

- [01-getting-started.md](../01-getting-started.md)
- [03-api-and-integrations.md](../03-api-and-integrations.md)
- [04-operations.md](../04-operations.md)
- [glossary.md](../glossary.md)