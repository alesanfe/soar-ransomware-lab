---
id: DOC-66-EVAL-PERIMETER-EGRESS-ZERO-RESIDUAL
title: "66 — Evaluación: perímetro/egress a residual cero (CIS 12 / NIST 800-207)"
description: "**Fecha**: 2026-11-13 · **Alcance**: eliminación del residual documentado \"egress NAT en `soar_net` (~30 servicios comparten el plano)\". **Veredicto**: residual eliminado — control físico (`internal: true`), no política. Verificado en vivo…"
type: explanation
subtype: evaluation
audience: [reviewer, maintainer]
owner: eval-team
status: active
criticality: medium
language: es
created: 2026-08-25
last_reviewed: 2026-12-02
next_review: 2027-12-02
review_cycle_days: 365
related: [DOC-INDEX, DOC-39-EVAL-NETWORK-PERIMETER, DOC-65-EVAL-BACKUP-DR-ZERO-RESIDUAL, DOC-67-EVAL-PKI-CRL-RENEWAL-ZERO-RESIDUAL, DOC-45-EVAL-RESIDUAL-HARDENING, DOC-59-EVAL-NETWORK-PERIMETER-800207-CIS, DOC-64-EVAL-RESIDUAL-HARDENING-CIS-80053, DOC-68-EVAL-CI-IDS-SIGMA-ZERO-RESIDUAL]
tags: [explanation, evaluation]
---

# 66 — Evaluación: perímetro/egress a residual cero (CIS 12 / NIST 800-207)

> **Fecha**: 2026-11-13 · **Alcance**: eliminación del residual documentado
> "egress NAT en `soar_net` (~30 servicios comparten el plano)".
> **Veredicto**: residual eliminado — control físico (`internal: true`),
> no política. Verificado en vivo con pruebas TCP directas.

## Índice

