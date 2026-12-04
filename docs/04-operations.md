---
id: DOC-04-OPERATIONS
title: "Operaciones — SOAR Ransomware Lab"
description: "Documentar todos los aspectos operativos: configuración, infraestructura, backups, certificados, logging, troubleshooting y playbooks."
type: how-to
subtype: operations
audience: [operator, maintainer]
owner: ops-team
status: active
criticality: critical
language: es
created: 2026-08-25
last_reviewed: 2026-12-02
next_review: 2027-03-02
review_cycle_days: 90
related: [DOC-CONFIGURATION, DOC-CONFIGURATION-OPS, DOC-ANNEX-CONFIGURATION, DOC-INFRASTRUCTURE, DOC-MANAGEMENT, DOC-BACKUP-RESTORE, DOC-OBSERVABILITY, DOC-TROUBLESHOOTING]
tags: [how-to, operations]
---

# Operaciones — SOAR Ransomware Lab

## Índice

- [1. Resumen](#1-resumen)
  - [1.1 Objetivo](#11-objetivo)
  - [1.2 Contexto](#12-contexto)
- [2. Alcance](#2-alcance)
  - [2.1 Qué cubre](#21-qué-cubre)
  - [2.2 Límites](#22-límites)
  - [2.3 Dependencias](#23-dependencias)
- [3. Contenido principal](#3-contenido-principal)
- [4. Validación](#4-validación)
  - [4.1 Verificación](#41-verificación)
  - [4.2 Criterios de aceptación](#42-criterios-de-aceptación)
  - [4.3 Evidencias](#43-evidencias)
- [5. Problemas](#5-problemas)
  - [5.1 Limitaciones](#51-limitaciones)
  - [5.2 Riesgos o incidencias](#52-riesgos-o-incidencias)
  - [5.3 Recomendaciones / troubleshooting](#53-recomendaciones--troubleshooting)
    - [Navegación](#navegación)
- [6. Referencias](#6-referencias)

## 1. Resumen

### 1.1 Objetivo

Documentar todos los aspectos operativos: configuración, infraestructura, backups, certificados, logging, troubleshooting y playbooks.

### 1.2 Contexto

Guía de referencia para operar y mantener el SOAR Ransomware Lab en producción.

---

## 2. Alcance

### 2.1 Qué cubre

- Configuración manual y variables de entorno
- Guía de infraestructura Docker
- Backups, restauración y certificados TLS
- Logging, observabilidad y troubleshooting
- Playbooks E2E y caso de estudio

### 2.2 Límites

- No cubre arquitectura de código (ver 02-architecture.md)
- No cubre estrategia de pruebas (ver 05-testing.md)

### 2.3 Dependencias

- Docker Compose en `infra/docker/compose/`
- Makefiles (`Makefile.win`, `Makefile.linux`)
- `.env.full` para configuración

---

## 3. Contenido principal

<!-- split-monolith:v1 -->

> Este documento era un monolito. El contenido se dividió en documentos temáticos — este índice es el mapa de navegación.

| Documento | Contenido |
|---|---|
| [`operations/configuration.md`](operations/configuration.md) | Configuration — setup wizard (pasos 1-10, verificación) — secciones 3.1, 3.3 |
| [`operations/configuration-ops.md`](operations/configuration-ops.md) | Configuration — referencia operativa: env files, scripts, troubleshooting, puertos y URLs |
| [`operations/annex-configuration.md`](operations/annex-configuration.md) | Technical Configuration Annex — secciones 3.16 |
| [`operations/infrastructure.md`](operations/infrastructure.md) | Infrastructure & OpenSearch Migration — secciones 3.2, 3.10 |
| [`operations/management.md`](operations/management.md) | Web Console & CLI — secciones 3.4, 3.5 |
| [`operations/backup-restore.md`](operations/backup-restore.md) | Backups, Restore & Certificates — secciones 3.6, 3.7 |
| [`operations/observability.md`](operations/observability.md) | Logging, Observability & Quality Checks — secciones 3.8, 3.9, 3.11 |
| [`operations/troubleshooting.md`](operations/troubleshooting.md) | Troubleshooting — Docker, servicios e integración — sección 3.12 |
| [`operations/troubleshooting-advanced.md`](operations/troubleshooting-advanced.md) | Troubleshooting — diagnóstico avanzado, rendimiento y CI |
| [`operations/playbook-forensics.md`](operations/playbook-forensics.md) | Incident Playbook ransomware E2E — sección 3.13 |
| [`operations/forensics-case-study.md`](operations/forensics-case-study.md) | Forensic Addendum & Case Study gminst4ll — secciones 3.14, 3.15 |
| [`operations/annex-workflow.md`](operations/annex-workflow.md) | SOAR Workflow Annex — secciones 3.17 |
| [`operations/repro-tfm.md`](operations/repro-tfm.md) | TFM Reproduction Package (REPOD) — secciones 3.19 |
| [`operations/annex-metrics.md`](operations/annex-metrics.md) | Metrics, KPI Analysis & Mutation Audit Annexes — secciones 3.18, 3.20, 3.21 |

## 4. Validación

### 4.1 Verificación

La configuración del laboratorio SOAR se considera exitosa cuando:

- Todos los servicios están ejecutándose y reportan estado healthy
- Las apps de Shuffle están descargadas, autenticadas y funcionando correctamente
- El workflow de respuesta a ransomware se ejecuta sin errores
- Las pruebas end-to-end pasan exitosamente
- Los servicios se comunican correctamente entre sí
- Los webhooks están configurados y funcionando

### 4.2 Criterios de aceptación

La configuración del laboratorio SOAR se considera exitosa cuando se cumplen los criterios de verificación descritos en
la sección 4.1.

### 4.3 Evidencias

Las evidencias de configuración exitosa incluyen:

- Logs de contenedores sin errores críticos
- Ejecuciones de workflows exitosas en Shuffle
- Casos creados en TheHive
- Análisis ejecutados en Cortex
- Datos indexados en Elasticsearch
- Webhooks configurados y funcionando

## 5. Problemas

### 5.1 Limitaciones

**Limitaciones de Integración:**

- Algunos analyzers de Cortex requieren API keys externas (VirusTotal, Shodan, etc.)
- La integración -Shuffle requiere configuración manual de reglas
- MISP requiere configuración adicional para sincronización bidireccional

### 5.2 Riesgos o incidencias

**Riesgos de Seguridad:**

- Las API keys deben guardarse de forma segura
- Las contraseñas predeterminadas deben cambiarse inmediatamente
- Los webhooks deben estar protegidos con autenticación

### 5.3 Recomendaciones / troubleshooting

> El troubleshooting detallado de Docker, Shuffle y TheHive está en la [sección 3.12](operations/troubleshooting.md#troubleshooting).

**Próximos Pasos:**

Una vez configurado el laboratorio SOAR, hay varias mejoras y extensiones que puedes implementar para enriquecer las
capacidades del sistema.

1. **Crear workflows adicionales** para otros tipos de incidentes
2. **Configurar más analyzers** en Cortex
3. **Integrar MISP** completamente con Shuffle
4. **Crear dashboards** en Grafana para visualización
5. **Configurar alertas** automáticas desde TheHive a Shuffle

**Soporte:**

Si encuentras problemas o tienes preguntas durante la configuración u operación del laboratorio SOAR, hay varios
recursos disponibles para obtener ayuda.

Para problemas o preguntas:

- Revisar logs: `docker logs <container_name>`
- Documentación oficial: <https://shuffler.io/docs>
- TheHive docs: <https://docs.strangebee.com/thehive/>
- Cortex docs: <https://docs.strangebee.com/cortex/>

---

#### Navegación

- [Instalación y guía rápida](01-getting-started.md)
- [Arquitectura hexagonal, Docker, código, seguridad](02-architecture.md)
- [API REST, endpoints e integraciones](03-api-and-integrations.md)
- [Estrategia de pruebas y suite](05-testing.md)
- [Objetivos, plan, riesgos, auditorías](06-project-management.md)
- [Glosario central](glossary.md)
- [Índice](index.md)
## 6. Referencias

**Referencias y Proyectos de Investigación:**

**Proyectos con Integración Webhook para Shuffle:**

**TheHive + Shuffle + MISP:**

- **Descripción**: Integración real-time entre TheHive, Shuffle y MISP para automatización de IoCs
- **Referencia**: [Real-time executions and IoC's with Shuffle, TheHive and MISP - Medium](https://medium.com/shuffle-automation/indicators-and-webhooks-with-thehive-cortex-and-misp-open-source-soar-part-4-f70cde942e59)
- **Webhook Config**: TheHive envía alertas a Shuffle vía webhook, Shuffle procesa y consulta MISP
- **Caso de uso**: Detección de IoCs desde texto, análisis con MISP, creación de casos en TheHive

**SIEM + Shuffle + TheHive:**

- **Descripción**: SOC automation project integrando SIEM con Shuffle y TheHive
- **Referencia**: [SIEM, TheHive, and Shuffle — SOC Automation Project - Medium](https://medium.com/@jblemard/-thehive-and-shuffle-soc-automation-project-08ff58e0a4c9)
- **Webhook Config**: SIEM envía alertas a Shuffle, Shuffle crea casos en TheHive, analiza con VirusTotal

**Shuffle + VirusTotal + TheHive:**

- **Descripción**: Integración de Shuffle con VirusTotal y TheHive para análisis de malware
- **Referencia**: [Integrating Shuffle with Virustotal and TheHive - Medium](https://medium.com/shuffle-automation/integrating-shuffle-with-virustotal-and-thehive-open-source-soar-part-3-8e2e0d3396a9)
- **Webhook Config**: Shuffle analiza archivos con VirusTotal, crea casos en TheHive
- **Caso de uso**: Análisis automatizado de malware, creación de casos en TheHive

**TheHive Webhook Configuration:**

- **Documentación**: [TheHive Webhook Setup](https://docs.strangebee.com/thehive/api-docs/)
- **Config**: Editar `application.conf` para configurar URL de webhook
- **Endpoint**: POST al webhook de Shuffle con datos del caso/alerta

**Repositorios de Apps Shuffle:**

**OpenAPI Apps:**

- **Repositorio**: [Shuffle/openapi-apps](https://github.com/Shuffle/openapi-apps)
- **Descripción**: Apps generadas desde especificaciones OpenAPI de seguridad
- **Apps Relevantes**: TheHive (OpenAPI v5), Cortex, MISP, VirusTotal, Shodan

**Python Apps:**

- **Repositorio**: [Shuffle/python-apps](https://github.com/Shuffle/python-apps)
- **Descripción**: Apps Python personalizadas para Shuffle
- **Apps Relevantes**: TheHive, Cortex, MISP (versión antigua, ahora en OpenAPI)

**Tutoriales en YouTube:**

**Shuffle SOAR Tutorials:**

- **Automate Everything with Shuffle!** - [Video Tutorial](https://www.youtube.com/watch?v=_riaZjLnoXo)
- **Host Your Own SOAR - Shuffle Install** - [Video Tutorial](https://www.youtube.com/watch?v=YDUKZojg0vk)
- **Shuffle: Automated Workflows** - [Video Tutorial](https://www.youtube.com/watch?v=toqzkIN1urA)
- **SOC Open Source, Build own SOAR with Shuffle, ELK-TheHive-Cortex-MISP** - [Video Tutorial](https://www.youtube.com/watch?v=Nb9_ahZMC5U)
- **Shuffle SOAR Home-Lab | Free Security Automation Tool** - [Video Tutorial](https://www.youtube.com/watch?v=i2rRDB2N2w8)

**TheHive Tutorials:**

- **Installing TheHive 4.1.x in 12 minutes** - [Video Tutorial](https://www.youtube.com/watch?v=V_toQk19PuE)
- **TheHive - Build Your Own Security Operations Center (SOC)** - [Video Tutorial](https://www.youtube.com/watch?v=VqIuP0AOCBg)
- **SOC Open Source, ELK- TheHive- Cortex- MISP Complete Setup Guide** - [Video Tutorial](https://www.youtube.com/watch?v=t6PqjLIVgdA)
- **#1 Cyber-SOC - Configurer TheHive et Cortex pour un SOC avec Shuffle** - [Video Tutorial](https://www.youtube.com/watch?v=OiuTbNhMw1A)

**Cortex Tutorials:**

- **How to enable Cortex analyzers** - [Video Tutorial](https://www.youtube.com/watch?v=YuMn02vTe5k)
- **CORTEX - Analyze Observables (IPs, domains, etc.) at Scale!** - [Video Tutorial](https://www.youtube.com/watch?v=qz6xtINwK3I)
- **TheHive and Cortex Integration** - [Video Tutorial](https://www.youtube.com/watch?v=lzsTSDJhAOw)
- **Leveraging TheHive & Cortex for automated IR** - [Video Tutorial](https://www.youtube.com/watch?v=K6K1fNpbf9w)

**MISP Tutorials:**

- **How to Build Your First MISP Instance From Scratch** - [Video Tutorial](https://www.youtube.com/watch?v=fP28LXD8IU8)
- **Cómo Instalar MISP: Configuración Rápida y Sencilla** - [Video Tutorial](https://www.youtube.com/watch?v=koCj1waK9RM)
- **MISP General Usage Training - Part 1 of 2** - [Video Tutorial](https://www.youtube.com/watch?v=-NuODyh1YJE)
- **How to Create MISP Events and Add Threat Intelligence** - [Video Tutorial](https://www.youtube.com/watch?v=sWOa4Ld4CQM)
- **MISP Install and Intro** - [Video Tutorial](https://www.youtube.com/watch?v=nZcTc60YsIs)

**Shuffle Tutorials:**

- **Shuffle SOAR Tutorial** - [Video Tutorial](https://www.youtube.com/watch?v=p2LCsizVMNI)
- **Deploy Your Open Source SOAR Platform in One Command** - [Video Tutorial](https://www.youtube.com/watch?v=NtBy9u1b7MM)
- **Shuffle + SIEM + TheHIVE + Cortex = Automation Bliss** - [Video Tutorial](https://www.youtube.com/watch?v=FBISHA7V15c)

**Issues y Discussions Relevantes:**

**TheHive App Issues:**

- **Issue #205**: [TheHive: update/patch cases](https://github.com/Shuffle/python-apps/issues/205)
- **Descripción**: Feature request para actualizar campos de casos en TheHive desde Shuffle

**TheHive + Shuffle Integration:**

- **Issue #1502**: [Unable to integrate Shuffle with TheHive and Cortex](https://github.com/Shuffle/Shuffle/issues/1502)
- **Descripción**: Problemas de integración entre Shuffle, TheHive y Cortex

**Documentación Oficial de APIs:**

**TheHive API:**

- **Documentación**: [TheHive 5 API Documentation](https://docs.strangebee.com/thehive/api-docs/)
- **Endpoints Relevantes**: `POST /api/v1/case`, `POST /api/v1/alert`, `GET /api/v1/case/{id}`, `PATCH /api/v1/case/{id}`, `POST /api/v1/query`

**Cortex API:**

- **Documentación**: [Cortex API Documentation](https://docs.strangebee.com/cortex/api-docs/)
- **Endpoints Relevantes**: `POST /api/analyzer/run`, `GET /api/analyzer/{id}`

**Docker Templates de Referencia:**

**TheHive + Cortex + MISP + Shuffle:**

- **Repositorio**: [TheHive-Project/Docker-Templates](https://github.com/TheHive-Project/Docker-Templates)
- **Template**: [docker/thehive4-cortex3-misp-shuffle/README.md](https://github.com/TheHive-Project/Docker-Templates/blob/main/docker/thehive4-cortex3-misp-shuffle/README.md)
- **Descripción**: Configuración Docker completa para TheHive, Cortex, MISP y Shuffle

**Referencias Generales:**

- **Repositorio del Proyecto**: [alesanfe/soar-ransomware-lab](https://github.com/alesanfe/soar-ransomware-lab.git)
- **Documentación de Shuffle**: <https://shuffler.io/docs>
- **Documentación de TheHive**: <https://docs.strangebee.com/thehive/>
- **Documentación de Cortex**: <https://docs.strangebee.com/cortex/>
- **Documentación de MISP**: <https://www.misp-project.org/documentation/>
- **Documentación de Elasticsearch**: <https://www.elastic.co/guide/en/elasticsearch/reference/current/index.html>
- **Documentación de Docker Compose**: <https://docs.docker.com/compose/>