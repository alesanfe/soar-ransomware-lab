---
id: EVD-MUTATION-README
title: "Mutation testing evidence (B.1)"
description: "Per-mutant data: `reports/mutmut/mutation_results.json` (full key list,"
type: reference
subtype: index
audience: [reviewer]
owner: ops-team
status: active
criticality: medium
language: en
created: 2026-08-25
last_reviewed: 2026-12-02
next_review: 2027-12-02
review_cycle_days: 365
related: [EVD-README, EVD-ATOMIC-ATTACK-COVERAGE, EVD-DR-2026-11-17-DRILL-REPORT, EVD-PERFORMANCE-2026-11-17-LOAD-REPORT, EVD-SECURITY-2026-11-17-SUPPLY-CHAIN, EVD-SECURITY-2026-12-01-SECRETS-SCAN, SEC-WEBHOOK-EVIDENCE-MATRIX, DOC-README]
tags: [reference, evidence, index]
---

# Mutation testing evidence (B.1)

## Índice

- [Result](#result)
- [Weakest modules (honest, needs assert hardening)](#weakest-modules-honest-needs-assert-hardening)

## Result

| Status | Count | Notes |
|---|---|---|
| killed 🎉 | 5,857 | exit 1 or 3 (tests caught the mutant) |
| survived 🙁 | 610 | tests passed with mutant applied |
| no tests 🫥 | 214 | no test mapped to that mutant |
| timeout ⏰ | 8 | SIGXCPU |
| segfault 💥 | 1 | |
| not checked ? | 47 | run was OOM-killed at 6,690/6,737 |

**Mutation score: 90.57%** — 5,857 / (5,857 + 610). Objective ≥80%: **PASS**.

Per-mutant data: `reports/mutmut/mutation_results.json` (full key list,
per-module breakdown, survived keys). Raw log:
`reports/mutmut/mutmut_full.log`. State survives in `/app/mutants/src/**/*.meta`
(`exit_code_by_key`).

## Weakest modules (honest, needs assert hardening)

| Module | Kill rate |
|---|---|
| `stix_export.x_build_bundle` | 40.4% (55k/81s) |
| `sigma_engine` module-level | 56.2% |
| `stix_export` module-level | 56.1% |
| `node_timings` | 60.0–72.1% |
| `sigma_engine.x_check_supported_mods` | 46.4% |
| `tls_config.x_ca_verify` | 50.0% |
| `statistics` | 70.5–74.1% |

The recently extracted domain services (sigma_engine, stix_export,
node_timings) reach ~98% line coverage but only ~50–70% mutation kill —
coverage measures execution, not assertion strength. Surviving-mutant
keys are in `mutation_results.json["survived_keys"]` for targeted
assert work.