- [1. Resumen](#1-resumen)
- [2. Decisiones de arquitectura](#2-decisiones-de-arquitectura)
- [3. Defectos corregidos en el proceso](#3-defectos-corregidos-en-el-proceso)
- [4. Gates (8 nuevos en `test_network_perimeter.py` → 25 total)](#4-gates-8-nuevos-en-test_network_perimeterpy--25-total)
- [5. Matriz CIS 12 / NIST 800-207](#5-matriz-cis-12--nist-800-207)
- [6. Residuales](#6-residuales)

## 1. Resumen

Antes de esta iteración `soar_net` era un bridge con NAT: **los ~29
servicios monohomed podían hablar con internet**, lo mismo que los ~16
de `logging_net`. El único egress controlado era el del api
(`api-egress-guard`, deny-all por iptables en su netns) y `misp_db_net`
(internal). La corrección eleva el modelo a planos físicos:

| Plano | Tipo | Adjunta | Egress |
|-------|------|---------|--------|
| `soar_net` | `internal: true` | ~29 servicios east-west | **imposible** |
| `ti_net` | `internal: true` | threat-intel interno | **imposible** |
| `logging_net` | `internal: true` | ~16 servicios obs | **imposible** |
| `egress_net` | bridge NAT | **solo** `cortex` + `shuffle-backend` | legítimo (catálogos) |
| `analyzer_net` | bridge NAT aislado | **ningún servicio** | jobs Cortex OSINT |
| `misp_internal` | bridge NAT | misp ↔ misp-modules | feeds (sin cambio) |

`internal: true` elimina el gateway NAT — el control es físico (sin
ruta), no una política que pueda quedar desactualizada. Verificado:

- Contenedor de prueba en `soar_net`: `curl https://1.1.1.1` → timeout,
  TCP nunca conecta.
- Mismo test en `egress_net` y `analyzer_net`: `Connected to 1.1.1.1:443`.

## 2. Decisiones de arquitectura

1. **Analyzers aislados**: `cortex.conf` spawna los jobs efímeros en
   `analyzer_net`, una red **sin ningún servicio adjunto** — egress para
   OSINT pero cero east-west (un analyzer comprometido no alcanza ni
   cortex ni el resto del lab). Los *responders* quedan en `soar_net`
   (actúan sobre APIs internas legítimamente).
2. **`egress_net` minimalista**: solo `cortex` (catálogo
   `download.thehive-project.org`) y `shuffle-backend` (catálogo de apps
   `github.com/shuffle/python-apps`). Gate permanente rechaza un tercer
   miembro.
3. **Workers sin egress**: los workers que Orborus spawna en `soar_net`
   pierden internet — correcto: sus acciones son llamadas a servicios
   internos; el enrichment externo lo hacen los analyzers vía API Cortex.
4. **Plugin de Grafana vendoreado**: `GF_INSTALL_PLUGINS` fetcheaba
   `grafana.com` en cada boot (restart loop tras el aislamiento).
   `marcusolsson-json-datasource` queda vendoreado en
   `infra/docker/config/grafana/plugins/` y bind-mounted `:ro` —
   determinista, offline, sin egress.
5. **api sin cambios**: su `EGRESS_GUARD` (deny-all) ya era zero-egress;
   con las tres redes internas a las que se adosa, el control queda
   redundante (defensa en profundidad).
6. **Creación por Makefile**: las redes son `external: true` para
   compose (las declara `docker-compose.logging.yml` y perfiles) — el
   `make up` las pre-crea con labels de proyecto. Los comandos de
   `docker network create` llevan ahora `--internal` y los subnets
   declarados; `egress_net`/`analyzer_net` se crean igual (NAT).
   Subnets corregidas al rango `10.100-10.201.0.0/16` — las antiguas
   `172.22/23` colisionaban con `docker_gwbridge` y `misp_internal`.

## 3. Defectos corregidos en el proceso

| ID | Defecto | Fix |
|----|---------|-----|
| PER-EVAL-001 | ~45 contenedores con egress NAT irrestricto | `internal: true` en soar/ti/logging + planos dedicados |
| PER-EVAL-002 | Jobs Cortex con east-west completo (`docker.network: soar_net`) | `analyzer_net` aislado, cero adjuntos |
| PER-EVAL-003 | `GF_INSTALL_PLUGINS` fetcheaba grafana.com en boot | plugin vendoreado + mount `:ro` |
| PER-EVAL-004 | `API_PORT=8000` reservada por Hyper-V (bind 10013 tras recreate) | `API_PORT→8074` en `.env.full`/`.env`/`.env.container` |
| PER-EVAL-005 | subnets compose `172.22/23` colisionaban con `docker_gwbridge`/`misp_internal` al recrear | `10.101/10.102.0.0/16` en compose + Makefiles |
| PER-EVAL-006 | dependabot no cubría `images/backup-agent` | entrada docker añadida en `.github/dependabot.yml` |

## 4. Gates (8 nuevos en `test_network_perimeter.py` → 25 total)

`test_east_west_planes_are_internal` · `test_egress_planes_exist_with_nat`
· `test_only_cortex_and_shuffle_on_egress_net` ·
`test_analyzer_net_has_no_service_attachment` ·
`test_cortex_spawns_analyzers_on_analyzer_net` ·
`test_makefile_precreates_planes_with_internal_flag` ·
`test_grafana_plugin_is_vendored` · `test_flow_inventory_documents_new_planes`

Regresión completa: **398/398** en `soar_api` (1 skip documentado —
índice Git, enforced en host/CI).

## 5. Matriz CIS 12 / NIST 800-207

| Control | Estado |
|---------|--------|
| CIS 12.2 — perimeter/documentación de flujos | `flow-inventory.yml` actualizado con los 3 planos nuevos + egress por red |
| CIS 12.4/12.6 — control de tráfico saliente | físico: egress solo por `egress_net`/`analyzer_net`/`misp_internal` |
| NIST 800-207 micro-segmentación | cada función en su plano; analyzer jobs sin east-west |
| SC-7 boundary protection | deny-by-default: ningún plano east-west tiene ruta externa |

## 6. Residuales

**Ninguno.** El último residual de perímetro ("egress NAT compartido")
queda eliminado con control físico y gates permanentes. Las únicas rutas
externas vivas son las tres documentadas: `egress_net` (2 servicios),
`analyzer_net` (jobs), `misp_internal` (feeds) — todas con propósito en
`flow-inventory.yml`.