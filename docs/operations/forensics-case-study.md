---
id: DOC-FORENSICS-CASE-STUDY
title: "Forensic Addendum & Ransomware Case Study (gminst4ll)"
description: "Extraído de `operations/playbook-forensics.md` (cola del documento). Índice en `playbook-forensics.md`."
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
related: [DOC-04-OPERATIONS, DOC-TROUBLESHOOTING-ADVANCED, DOC-PLAYBOOK-FORENSICS, DOC-CONFIGURATION-OPS, DOC-CONFIGURATION, DOC-ANNEX-CONFIGURATION, DOC-INFRASTRUCTURE, DOC-MANAGEMENT]
tags: [explanation, general, operations]
---

## Índice

- [Addendum forense](#addendum-forense)
  - [1. TheHive healthcheck: `/api/status`](#1-thehive-healthcheck-apistatus)
  - [2. Orborus y red de analizadores](#2-orborus-y-red-de-analizadores)
  - [3. Campos forenses de la plantilla de caso](#3-campos-forenses-de-la-plantilla-de-caso)
  - [Simulación vs contención real](#simulación-vs-contención-real)
  - [Campo `total_time_manual` (obsoleto)](#campo-total_time_manual-obsoleto)
  - [4. MTTR y percentiles (P50 / P90)](#4-mttr-y-percentiles-p50--p90)
  - [5. Definiciones: MTTR, IaC y CORS](#5-definiciones-mttr-iac-y-cors)
  - [Referencias](#referencias)
- [Caso de estudio gminst4ll](#caso-de-estudio-gminst4ll)
  - [1. Resumen](#1-resumen)
  - [Objetivo](#objetivo)
  - [Contexto](#contexto)
  - [2. Alcance](#2-alcance)
  - [Qué cubre](#qué-cubre)
  - [Límites](#límites)
  - [Dependencias](#dependencias)
  - [3. Contenido principal](#3-contenido-principal)
  - [Contexto del malware](#contexto-del-malware)
  - [Clasificación](#clasificación)
  - [Vector de infección](#vector-de-infección)
  - [Flujo de infección](#flujo-de-infección)
  - [Capacidades del malware](#capacidades-del-malware)
  - [GMinst4ll (Loader Principal)](#gminst4ll-loader-principal)
  - [SystemSP (Payload Secundario)](#systemsp-payload-secundario)
  - [Pulsar RAT v1.6.6.0](#pulsar-rat-v1660)
  - [Mapeo MITRE ATT&CK](#mapeo-mitre-attck)
  - [IoCs principales](#iocs-principales)
  - [Hashes SHA256](#hashes-sha256)
  - [URLs C2](#urls-c2)
  - [IPs C2](#ips-c2)
  - [Telegram (Exfiltración)](#telegram-exfiltración)
  - [Persistencia (Registry)](#persistencia-registry)
  - [Actor de amenaza](#actor-de-amenaza)
  - [Validación en el laboratorio SOAR](#validación-en-el-laboratorio-soar)
  - [Test E2E TC-33](#test-e2e-tc-33)
  - [Flujo SOAR para IoCs del GMinst4ll](#flujo-soar-para-iocs-del-gminst4ll)
  - [Fixture de IoCs](#fixture-de-iocs)
  - [Reglas de detección](#reglas-de-detección)
  - [YARA](#yara)
  - [Sigma](#sigma)
  - [4. Validación](#4-validación)
  - [Verificación](#verificación)
  - [Criterios de aceptación](#criterios-de-aceptación)
  - [Evidencias](#evidencias)
  - [5. Problemas](#5-problemas)
  - [Limitaciones](#limitaciones)
  - [Riesgos o incidencias](#riesgos-o-incidencias)
  - [Recomendaciones / troubleshooting](#recomendaciones--troubleshooting)
  - [6. Referencias](#6-referencias)

## Addendum forense

### 1. TheHive healthcheck: `/api/status`

TheHive expone el endpoint `GET /api/status` para verificar salud sin autenticación previa. Se usa en el healthcheck de Docker Compose para evitar falsos negativos mientras Elasticsearch prepara los índices de TheHive.

```bash
curl -f <http://localhost:8100/api/status>
```

Respuesta típica (JSON con `status`):

```json
{ "status": "OK", "version": "5.7.8-1" }
```

### 2. Orborus y red de analizadores

- **Orborus** (`ghcr.io/shuffle/shuffle-orborus:2.2.1-patched`) ejecuta los contenedores de analizadores que lanza el workflow de Shuffle.
- Requiere acceso al socket Docker del host (`/var/run/docker.sock`) para crear contenedores en la misma red `soar_net`.
- El entorno `SHUFFLE_APP_NETWORK` debe apuntar a `${COMPOSE_PROJECT_NAME}_net` (por defecto `soar_net`) para que los analizadores puedan resolver `api`, `thehive`, `cortex`, `misp` y `elasticsearch` por DNS interno.
- `SHUFFLE_ORBORUS_EXECUTION_CONCURRENCY` se fija a `5` en `docker-compose.core.yml` para evitar timeouts bajo carga concurrente.

### 3. Campos forenses de la plantilla de caso

La plantilla de caso de TheHive incluye campos personalizados relevantes para la trazabilidad forense:

| Campo | Tipo | Propósito |
| ------- | ------ | ----------- |
| `hostname` | string | Endpoint afectado |
| `username` | string | Cuenta de usuario involucrada |
| `file_hash` | string | Hash SHA256 del archivo sospechoso |
| `src_ip` | ip | IP origen del actor de amenaza |
| `detection_time` | date | Timestamp de detección |
| `shuffle_workflow_id` | string | ID de ejecución del workflow en Shuffle |
| `misp_event_id` | string | ID del evento MISP correlacionado |
| `containment_status` | string | Estado de la contención (`pending` / `in_progress` / `completed`) |
| `containment_action_id` | string | Identificador de la acción de contención ejecutada (ej. `network_isolation_001`) |
| `containment_status_history` | string | Historial de transiciones de estado, separado por comas |
| `mitre_tactic_id` | string | Táctica MITRE ATT&CK principal asociada (ej. `TA0040`) |
| `analyzer_score` | number | Puntuación de amenaza de los analyzers de Cortex (0-100) |

### Simulación vs contención real

- El workflow E2E y los campos de la plantilla de caso de TheHive documentan **acciones simuladas o notificadas**.
- `containment_status`, `containment_action_id` y `containment_status_history` reflejan el estado decidido por el workflow, **no modifican directamente endpoints reales**.
- Una contención real requiere una integración con EDR/agente o firewall operativo; en este laboratorio se simula mediante `notify.sh` / llamadas a `api/v1/contain` que registran la acción sin ejecutar cambios reales en hosts de producción.

### Campo `total_time_manual` (obsoleto)

- `total_time_manual` es un término obsoleto, no presente en el código ni en los índices de métricas actuales.
- Fue eliminado del modelo de datos; el MTTR se calcula de forma automatizada (`mttr_seconds` en `soar-metrics`) y se almacena mediante `src/soar_lab/domain/services/kpi_analyzer.py`.
- Si aparece en documentación antigua o en `legacy/`, debe considerarse obsoleto.

### 4. MTTR y percentiles (P50 / P90)

- **MTTR (Mean Time To Respond)**: tiempo medio desde la detección de la alerta hasta el cierre o contención del incidente.
- **P50**: mediana de los tiempos de respuesta observados.
- **P90**: percentil 90; el 90% de las ejecuciones responden en menos de este valor.

Umbrales definidos en el alcance del proyecto:

| Métrica | Objetivo | Estado |
|---------|----------|--------|
| P50 | ≤ 120 s | Operativo |
| P90 | ≤ 180 s | Operativo |

El cálculo se realiza en `src/soar_lab/domain/services/kpi_analyzer.py` y se indexa en `soar-metrics` con el campo `mttr_seconds` (`float`) y `@timestamp` (`date`) para consultas en Grafana.

### 5. Definiciones: MTTR, IaC y CORS

- **MTTR**: Mean Time To Respond / Mean Time To Remediate. En este proyecto se mide desde el envío de la alerta al webhook hasta la finalización del workflow, registrado en `runtime/logs/playbook_execution.log` e indexado en `soar-metrics`.
- **IaC (Infrastructure as Code)**: toda la infraestructura del laboratorio está declarada en archivos Docker Compose bajo `infra/docker/compose/`. No se requiere configuración manual de red o volúmenes salvo la generación de secretos y certificados.
- **CORS (Cross-Origin Resource Sharing)**: configurado en `src/soar_lab/interfaces/api/main.py` mediante `CORSMiddleware`, leyendo orígenes desde `CORS_ORIGINS` en `.env.full`. Permite que la SPA `apps/web-management` consuma la API tanto desde `<https://soar.local`> como desde `<http://localhost:8085`>.

### Referencias

- `docs/03-api-and-integrations.md`
- `src/soar_lab/domain/services/kpi_analyzer.py`
- `infra/docker/compose/docker-compose.core.yml`
- `src/soar_lab/interfaces/api/main.py`

## Caso de estudio gminst4ll

- [1. Resumen](../04-operations.md#1-resumen)
  - [1.1 Objetivo](../04-operations.md#11-objetivo)
  - [1.2 Contexto](../04-operations.md#12-contexto)
- [2. Alcance](../04-operations.md#2-alcance)
  - [2.1 Qué cubre](../04-operations.md#21-qué-cubre)
  - [2.2 Límites](../04-operations.md#22-límites)
  - [2.3 Dependencias](../04-operations.md#23-dependencias)
- [3. Contenido principal](../04-operations.md#3-contenido-principal)
  - [3.1 Contexto del malware](#contexto-del-malware)
  - [3.2 Capacidades del malware](#capacidades-del-malware)
  - [3.3 Mapeo MITRE ATT&CK](#mapeo-mitre-attck)
  - [3.4 IoCs principales](#iocs-principales)
  - [3.5 Actor de amenaza](#actor-de-amenaza)
  - [3.6 Validación en el laboratorio SOAR](#validación-en-el-laboratorio-soar)
  - [3.7 Reglas de detección](#reglas-de-detección)
- [4. Validación](troubleshooting-advanced.md#4-validación)
  - [4.1 Verificación](troubleshooting-advanced.md#verificación)
  - [4.2 Criterios de aceptación](troubleshooting-advanced.md#criterios-de-aceptación)
  - [4.3 Evidencias](troubleshooting-advanced.md#evidencias)
- [5. Problemas](troubleshooting-advanced.md#5-problemas)
  - [5.1 Limitaciones](playbook-forensics.md#limitaciones)
  - [5.2 Riesgos o incidencias](playbook-forensics.md#riesgos-o-incidencias)
  - [5.3 Recomendaciones / troubleshooting](playbook-forensics.md#recomendaciones--troubleshooting)
- [6. Referencias](configuration-ops.md#6-referencias)

---

### 1. Resumen

### Objetivo

Este documento describe cómo el laboratorio SOAR procesa los IoCs reales extraídos del
análisis forense del malware **GMinst4ll 2.03.rar**, un InfoStealer/loader que distribuye
múltiples payloads incluyendo **Pulsar RAT v1.6.6.0**, **SystemSP** (killer AV + persistencia)
y ejecutables Python/Rust desde GitHub como C2.

El test E2E **TC-33** (`tests/e2e/TC-33/test_gminst4ll_real_iocs.py`) valida el pipeline
completo del laboratorio SOAR usando estos IoCs reales, sin necesidad de ejecutar el malware.

### Contexto

El caso de estudio se basa en el análisis forense del malware GMinst4ll 2.03, realizado entre
los días 11 y 13 de junio de 2026. El malware se distribuye mediante engaño en plataformas
legítimas (YouTube, Tumblr, MediaFire, Discord) presentándose como software de minería de
criptomonedas (GMiner). El repositorio forense
[gminst4ll-forensics](https://github.com/alesanfe/gminst4ll-forensics) contiene el informe
completo, los IoCs y las reglas de detección.

---

### 2. Alcance

### Qué cubre

- Clasificación y contexto del malware GMinst4ll 2.03 / Pulsar RAT
- Vector de infección y flujo de despliegue de payloads
- Capacidades del loader, payload secundario (SystemSP) y RAT (Pulsar)
- Mapeo MITRE ATT&CK de las técnicas observadas
- IoCs principales: hashes SHA256, URLs C2, IPs C2, Telegram, persistencia en registro
- Información del actor de amenaza
- Validación del pipeline SOAR mediante el test E2E TC-33
- Reglas de detección YARA y Sigma

### Límites

- No se ejecuta ni se descomprime el malware en ningún momento
- El test TC-33-01 descarga muestras binarias reales **solo para verificar el hash SHA256** y las elimina inmediatamente
- No se cubre el análisis dinámico (sandbox) del malware
- No se incluye el listado completo de IoCs (ver `tests/e2e/fixtures/gminst4ll_iocs.json`)

### Dependencias

- Repositorio forense: [alesanfe/gminst4ll-forensics](https://github.com/alesanfe/gminst4ll-forensics)
- Test E2E: `tests/e2e/TC-33/test_gminst4ll_real_iocs.py`
- Fixture de IoCs: `tests/e2e/fixtures/gminst4ll_iocs.json`
- Laboratorio SOAR desplegado (Shuffle, TheHive, Cortex, MISP, Elasticsearch)

---

### 3. Contenido principal

### Contexto del malware

### Clasificación

| Atributo | Valor |
| ---------- | ------- |
| **Familia** | GMinst4ll / Pulsar RAT |
| **Tipo** | InfoStealer / Loader / RAT |
| **Sistemas objetivo** | Windows x64 |
| **Nivel de riesgo** | Alto |
| **Sofisticación** | Media-alta |
| **Fecha de análisis** | 11-13 de junio de 2026 |
| **Fuente forense** | [gminst4ll-forensics](https://github.com/alesanfe/gminst4ll-forensics) |

### Vector de infección

El malware se distribuye mediante engaño en plataformas legítimas:

1. **YouTube** — Canal "асÑOминог" con vídeos que prometen herramientas de minería
2. **Tumblr** — @tutorialsfrommax con tutoriales falsos
3. **MediaFire** — Descarga del RAR con contraseña
4. **Discord** — sub4unlock.io (scam)

El archivo se presenta como **GMiner** (software legítimo de minería de criptomonedas),
empaquetado en un RAR anidado con contraseña `4204`.

### Flujo de infección

```mermaid
graph TD
 A[YouTube/Tumblr] -->|Engaño| B[MediaFire]
 B -->|Descarga RAR pw: 4204| C[GMinst4ll 2.03.rar]
 C -->|Ejecución TREZ_cor| D{C2 Check}
 D -->|Pastebin| E[Config Telegram]
 D -->|Dropbox| F[SystemSP.rar pw: zoroz]
 D -->|Reddit| G[IoCs/Dead drop]
 D -->|Telegram| H[Exfiltración]
 F --> I[max.vbs - Persistencia]
 F --> J[babuchen.bat - Killer AV]
 F --> K[rodendron.vbs - GitHub C2]
 F --> L[WinStatChecking.bat - DNS block]
 K --> M[Windows Compatibility Agent.exe]
 M --> N[Pulsar RAT v1.6.6.0]
 N --> O[HVNC, Keylogger, Webcam, Wallet Clipper]
 style A fill:#ff6b6b
 style C fill:#ff6b6b
 style N fill:#ff6b6b
 style O fill:#ff6b6b
```

### Capacidades del malware

### GMinst4ll (Loader Principal)

- **Persistencia:** Winlogon UserInit, tareas programadas, RunOnce
- **Exfiltración:** Telegram Bot API, Pastebin C2, Dropbox
- **Robo de información:** Navegadores (Chrome, Edge, Brave, Opera, Firefox), wallets
 (Metamask, Trust Wallet, Atomic), tokens de Discord
- **Evasión:** Anti-VM, anti-debugging

### SystemSP (Payload Secundario)

- **Killer AV:** Detiene 14 servicios AV, destruye 34 suites de seguridad
- **Persistencia:** Winlogon UserInit, RunOnce, tareas programadas
- **Bloqueo de seguridad:** Modifica hosts file (66 dominios AV), fuerza DNS a 8.8.8.8
- **Deshabilita Windows Update:** Elimina servicios y claves de registro
- **Desactiva UAC:** `EnableLUA = 0`

### Pulsar RAT v1.6.6.0

| Capacidad | Librería / Implementación |
| ----------- | -------------------------- |
| HVNC (Hidden Virtual Desktop) | SharpDX DirectX |
| Keylogger | Gma.System.MouseKeyHook |
| Webcam access | AForge.Video.DirectShow |
| Audio capture | NAudio (Core, Wasapi, WinMM) |
| Clipboard hijacker | — |
| Remote desktop | — |
| Wallet clipper | BTC, LTC, ETH, XMR, SOL, DASH, XRP, TRX, BCH |
| Anti-VM | 14 checks (AnyRun, Triage, Qemu, Parallels, Sandboxie, Cuckoo, etc.) |
| Anti-debug | 10 checks (IsDebuggerPresent, NtGlobalFlag, hardware breakpoints, etc.) |

### Mapeo MITRE ATT&CK

| Táctica | Técnica | Descripción |
| --------- | --------- | ------------- |
| Initial Access | T1566.002 | Spearphishing Link (YouTube/Tumblr/MediaFire) |
| Execution | T1059.001 | Command and Scripting Interpreter (PowerShell) |
| Persistence | T1547.001 | Modify System Binary (Winlogon UserInit) |
| Defense Evasion | T1562.001 | Impair Defenses (Killer AV) |
| Credential Access | T1056.001 | Input Capture (Keylogger) |
| Command and Control | T1102 | Web Service (Pastebin, Reddit, Telegram, Dropbox, GitHub) |
| Exfiltration | T1567.002 | Exfiltration Over Web Service (Telegram) |

### IoCs principales

### Hashes SHA256

| Archivo | SHA256 | Descripción |
| --------- | -------- | ------------- |
| GMinst4ll 2.03.rar | `d70c31b02f88ad239507c47c9fbde3353b5b93b6892e48bf5ba25322aa667e77` | Loader principal (844 MiB) |
| TREZ_cor 4.52.3.exe | `a75def5353a7d9cb08949f144bebcdb894650ff75c941d9713eb40433c9d580a` | Ejecutable Rust (~835 MB) |
| SystemSP.rar | `a50e078598a08faa5ec554c36e58cf201f167e5f272b39f5107fffc6c44369f8` | Payload secundario C2 |
| appy.exe (Pulsar RAT) | `5b20cb36abbacc69ee5d0c7008f1ad081db2767625659b4bb8eba6ecc511bd2a` | Pulsar RAT v1.6.6.0 (.NET) |
| max.vbs | `4edbc0f24b9c11875bcbc9dfc628dd47c3f9eea9807750487602d00cdac15707` | Script persistencia |
| babuchen.bat | `e861568c8c88b45ed8f969e31da8fbf0cc6cc4a8466e255ef21c446178463875` | Killer AV |
| rodendron.vbs | `493b1137f016c03f7d0037fa5e190a01aca7dcd05074d36518499b98f706bed4` | Descargador GitHub C2 |

> Lista completa en `tests/e2e/fixtures/gminst4ll_iocs.json`

### URLs C2

| URL | Servicio | Propósito |
| ----- | ---------- | ----------- |
| `<https://pastebin.com/raw/FgUMQ9vE`> | Pastebin | Token Telegram + Chat ID |
| `<https://pastebin.com/raw/E3s5iTTz`> | Pastebin | URL descarga SystemSP.rar |
| `<https://www.dropbox.com/scl/fi/5awp2xpk4r65t6dz0bmcu/SystemSP.rar`> | Dropbox | Payload secundario |
| `<https://www.reddit.com/user/Over_Media6257/comments/1s5bjdo/miks/.json`> | Reddit | Dead drop resolver |
| `<https://github.com/boycots563/wlt56/raw/main/Windows%20Compatibility%20Agent.exe`> | GitHub | Payload Python C2 |
| `<https://api.telegram.org/bot7675556882:[TOKEN]/sendDocument`> | Telegram | Exfiltración |

### IPs C2

| IP | Servicio |
| ---- | ---------- |
| 172.66.171.73 | Pastebin |
| 104.20.29.150 | Pastebin |
| 162.125.248.18 | Dropbox |
| 151.101.129.140 | Reddit |
| 149.154.166.110 | Telegram API |

### Telegram (Exfiltración)

| Campo | Valor |
| ------- | ------- |
| Bot ID | `7675556882` |
| Bot username | `buchstys4_bot` |
| Chat ID exfiltración | `6820575341` |
| Operador | `@KJL4999S` |

### Persistencia (Registry)

| Clave | Valor malicioso | Técnica |
| ------- | ----------------- | --------- |
| `HKLM\...\Winlogon\UserInit` | `,wscript.exe "...\max.vbs"` | T1547.001 |
| `HKLM\...\Policies\System\EnableLUA` | `0` (desactiva UAC) | T1548.002 |
| `HKLM\...\RunOnceEx\0001\RodendronLoader` | `wscript.exe "...\rodendron.vbs"` | T1547.001 |

### Actor de amenaza

| Atributo | Valor |
| ---------- | ------- |
| Usuario GitHub | `boycots563` |
| Repositorio C2 | `boycots563/wlt56` (251 commits, activo hasta 2026-06-11) |
| Telegram operador | `@KJL4999S` |
| Chat ID | `6820575341` |
| Origen probable | Eslovaquia (subida a MediaFire el 2026-06-10) |
| Plataformas distribución | YouTube, Tumblr, MediaFire, Discord |

### Validación en el laboratorio SOAR

### Test E2E TC-33

El test `tests/e2e/TC-33/test_gminst4ll_real_iocs.py` valida el pipeline SOAR con los IoCs
reales del GMinst4ll. Consta de 10 subtests:

| Subtest | Descripción | IoCs enviados |
| --------- | ------------- | --------------- |
| TC-33-01 | Descarga de **8 muestras** reales, verificación SHA256, borrado | 8 archivos binarios |
| TC-33-02 | Hash IoC del loader principal (TREZ_cor) | 1 hash SHA256 |
| TC-33-03 | Hash IoC de Pulsar RAT | 1 hash SHA256 |
| TC-33-04 | URLs C2 (Pastebin, Dropbox, GitHub) | 7 URLs |
| TC-33-05 | Dominios C2 | 6 dominios |
| TC-33-06 | IPs C2 | 6 IPs |
| TC-33-07 | Telegram exfiltration IoC | Bot ID + Chat ID |
| TC-33-08 | Registry persistence IoCs | 3 claves |
| TC-33-09 | MITRE ATT&CK mapping | 7 técnicas |
| TC-33-10 | Multi-IoC (todos en una ejecución) | Todos los IoCs |

### Flujo SOAR para IoCs del GMinst4ll

```mermaid
graph LR
 A[Webhook Shuffle] --> B[Workflow SOAR]
 B --> C[Cortex: análisis hash/URL/IP]
 B --> D[MISP: búsqueda IoCs]
 B --> E[TheHive: caso + observables]
 B --> F[Elasticsearch: indexación]
 C --> G[Enriquecimiento DShield/Mnemonic_pDNS]
 D --> H[Correlación amenazas]
 E --> I[Tareas IR: aislar, bloquear, preservar]
 style A fill:#2196F3
 style E fill:#4CAF50
 style I fill:#ff6b6b
```

### Fixture de IoCs

Los IoCs están consolidados en `tests/e2e/fixtures/gminst4ll_iocs.json` con la siguiente
estructura:

- `hashes_sha256[]` — 13 hashes de archivos maliciosos
- `urls_c2[]` — 7 URLs C2
- `domains_c2[]` — 6 dominios C2
- `ips_c2[]` — 6 IPs con servicio asociado
- `telegram{}` — Bot ID, Chat ID, operador
- `registry_persistence[]` — 3 claves de registro
- `mitre_attack[]` — 7 técnicas MITRE ATT&CK
- `actor{}` — Información del actor de amenaza
- `av_services_killed[]` — 14 servicios AV objetivo
- `pulsar_rat_capabilities[]` — Capacidades del RAT

### Reglas de detección

### YARA

Se han desarrollado reglas YARA para detección:

- **GMinst4ll_Stealer** — Detecta loader principal por URLs C2, token Telegram, mutex
- **PulsarRAT_AES_GCM_Config** — Detecta Pulsar RAT por nonces AES-GCM de config C2
- **PulsarRAT_Deobfuscated_Strings** — Detecta Pulsar RAT por strings desofuscados

### Sigma

- **Winlogon UserInit Modification** — Detecta persistencia (EventID 13)
- **SystemSP Directory Creation** — Detecta instalación (EventID 11)
- **Suspicious WScript Execution** — Detecta ejecución de scripts (EventID 1)

> Las reglas completas están en el repositorio forense
> [gminst4ll-forensics](https://github.com/alesanfe/gminst4ll-forensics).

---

### 4. Validación

### Verificación

La validación del caso de estudio se realiza mediante el test E2E TC-33, que verifica:

- Descarga y verificación de hashes SHA256 de 8 muestras reales (TC-33-01)
- Envío de IoCs de tipo hash al pipeline SOAR (TC-33-02, TC-33-03)
- Envío de URLs C2 al pipeline SOAR (TC-33-04)
- Envío de dominios C2 al pipeline SOAR (TC-33-05)
- Envío de IPs C2 al pipeline SOAR (TC-33-06)
- Envío de IoCs de exfiltración Telegram (TC-33-07)
- Envío de IoCs de persistencia en registro (TC-33-08)
- Mapeo MITRE ATT&CK (TC-33-09)
- Envío combinado de todos los IoCs en una sola ejecución (TC-33-10)

### Criterios de aceptación

- Los 10 subtests de TC-33 pasan exitosamente
- Los IoCs se indexan correctamente en Elasticsearch
- Los casos se crean correctamente en TheHive
- Los analyzers de Cortex ejecutan sin errores
- MISP recibe y correlaciona los IoCs

### Evidencias

- Resultados de ejecución de `tests/e2e/TC-33/test_gminst4ll_real_iocs.py`
- Archivo `tests/e2e/fixtures/gminst4ll_iocs.json` con los IoCs consolidados
- Reglas YARA y Sigma en el repositorio forense
- Informe principal: `01_INFORME_PRINCIPAL_GMINST4LL.md` (repo forense externo, no incluido en este repo)
- IoCs y detección: `03_IOCS_Y_DETECCION_GMINST4LL.md` (repo forense externo, no incluido en este repo)

---

### 5. Problemas

### Limitaciones

- El test TC-33-01 descarga muestras binarias reales solo para verificar el hash SHA256; no se descomprimen ni ejecutan.
- El listado de IoCs en este documento es un resumen; el listado completo está en `tests/e2e/fixtures/gminst4ll_iocs.json`.
- No se realiza análisis dinámico del malware en este caso de estudio.

### Riesgos o incidencias

> **ADVERTENCIA:** Este caso de estudio usa IoCs de malware real. El test TC-33-01
> descarga **8 muestras binarias reales** del repositorio forense (GMinst4ll 2.03.rar,
> SystemSP.rar, beket.rar, appy.exe, Windows_Compatibility_Agent.exe,
> Windows_Compatibility_Agent_Host.exe, kamzat.exe, postevak.exe) **solo para verificar
> el hash SHA256** de cada una y las elimina inmediatamente. No se descomprimen ni
> ejecutan en ningún momento.

> Las muestras de malware están protegidas con contraseñas (`4204` externo, `zoroz`
> interno) y deben analizarse únicamente en entornos aislados (sandbox/VM).

### Recomendaciones / troubleshooting

- Ejecutar el test TC-33 únicamente en entornos de laboratorio aislados.
- Verificar que el laboratorio SOAR esté desplegado y todos los servicios estén healthy antes de ejecutar TC-33.
- Si TC-33-01 falla por conectividad, verificar acceso al repositorio forense en GitHub.
- Si los subtests de IoCs fallan, revisar la conectividad entre Shuffle, Cortex, TheHive, MISP y Elasticsearch.
- Consultar el flujo SOAR (sección 3.6.2) para diagnosticar cuellos de botella en el pipeline.

---

### 6. Referencias

- **Repositorio forense:** [alesanfe/gminst4ll-forensics](https://github.com/alesanfe/gminst4ll-forensics)
- **Test E2E:** `tests/e2e/TC-33/test_gminst4ll_real_iocs.py`
- **Fixture de IoCs:** `tests/e2e/fixtures/gminst4ll_iocs.json`
- **Informe principal:** `01_INFORME_PRINCIPAL_GMINST4LL.md` (repo forense externo)
- **IoCs y detección:** `03_IOCS_Y_DETECCION_GMINST4LL.md` (repo forense externo)
- **MITRE ATT&CK:** [<https://attack.mitre.org/](https://attack.mitre.org/>)

---