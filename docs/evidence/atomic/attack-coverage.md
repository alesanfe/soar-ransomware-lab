---
id: EVD-ATOMIC-ATTACK-COVERAGE
title: "ATT&CK coverage evidence (H)"
description: "classic_ransomware, double extortion, wannacry_variant,"
type: reference
subtype: evidence
audience: [reviewer]
owner: ops-team
status: active
criticality: low
language: es
created: 2026-08-25
last_reviewed: 2026-12-02
next_review: 2028-12-01
review_cycle_days: 730
related: [EVD-README, DOC-68-EVAL-CI-IDS-SIGMA-ZERO-RESIDUAL, EVD-DR-2026-11-17-DRILL-REPORT, EVD-MUTATION-README, EVD-PERFORMANCE-2026-11-17-LOAD-REPORT, EVD-SECURITY-2026-11-17-SUPPLY-CHAIN, EVD-SECURITY-2026-12-01-SECRETS-SCAN, SEC-WEBHOOK-EVIDENCE-MATRIX]
tags: [reference, evidence]
---

# ATT&CK coverage evidence (H)

## Índice

- [Ejecutado 2026-11-17](#ejecutado-2026-11-17)
- [Escenarios mapeados (grouping SDOs)](#escenarios-mapeados-grouping-sdos)
- [Métricas de cobertura honestas](#métricas-de-cobertura-honestas)
- [TAXII](#taxii)

## Ejecutado 2026-11-17

| Artefacto | Valor |
| --- | --- |
| `reports/stix/attack_coverage.stix.json` | 141 objetos STIX 2.1 — **53 técnicas**, 13 course-of-action, 65 relaciones `mitigates→`, 9 grouping por escenario. Validación estructural OK. IDs deterministas (uuid5, diff-able). |
| `docs/evidence/attack/navigator-layer.json` | ATT&CK Navigator layer 4.5 / ATT&CK v17 — servido por endpoint vivo `/api/analytics/attack-coverage?format=navigator` |
| `docs/evidence/attack/coverage-summary.json` | Datos vivos OpenSearch: 100 alertas, **30% con técnicas**, T1486×26 (ransomware dominante, correcto), T1059×4 |

## Escenarios mapeados (grouping SDOs)

classic_ransomware, double extortion, wannacry_variant,
cobalt_strike_beacon, metasploit_meterpreter, conficker_worm,
eternalblue_exploit, xmrig_miner, jsecoin_miner — cada uno enlaza
sus técnicas a las respuestas esperadas del playbook
(`course-of-action --mitigates--> attack-pattern`).

## Métricas de cobertura honestas

- **Capability**: 53 técnicas cubiéndose potencialmente (escenarios).
- **Usage live**: 5 técnicas observadas en las últimas 100 alertas —
  el pipeline produce trazabilidad real, no teórica.
- **Validation coverage**: tests/atomic (101 tests) valida los inputs
  de detección (schemas, IoCs, secrets); los escenarios e2e ejercitan
  la cadena completa. El mapping "cada test → técnica" no es 1:1 por
  diseño — las agrupaciones STIX son el registro canónico.

## TAXII

`soar_taxii` sirve el bundle por API (write→status→readback verificado
en runs previos, 230 indicadores 0 patrones inválidos).