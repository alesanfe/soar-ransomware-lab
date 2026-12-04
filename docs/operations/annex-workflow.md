---
id: DOC-ANNEX-WORKFLOW
title: "SOAR Workflow Annex"
description: "Aviso de sincronización: este anexo es una instantánea estática del workflow de Shuffle."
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
related: [DOC-04-OPERATIONS, DOC-CONFIGURATION, DOC-CONFIGURATION-OPS, DOC-ANNEX-CONFIGURATION, DOC-INFRASTRUCTURE, DOC-MANAGEMENT, DOC-BACKUP-RESTORE, DOC-OBSERVABILITY]
tags: [explanation, general, operations]
---

## Índice

- [Anexo: Workflow SOAR Completo](#anexo-workflow-soar-completo)
  - [B.1. Visión General del Workflow](#b1-visión-general-del-workflow)
  - [B.2. Arquitectura del Workflow](#b2-arquitectura-del-workflow)
  - [B.3. Catálogo de Nodos del Workflow](#b3-catálogo-de-nodos-del-workflow)
    - [B.3.1. Nodos HTTP (integraciones externas)](#b31-nodos-http-integraciones-externas)
    - [B.3.2. Nodos Python (lógica embebida)](#b32-nodos-python-lógica-embebida)
  - [B.4. Modelo de Scoring (calc_decision)](#b4-modelo-de-scoring-calc_decision)
    - [B.4.1. Componentes del Score](#b41-componentes-del-score)
    - [B.4.2. Umbral de Decisión](#b42-umbral-de-decisión)
    - [B.4.3. Técnicas MITRE de Alto Riesgo](#b43-técnicas-mitre-de-alto-riesgo)
  - [B.5. Ramas (Edges) del Workflow](#b5-ramas-edges-del-workflow)
  - [B.6. Resultados Experimentales del Workflow](#b6-resultados-experimentales-del-workflow)

## Anexo: Workflow SOAR Completo

Aviso de sincronización: este anexo es una instantánea estática del workflow de Shuffle.
La versión canónica y actualizada se encuentra en `scripts/setup/shuffle_workflow/`
(`workflow_definition.py`, `workflow_actions.py`, y 26 scripts embebidos en `scripts/`).
En caso de discrepancia, prevalece el código del repositorio.

---

### B.1. Visión General del Workflow

El workflow SOAR se ejecuta en Shuffle 2.2.1 (Shuffle Tools, 2024) y orquesta la respuesta completa ante alertas
de ransomware. Recibe alertas vía webhook, las enriquece con TheHive (TheHive Project, 2024), Cortex (Cortex Project, 2024), MISP (MISP Project, 2024) y fuentes
de logging, calcula un score de riesgo, toma una decisión automatizada (contener u observar),
y registra métricas MTTR en Elasticsearch (Elastic, 2024).

| Parámetro | Valor |
| ----------- | ------- |
| **Nombre** | `SOAR-Ransomware-Response` |
| **Trigger** | Webhook (Shuffle Triggers) |
| **Acciones totales** | 42 nodos de acción + 1 trigger = 43 nodos definidos |
| **Ramas (edges)** | 52 |
| **Apps usadas** | HTTP, Shuffle Tools (Python embebido) |
| **Timeout por acción** | 30-180s según nodo |
| **Concurrencia** | Análisis paralelo tras creación de caso |

---

### B.2. Arquitectura del Workflow

El workflow sigue un patrón fan-out/fan-in: tras la creación del caso en TheHive, 10 ramas paralelas ejecutan enriquecimiento (Cortex, MISP, Tenzir, Network Watcher, Redis, Loki, ES index) y registro de observables (hash, IP, tarea). Todas las señales convergen en `act_calc_decision`, que calcula el score y dispatcha a contención (score ≥ 80 OR verdict=malicious) o falso positivo (score < 80). El flujo cierra con cálculo de MTTR, enriquecimiento del caso y indexación de métricas en `soar-metrics`.

El diagrama canónico del flujo end-to-end está en el Anexo F, sección F.5 (Flujo End-to-End de Alertas) y F.7 (Respuesta Automatizada).

---

### B.3. Catálogo de Nodos del Workflow

El workflow tiene 43 nodos definidos (42 acciones + 1 trigger). Se agrupan por tipo:

#### B.3.1. Nodos HTTP (integraciones externas)

| ID | Nombre | Tipo | Descripción |
| ---- | -------- | ------ | ------------- |
| `webhook_trigger` | Webhook | Trigger | Recibe alerta SIEM vía POST |
| `act_thehive_create_case` | Create Case | HTTP POST | `POST /api/v1/case` — crea caso con título, descripción, severidad, TLP, tags |
| `act_thehive_add_task` | Add Task | HTTP POST | `POST /api/v1/case/{id}/task` — añade tarea de investigación |
| `act_thehive_obs_hash` | Observable Hash | HTTP POST | `POST /api/v1/case/{id}/observable` — registra hash como IoC |
| `act_thehive_obs_ip` | Observable IP | HTTP POST | `POST /api/v1/case/{id}/observable` — registra IP como IoC |
| `act_enrich_case` | Enrich Case | HTTP PATCH | `PATCH /api/v1/case/{id}` — actualiza descripción con resumen y tags |
| `act_cortex_hash` | Cortex Hash | HTTP POST | `analyzer/run` — analiza hash (Hashdd_Status) |
| `act_cortex_ip` | Cortex IP | HTTP POST | `analyzer/run` — geolocaliza IP (IP-API) |
| `act_cortex_ip_dshield` | DShield | HTTP POST | Reputa IP en DShield (dinámico) |
| `act_cortex_ip_mnemonic_pdns` | Mnemonic pDNS | HTTP POST | Passive DNS lookup (dinámico) |
| `act_cortex_ip_googledns` | GoogleDNS | HTTP POST | DNS resolution (dinámico) |
| `act_cortex_ip_ipapi` | IP-API (sec) | HTTP POST | Info adicional de IP (dinámico) |
| `act_misp_create_event` | MISP Create | HTTP POST | `POST /events` — crea evento con hash e IP |
| `act_misp_search` | MISP Search | HTTP POST | `POST /attributes/restSearch` — busca hash en base MISP |
| `act_tenzir_analyze` | Tenzir Analyze | HTTP POST | `POST /api/v0/pipeline/create` — pipeline de análisis de red |
| `act_tenzir_serve` | Tenzir Serve | HTTP POST | `POST /api/v0/serve` — obtiene resultados del pipeline |
| `act_network_watch` | Network Watch | HTTP GET | `GET /api/connections?ip=...` — conexiones sospechosas |
| `act_redis_cache` | Redis Cache | HTTP POST | `POST /api/v1/cache/ioc` — cachea IoC con TTL 3600s |
| `act_loki_search` | Loki Search | HTTP GET | `GET /loki/api/v1/query_range` — busca logs relacionados |
| `act_es` | ES Index Alert | HTTP POST | `POST /soar-alerts/_doc/{alert_id}` — indexa alerta |
| `act_index_metrics` | Index Metrics | HTTP POST | `POST /soar-metrics/_doc/{alert_id}` — indexa métricas |

Nota: Los analyzers secundarios (DShield, Mnemonic pDNS, GoogleDNS, IP-API secundario)
se incluyen dinámicamente solo si están instalados en Cortex. El workflow detecta
automáticamente qué analyzers están disponibles. Adicionalmente, cualquier analyzer
instalado no listado arriba se cablea dinámicamente como `act_cortex_dyn_*` (ej.
`DomainMailSPFDMARC_1_2` para análisis de dominios SPF/DMARC, 12 jobs en la ejecución
experimental). `Virusshare_2_0` está en `_SKIP_DYNAMIC_NAMES` (fallo persistente) y no
se cablea.

#### B.3.2. Nodos Python (lógica embebida)

| ID | Nombre | Descripción |
| ---- | -------- | ------------- |
| `act_normalize_inputs` | Normalize Inputs | Valida campos obligatorios, normaliza severidad, extrae hash/IP/hostname, construye el case JSON inline (fusión de build_case_json) |
| `act_calc_task_title` | Calc Task Title | Genera título dinámico para tarea de investigación |
| `act_verify_task` | Verify Task | Confirma que la tarea se creó correctamente |
| `act_verify_obs_hash` | Verify Obs Hash | Confirma que el observable hash se registró |
| `act_verify_obs_ip` | Verify Obs IP | Confirma que el observable IP se registró |
| `act_verify_cortex_hash` | Verify Cortex Hash | Extrae taxonomías del job de Cortex (hash) |
| `act_verify_cortex_ip` | Verify Cortex IP | Extrae taxonomías del job de Cortex (IP) |
| `act_verify_misp` | Verify MISP | Procesa resultados de búsqueda MISP |
| `act_verify_es` | Verify ES | Confirma indexación en Elasticsearch |
| `act_verify_tenzir` | Verify Tenzir | Procesa eventos de red de Tenzir |
| `act_verify_network` | Verify Network | Procesa conexiones del Network Watcher |
| `act_verify_redis` | Verify Redis | Confirma caching de IoC en Redis |
| `act_verify_loki` | Verify Loki | Procesa logs relevantes de Loki |
| `act_build_es_json` | Build ES JSON | Construye documento para indexar alerta en ES |
| `act_calc_decision` | Calc Decision | **Núcleo del workflow**: calcula score (0-100) y verdict |
| `act_containment` | Containment | Contención vía Lab API (`POST /api/v1/contain`) |
| `act_mark_false_positive` | Mark FP | Marca caso como falso positivo en TheHive |
| `act_update_inprogress` | Update InProgress | Transita el caso a `InProgress` (PATCH `/api/v1/case/{id}` `{status:"InProgress"}`) |
| `act_notify_critical` | Notify Critical | Envía notificación crítica (email) |
| `act_notify_info` | Notify Info | Envía notificación informativa (email) |
| `act_calc_mttr` | Calc MTTR | Calcula MTTR y construye el resumen ejecutivo del caso (fusión de build_hive_summary) |
| `act_build_metrics_json` | Build Metrics JSON | Construye documento de métricas (score, verdict, MTTR) |

Los 26 scripts Python embebidos viven como archivos `.py` independientes en `scripts/setup/shuffle_workflow/scripts/`, con nombres coincidentes a los IDs de nodo (ej. `calc_decision.py`, `containment.py`, `notify_critical.py`). Los nodos que llaman servicios externos (TheHive, MISP, ES, Cortex, Tenzir, Loki, Redis, Network Watcher) usan envolturas guardadas (`service_call_guarded`, `thehive_call_guarded`, `cortex_run_guarded`) que cortocircuitan con `SKIPPED_INPUT_REJECTED` cuando `normalize_inputs` rechazó la alerta.

---

### B.4. Modelo de Scoring (calc_decision)

El nodo `calc_decision` es el núcleo del workflow. Calcula un score de 0 a 100 y un verdict
(malicious, suspicious, safe, unknown) agregando señales de todas las fuentes de enriquecimiento.

#### B.4.1. Componentes del Score

| Fuente | Contribución | Descripción |
| -------- | ------------- | ------------- |
| **Cortex taxonomies** | max(level value) | Score máximo entre todos los analyzers de Cortex |
| **MISP IoCs** | +15 si hay matches | Suma fija si MISP encuentra coincidencias |
| **Webhook confidence** | base score | Confianza declarada por el SIEM en la alerta |
| **Severidad** | 1->20, 2->40, 3->60 | Mapeo directo de severidad (Low/Medium/High) |
| **Tipo de alerta** | ransomware +25, malware/phishing/intrusion +15 | Bonus según tipo de alerta |
| **Event type** | +10 si contiene "ransomware" | Bonus adicional para eventos de ransomware |
| **MITRE high-risk** | +10 por técnica | Técnicas de alto riesgo (T1486, T1485, T1490, etc.) |
| **Tenzir** | +5 a +25 | Patrones de red sospechosos |
| **Network Watcher** | +5 a +20 | Conexiones sospechosas detectadas |
| **Loki** | +3 a +30 | Indicadores de ransomware en logs (fórmula: `min(30, matches*3 + critical*10)`) |

#### B.4.2. Umbral de Decisión

| Condición | Verdict | Decision | Acción |
|-----------|---------|----------|--------|
| `score ≥ 80` OR `verdict == "malicious"` | malicious | **contain** | Contención vía Lab API (`POST /api/v1/contain`), caso permanece `Open`, notify critical |
| `score < 80` AND `verdict != "malicious"` | suspicious/safe | **observe** | Marcar caso como `Resolved`/`FalsePositive` en TheHive, notify info |

Nota: La condición de contención es `score >= 80 OR verdict == "malicious"`, no solo `score >= 80`.
Esto permite que un verdict "malicious" de Cortex (independientemente del score) dispare contención.

#### B.4.3. Técnicas MITRE de Alto Riesgo

Las técnicas de alto riesgo se basan en el framework MITRE ATT&CK (MITRE, 2025):

```python
HIGH_RISK_TECHNIQUES = {
    "T1486": "Data Encrypted for Impact",
    "T1485": "Data Destroyed",
    "T1490": "Inhibit System Recovery",
    "T1059": "Command and Scripting Interpreter",
    "T1218": "System Binary Proxy Execution",
    "T1071": "Application Layer Protocol",
    "T1571": "Non-Standard Port",
    "T1572": "Protocol Tunneling",
    "T1573": "Encrypted Channel",
}
```

Cada técnica de alto riesgo detectada suma **+10 puntos** al score.

---

### B.5. Ramas (Edges) del Workflow

El workflow tiene **52 ramas** que conectan los nodos en un patrón fan-out/fan-in:

| Flujo | Descripción |
| ------- | ------------- |
| Principal | webhook → normalize (incluye case JSON) → thehive_create_case → fan-out a 10 ramas paralelas (Cortex hash/IP, MISP, Tenzir, Network Watcher, Redis, Loki, ES index, obs hash, obs IP, task) |
| Decisión | Todas las verificaciones convergen en `act_calc_decision` → dispatch a `act_containment` (score ≥ 80 OR verdict=malicious) o `act_mark_false_positive` (score < 80 AND verdict≠malicious) |
| Cierre | notify → calc_mttr (incluye summary) → enrich_case → build_metrics_json → index_metrics |

Nota técnica: Shuffle 2.2.1 no evalúa condiciones en las ramas nativamente.
Ambas ramas (contain y observe) se ejecutan incondicionalmente, pero cada nodo
downstream verifica internamente `$calc_decision.message.decision` y ejecuta
su lógica solo si el verdict corresponde.

---

### B.6. Resultados Experimentales del Workflow

Datos medidos en la campaña E2E completa (e2e-20261201-151942-dde3f3d2, 2026-12-01, fuente: `docs/thesis/reports/e2e_report.json`):

| Métrica | Valor |
| --------- | ------- |
| Tests E2E | 48/48 TCs PASSED (440 tests) |
| Alertas procesadas | 368 |
| Ejecuciones de workflow | 432 (100% FINISHED) |
| MTTR medio | 29.71s |
| MTTR P50 | 14.21s |
| MTTR P90 | 72.57s |
| MTTR P95 | 134.57s |
| MTTR min/max | 0.01s / 274.44s |
| Muestras MTTR | 359 |
| Tasa de contención (score ≥ 80) | 84.7% |
| Tasa de observación (score < 80) | 15.3% |
| Nodos en workflow | 44 |
| Casos TheHive | 376 (InProgress 313, FalsePositive 57, New 5, TruePositive 1) |
| Tasa de automatización | 100% (sin intervención humana) |