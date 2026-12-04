---
id: DOC-GOVERNANCE
title: "Governance, Review Status & Final Audit"
description: "Documento consolidado para las FASEs 54–65 del plan de remediación documental. Define matriz de trazabilidad, gobernanza del backlog, validación reproducible, arquitectura, seguridad, API/Docker/observabilidad, testing, operativa, tesis y…"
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
related: [DOC-04-OPERATIONS, DOC-01-GETTING-STARTED, DOC-02-ARCHITECTURE, DOC-GLOSSARY, DOC-06-PROJECT-MANAGEMENT, DOC-OBJECTIVES-SCOPE, DOC-PLAN-MATRIX, DOC-RISKS-DEBT]
tags: [explanation, general, project]
---

## Índice

- [Gobernanza y validación](#gobernanza-y-validación)
  - [1. Gobernanza, trazabilidad y control del backlog (FASE 54)](#1-gobernanza-trazabilidad-y-control-del-backlog-fase-54)
  - [Matriz de trazabilidad requisito → tarea → evidencia → documento → commit (N001)](#matriz-de-trazabilidad-requisito--tarea--evidencia--documento--commit-n001)
  - [Tipificación de cambios (N002)](#tipificación-de-cambios-n002)
  - [Dependencias y orden de ejecución (N003)](#dependencias-y-orden-de-ejecución-n003)
  - [Caducidad de datos volátiles (N004)](#caducidad-de-datos-volátiles-n004)
  - [Registro de decisiones (N005)](#registro-de-decisiones-n005)
  - [Revisión de privacidad y publicación (N006)](#revisión-de-privacidad-y-publicación-n006)
  - [2. Validación reproducible y evidencias (FASE 55)](#2-validación-reproducible-y-evidencias-fase-55)
  - [Manifiesto de evidencias (N007)](#manifiesto-de-evidencias-n007)
  - [Convención de nombres y retención (N008)](#convención-de-nombres-y-retención-n008)
  - [Prueba de entorno limpio reset → up (N009)](#prueba-de-entorno-limpio-reset--up-n009)
  - [Fingerprint del entorno (N010)](#fingerprint-del-entorno-n010)
  - [Plantilla de registro de comandos fallidos (N011)](#plantilla-de-registro-de-comandos-fallidos-n011)
  - [Detección de afirmaciones sin evidencia (N012)](#detección-de-afirmaciones-sin-evidencia-n012)
  - [3. Arquitectura hexagonal y límites de seguridad (FASE 56)](#3-arquitectura-hexagonal-y-límites-de-seguridad-fase-56)
  - [Pruebas de dependencias entre capas (N013)](#pruebas-de-dependencias-entre-capas-n013)
  - [Catálogo puerto → adaptador → implementación (N014)](#catálogo-puerto--adaptador--implementación-n014)
  - [4. Seguridad de secretos, autenticación y cadena de suministro (FASE 57)](#4-seguridad-de-secretos-autenticación-y-cadena-de-suministro-fase-57)
  - [Jerarquía de secretos](#jerarquía-de-secretos)
  - [JWT](#jwt)
  - [Cadena de suministro](#cadena-de-suministro)
  - [5. API, WebSocket y contratos (FASE 58)](#5-api-websocket-y-contratos-fase-58)
  - [6. Docker, red, reset y recuperación (FASE 59)](#6-docker-red-reset-y-recuperación-fase-59)
  - [7. Observabilidad, métricas y calidad de datos (FASE 60)](#7-observabilidad-métricas-y-calidad-de-datos-fase-60)
  - [8. Testing, CI y confiabilidad (FASE 61)](#8-testing-ci-y-confiabilidad-fase-61)
  - [9. Experiencia operativa y documentación (FASE 62)](#9-experiencia-operativa-y-documentación-fase-62)
  - [10. Tesis, resultados y reproducibilidad académica (FASE 63)](#10-tesis-resultados-y-reproducibilidad-académica-fase-63)
  - [11. Cierre y mantenimiento continuo (FASE 64)](#11-cierre-y-mantenimiento-continuo-fase-64)
  - [12. Gobernanza, privacidad, limpieza y consolidación estructural (FASE 65)](#12-gobernanza-privacidad-limpieza-y-consolidación-estructural-fase-65)
  - [Referencias](#referencias)
- [Estado de revisión documental](#estado-de-revisión-documental)
  - [Resumen ejecutivo](#resumen-ejecutivo)
  - [Alcance](#alcance)
  - [Hallazgos principales](#hallazgos-principales)
  - [1. Autenticación y configuración de Elasticsearch/OpenSearch](#1-autenticación-y-configuración-de-elasticsearchopensearch)
  - [2. Shuffle y orquestación](#2-shuffle-y-orquestación)
  - [3. Logs y observabilidad](#3-logs-y-observabilidad)
  - [4. Tests y cobertura](#4-tests-y-cobertura)
  - [5. Documentación y guías operativas](#5-documentación-y-guías-operativas)
  - [6. Seguridad de credenciales](#6-seguridad-de-credenciales)
  - [Evidencia de validación](#evidencia-de-validación)
  - [Riesgos y limitaciones remanentes](#riesgos-y-limitaciones-remanentes)
  - [Recomendaciones](#recomendaciones)
  - [Referencias](#referencias-1)
- [Auditoría final](#auditoría-final)
  - [Alcance](#alcance-1)
  - [Estado del repositorio](#estado-del-repositorio)
  - [Clasificación de archivos encontrados](#clasificación-de-archivos-encontrados)
  - [1. Scripts temporales de remediación (riesgo: bajo, acción: ignorar)](#1-scripts-temporales-de-remediación-riesgo-bajo-acción-ignorar)
  - [2. Artefactos de pruebas y cobertura (riesgo: bajo, acción: ignorar)](#2-artefactos-de-pruebas-y-cobertura-riesgo-bajo-acción-ignorar)
  - [3. Datos de runtime y backups (riesgo: medio, acción: ignorar)](#3-datos-de-runtime-y-backups-riesgo-medio-acción-ignorar)
  - [4. Archivos de documentación generada / legacy (riesgo: bajo-medio, acción: revisar manualmente)](#4-archivos-de-documentación-generada--legacy-riesgo-bajo-medio-acción-revisar-manualmente)
  - [5. Archivos de configuración sensibles (riesgo: alto, acción: confirmar que están ignorados)](#5-archivos-de-configuración-sensibles-riesgo-alto-acción-confirmar-que-están-ignorados)
  - [Cambios aplicados](#cambios-aplicados)
  - [Limitaciones y trabajo pendiente](#limitaciones-y-trabajo-pendiente)
  - [Referencias](#referencias-2)
  - [4. Validación](#4-validación)
  - [Verificación](#verificación)
  - [Criterios de aceptación](#criterios-de-aceptación)
  - [Evidencias](#evidencias)
  - [5. Problemas](#5-problemas)
  - [Limitaciones](#limitaciones)
  - [Riesgos o incidencias](#riesgos-o-incidencias)
  - [Recomendaciones / troubleshooting](#recomendaciones--troubleshooting)
  - [6. Referencias](#6-referencias)

## Gobernanza y validación

Documento consolidado para las FASEs 54–65 del plan de remediación documental. Define matriz de trazabilidad, gobernanza del backlog, validación reproducible, arquitectura, seguridad, API/Docker/observabilidad, testing, operativa, tesis y cierre.

### 1. Gobernanza, trazabilidad y control del backlog (FASE 54)

### Matriz de trazabilidad requisito → tarea → evidencia → documento → commit (N001)

| Requisito | Tarea | Evidencia | Documento actualizado | Estado |
| ----------- | ------- | ----------- | ---------------------- | -------- |
| Hardcoded secrets removidos | FASE 46, FASE 52 | Diff de Compose/script | este documento | ✅ |
| MISP DB bind mount arreglado | FASE 48, FASE 52 | `docker-compose.misp.yml` sin bind; `docker inspect` tipo `volume` | `docs/04-operations.md`, `docs/04-operations.md` | ✅ |
| Grafana funcional | FASE 50, FASE 60 | E2E KPI pasado, datos en `soar-metrics` | `docs/04-operations.md`, `docs/01-getting-started.md` | ✅ |
| Nginx/SSL OK | FASE 47 | `nginx -t`, certificado válido | `docs/04-operations.md` | ✅ |
| Arquitectura hexagonal validada | FASE 56 | `tests/architecture/test_hexagonal_imports.py` | `docs/02-architecture.md` | ✅ |
| Backlog de fases 1022-2760 | Esta sesión | TODOS y documentos generados | este documento | En curso |

> **Responsabilidad:** cada tarea crítica debe tener un responsable, evidencia y estado antes de cerrarse.

### Tipificación de cambios (N002)

| Tipo | Ejemplo | Documento predominante |
| ------ | --------- | -------------------------- |
| Código | Nuevo test de arquitectura | `tests/architecture/`, `pytest.ini` |
| Infraestructura | Ajuste de Compose, volúmenes | `infra/docker/compose/`, `docs/04-operations.md` |
| Seguridad | Eliminación de secretos hardcodeados | este documento |
| Documentación | Expansión de A.6.1 | `docs/thesis/` |
| Pruebas | E2E, unit, smoke | `docs/05-testing.md`, `pytest.ini` |
| Académico | Secciones de la tesis | `docs/thesis/` |

### Dependencias y orden de ejecución (N003)

```mermaid
graph TD
 A[Definir/validar entorno] --> B[Generar secretos con make generate-secrets]
 B --> C[make up]
 C --> D[make health]
 D --> E[pytest tests/e2e/]
 E --> F[Actualizar docs and matriz]
 F --> G[Commit + cierre]
```

### Caducidad de datos volátiles (N004)

- **Credenciales, workflow IDs, API keys:** vigentes solo para el commit/entorno en el que se generaron; regenerar con `make reset && make up`.
- **Capturas/logs:** conservar 30 días como máximo en desarrollo; en CI, se descartan tras el workflow.
- **Versiones de imágenes Docker:** fijar en `.env.example` y Dockerfiles; actualizar tras validación.
- **Resultados de pruebas:** fechar y referenciar al commit; revalidar si cambia código relevante.

### Registro de decisiones (N005)

Las decisiones conscientes que no se derivan automáticamente del código se registran en este plan o en este documento.

### Revisión de privacidad y publicación (N006)

Checklist previo a publicar capturas, logs o artefactos académicos:

- [ ] No aparecen secretos, tokens, IPs internas, nombres de usuario o rutas locales.
- [ ] `.env.full` no se publica (está en `.gitignore`).
- [ ] Certificados y claves privadas (`*.key`, `*.crt`) están en `.gitignore`.

### 2. Validación reproducible y evidencias (FASE 55)

### Manifiesto de evidencias (N007)

Cada artefacto de auditoría debe incluir: hash, fecha, entorno, comando y ubicación.

Ejemplo:

```text
archivo: reports/evidence/e2e_2026-07-19.txt
sha256: <hash>
fecha: 2026-07-19T20:00:00+02:00
entorno: Windows 11 + Docker Desktop 4.x + WSL2
comando: pytest tests/e2e/ -m e2e
resultado: 48 test files (39 TCs) PASSED
```

### Convención de nombres y retención (N008)

| Artefacto | Patrón | Retención |
| ----------- | -------- | ----------- |
| Logs E2E | `e2e_<fecha>_<commit>.log` | 30 días |
| Cobertura | `coverage_<fecha>.xml` | 90 días |
| Backups | `backup_<timestamp>_<tipo>.tar.gz` | según política (default 7 días) |
| Capturas | `screenshot_<TC>_<fecha>.png` | 30 días |

### Prueba de entorno limpio reset → up (N009)

Procedimiento:

1. `make down -v` (limpiar contenedores/volúmenes).
2. Guardar estado: `docker ps -a`, `docker volume ls`, `git status`.
3. `make generate-secrets` y `make up`.
4. `make health`.
5. Comparar estado; no debe quedar ningún contenedor/volumen no definido en Compose.

### Fingerprint del entorno (N010)

Capturar al inicio de cada sesión de auditoría:

```bash
uname -a
python --version
docker --version
docker compose version
make --version
echo "vagrant no disponible (eliminado)"
VBoxManage --version 2>/dev/null || echo "VirtualBox no disponible"
git rev-parse HEAD
```

### Plantilla de registro de comandos fallidos (N011)

| Campo | Valor |
| ------- | ------- |
| Fecha/hora | |
| Comando | |
| Entorno | |
| Salida relevante | |
| Causa raíz | |
| Bloquea a | |
| Impacto | |
| Siguiente acción | |
| Responsable | |

### Detección de afirmaciones sin evidencia (N012)

Control manual/automatizado: todo párrafo que afirme "funciona", "está configurado" o "supera umbral" debe citar prueba, comando, OpenAPI, Compose o artefacto. Revisión como checklist en `docs/05-testing.md`.

### 3. Arquitectura hexagonal y límites de seguridad (FASE 56)

### Pruebas de dependencias entre capas (N013)

- Test: `tests/architecture/test_hexagonal_imports.py`.
- Regla: `src/soar_lab/domain` no importa `infrastructure`, `interfaces`, `application`, `scripts`, `api`, etc.
- Excepciones temporales: documentar en este plan con justificación y fecha de remediación.

### Catálogo puerto → adaptador → implementación (N014)

| Puerto (domain/ports) | Adaptador | Implementación | Consumidor |
| ----------------------- | ----------- | ---------------- | ------------ |
| AlertRepository | SqliteAlertRepository | `src/soar_lab/infrastructure/persistence/sqlite_alert_repository.py` | Casos de uso API |
| BackupDriver | TarBackupDriver | `src/soar_lab/infrastructure/tar_backup_driver.py` | BackupService |
| TokenProviderInterface | JWTTokenProvider | `src/soar_lab/infrastructure/jwt_token_provider.py` | AuthService |
| SystemMetricsInterface | HTTPClient | `src/soar_lab/infrastructure/http_client.py` | AnalyticsService |

> El catálogo se mantiene automáticamente inspeccionando `src/soar_lab/domain/ports/` e `src/soar_lab/infrastructure/**/adapters/`.

### 4. Seguridad de secretos, autenticación y cadena de suministro (FASE 57)

### Jerarquía de secretos

- Origen: `.env.full` generado por `make generate-secrets`.
- Runtime: montado en `/app/.env.full` en `api`; nunca en repositorio.
- Rotación: `make reset` regenera excepto que se haga backup previo.
- Escaneo: `grep -R` y bandit evitan defaults en código/Compose.

### JWT

- Algoritmo: `HS256`.
- `JWT_SECRET_KEY` se genera con `secrets.token_urlsafe(32)`; si no existe, `AuthService` usa `API_AUTH_SECRET`.
- Validación: tests de token expirado/manipulado.

### Cadena de suministro

- Imágenes Docker con tag fijo; `latest` solo en desarrollo experimental.
- Revisar dependencias con `safety`/`bandit`.
- No usar credenciales previsibles en `.env.example`.

### 5. API, WebSocket y contratos (FASE 58)

- Fuente de verdad: `src/soar_lab/interfaces/api/main.py` genera `/openapi.json`.
- `docs/03-api-and-integrations.md` describe los contratos y usa placeholders (`<WEB_UI_PASSWORD>`).
- WebSocket: `src/soar_lab/infrastructure/websocket_manager.py` (si aplica) documenta eventos y payloads.

### 6. Docker, red, reset y recuperación (FASE 59)

- `make up` usa todos los compose files en `infra/docker/compose/`.
- `make reset` respalda `.env.full`, destruye volúmenes y re-levanta.
- `network-watcher` conecta workers de Shuffle a `soar_net` y reescribe `/etc/resolv.conf`.
- MISP DB usa volumen Docker normal (no bind) para evitar `Permission denied` en Windows.

### 7. Observabilidad, métricas y calidad de datos (FASE 60)

- Promtail → Loki → Grafana.
- Índice `soar-metrics`; mapping: `mttr_seconds` float, `@timestamp` date.
- Plugin Elasticsearch incluido nativamente en Grafana 10.3.4 (no requiere `GF_INSTALL_PLUGINS`).
- Grafana en `soar_net` y `logging_net`.

### 8. Testing, CI y confiabilidad (FASE 61)

- `pytest.ini` categoriza: unit, integration, e2e, smoke, kpi, architecture.
- CI: `pytest tests/unit/` y `pytest tests/integration/` ejecutan tests unitarios/integración; `make test-e2e` requiere Docker.
- Quality gates: tests + coverage + bandit.

### 9. Experiencia operativa y documentación (FASE 62)

- Guías: `docs/01-getting-started.md`, `docs/04-operations.md`.
- Inicio rápido: `make generate-secrets && make up && make health && make test-e2e`.

### 10. Tesis, resultados y reproducibilidad académica (FASE 63)

- Secciones clave: `docs/README.md` (Contexto Académico), `docs/04-operations.md` (Anexo A.6.1).
- Resultados: E2E 48 test files (39 TCs) PASSED, MTTR medible en Grafana, arquitectura validada.
- Reproducibilidad: entorno fijado con Docker, Compose y `.env.example`.

### 11. Cierre y mantenimiento continuo (FASE 64)

- Checklist de cierre:
 1. Todos los tests pasan.
 2. Documentación enlazada y libre de secretos.
 3. Informes históricos eliminados.
 4. este documento refleja estado actual.
 5. este documento cerrado.
- Mantenimiento: revisión mensual de secretos, volúmenes, versiones de imagen.

### 12. Gobernanza, privacidad, limpieza y consolidación estructural (FASE 65)

- Consolidar documentos de proyecto en este documento.
- No duplicar contenido en `.bak`.
- Revisar `.gitignore` anualmente.
- Publicar documentación solo tras checklist de privacidad.

### Referencias

- este documento
- `docs/05-testing.md`
- `docs/02-architecture.md`
- `pytest.ini`

## Estado de revisión documental

### Resumen ejecutivo

Este informe recoge el estado final de la auditoría DevOps/QA del SOAR Ransomware Lab tras completar las fases AUDIT-F1 a F12. El despliegue principal (`make up`) finaliza con éxito, todos los servicios esenciales superan `make health`, el contenedor `soar_promtail` ya no reinicia, los tests unitarios alcanzan 1030 passed con 83,62 % de cobertura, y los flujos `make metrics` y `make simulate-malicious` producen resultados correctos. Se corrigieron problemas de autenticación de Elasticsearch, dependencias de Shuffle/OpenSearch, variables de entorno, cobertura de tests y múltiples incongruencias documentales. Quedan pendiente un repaso del target `make test-coverage`.

### Alcance

| Fase | Ámbito | Estado |
| ------ | -------- | -------- |
| AUDIT-F1 | Inspección inicial del repo, Makefiles y Docker Compose | Completada |
| AUDIT-F2 | Validación y ajuste de `docs/01-getting-started.md` | Completada |
| AUDIT-F3 (y sub-tareas 3.1-3.12) | `Makefile.win`, build context, hashes autenticación ES, contraseñas TheHive/Cortex, coexistencia OpenSearch Dashboard health | Completada |
| AUDIT-F4 | Validación Docker: build, contenedores, healthchecks, puertos | Completada |
| AUDIT-F4.1 | Contenedor `soar_promtail` en bucle de reinicio (exit code 139) | Completada |
| AUDIT-F5 | Validación Vagrant/VirtualBox | Obsoleto (Vagrant eliminado) |
| AUDIT-F6 | Validación Nginx + SSL | Completada |
| AUDIT-F7 (y sub-tareas 7.1-7.4) | Tests unitarios, integración, E2E, cobertura >80 % | Completada |
| AUDIT-F8 | Métricas, KPIs, dashboards y gráficas | Completada |
| AUDIT-F9 | Análisis de archivos obsoletos/temporales/debug | Completada |
| AUDIT-F10 | Auditoría de incongruencias y contradicciones | Completada |
| AUDIT-F11 | Actualización de documentación (user_guide, README, etc.) | Completada |
| AUDIT-F12 | Informe final exhaustivo con evidencias | En entrega |

- Componentes críticos revisados: scripts de setup, clientes de integración, Docker Compose, Nginx, certificados, `.gitignore`, tests, documentación y matriz de inconsistencias.

### Hallazgos principales

### 1. Autenticación y configuración de Elasticsearch/OpenSearch

- **Corregido:** `configure_es.py`, `init_thehive.py`, `reset_cortex.py` e `init_shuffle_webhook.py` ahora usan `ELASTIC_USERNAME`/`ELASTIC_PASSWORD` y envían autenticación Basic Auth a Elasticsearch.
- **Corregido:** `cortex.conf` y `thehive.conf` se sincronizan con `ELASTIC_PASSWORD` generado en `.env.full`.
- **Corregido:** `xpack.security.enabled` se deshabilitó en Elasticsearch para evitar incompatibilidades REST con TheHive/Cortex.
- **Corregido:** `docker-compose.opensearch.yml` usa `OPENSEARCH_PASSWORD` en lugar de `OPENSEARCH_ADMIN_PASSWORD` y se añadieron `httpx`/`pyyaml` a las dependencias de test.
- **Documentado:** Se creó `docs/02-architecture.md` explicando por qué coexisten Elasticsearch 7.10.2 (TheHive/Cortex) y OpenSearch 2.10.0 (Shuffle).

### 2. Shuffle y orquestación

- **Corregido:** `orborus` apunta a `<http://opensearch:9200`> en lugar de URL errónea.
- **Corregido:** `shuffle-backend` depende de `opensearch` arrancado.
- **Corregido:** `init_shuffle_webhook.py` genera workflows con formato compatible: `$calc_mttr.message`, campos quoted, parámetro `verify`, y `webhook_info.json` con URLs interna (`webhook_url`) y host (`webhook_url_host`).
- **Corregido:** `send_alert.py` resuelve `BASE_DIR` correctamente a la raíz del repositorio.
- **Corregido:** `src/soar_lab/infrastructure/messaging/__init__.py` ya no importa `*` desde `send_alert`, evitando el `RuntimeWarning` que provocaba `exit code 1` en `make simulate-malicious`.

### 3. Logs y observabilidad

- **Corregido:** `Makefile.win` target `metrics`/`data-generate` usa sintaxis PowerShell `$env:` para evitar problemas de espacios en variables.
- **Corregido:** `grafana-datasources.yml` y `kpi-dashboard.json` adaptados a Grafana 10.3.4; `soar_net` añadido a Grafana para resolver `elasticsearch:9200`.
- **Corregido:** `soar_promtail` se bajó de `grafana/promtail:2.9.9` a `2.9.9` para evitar el segfault en el arranque (exit code 139). El contenedor ahora está activo y envía logs a Loki.

### 4. Tests y cobertura

- **Corregido:** 4 tests fallidos en `test_infrastructure_clients.py` por mocks de Docker.
- **Corregido:** `.coveragerc` se copia al contenedor `soar_api` en `sync-src` y se omiten scripts de setup/integración y el entrypoint de la API del cálculo unitario.
- **Resultado:** `make test-unit` pasa 1030 tests con 83,62 % de cobertura (>80 %).

### 5. Documentación y guías operativas

### 6. Seguridad de credenciales

- **Corregido:** Eliminación de *fallbacks* hardcodeados de contraseñas en scripts de setup, clientes de integración y archivos Compose.
- **Mitigado:** `grafana-datasources.yml` generado en runtime está en `.gitignore`; el template usa placeholders.
- **Limitación remanente:** `.env.full` sigue presente en el historial de Git; se recomienda purgarlo antes de publicar.

### Evidencia de validación

| Verificación | Comando / Método | Resultado |
| -------------- | ------------------ | ----------- |
| `make health` | `make -f Makefile.win health` | TheHive, Cortex, Shuffle, Elasticsearch, API, Web Management, MISP, Grafana, Redis, Nginx, Tenzir: **OK** |
| Contenedores activos | `docker ps --filter name=soar_` | Todos los servicios esenciales `Up`; `soar_promtail` estable con imagen `2.9.9` |
| Tests unitarios | `docker exec soar_api pytest tests/unit -q --cov=src/soar_lab --cov-config=/app/.coveragerc --cov-fail-under=80` | **1030 passed**, cobertura **83,62 %** |
| Métricas/KPIs | `make -f Makefile.win metrics` | `kpis.csv` generado correctamente (1 MTTR value, 1 alerta ransomware, TheHive success) |
| Simulación de alerta | `make -f Makefile.win simulate-malicious` | Alerta enviada correctamente, **exit code 0** tras corregir `__init__.py` |
| Nginx config | `docker run --rm -v "$PWD/infra/docker/config/nginx/nginx.conf:/etc/nginx/nginx.conf:ro" -v "$PWD/infra/docker/config/nginx/ssl:/etc/nginx/ssl:ro" nginx:latest nginx -t` | OK |
| Certificado | `python -c "import ssl; print(ssl._ssl._test_decode_cert('infra/docker/config/nginx/ssl/soar.local.crt'))"` | CN=soar.local, válido hasta 2027-05-18 |
| Promtail segfault | `docker run --rm --entrypoint /usr/bin/promtail grafana/promtail:2.9.9 --version` y `2.9.9 --version` | 2.9.10 falla con `Segmentation fault`; 2.9.9 arranca correctamente |

### Riesgos y limitaciones remanentes

1. **Historial de Git con `.env.full`:** Si el repositorio se hace público, los secretos quedarían expuestos. Acción: rotar todos los secretos y ejecutar `git filter-repo` o `git filter-branch` para purgar el archivo del historial.
2. **Validación Vagrant/VirtualBox (AUDIT-F5):** Obsoleta — Vagrant fue eliminado del proyecto. AUDIT-F5 cerrado como obsoleto.
3. **`make test-coverage`:** El target ejecuta tests de integración/performance que requieren servicios concretos o dependencias adicionales; queda pendiente ajustar su alcance.
4. **Dependencia de Docker Desktop / WSL:** Algunos tests y validaciones (`openssl`, `make certs`) requieren un entorno Linux o WSL; en Windows nativo pueden fallar.
5. **OpenSSL en Windows:** Si no está instalado, `make certs` falla; usar WSL o generar certificados manualmente.

### Recomendaciones

- Completar el purge del historial de `.env.full` antes de publicar el repositorio.
- AUDIT-F5 cerrado como obsoleto (Vagrant eliminado).
- Revisar y ajustar `make test-coverage` para separar tests que requieren servicios desplegados de los tests de cobertura unitaria.
- Mantener este documento y este documento actualizados tras cada cambio arquitectónico.

### Referencias

- este documento
- `docs/05-testing.md`
- `docs/04-operations.md`
- `.gitignore`
- `infra/docker/config/nginx/nginx.conf`

## Auditoría final

### Alcance

### Estado del repositorio

- `git status` muestra **~600 entradas** entre eliminaciones, modificaciones y archivos no trackeados.
- La mayoría de los archivos no trackeados son **scripts de ayuda de remediación**, **artefactos de pruebas**, **datos de runtime** y **documentación generada**.

### Clasificación de archivos encontrados

### 1. Scripts temporales de remediación (riesgo: bajo, acción: ignorar)

Ubicados en la raíz del repositorio. Generados durante sesiones de remediación de documentación y código. No son parte del producto final.

Ejemplos:

- `_append_*.py`
- `_capture_*.py`
- `_check_*.py`
- `_compile_*.py`
- `_count_*.py`
- `_create_*.py`
- `_deduplicate_*.py`
- `_doc_remediation.py`
- `_extend_*.py`
- `_extract_*.py`
- `_final_validation*.py`
- `_fix_*.py`
- `_generate_*.py`
- `_inspect_*.py.txt`
- `_parse_*.py`
- `_process_*.py`
- `_repair_*.py`
- `_run_*.py`
- `_sanitize_docs_secrets.py` (script de limpieza de secretos en docs; se mantiene explícitamente en Git)
- `_sync_*.py`
- `_test_*.py`
- `_update_*.py`
- `_validate_*.py`
- `_utf8_test.txt`
- `__fix_init_webhook.py`
- `check_null_bytes.py`
- `compile_test.py`
- `debug_import.py`
- `fix_broken_imports.py`
- `scan_doc_inconsistencies.py`
- `tmp_*.py`
- `tmp_*.md`

**Decisión:** Se añaden patrones a `.gitignore` para que no aparezcan en futuros `git status`.

### 2. Artefactos de pruebas y cobertura (riesgo: bajo, acción: ignorar)

- `.pytest_cache/`
- `pytest-cache-files-*/`
- `htmlcov/`
- `.coverage`
- `coverage.xml`
- `pytest_collect*.txt`
- `baseline/`

**Decisión:** Ya están cubiertos en gran parte por `.gitignore`; se refuerzan patrones faltantes.

### 3. Datos de runtime y backups (riesgo: medio, acción: ignorar)

- `runtime/logs/`, `runtime/results/`, `runtime/coverage/`, `runtime/backups/`, `runtime/temp/` — directorios de salida de operación.

**Decisión:** Se añade `/runtime/data/` a `.gitignore` (el resto ya estaba parcialmente ignorado). Los directorios se recrean en despliegue o mediante Makefile.

### 4. Archivos de documentación generada / legacy (riesgo: bajo-medio, acción: revisar manualmente)

**Decisión:** Se mantienen por histórico, explícitamente marcados como `legacy` y no se duplican en documentación operativa.

### 5. Archivos de configuración sensibles (riesgo: alto, acción: confirmar que están ignorados)

- `.env.full`
- `.env`
- `.env.testing`
- `.env.local`
- `runtime/config/grafana-datasources.yml` (generado en runtime por `scripts/setup/render_configs.py`)

**Decisión:** Confirmados en `.gitignore`. **Nota histórica:** `.env.full` aparece en commits anteriores del repositorio. El usuario ha decidido no reescribir el historial de Git por el momento; se recomienda rotar esos secretos y considerar un purge posterior si el repositorio se vuelve público.

### Cambios aplicados

- `.gitignore` ampliado con:
  - `/runtime/data/`
  - Patrones para scripts temporales de remediación.
  - `pytest-cache-files-*/`, `pytest_collect*.txt`, `baseline/`.

### Limitaciones y trabajo pendiente

- No se eliminan archivos de la copia de trabajo; solo se configura su ignorancia en futuros commits.
- El historial de Git conserva versiones antiguas de `.env.full`; requiere decisión explícita del usuario para purgarlo (`git filter-branch` / `git filter-repo`).

### Referencias

- `.gitignore`
- este documento — FASE 48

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
- [02-architecture.md](../02-architecture.md)
- [glossary.md](../glossary.md)