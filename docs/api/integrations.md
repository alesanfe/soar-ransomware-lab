---
id: DOC-INTEGRATIONS
title: "TheHive, Cortex, Shuffle & Technical References"
description: "Este documento ofrece una visión general de las integraciones entre los componentes del SOAR Ransomware Lab."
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
related: [DOC-CONTRACTS, DOC-02-ARCHITECTURE, DOC-04-OPERATIONS, DOC-AUTH, DOC-03-API-AND-INTEGRATIONS, DOC-OVERVIEW-ENDPOINTS, DOC-25-EVAL-CORE-STACK, DOC-36-EVAL-DOMAIN-CONTENT]
tags: [explanation, general, api]
---

## Índice

- [Integración con TheHive](#integración-con-thehive)
  - [Resumen](#resumen)
  - [Servicios Integrados](#servicios-integrados)
  - [Flujo de Datos](#flujo-de-datos)
    - [Workarounds y limitaciones conocidas](#workarounds-y-limitaciones-conocidas)
  - [Shuffle](#shuffle)
  - [Elasticsearch / Grafana](#elasticsearch--grafana)
  - [Contratos de API](#contratos-de-api)
  - [Credenciales y Autenticación](#credenciales-y-autenticación)
  - [Referencias](#referencias)
  - [Versiones verificadas](#versiones-verificadas)
- [Integración con Cortex](#integración-con-cortex)
- [Integración con Shuffle](#integración-con-shuffle)
- [Referencias técnicas](#referencias-técnicas)

## Integración con TheHive

Este documento ofrece una visión general de las integraciones entre los componentes del SOAR Ransomware Lab.

### Índice

- [3.5.1 Resumen](#resumen)
- [3.5.2 Servicios Integrados](#servicios-integrados)
- [3.5.3 Flujo de Datos](#flujo-de-datos)
- [3.5.4 Contratos de API](#contratos-de-api)
- [3.5.5 Credenciales y Autenticación](#credenciales-y-autenticación)
- [3.5.6 Referencias](#referencias)
- [3.5.7 Versiones verificadas](#versiones-verificadas)

---

### Resumen

El laboratorio integra herramientas de orquestación (Shuffle), gestión de casos (TheHive), análisis de IoCs (Cortex),
inteligencia de amenazas (MISP), detección y observabilidad (Grafana, Loki, Promtail) para automatizar la
respuesta ante incidentes de ransomware.

### Servicios Integrados

> **Nota:** Los valores por defecto se toman de `.env.example`. En un despliegue real se generan con
> `soar-lab generate-secrets --env`. La interfaz de Shuffle no se sirve por Nginx porque usa rutas absolutas; el
> acceso directo por `<http://localhost:8081`> es obligatorio.

### Flujo de Datos

1. **Detección**: genera alertas y las envía a un webhook de Shuffle (configurado en
 `scripts/setup/init_shuffle_webhook.py`).
2. **Orquestación**: Shuffle recibe la alerta, la normaliza y lanza el workflow de respuesta.
3. **Análisis**: Cortex ejecuta analyzers sobre observables (hash, IP, dominio, etc.). Los analyzers se lanzan en
 contenedores efímeros gestionados por Orborus.
4. **Inteligencia**: MISP enriquece con IoCs y feeds de amenazas.
5. **Gestión**: TheHive crea un caso con observables, resultados de analyzers y métricas.
6. **Contención**: La contención del endpoint se simula en entornos controlados mediante scripts y APIs; la ejecución
 real sobre endpoints de producción queda fuera del alcance del laboratorio.
7. **Métricas**: Los KPIs (MTTR, etc.) se calculan en Shuffle, se indexan en el índice `soar-metrics` de Elasticsearch y se
 visualizan en el dashboard de Grafana.

> **Real vs. simulado:** TheHive, Cortex, MISP, Shuffle, Elasticsearch y Grafana son servicios reales levantados con
> Docker. Las acciones de contención sobre endpoints son simuladas salvo que se configuren agentes reales en la red de
> pruebas.

#### Workarounds y limitaciones conocidas

**Cortex y MISP**

- **Cortex** puede devolver `400` en workflows que requieren autenticación adicional o analyzers no inicializados. En `tests/e2e/TC-03/` se omite la verificación de Cortex temporalmente (`TODO`).
- **MISP** puede devolver respuesta vacía por `403` o falta de eventos. El test TC-03 la omite mientras se ajusta la autenticación.

### Shuffle

- El webhook de Shuffle se crea con `init_shuffle_webhook.py`, que ajusta el workflow y genera `webhook_info.json`.
- Tras `make reset`, el `SHUFFLE_DEFAULT_APIKEY` cambia. `ShuffleClient` se auto-sana (`_fetch_real_apikey`) leyendo la clave de OpenSearch.

### Elasticsearch / Grafana

- El índice de métricas es `soar-metrics` con mapping `mttr_seconds` como `float`.
- Grafana 10.3.4 incluye el plugin `elasticsearch` nativamente y debe estar en `soar_net` para resolver `elasticsearch:9200`.

### Contratos de API

Los contratos detallados, endpoints, ejemplos de payloads y procedimientos de rotación de API keys se encuentran en la [sección 3.3 Contratos de integración](contracts.md#contratos-de-integración) de este documento.

### Credenciales y Autenticación

Todas las contraseñas por defecto se definen en `.env.full` y se mantienen sincronizadas con los scripts de
inicialización:

- `init_thehive.py` genera el usuario y API key de TheHive.
- `reset_cortex.py` genera el usuario y API key de Cortex.
- `init_shuffle_webhook.py` configura el workflow y el API key de Shuffle.

Las claves más relevantes de `.env.full` son:

- `THEHIVE_API_KEY`
- `CORTEX_API_KEY`
- `SHUFFLE_DEFAULT_APIKEY`
- `MISP_API_KEY`
- `ELASTIC_PASSWORD`
- `REDIS_PASSWORD`
- `GRAFANA_ADMIN_PASSWORD`
- `WEB_UI_PASSWORD`

### Referencias

- [docs/02-architecture.md](../02-architecture.md)
- [docs/04-operations.md](../04-operations.md)

### Versiones verificadas

Las versiones canónicas de los componentes principales se consultan directamente en `infra/docker/compose/docker-compose.core.yml` y en [docs/02-architecture.md](../02-architecture.md).

| Componente | Versión verificada | Fuente | Documentación oficial |
| ------------ | -------------------- | -------- | ----------------------- |
| **Shuffle** | `2.2.1` (`ghcr.io/shuffle/shuffle-frontend:2.2.1`, `ghcr.io/shuffle/shuffle-backend:2.2.1`, `ghcr.io/shuffle/shuffle-orborus:2.2.1-patched`) | `infra/docker/compose/docker-compose.core.yml` | <https://shuffler.io/docs> |
| **TheHive** | `5.7.8-1` (`strangebee/thehive:5.7.8-1`) | `infra/docker/compose/docker-compose.core.yml` | <https://docs.strangebee.com/thehive/> |
| **Cortex** | `3.2.0-1` (conector nativo de TheHive 5, `TH_CORTEX_*`) | `infra/docker/compose/docker-compose.core.yml` | <https://docs.strangebee.com/cortex/> |
| **MISP** | `v2.5.44` (`ghcr.io/misp/misp-docker/misp-core:v2.5.44`) | `infra/docker/compose/docker-compose.misp.yml` | <https://www.misp-project.org/documentation/> |
| **Elasticsearch** | `7.10.2` | `infra/docker/compose/docker-compose.yml` | <https://www.elastic.co/guide/en/elasticsearch/reference/7.10/index.html> |
| **OpenSearch** | `2.10.0` | `infra/docker/compose/docker-compose.opensearch.yml` | <https://opensearch.org/docs/latest/> |

> **Nota:** Se despliega TheHive `5.7.8-1` (TH-001). La API es `/api/v1` — los listados usan `POST /api/v1/query` (operaciones `listCase`/`filter`/`page`) y los estados de caso son `New`/`InProgress`/`TruePositive`/`FalsePositive`/`Indeterminate`/`Duplicated`/`Other`. Almacenamiento embebido (JanusGraph/BerkeleyJE + Lucene): no requiere Elasticsearch.

## Integración con Cortex

> Ver [3.5 Integración con TheHive](#integración-con-thehive) para la visión general, flujo de datos,
> workarounds, credenciales y versiones verificadas (común a todos los componentes).
>
> Especificidad de Cortex: analyzers configurados (Hashdd_Status, DShield, Mnemonic_pDNS, GoogleDNS, etc.),
> rotación de API key con `reset_cortex.py`, e integración con TheHive para análisis de observables.

## Integración con Shuffle

> La visión general de integraciones y flujo de datos común a todos los componentes está en
> [3.5 Integración con TheHive](#integración-con-thehive).
>
> Especificidad de Shuffle: webhook creado con `init_shuffle_webhook.py`, auto-sana de API key
> (`_fetch_real_apikey`), orquestación de workflows con 44 nodos y 61 ramas (ver Anexo B en 04-operations).

## Referencias técnicas

> Credenciales, versiones verificadas y workarounds comunes están en
> [3.5 Integración con TheHive](#integración-con-thehive).
>
> Detalle de endpoints, modelos de datos y contratos: en [3.3 Contratos de integración](contracts.md#contratos-de-integración) y [3.4 Autenticación y autorización](auth.md#autenticación-y-autorización).

---