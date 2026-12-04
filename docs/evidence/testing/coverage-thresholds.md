---
id: EVD-TESTING-COVERAGE-THRESHOLDS
title: "Umbrales de cobertura risk-based (B.2)"
description: "Umbrales de cobertura de tests y evidencia de su cumplimiento por módulo."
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
related: [DOC-05-TESTING, DOC-41-EVAL-TEST-SUITE, EVD-README, DOC-68-EVAL-CI-IDS-SIGMA-ZERO-RESIDUAL, EVD-ATOMIC-ATTACK-COVERAGE, DOC-RISK-REGISTER]
tags: [reference, evidence, coverage, testing]
---

# Umbrales de cobertura risk-based (B.2)

> Umbrales de cobertura configurados en
> `scripts/quality/thresholds/coverage_thresholds.yaml` y
> `documentation_thresholds.yaml`, con la evidencia de su cumplimiento
> en la campaña de validación.

## Índice

- [Propósito](#propósito)
- [Umbrales configurados](#umbrales-configurados)
- [Módulos críticos](#módulos-críticos)
- [Evidencia de cumplimiento](#evidencia-de-cumplimiento)
- [Verificación](#verificación)
- [Limitaciones honestas](#limitaciones-honestas)
- [Referencias](#referencias)

## Propósito

Definir y evidenciar los umbrales de cobertura por criticidad — no un
porcentaje global único, sino pisos diferenciados por riesgo.

## Umbrales configurados

| Umbral | Valor | Fuente |
|---|---|---|
| Cobertura global línea | ≥ 85% | `coverage_thresholds.yaml` |
| Cobertura por fichero | ≥ 75% | `coverage_thresholds.yaml` |
| Módulos críticos línea | ≥ 90% | `coverage_thresholds.yaml` |
| Branch coverage global | ≥ 70% | `coverage_thresholds.yaml` |
| Branch coverage críticos | ≥ 80% | `coverage_thresholds.yaml` |
| Docstring global | ≥ 80% | `documentation_thresholds.yaml` |
| Docstring API pública | ≥ 90% | `documentation_thresholds.yaml` |
| Docstring clases públicas | 100% | `documentation_thresholds.yaml` |

## Módulos críticos

`src/soar_lab/domain/`, `src/soar_lab/application/`,
`src/soar_lab/security/` — dominio, casos de uso y seguridad tienen el
umbral más alto (90% línea / 80% branch).

## Evidencia de cumplimiento

Campaña 2026-12-01 (`e2e-20261201-151942-dde3f3d2`):

- Cobertura global reportada en suites de validación: **86.52%**
  (gate 80/85% cumplido).
- Suite completa: **440/440 tests E2E PASSED**, 48/48 TCs.
- `critical-gate`: la evidencia histórica (2026-11-17) detectó deuda
  real — `routes_ingest` 69.84% bajo floor — que motivó tests
  adicionales; el estado actual se verifica en cada campaña.

## Verificación

1. `make test-coverage` → coverage.xml + umbrales evaluados.
2. `pytest --cov=src/soar_lab --cov-fail-under=85`.
3. `scripts/quality/parse_coverage.py` → informe por módulo.
4. `reports/quality/` — reportes de cobertura por campaña.

## Limitaciones honestas

- La cobertura mide ejecución de líneas, no calidad de aserciones —
  un test que ejecuta sin verificar da cobertura "falsa".
- `routes_ingest` históricamente bajo floor — la evidencia de deuda
  queda registrada; la corrección es trabajo de tests, no de umbral.
- Branch coverage 70% global es exigente pero alcanzable; los módulos
  críticos tienen el 80%.
- Los umbrales son point-in-time — se revisan con cada campaña.

## Referencias

- `scripts/quality/thresholds/coverage_thresholds.yaml`
- `scripts/quality/thresholds/documentation_thresholds.yaml`
- `docs/05-testing.md`, `docs/41-eval-test-suite.md`
- `docs/evidence/` — reportes de cobertura por campaña