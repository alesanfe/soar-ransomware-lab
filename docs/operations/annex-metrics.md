---
id: DOC-ANNEX-METRICS
title: "Requisito: stack levantado y .env.full cargado"
description: "Este apéndice consolida la información necesaria para reproducir las métricas del proyecto, identificar versiones verificadas, entender la trazabilidad del código y enlazar con el glosario de acrónimos."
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
related: [DOC-GLOSSARY, DOC-04-OPERATIONS, DOC-CONFIGURATION, DOC-CONFIGURATION-OPS, DOC-ANNEX-CONFIGURATION, DOC-INFRASTRUCTURE, DOC-MANAGEMENT, DOC-BACKUP-RESTORE]
tags: [explanation, general, operations]
---

## Índice

- [Anexo: Métricas, versiones, trazabilidad y glosario](#anexo-métricas-versiones-trazabilidad-y-glosario)
  - [Glosario de acrónimos](#glosario-de-acrónimos)
  - [Métricas observadas, objetivos y umbrales](#métricas-observadas-objetivos-y-umbrales)
  - [Composition Root](#composition-root)
  - [Estructura hexagonal del código](#estructura-hexagonal-del-código)
  - [Distinción entre Elasticsearch, OpenSearch y OpenSearch Dashboards](#distinción-entre-elasticsearch-opensearch-y-opensearch-dashboards)
  - [Estado de capacidades (implementado / simulado / planificado / no verificado)](#estado-de-capacidades-implementado--simulado--planificado--no-verificado)
  - [Trabajo futuro y límites del alcance](#trabajo-futuro-y-límites-del-alcance)
  - [Scripts de mantenimiento](#scripts-de-mantenimiento)
  - [SSO / OIDC (Keycloak + oauth2-proxy)](#sso--oidc-keycloak--oauth2-proxy)
  - [Escalado horizontal del API (multi-worker)](#escalado-horizontal-del-api-multi-worker)
  - [Registro de cambios](#registro-de-cambios)
- [Análisis experimental de KPIs (EXP)](#análisis-experimental-de-kpis-exp)
- [Auditoría de mutation testing (MUT)](#auditoría-de-mutation-testing-mut)

## Anexo: Métricas, versiones, trazabilidad y glosario

Este apéndice consolida la información necesaria para reproducir las métricas del proyecto, identificar versiones verificadas, entender la trazabilidad del código y enlazar con el glosario de acrónimos.

### Glosario de acrónimos

Los acrónimos técnicos (MTTR, KPI, E2E, CORS, JWT, SSO, MFA, WAF, IaC, etc.) se definen en [docs/glossary.md](../glossary.md). Al introducir un acrónimo en cualquier documento nuevo, escribir la expansión completa la primera vez y enlazar al glosario para la definición detallada.

### Métricas observadas, objetivos y umbrales

- **Observada**: valor real obtenido de las ejecuciones del workflow y almacenado en el índice `soar-metrics`.
- **Objetivo**: valor deseado para la mejora continua del laboratorio.
- **Umbral (`threshold_p50`, `threshold_p90`)**: límite que una métrica observada no debería superar.

| Métrica | Definición | Umbral actual | Procedimiento de verificación |
| --------- | ------------ | --------------- | ------------------------------- |
| **MTTR** | Tiempo medio desde la detección de la alerta hasta la finalización del workflow (segundos) | P50 ≤ 120 s, P90 ≤ 180 s | Ver `soar-metrics` en Elasticsearch o el dashboard de Grafana |
| **P50** | Percentil 50 de los tiempos de respuesta observados | ≤ 120 s | Consulta ES `percentiles` sobre `mttr_seconds` |
| **P90** | Percentil 90 de los tiempos de respuesta observados | ≤ 180 s | Consulta ES `percentiles` sobre `mttr_seconds` |

**Comandos reproducibles para MTTR / percentiles:**

```bash
# Requisito: stack levantado y .env.full cargado
set -a; source .env.full; set +a

# 1. Contar documentos en soar-metrics
curl -s -u "elastic:${ELASTIC_PASSWORD}" \
 "<http://localhost:8200/soar-metrics/_count">

# 2. Calcular MTTR promedio y percentiles
curl -s -u "elastic:${ELASTIC_PASSWORD}" \
 -H "Content-Type: application/json" \
 -X POST "<http://localhost:8200/soar-metrics/_search?size=0"> \
 -d '{
 "aggs": {
 "avg_mttr": {"avg": {"field": "mttr_seconds"}},
 "percentiles_mttr": {"percentiles": {"field": "mttr_seconds", "percents": [50, 90]}}
 }
 }'

# 3. Verificar dashboard de Grafana
# Acceder a <https://localhost:8084> y seleccionar "SOAR Ransomware KPI"
```

**Interpretación de las cifras documentadas**:

- Los valores `MTTR 31.85 s` y `P50 17.36 s` son **resultados de ejecuciones de prueba** en el entorno de laboratorio; dependen de la carga, recursos y latencia de red.
- Para validarlas en otro entorno, ejecutar los tests E2E (`pytest tests/e2e/ -m e2e`) y repetir las consultas anteriores.
- La fuente de verdad es el índice `soar-metrics`; Grafana y `runtime/results/kpis.csv` son vistas derivadas.

### Composition Root

El `CompositionRoot` en `src/soar_lab/interfaces/api/composition.py` ensambla los adaptadores de infraestructura con los puertos del dominio. Los elementos principales son:

| Instancia | Puerto / Rol | Implementación | Uso típico |
| ----------- | -------------- | ---------------- | ------------ |
| `config_provider` | Configuración centralizada | `InfrastructureConfigProvider` (`src/soar_lab/infrastructure/config_provider.py`) | Lee `Settings` y `.env.full`; resuelve JWT secret, CORS, URLs de servicios |
| `storage` | Almacenamiento de archivos | `FilesystemStorage` (`src/soar_lab/infrastructure/filesystem_storage.py`) | Guarda resultados CSV, backups temporales, artefactos |
| `alert_repository` | Repositorio de alertas | `SqliteAlertRepository` / `InMemoryAlertRepository` (`src/soar_lab/infrastructure/persistence/` y `src/soar_lab/infrastructure/`) | Persistencia de alertas durante la ejecución del workflow |
| `http_client` | Cliente HTTP genérico | `AioHTTPClient` (`src/soar_lab/infrastructure/http_client.py`) — fachada async sobre `requests` | Peticiones a TheHive, Cortex, Shuffle, MISP |
| `backup_driver` | Backup comprimido | `TarBackupDriver` (`src/soar_lab/infrastructure/tar_backup_driver.py`) | Genera `soar_backup_*.tar.gz` |
| `test_runner` | Ejecutor de tests | `PytestTestRunner` (`src/soar_lab/infrastructure/pytest_test_runner.py`) | Lanza `pytest` con los marcadores adecuados |
| `health_checker` | Chequeos de salud | `HTTPHealthCheckAdapter` + `HealthService` (`src/soar_lab/infrastructure/monitoring/`) | Verifica servicios externos y expone `/health` |
| `websocket_manager` | WebSocket `/ws/logs` | `ConnectionManager` (`src/soar_lab/infrastructure/websocket_manager.py`) | Streaming de logs a clientes conectados |

Las dependencias se inyectan en `src/soar_lab/interfaces/api/main.py` a través de `lifespan` o de `get_*` helpers definidos en el propio `main.py` y en `src/soar_lab/interfaces/api/route_helpers.py`.

### Estructura hexagonal del código

La organización de `src/soar_lab/` sigue arquitectura hexagonal/ports-and-adapters:

- `domain/`: entidades, value objects, puertos y reglas de negocio puro.
- `application/`: casos de uso (`auth_service`, `backup_service`, `analytics_service`, `health_service`, etc.).
- `infrastructure/`: adaptadores (clientes HTTP, repositorios, drivers, gestores).
- `interfaces/`: puntos de entrada (FastAPI, CLI, WebSocket).
- `config/`: carga centralizada de variables de entorno y validación.
- `scripts/`: scripts de inicialización, setup y mantenimiento.

Ver detalles en:

- `docs/02-architecture.md`

### Distinción entre Elasticsearch, OpenSearch y OpenSearch Dashboards

| Componente | Rol en el laboratorio | Imagen / versión | Puerto host | Notas |
|------------|-----------------------|------------------|-------------|-------|
| **Elasticsearch** | Motor de búsqueda para TheHive, Cortex y métricas SOAR (índices `soar-alerts`, `soar-metrics`) | `docker.elastic.co/elasticsearch/elasticsearch:7.10.2` | `8200` | Usado por TheHive, Cortex, Grafana, KPIs y Lab API |
| **OpenSearch** | Backend interno de Shuffle (almacenamiento de workflows y ejecuciones) | `opensearchproject/opensearch:2.10.0` | `8201` (por defecto en `.env.example`) | Motor principal actual de Shuffle; no es una migración futura |

La documentación operativa debe referirse al nombre completo del servicio (`elasticsearch` para el core del laboratorio, `opensearch` para el backend de Shuffle, `opensearch-dashboards` para la interfaz de visualización de OpenSearch) para evitar ambigüedades. No se usa Kibana; Grafana es la herramienta de visualización central.

### Estado de capacidades (implementado / simulado / planificado / no verificado)

Esta tabla complementa la matriz de integraciones de la sección 4. Los estados se extraen del código y de los tests; en caso de discrepancia prevalece el comportamiento verificable.

| Capacidad | Estado | Notas |
| ----------- | -------- | ------- |
| Webhook → Shuffle | Implementado | `scripts/setup/init_shuffle_webhook.py` |
| Creación/actualización de casos en TheHive | Implementado | Cliente y tests de integración |
| Ejecución de analyzers en Cortex | Implementado | Requiere API key y apps descargadas |
| Enriquecimiento MISP y correlación de IoCs | Implementado | Sincronización bidireccional puede requerir ajuste manual |
| Cálculo e indexado de KPIs (MTTR) | Implementado | Índice `soar-metrics` |
| Dashboard de Grafana | Implementado | Datasource y `kpi-dashboard.json` |
| Contención real de endpoints | Simulado | `notify.sh` / `api/v1/contain` registran la acción; no modifican hosts reales sin agente EDR |
| MFA / SSO | Implementado (opt-in) | Overlay `docker-compose.sso.yml`: Keycloak + oauth2-proxy en :8088/:8089 — ver §7.9 |
| WAF / mTLS avanzado | Planificado / No verificado | Nginx actúa como proxy inverso con certificado autofirmado |
| Alta disponibilidad | Planificado | Despliegue single-host actual |
| Notificaciones por SMS / ticket externo | No implementado | Puede añadirse como workflow futuro |

### Trabajo futuro y límites del alcance

Capacidades que quedan fuera del alcance operativo actual y que deben tratarse como trabajo futuro o investigación:

1. **Contención real de endpoints**: integrar un EDR/agente real ( active-response, GRR, Velociraptor, etc.) o un firewall con API operativa.
2. **SSO a servicios adicionales**: el overlay OIDC (§7.9) cubre web-management y Shuffle como referencia; extender oauth2-proxy/OIDC nativo a OpenSearch Dashboards, MISP y Grafana (env `GF_OAUTH_*` ya preparado).
3. **WAF**: añadir reglas de seguridad a Nginx o desplegar un WAF dedicado.
4. **mTLS entre servicios**: certificados por servicio y verificación bidireccional.
5. **Alta disponibilidad**: replicación de Elasticsearch, múltiples nodos Shuffle, clustering de OpenSearch.
6. **Integraciones adicionales**: ServiceNow, Jira, Slack, Teams, Telegram.

### Scripts de mantenimiento

Los scripts de mantenimiento se ubican en `scripts/maintenance/`:

- `clean_shuffle_executions.py`: limpia ejecuciones antiguas de Shuffle para liberar espacio en Elasticsearch.

El término "Nivel III" no se utiliza en la documentación operativa actual. Los scripts se clasifican simplemente como **mantenimiento** (modifican artefactos generados) o **diagnóstico** (consultan estado).

### SSO / OIDC (Keycloak + oauth2-proxy)

Overlay **opt-in** `infra/docker/compose/docker-compose.sso.yml` que añade SSO común sin tocar el stack por defecto:

- **Keycloak 26** (`soar_keycloak`, `127.0.0.1:${KEYCLOAK_PORT:-8087}`): importa `infra/docker/config/keycloak/realm-soar.json` — realm `soar`, client `soar-proxy`, usuarios `admin`/`analyst` y roles alineados con `docs/rbac-matrix.md`. Credenciales admin: `KEYCLOAK_ADMIN`/`KEYCLOAK_ADMIN_PASSWORD` en `.env.full`.
- **oauth2-proxy** ×2: `127.0.0.1:8088` → web-management, `127.0.0.1:8089` → shuffle-frontend. Flujo: browser → proxy → redirect a Keycloak (`localhost:8087`, canal front) → login → callback → upstream (verificación del issuer por backchannel `keycloak:8080` con `skip-oidc-discovery`).

```bash
# Levantar el stack + overlay SSO
docker compose -f infra/docker/compose/docker-compose.yml \
  -f infra/docker/compose/docker-compose.core.yml \
  -f infra/docker/compose/docker-compose.opensearch.yml \
  -f infra/docker/compose/docker-compose.api.yml \
  -f infra/docker/compose/docker-compose.sso.yml --env-file .env.full up -d
```

Notas de implementación:

- `cookie-secret` debe ser 16/24/32 **bytes** (no hex de 64 chars).
- Health de Keycloak 26 va por el puerto management `9000` (`/health/ready`), no por 8080.
- Usuarios del realm deben tener `temporary:false` en credentials y `emailVerified:true` — si no, el primer login exige flujo de cambio de password/verificación.
- Extensión a otras UIs: OpenSearch Dashboards y MISP irían detrás de otro oauth2-proxy; Grafana soporta OIDC nativo (`GF_OAUTH_*`, `GF_OAUTH_ENABLED=false` por defecto en `.env.full`).
- Verificado E2E con Playwright: `:8088` → Keycloak → login `analyst` → callback → Management UI renderizada.

### Escalado horizontal del API (multi-worker)

El API corre por defecto con **1 worker** uvicorn — suficiente para la carga
del laboratorio (soak medido: admisión P95=90 ms, 0% fallos). Para escalar
horizontalmente está disponible el modo multi-worker opt-in:

```bash
UVICORN_WORKERS=2
RATE_LIMIT_BACKEND=redis   # obligatorio con >1 worker
WS_TICKET_BACKEND=redis    # obligatorio con >1 worker
```

- `RATE_LIMIT_BACKEND=redis` — `RedisSlidingWindowStore` comparte la
  ventana deslizante entre procesos (un presupuesto, no N).
- `WS_TICKET_BACKEND=redis` — `RedisWsTicketStore` comparte los tickets
  WS single-use con consume atómico `GETDEL`; cae a memoria con warning
  si Redis no responde.
- Limitación aceptada (ADR-0013): el fanout de broadcast `/ws/logs` queda
  por worker — un cliente solo ve eventos emitidos en su worker; con
  balanceo sticky desaparece.
- **Verificado en vivo** (2026-11-09): `--workers 2` + ambos backends
  Redis — ticket consumido cross-worker (GETDEL) y presupuesto
  rate-limit único en `ratelimit:*` ZSETs.

### Registro de cambios

Cada modificación sustantiva de configuración, código o documentación debe registrarse con:

- Archivo(s) afectado(s).
- Motivo del cambio.
- Evidencia de validación (comando ejecutado, test superado, diff).
- Fecha y entorno.

---

## Análisis experimental de KPIs (EXP)

Análisis estadístico riguroso sobre los datos de `soar-metrics` para la
sección experimental del TFM: distribuciones completas, intervalos de
confianza bootstrap y análisis de sensibilidad.

```bash
make kpi-analysis                 # corre en soar_api y copia resultados a reports/experiments/
make kpi-analysis NBOOT=20000 SEED=42
# offline, desde un dump JSON de docs soar-metrics:
docker exec soar_api python3 /app/scripts/reports/kpi_experiment_analysis.py --input-json dump.json
```

**Metodología** (documentada también en el propio informe generado):

- **Fuente**: índice `soar-metrics` — un documento por alerta procesada
  (`mttr_seconds`, tiempos por fase, `severity`, `alert_type`, `decision`,
  `verdict`, `containment_executed`, `success`).
- **Distribución completa**: n, media, σ, error estándar, min, p25/p50/p75,
  p90/p95/p99, máx, coeficiente de variación, asimetría (Fisher-Pearson g1),
  curtosis (exceso g2), outliers de Tukey y histograma (regla √n, 5–40 bins).
- **IC bootstrap percentil**: B=10000 réplicas, α=0.05, semilla fija
  (`--seed`, por defecto 20261201) → resultados bit a bit reproducibles.
  Se reportan IC95% para media, mediana y p90, y para tasas de éxito
  (proporciones 0/1).
- **Baseline manual**: comparación del MTTR automático contra el tiempo de
  respuesta manual asumido (3600 s, misma convención que el informe E2E),
  con rejilla de sensibilidad {900, 1800, 3600, 5400, 7200} s.
- **Sensibilidad**: recorte en p99, latencia adicional inyectada
  {1, 5, 10, 30} s y desglose por severidad.

**Salidas**: `reports/experiments/kpi-analysis.json` (datos completos) y
`reports/experiments/kpi-analysis.md` (informe legible). Ambos se incluyen
en el paquete de reproducción (`make repro-package`).

| Métrica | Valor (campaña 2026-12-01) |
|---|---|
| Docs soar-metrics | 741 (728 con MTTR) |
| MTTR media | 65.51 s (IC95% [57.85, 73.46]) |
| MTTR p50 / p90 / p99 | 24.28 s / 169.90 s / 570.49 s |
| Mejora vs baseline 3600 s | 98.2% (IC95% [98.0%, 98.4%]) ≈ 55× |

## Auditoría de mutation testing (MUT)

```bash
make mutation-audit               # reconcilia artefactos mutmut -> reports/mutation/audit/
make mutation-audit SAMPLE=50 SEED=7
```

`scripts/quality/mutation_audit.py` reconcilia las tres generaciones de
evidencia mutmut (`mutation_results.json`, `results.txt`,
`mutation_summary.json`) y produce score **por módulo/paquete**, detecta
inestabilidad de veredictos (mutantes `survived`→`timeout` entre runs) y
emite una muestra determinista para verificación manual
(`mutmut show <nombre>` por mutante).

**Resultados de la auditoría** (artefactos del 2026-11-17/18):

| Métrica | Valor |
|---|---|
| Mutantes totales | 6518 |
| killed | 4703 (72.2%) |
| timeout | 1815 (27.9%) |
| survived (estado final) | 0 |
| **Score detected** (killed+timeout) | **100.0%** |
| Score killed-only (conservador) | 72.2% |
| Veredictos inestables survived→timeout | 217 |

**Lectura honesta del 100%**: el score "detected" cuenta timeouts como
detección (el mutante cuelga la suite = comportamiento anómalo detectado).
El 27.9% de timeouts es elevado — una fracción proviene de tests
infra-dependientes que agotan el timeout bajo carga, no de bucles infinitos
del mutante. El score killed-only (72.2%) es la cota inferior conservadora.

**Muestreo manual realizado**: 8 mutantes de `survived_partial.txt`
revisados por diff — **7 equivalentes/cosméticos** (case de headers HTTP
RFC 7230, feature-names de Permissions-Policy, strings de log, clave
ASGI `more_body` con default equivalente) y **1 borderline**
(`body_limit.__call___mutmut_108`: `"http.request"`→`"HTTP.REQUEST"`,
case-sensitive por spec ASGI — veredicto final killed/timeout, la rama
`_READ_TIMEOUT_S` está cubierta). Los 238 diffs quedan disponibles para
revisión equivalente-mutante; el checklist completo está en
`reports/mutation/audit/mutation_audit.md`.

**Limitación**: el árbol `mutants/` de mutmut es efímero (container-local);
la auditoría reconcilia artefactos exportados y no re-ejecuta mutantes.
Una nueva corrida `make mutation` regenera la evidencia desde cero.

---