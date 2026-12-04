---
id: DOC-PLAYBOOK-FORENSICS
title: "Verificar estado de servicios"
description: "Este documento presenta la documentación completa del flujo automatizado Shuffle para respuesta ante ransomware,"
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
related: [DOC-02-ARCHITECTURE, DOC-03-API-AND-INTEGRATIONS, DOC-05-TESTING, DOC-04-OPERATIONS, DOC-CONFIGURATION, DOC-CONFIGURATION-OPS, DOC-ANNEX-CONFIGURATION, DOC-INFRASTRUCTURE]
tags: [explanation, general, operations]
---

## Índice

- [Playbook ransomware E2E](#playbook-ransomware-e2e)
  - [1. Resumen](#1-resumen)
  - [Objetivo](#objetivo)
  - [Contexto](#contexto)
  - [2. Alcance](#2-alcance)
  - [Qué cubre](#qué-cubre)
  - [Límites](#límites)
  - [Dependencias](#dependencias)
  - [3. Contenido principal](#3-contenido-principal)
  - [Diseño del playbook](#diseño-del-playbook)
  - [Resumen del flujo](#resumen-del-flujo)
  - [Nodos del playbook](#nodos-del-playbook)
  - [Flujo de trabajo](#flujo-de-trabajo)
  - [Flujo cronológico](#flujo-cronológico)
  - [Integraciones](#integraciones)
  - [N1 — recepción y validación de alerta \[REAL\]](#n1--recepción-y-validación-de-alerta-real)
  - [N2 — normalización y extracción de IoCs \[REAL\]](#n2--normalización-y-extracción-de-iocs-real)
  - [N3 — creación de caso en TheHive \[REAL\]](#n3--creación-de-caso-en-thehive-real)
  - [N4 — adjuntar observables al caso \[REAL\]](#n4--adjuntar-observables-al-caso-real)
  - [N5 — ejecución de analyzers en Cortex \[PARCIAL\]](#n5--ejecución-de-analyzers-en-cortex-parcial)
  - [N6 — decisión: ¿contención? \[REAL\]](#n6--decisión-contención-real)
  - [N7 — contención simulada \[SIMULADO\]](#n7--contención-simulada-simulado)
  - [N7b — marcar como benigno \[REAL\]](#n7b--marcar-como-benigno-real)
  - [N8/N8b — actualización del caso \[REAL\]](#n8n8b--actualización-del-caso-real)
  - [N9/N9b — notificación \[SIMULADO\]](#n9n9b--notificación-simulado)
  - [N10/N10b — registro MTTR \[REAL\]](#n10n10b--registro-mttr-real)
  - [Diagrama de decisión](#diagrama-de-decisión)
  - [Casos de prueba E2E](#casos-de-prueba-e2e)
  - [Configuración requerida](#configuración-requerida)
  - [Casos de prueba](#casos-de-prueba)
  - [TC-01: caso malicioso](#tc-01-caso-malicioso)
  - [TC-02: caso benigno](#tc-02-caso-benigno)
  - [TC-03: edge cases](#tc-03-edge-cases)
  - [Resultados esperados](#resultados-esperados)
  - [Métricas de éxito](#métricas-de-éxito)
  - [KPIs calculados](#kpis-calculados)
  - [4. Validación](#4-validación)
  - [Verificación](#verificación)
  - [Criterios de aceptación](#criterios-de-aceptación)
  - [Evidencias](#evidencias)
  - [5. Problemas](#5-problemas)
  - [Limitaciones](#limitaciones)
  - [Riesgos o incidencias](#riesgos-o-incidencias)
  - [Recomendaciones / troubleshooting](#recomendaciones--troubleshooting)
  - [6. Referencias](#6-referencias)

## Playbook ransomware E2E

### 1. Resumen

### Objetivo

Este documento presenta la documentación completa del flujo automatizado Shuffle para respuesta ante ransomware,
cubriendo entradas/salidas de cada nodo, rutas de error y umbrales de decisión.

### Contexto

El playbook E2E es el componente central del SOAR Ransomware Lab, orquestando la respuesta automatizada desde la
recepción de una alerta del SIEM hasta la contención o clasificación benigna del incidente. El flujo integra TheHive,
Cortex y Shuffle con scripts de contención simulada.

### 2. Alcance

### Qué cubre

Este documento cubre:

- Resumen del flujo del playbook
- Detalle de cada nodo (N1-N10)
- Entradas, salidas y rutas de error de cada nodo
- Lógica de decisión y umbrales
- Diagrama de decisión visual
- Casos de prueba E2E
- Configuración requerida

### Límites

Este documento no cubre:

- Implementación técnica de Shuffle (ver documentación oficial de Shuffle)
- Configuración detallada de TheHive (ver docs/02-architecture.md)
- Configuración detallada de Cortex (ver docs/02-architecture.md)
- Estrategias de seguridad (ver docs/02-architecture.md)
- Arquitectura del sistema (ver docs/02-architecture.md)

### Dependencias

Este documento depende de:

- Documentación de arquitectura (docs/02-architecture.md)
- Especificación de APIs (docs/03-api-and-integrations.md)
- Esquema de alerta (src/soar_lab/config/schemas/__init__.py)
- Scripts de contención (simulados en código Python)
- Estrategia de pruebas (docs/05-testing.md)

### 3. Contenido principal

### Diseño del playbook

### Resumen del flujo

```text
Webhook (/SIEM)
 │
 ▼
[N1] Recepción y validación de alerta
 │
 ▼
[N2] Normalización y extracción de IoCs
 │
 ▼
[N3] Creación de caso en TheHive
 │
 ▼
[N4] Adjuntar observables (hash, IP, hostname)
 │
 ▼
[N5] Ejecución de analyzers en Cortex
 │
 ▼
[N6] Decisión: score ≥ 80 o verdict == "malicious"?
 │
 ├── SÍ ──▶ [N7] Contención simulada
 │ │
 │ ▼
 │ [N8] Actualizar caso TheHive → "In Progress"
 │ │
 │ ▼
 │ [N9] Notificación (email/webhook)
 │ │
 │ ▼
 │ [N10] Registro MTTR → runtime/logs/notify.log
 │
 └── NO ──▶ [N7b] Marcar caso como benigno/falso positivo
 │
 ▼
 [N8b] Actualizar caso TheHive → "FalsePositive"
 │
 ▼
 [N9b] Notificación (observación)
 │
 ▼
 [N10b] Registro MTTR → runtime/logs/notify.log
```

### Nodos del playbook

**N1 — Recepción y Validación de Alerta**

- Trigger: HTTP POST al webhook de Shuffle
- Autenticación: Bearer token
- Validación de esquema JSON

**N2 — Normalización y Extracción de IoCs**

- Extracción de hash, IP y hostname
- Mapeo de severidad
- Normalización de IoCs

**N3 — Creación de Caso en TheHive**

- API TheHive
- Creación de caso con IoCs

**N4 — Adjuntar Observables al Caso**

- API TheHive
- Adjuntar hash, IP y hostname

**N5 — Ejecución de Analyzers en Cortex**

- API Cortex
- Ejecución de analyzers offline y online

**N6 — Decisión de Contención**

- Lógica de decisión basada en score y verdict
- Umbral de contención: score ≥ 80 o verdict == "malicious"

**N7/N7b — Contención o Clasificación Benigna**

- Rama maliciosa: ejecutar script de contención
- Rama benigna: marcar como falso positivo

**N8/N8b — Actualización del Caso**

- API TheHive
- Actualizar estado del caso

**N9/N9b — Notificación**

- Email y/o webhook
- Notificación según rama

**N10/N10b — Registro MTTR**

- Cálculo de MTTR
- Registro en logs y KPIs

### Flujo de trabajo

### Flujo cronológico

1. **Recepción**: Webhook recibe alerta del SIEM
2. **Validación**: Se valida esquema JSON
3. **Normalización**: Se extraen y normalizan IoCs
4. **Creación de Caso**: Se crea caso en TheHive
5. **Adjuntar Observables**: Se adjuntan IoCs al caso
6. **Análisis**: Se ejecutan analyzers en Cortex
7. **Decisión**: Se decide contención u observación
8. **Contención/Clasificación**: Se ejecuta acción según decisión
9. **Actualización**: Se actualiza estado del caso
10. **Notificación**: Se envía notificación
11. **Registro MTTR**: Se calcula y registra MTTR

### Integraciones

**Leyenda de estado funcional:**

- **\[REAL\]**: Implementado y ejecutado por el workflow de Shuffle en el laboratorio.
- **\[PARCIAL\]**: Funcionalidad operativa con limitaciones o dependencias opcionales (p. ej., analyzers online).
- **\[SIMULADO\]**: Acción ejecutada por el workflow pero sin efecto real sobre endpoints/firewalls.
- **\[PLANIFICADO\]**: Identificado en el diseño pero aún no implementado.

### N1 — recepción y validación de alerta \[REAL\]

| Campo | Detalle |
| ------------------------- | ------------------------------------------------------------------------------------------------ |
| **Trigger** | HTTP POST al webhook de Shuffle (`<http://localhost:5001/api/v1/hooks/<id>>`) |
| **Autenticación** | `Authorization: Bearer <SIEM_WEBHOOK_TOKEN>` |
| **Entrada** | JSON con esquema definido en `src/soar_lab/config/schemas/__init__.py` |
| **Campos obligatorios** | `alert_id`, `hostname`, `src_ip`, `hash`, `severity`, `source`, `detection_time`, `event_type` |
| **Salida (OK)** | Objeto alerta normalizado, `execution_id` de Shuffle |
| **Salida (Error)** | HTTP 400 si schema inválido; HTTP 401 si token incorrecto |
| **Ruta de error** | Abortar ejecución + log en Shuffle; no se crea caso en TheHive |

**Payload de ejemplo (TC-01 malicioso):**

```json
{
 "alert_id": "ALERT-2025-001234",
 "hostname": "WIN-001",
 "src_ip": "185.220.101.182",
 "hash": "44d88612fea8a8f36de82e1278abb02f",
 "severity": 3,
 "source": "siem-ransomware-detection",
 "detection_time": "2025-05-03T18:42:15Z",
 "event_type": "ransomware_detection",
 "confidence": 95
}
```

**Payload de ejemplo (TC-02 benigno):**

```json
{
 "alert_id": "ALERT-2025-001235",
 "hostname": "WIN-002",
 "src_ip": "192.168.1.100",
 "hash": "e3b0c44298fc1c149afbf4c8996fb924",
 "severity": 1,
 "source": "siem-file-monitoring",
 "event_type": "file_monitoring",
 "confidence": 25
}
```

---

### N2 — normalización y extracción de IoCs \[REAL\]

| Campo | Detalle |
| -------------------- | ---------------------------------------------------------------------------------------------------------------- |
| **Entrada** | Objeto alerta validado de N1 |
| **Operaciones** | Extraer `hash` (MD5/SHA256), `src_ip`, `hostname`; mapear `severity` a nivel TheHive (1→Low, 2→Medium, 3→High) |
| **Salida (OK)** | Lista de IoCs `[{type: "hash", value: "..."}, {type: "ip", value: "..."}, ...]` |
| **Salida (Error)** | Si `hash` o `src_ip` ausentes → continuar sin ese IoC (no abortar) |
| **Ruta de error** | Log de advertencia en Shuffle; continuar con IoCs disponibles |

---

### N3 — creación de caso en TheHive \[REAL\]

| Campo | Detalle |
| --------------------------- | ---------------------------------------------------------------------------------------- |
| **Servicio** | TheHive API `<http://thehive:9000/api/v1/case`> |
| **Autenticación** | `Authorization: Bearer <THEHIVE_API_KEY>` |
| **Entrada** | IoCs de N2 + campos de alerta original |
| **Cuerpo de la petición** | `title`, `description`, `severity` (1–3), `tags: ["ransomware", "soar-lab"]`, `tlp: 2` |
| **Salida (OK)** | `case_id` (ej. `~123456789`), `case_number`, timestamp de creación |
| **Salida (Error)** | HTTP 4xx/5xx de TheHive |
| **Ruta de error** | Reintentar 3 veces con backoff de 5 s; si persiste → abortar y notificar error crítico |
| **Timeout** | 30 s por intento |

---

### N4 — adjuntar observables al caso \[REAL\]

| Campo | Detalle |
| ------------------------- | ------------------------------------------------------------------------------------------ |
| **Servicio** | TheHive API `POST /api/v1/case/<case_id>/observable` |
| **Entrada** | `case_id` de N3 + lista de IoCs de N2 |
| **Tipos de observable** | `hash` (MD5/SHA256), `ip` (src_ip), `fqdn` (hostname) |
| **Salida (OK)** | Lista de `observable_id` creados en TheHive |
| **Salida (Error)** | Observable duplicado (HTTP 400) → ignorar y continuar; error de red → reintentar 2 veces |
| **Ruta de error** | Continuar al N5 aunque algún observable falle; registrar en log |

---

### N5 — ejecución de analyzers en Cortex \[PARCIAL\]

| Campo | Detalle |
| ----------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Servicio** | Cortex API `POST /api/analyzer/<analyzer_id>/run` |
| **Autenticación** | `Authorization: Bearer <CORTEX_API_KEY>` |
| **Entrada** | `observable_id` + `observable_value` + `observable_type` de N4 |
| **Analyzers activos** | `DShield_lookup_1_0` (IP reputation, offline), `Mnemonic_pDNS_Public_3_0` (passive DNS, offline), `Hashdd_Status_2_0` (hash lookup, offline) |
| **Salida (OK)** | `job_id` por analyzer; resultado con `summary.taxonomies[].level` (info/safe/suspicious/malicious) y `summary.taxonomies[].value` (score numérico) |
| **Salida (Error)** | Analyzer no disponible → skip ese analyzer; job timeout → marcar como inconcluso |
| **Ruta de error** | Si todos los analyzers fallan → continuar con `score = 0`, `verdict = "unknown"` |
| **Timeout por job** | 60 s (configurable en Cortex) |

---

### N6 — decisión: ¿contención? \[REAL\]

| Campo | Detalle |
| -------------------------- | ------------------------------------------------------------------------------------------------------------------------------ |
| **Entrada** | Resultados de analyzers de N5 |
| **Lógica de decisión** | Calcular `score_max = max(taxonomy.value for all taxonomies)` y `verdict = "malicious" if any taxonomy.level == "malicious"` |
| **Umbral de contención** | **`score_max ≥ 80`** O **`verdict == "malicious"`** → rama MALICIOSO |
| **Umbral benigno** | `score_max < 80` Y `verdict != "malicious"` → rama BENIGNO |
| **Caso borde** | `verdict == "unknown"` (todos los analyzers fallaron) → tratar como BENIGNO con alerta manual |
| **Salida** | `decision: "contain"` o `decision: "observe"` + `score_max` + `verdict` |

```text
score_max ≥ 80 OR verdict == "malicious"
 → decision = "contain" (TC-01: confidence=95 → CONTAIN)

score_max < 80 AND verdict != "malicious"
 → decision = "observe" (TC-02: confidence=20 → OBSERVE)
```

---

### N7 — contención simulada \[SIMULADO\]

| Campo | Detalle |
| ------------------------ | --------------------------------------------------------------------------------------------------------------------------- |
| **Script** | Simulado en código Python (módulo de contención) |
| **Modo** | `SIMULATION_MODE=true` (por defecto en lab) |
| **Entrada** | `hostname` y `case_id` de N3 |
| **Acciones simuladas** | Aislamiento de red (iptables DROP), terminación de procesos, bloqueo de cuentas, protección de filesystem, backup forense |
| **Salida (OK)** | `runtime/backups/<case_id>_<hostname>_<ts>/` + reporte JSON + entrada en `runtime/logs/containment.log` |
| **Salida (Error)** | Exit code ≠ 0 del script → log de error; continuar al N8 con flag `containment_failed=true` |
| **Ruta de error** | Notificar operador manualmente; registrar en caso TheHive |

### N7b — marcar como benigno \[REAL\]

| Campo | Detalle |
| -------------------- | --------------------------------------------------------------------------------------------------- |
| **Entrada** | `case_id` + `decision = "observe"` |
| **Operación** | `PATCH /api/v1/case/<case_id>` con `{status: "FalsePositive"}` |
| **Salida (OK)** | Caso TheHive actualizado; ninguna acción de contención ejecutada |
| **Salida (Error)** | Error de API → log; caso queda en estado `New` para revisión manual |

---

### N8/N8b — actualización del caso \[REAL\]

| Campo | Detalle |
| ------------------------- | --------------------------------------------------------------------------------------------- |
| **Servicio** | TheHive API `PATCH /api/v1/case/<case_id>` |
| **Rama malicioso (N8)** | `{status: "InProgress"}` |
| **Rama benigno (N8b)** | `{status: "FalsePositive"}` |
| **Salida (OK)** | Caso actualizado con timestamps y resultado |
| **Ruta de error** | Log de advertencia; no bloquea la notificación |

---

### N9/N9b — notificación \[SIMULADO\]

| Campo | Detalle |
| ------------------------- | --------------------------------------------------------------------------------------------------------------------- |
| **Canal** | Email (SMTP) y/o webhook de notificación externo |
| **Rama malicioso (N9)** | Asunto: `[CRITICAL] Ransomware detected – <hostname> contained`; cuerpo con `case_id`, `score`, acciones ejecutadas |
| **Rama benigno (N9b)** | Asunto: `[INFO] Alert resolved as FalsePositive – <hostname>`; cuerpo con justificación |
| **Salida (OK)** | Entrada `Notification sent` en `runtime/logs/notify.log` |
| **Ruta de error** | Error SMTP → reintentar 1 vez; si falla → log de error, no abortar el flujo |

---

### N10/N10b — registro MTTR \[REAL\]

| Campo | Detalle |
| ----------------------- | ----------------------------------------------------------------------------------------------------------------------------------- |
| **Entrada** | `t_alert = detection_time` del payload; `t_contain = timestamp` de N7/N7b |
| **Cálculo** | `MTTR = t_contain - t_alert` (segundos) |
| **Salida** | Entrada en `runtime/logs/notify.log`; actualización de `runtime/results/kpis.csv` vía `src/soar_lab/domain/services/kpi_analyzer.py` |
| **Umbrales objetivo** | p50 ≤ 120 s; p90 ≤ 180 s |

### Diagrama de decisión

```mermaid
flowchart TD
 A([Webhook POST /webhook]) --> B[N1: Validar esquema]
 B -->|schema inválido| ERR1([Abort + log error])
 B -->|OK| C[N2: Extraer IoCs]
 C --> D[N3: Crear caso TheHive]
 D -->|API error x3| ERR2([Abort + notificar crítico])
 D -->|OK case_id| E[N4: Adjuntar observables]
 E --> F[N5: Ejecutar analyzers Cortex]
 F --> G{N6: score ≥ 80\nor verdict == malicious?}

 G -->|SÍ| H[N7: isolate_host.sh]
 H --> I[N8: TheHive → InProgress]
 I --> J[N9: Notificación CRITICAL]
 J --> K[N10: Registrar MTTR]
 K --> Z([FIN — caso contenido])

 G -->|NO| H2[N7b: TheHive → FalsePositive]
 H2 --> I2[N8b: TheHive → Resolved]
 I2 --> J2[N9b: Notificación INFO]
 J2 --> K2[N10b: Registrar MTTR]
 K2 --> Z2([FIN — falso positivo resuelto])
```

### Casos de prueba E2E

| Test | Payload | `confidence` | Decisión esperada | Resultado esperado |
| ------- | ---------------------- | -------------- | ------------------- | ------------------------------------------------------ |
| TC-01 | `tests/e2e/TC-01/test_malicious.py` | 95 | CONTAIN | Caso TheHive `InProgress`, `containment.log` escrito |
| TC-02 | `tests/e2e/TC-02/` | 20 | OBSERVE | Caso TheHive `FalsePositive`, sin `containment.log` |
| TC-03 | `tests/e2e/TC-03/` | varios | Varios | Sistema estable, sin excepciones no controladas |

### Configuración requerida

| Variable | Descripción | Valor por defecto |
| ------------------------- | ------------------------------------ | ---------------------------------- |
| `SIEM_WEBHOOK_TOKEN` | Token de autenticación del webhook | `SiemWebhookToken2024-LabSecure` (ver `.env.example`) |
| `THEHIVE_API_KEY` | API key de TheHive | en `.env.full` |
| `CORTEX_API_KEY` | API key de Cortex | en `.env.full` |
| `SIMULATION_MODE` | Modo simulación de contención | `true` |
| `LOG_FILE` | Ruta del log de contención | `runtime/logs/containment.log` |

### Casos de prueba

### TC-01: caso malicioso

**Descripción**: Alerta con confidence=95 debe activar contención.

**Entrada**: Payload con `confidence=95`, `event_type="ransomware_detection"`, `mitre_techniques=["T1486"]`

**Salida esperada**:

- Caso creado en TheHive con estado "In Progress"
- Script de contención ejecutado
- Log en `runtime/logs/containment.log`
- MTTR calculado y registrado

### TC-02: caso benigno

**Descripción**: Alerta con confidence=20 debe clasificar como falso positivo.

**Entrada**: Payload con `confidence=20`, `event_type="file_monitoring"`

**Salida esperada**:

- Caso creado en TheHive con estado "FalsePositive"
- No se ejecuta contención
- Notificación de observación enviada
- MTTR calculado y registrado

### TC-03: edge cases

**Descripción**: Manejo de casos límite y errores.

**Casos**:

- Payload incompleto → Error de validación
- API TheHive no responde → Reintento automático
- Analyzers fallan → Verdict unknown → Observación

### Resultados esperados

### Métricas de éxito

| Métrica | Umbral | Método de Medida |
| -------------------------------- | --------- | ---------------------------------- |
| **MTTR p50** | ≤ 120 s | Timestamps y cálculo estadístico |
| **MTTR p90** | ≤ 180 s | Timestamps y cálculo estadístico |
| **Tasa de éxito playbook** | 100% | Logs de Shuffle |
| **Tasa de éxito contención** | 100% | Logs de script de contención |
| **Precisión de clasificación** | ≥ 90% | Comparación con casos esperados |

### KPIs calculados

Los KPIs se calculan y almacenan en `runtime/results/kpis.csv`:

- MTTR por caso
- Percentiles p50 y p90
- Tasa de éxito de playbook
- Tasa de contención activada
- Tiempo de ejecución por nodo

### 4. Validación

### Verificación

El playbook se verifica mediante:

- Ejecución de tests E2E (tests/e2e/TC-01/, TC-02/, TC-03/)
- Verificación de logs de ejecución (runtime/logs/)
- Validación de casos creados en TheHive
- Verificación de resultados de analyzers en Cortex
- Confirmación de ejecución de script de contención
- Validación de cálculo de MTTR y KPIs

### Criterios de aceptación

El playbook se considera válido cuando:

- TC-01 ejecuta contención correctamente (confidence=95 → CONTAIN)
- TC-02 clasifica como falso positivo (confidence=20 → OBSERVE)
- TC-03 maneja edge cases sin excepciones no controladas
- MTTR cumple umbrales objetivo (p50 ≤ 120 s; p90 ≤ 180 s)
- Todos los nodos ejecutan sin errores críticos
- Logs de contención y notificación se generan correctamente

### Evidencias

Las evidencias de validación incluyen:

- Logs de ejecución del playbook en Shuffle
- Casos creados en TheHive con estado correcto
- Resultados de analyzers en Cortex
- Archivo runtime/logs/containment.log (rama maliciosa)
- Archivo runtime/logs/notify.log
- Archivo runtime/results/kpis.csv con KPIs calculados
- Capturas de pantalla de ejecución de tests

### 5. Problemas

### Limitaciones

- **Dependencia de servicios externos**: VirusTotal requiere API key externa
- **Modo simulación**: Contención se simula, no es aislamiento real
- **Single-node**: Configuración no soporta clustering
- **Timeouts**: Analyzers pueden timeout en 60 s
- **Rate limiting**: Webhook tiene límite de 60 req/min

### Riesgos o incidencias

- **Fallo de API**: TheHive o Cortex no responden
- **Schema inválido**: Payload no cumple esquema
- **Analyzers fallidos**: Todos los analyzers fallan → verdict unknown
- **Script de contención fallido**: Exit code ≠ 0
- **MTTR fuera de umbral**: Tiempo de respuesta excede objetivos

### Recomendaciones / troubleshooting

**Fallo de API TheHive/Cortex:**

```bash
# Verificar estado de servicios
docker logs soar_thehive
docker logs soar_cortex

# Verificar API keys
echo $THEHIVE_API_KEY
echo $CORTEX_API_KEY

# Reintentar ejecución del playbook
# Shuffle reintentará automáticamente hasta 3 veces
```

**Schema inválido:**

```bash
# Verificar esquema Pydantic de alertas
python3 -c "from soar_lab.config.schemas import RansomwareAlert; print(RansomwareAlert.model_json_schema())"
```

**Analyzers fallidos:**

```bash
# Verificar estado de Cortex
curl <http://localhost:8101/api/analyzer>

# Verificar logs de Cortex
docker logs soar_cortex

# Si VirusTotal falla, verificar API key
echo $VIRUSTOTAL_API_KEY
```

**Script de contención fallido:**

```bash
# Simular una alerta maliciosa manualmente (genera caso + contención simulada)
PYTHONPATH=src python3 -m soar_lab.simulator.simulate_alerts \
 --count 1 \
 --delay 0 \
 --webhook <http://localhost:5001/api/v1/hooks/<workflow_id>>

# Verificar logs de ejecución del workflow
docker logs soar_shuffle_backend

# Verificar logs del API Lab
docker logs soar_api
```

**MTTR fuera de umbral:**

```bash
# Revisar archivo de KPIs
cat runtime/results/kpis.csv

# Re-ejecutar tests para recopilar nuevos datos
pytest tests/e2e/ --generate-kpis

# Analizar cuello de botella en logs
cat runtime/logs/notify.log
```

### 6. Referencias

- **Repositorio del Proyecto**: [alesanfe/soar-ransomware-lab](https://github.com/alesanfe/soar-ransomware-lab.git)
- **Documentación de Shuffle Workflows**: <https://shuffler.io/docs/workflows>
- **Documentación de TheHive API**: <https://docs.strangebee.com/thehive/api-docs/>
- **Documentación de Cortex API**: <https://docs.strangebee.com/cortex/api-docs/>
- **Documentación de MISP API**: <https://www.misp-project.org/api/>
- **Documentación de Arquitectura**: [docs/02-architecture.md](../02-architecture.md)
- **Especificación de APIs**: [docs/03-api-and-integrations.md](../03-api-and-integrations.md)
- **Estrategia de Pruebas**: [docs/05-testing.md](../05-testing.md)
- **Esquema de alerta**: `src/soar_lab/config/schemas/__init__.py`
- **Script de contención**: Simulado en código Python (módulo de contención)
- Tests E2E: `tests/e2e/TC-01/`, `tests/e2e/TC-02/`, `tests/e2e/TC-03/`
- KPIs: `src/soar_lab/domain/services/kpi_analyzer.py` → `runtime/results/kpis.csv`

---