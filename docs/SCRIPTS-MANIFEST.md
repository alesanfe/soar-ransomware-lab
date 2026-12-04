---
id: DOC-SCRIPTS-MANIFEST
title: "Scripts Manifest"
description: "Inventario canónico de scripts del repositorio: ubicación, propósito y punto de entrada."
type: reference
subtype: catalog
audience: [maintainer, reviewer]
owner: soar-team
status: active
criticality: medium
language: en
created: 2026-11-09
last_reviewed: 2026-12-02
next_review: 2027-12-02
review_cycle_days: 365
related: [DOC-INDEX]
tags: [reference, catalog]
---

# Scripts Manifest

## Índice

- [`(root)` — tooling](#root--tooling)
- [`audit` — operational](#audit--operational)
- [`ci` — blocking](#ci--blocking)
- [`debug` — operational](#debug--operational)
- [`maintenance` — operational](#maintenance--operational)
- [`perf` — operational](#perf--operational)
- [`quality` — tooling](#quality--tooling)
- [`reports` — operational](#reports--operational)
- [`safety` — blocking](#safety--blocking)
- [`setup` — blocking](#setup--blocking)

## `(root)` — tooling

| Script | Purpose |
|---|---|
| `scripts/__init__.py` | SOAR lab scripts package. |
| `scripts/generate_kpi_data.py` | Script para generar datos simulados de rendimiento y calcular KPIs. |

## `audit` — operational

| Script | Purpose |
|---|---|
| `scripts/audit/inventory_secrets.py` | SEC-001: Inventory env vars as a secret-risk matrix WITHOUT printing values. |

## `ci` — blocking

| Script | Purpose |
|---|---|
| `scripts/ci/__init__.py` | CI helper scripts package. |
| `scripts/ci/architecture_metrics.py` | Architecture metrics (HEX-E1) - ports, adapters, violations, coupling. |
| `scripts/ci/check_dep_freshness.py` | Dependency freshness gate (SC5 — minimum release age). |
| `scripts/ci/check_http_timeouts.py` | CI gate (R4): every outbound HTTP call must set an explicit timeout. |
| `scripts/ci/check_makefile_parity.py` | CI gate: Makefile.win and Makefile.linux must expose the same targets. |
| `scripts/ci/docs_quality.py` | CI checks for documentation consistency. |
| `scripts/ci/e2e_close_gate.py` | E9-05 — formal E2E close gate. |
| `scripts/ci/e2e_host_preflight.py` | E2E host preflight — E11-04/E11-06. |
| `scripts/ci/e2e_suites.py` | Discover, validate and run E2E suites in deterministic order. |
| `scripts/ci/export_openapi.py` | Export the live FastAPI OpenAPI spec to the repo snapshots. |
| `scripts/ci/flaky_report.py` | Flaky-test tracker (T5). |
| `scripts/ci/g3_summarize.py` | Summarize a G3 campaign: per-test outcomes across runs → flakiness stats. |
| `scripts/ci/generate_scripts_manifest.py` | MNT-01: generate docs/SCRIPTS-MANIFEST.md from the scripts/ tree. |
| `scripts/ci/mutation_gate.py` | CI mutation gate for mutmut 3.x (TST-003 / HEX-G2). |
| `scripts/ci/pin_image_digests.py` | SUPPLY-P1: refresh tag@sha256 pins across compose files and env files. |
| `scripts/ci/sync_docs_to_docusaurus.py` | Sync docs/ → apps/docs-site/docs/ |
| `scripts/ci/sync_reports_to_docusaurus.py` | Sync reports/ → apps/docs-site/docs/reports/ |
| `scripts/ci/terminology_check.py` | Terminology checker for documentation. |

## `debug` — operational

| Script | Purpose |
|---|---|
| `scripts/debug/__init__.py` | Debug/diagnostic scripts package. |
| `scripts/debug/_ds_triage.py` | Debug helper: triage dataset/defect samples (dev-only). |
| `scripts/debug/_elevate_imports.py` | One-off: elevate trivially-safe lazy imports to module top-level. |
| `scripts/debug/check_shuffle_actions.py` | Debug: list actions/status of a Shuffle workflow execution. |
| `scripts/debug/check_workflow.py` | Debug: inspect a Shuffle workflow definition and node wiring. |
| `scripts/debug/check_workflow_tokens.py` | ⚠ no docstring |
| `scripts/debug/debug_auth.py` | Debug: probe API auth endpoints and token flow. |
| `scripts/debug/drill_admission_recovery.py` | Live admission-pipeline recovery drill against the real Redis Streams backend. |
| `scripts/debug/gen_subtest_eval.py` | ⚠ no docstring |
| `scripts/debug/inspect_latest_execution.py` | ⚠ no docstring |
| `scripts/debug/merge_workflowexecution_index.py` | One-off: merge concrete `workflowexecution` index into `workflowexecution-000001` |
| `scripts/debug/mk_test_runner.py` | Create/recreate the soar_test_runner container (E7-01/02/03). |
| `scripts/debug/netns_orphan_report.py` | E5-04 — diagnose orphaned netns-attached sidecars. |
| `scripts/debug/rm_test_runner.py` | Safe removal of soar_test_runner (E7-04). |
| `scripts/debug/test_webhook.py` | Debug: post a probe alert to the Shuffle webhook. |
| `scripts/debug/verify_webhook.py` | ⚠ no docstring |

## `maintenance` — operational

| Script | Purpose |
|---|---|
| `scripts/maintenance/__init__.py` | Maintenance scripts package. |
| `scripts/maintenance/analyzer_inventory.py` | Cortex analyzer inventory (A-04). |
| `scripts/maintenance/archive_legacy_data.py` | Archive legacy bind-mount data directories left behind by the named-volume |
| `scripts/maintenance/backfill_node_timings.py` | Backfill per-node timings into ``soar-metrics`` workflow_execution docs. |
| `scripts/maintenance/build_dataset.py` | Build the publishable, anonymized SOAR ransomware alert dataset (EXP-01). |
| `scripts/maintenance/check_disk_watermarks.py` | Proactive disk / flood-stage guardrail for the SOAR stack. |
| `scripts/maintenance/check_opensearch.py` | Check OpenSearch cluster/index health for the lab. |
| `scripts/maintenance/clean_run.py` | Unified E2E cleanup — wipe run artifacts across every subsystem. |
| `scripts/maintenance/clean_shuffle_executions.py` | Clean stale Shuffle executions from OpenSearch and abort them via API. |
| `scripts/maintenance/clean_thehive_cases.py` | Clean old TheHive cases so each E2E run starts from a clean baseline. |
| `scripts/maintenance/disk_watchdog.py` | Continuous disk guardrail for the SOAR stack (host-side). |
| `scripts/maintenance/doctor.py` | SOAR Lab diagnostics (OP4 — `make doctor`). |
| `scripts/maintenance/export_workflows.py` | Export Shuffle workflows to versioned JSON playbooks (IR2). |
| `scripts/maintenance/gen_observe_only_playbook.py` | Generate the observe-only playbook variant (SOAR-01, 2nd playbook). |
| `scripts/maintenance/grafana_dashboards_deploy.py` | GRAF-D3: frictionless dashboard provisioning reload. |
| `scripts/maintenance/misp_update_taxonomies.py` | Refresh MISP taxonomies, galaxies and warninglists from upstream. |
| `scripts/maintenance/replay_dataset.py` | Replay an alert dataset through the SOAR pipeline (benchmark mode). |
| `scripts/maintenance/rotate_runtime.py` | E11-03 — runtime/ + reports/ retention policy. |
| `scripts/maintenance/run_atomic.py` | Execute atomic-style test techniques inside the victim container (F2). |
| `scripts/maintenance/score_dataset_replay.py` | EXP-01 scorer: compare dataset replay outcomes vs expected labels. |
| `scripts/maintenance/verify_image_digests.py` | Verify Docker image digests for all services defined in .env. |
| `scripts/maintenance/wait_for_workflows.py` | Wait for all workflow executions to reach a terminal state (FINISHED/ABORTED). |
| `scripts/maintenance/warmup_shuffle.py` | Warmup Shuffle backend before sending a batch of alerts. |

## `perf` — operational

| Script | Purpose |
|---|---|
| `scripts/perf/__init__.py` | Performance tooling package. |
| `scripts/perf/admission_load.py` | PERF-001 admission-path load evidence. |
| `scripts/perf/chaos_campaign.py` | Chaos campaign runner (RES-02 formal): multi-fault injection with evidence. |
| `scripts/perf/chaos_lite.py` | Chaos-lite: inject a partial integration outage mid-workflow (RES-02). |
| `scripts/perf/flake_hunt.py` | Flaky-test hunter for repeated suite runs (ÉPICA 4 / REPOD-005). |
| `scripts/perf/locustfile.py` | Locust load profile for the admission endpoint (PERF soak). |
| `scripts/perf/run_load_report.py` | Locust headless runner producing a structured load-report artifact (PERF). |
| `scripts/perf/soak_monitor.py` | Soak monitor — sampled evidence for the formal >=30 min soak run (MNT-01). |
| `scripts/perf/test_perf_report.py` | Test-suite performance report — aggregates per-test phase durations |
| `scripts/perf/workflow_bottleneck.py` | Workflow bottleneck detector — aggregates per-node timings across recent |

## `quality` — tooling

| Script | Purpose |
|---|---|
| `scripts/quality/__init__.py` | Quality tool parsers. |
| `scripts/quality/calculate_quality_score.py` | Calculate global quality score (0-100) from all metrics. |
| `scripts/quality/check_critical_coverage.py` | TEST-005: per-module coverage gate for security-critical webhook code. |
| `scripts/quality/check_doc_links.py` | DOCS-005/006: check (and optionally fix) same-page heading anchors and |
| `scripts/quality/check_grafana_provisioning.py` | Validate Grafana provisioning artifacts (GRAF-005). |
| `scripts/quality/check_ui_inventory.py` | UI-GLOBAL-001: validate that every published host port has an entry in |
| `scripts/quality/container_function_audit.py` | container_function_audit — prove each container does its job, from logs. |
| `scripts/quality/e2e_oracle_audit.py` | E2E-ORACLE audit — AST scanner for weak test oracles in tests/e2e/. |
| `scripts/quality/e2e_preflight.py` | e2e_preflight — fail-fast gate before running the e2e suite. |
| `scripts/quality/export_attack_stix.py` | Export the lab's MITRE ATT&CK coverage as a STIX 2.1 bundle (VAL-008). |
| `scripts/quality/export_cacao.py` | Export the SOAR Shuffle workflow to a CACAO 2.0 playbook. |
| `scripts/quality/generate_report.py` | Generate quality summary reports in Markdown and JSON. |
| `scripts/quality/log_audit.py` | log_audit — container-log triage against a curated noise catalog. |
| `scripts/quality/mutation_audit.py` | Mutation-testing audit — ÉPICA 8 (MUT-*). |
| `scripts/quality/parse_bandit.py` | Parse bandit security scan output. |
| `scripts/quality/parse_coverage.py` | Parse coverage.py XML output. |
| `scripts/quality/parse_mutmut.py` | Parse mutmut mutation testing output. |
| `scripts/quality/parse_pylint.py` | Parse pylint output. |
| `scripts/quality/parse_radon.py` | Parse radon output for complexity, maintainability, Halstead, and raw |
| `scripts/quality/parse_ruff.py` | Parse ruff linting output. |
| `scripts/quality/parse_vulture.py` | Parse vulture dead code detection output. |
| `scripts/quality/pip_audit_host.py` | Container-side pip-audit runner for the egress-guarded lab. |
| `scripts/quality/run_linters.py` | Run every available linter and generate a consolidated report. |
| `scripts/quality/run_quality_checks.py` | Run all quality checks and generate reports. |
| `scripts/quality/scan_secrets.py` | Secret-exposure scanner for the SOAR Ransomware Lab (SOAR-019). |
| `scripts/quality/score_evidence.py` | EVID-003: automatic evidence-package quality scoring. |
| `scripts/quality/validate_dashboards.py` | Static validation of provisioned Grafana dashboards (GRAF-038). |

## `reports` — operational

| Script | Purpose |
|---|---|
| `scripts/reports/__init__.py` | Report generators package. |
| `scripts/reports/build_audit_pack.py` | Assemble the reproducible audit pack (EPIC A.2). |
| `scripts/reports/build_repro_package.py` | Build the thesis reproduction package (ÉPICA 4 / REPOD-006). |
| `scripts/reports/generate_audit_report.py` | Regenerate the live-data block of docs/16 (ISO 25040 audit ficha). |
| `scripts/reports/generate_campaign_manifest.py` | Generate the E2E campaign manifest (ÉPICA 2 / DAT-001..005). |
| `scripts/reports/generate_e2e_md_from_json.py` | Generate e2e_report.md from an existing e2e_report.json. |
| `scripts/reports/generate_e2e_report.py` | Generate a comprehensive E2E test report (Markdown + JSON) from real SOAR |
| `scripts/reports/generate_mutmut_report.py` | Generate a comprehensive mutation testing report (Markdown) from mutmut |
| `scripts/reports/generate_objectives_matrix.py` | Generate the SMART objectives evidence matrix (ÉPICA 3 / TRA-001..006). |
| `scripts/reports/holistic_review.py` | Holistic Project Radar (HPR) — SOAR Ransomware Lab. |
| `scripts/reports/kpi_experiment_analysis.py` | KPI experiment analysis — ÉPICA 5 (EXP-*). |
| `scripts/reports/test_review.py` | Test Review Methodology — SOAR Ransomware Lab. |
| `scripts/reports/test_summary.py` | Unified test-suite summary generator (SOAR-009). |

## `safety` — blocking

| Script | Purpose |
|---|---|
| `scripts/safety/__init__.py` | Safety checks package. |
| `scripts/safety/scan_secrets.py` | BL-SEC-013: repository secret scanner. |

## `setup` — blocking

| Script | Purpose |
|---|---|
| `scripts/setup/__init__.py` | Setup/bootstrap scripts package. |
| `scripts/setup/build_local_env.py` | Build the local ``.env`` for Docker Desktop from ``.env.full``. |
| `scripts/setup/configure_es.py` | Configure Elasticsearch index templates for single-node deployment. |
| `scripts/setup/disable_replicas.py` | Disable replicas on all OpenSearch indices (single-node optimization). |
| `scripts/setup/env_files.py` | Propagate rotated credentials to the container env snapshot. |
| `scripts/setup/fetch_gminst4ll_samples.py` | fetch_gminst4ll_samples.py - Stage the GMinst4ll forensic samples locally. |
| `scripts/setup/fix_org_users.py` | Fix missing org user id/apikey in Elasticsearch organizations index. |
| `scripts/setup/gen_secret_files.py` | SEC-FILE-001: materialize runtime/secrets/*.txt from .env for *_FILE vars. |
| `scripts/setup/generate_env.py` | Generate a runnable .env.full and grafana-datasources.yml from templates. |
| `scripts/setup/generate_secrets.py` | SOAR Ransomware Lab - Secret Generator Service |
| `scripts/setup/health_check.py` | Cross-platform health check for SOAR services. |
| `scripts/setup/init_opensearch.py` | Provision OpenSearch + OpenSearch Dashboards for the SOAR lab. |
| `scripts/setup/init_shuffle_webhook.py` | Initialize Shuffle with a complete SOAR workflow that orchestrates: |
| `scripts/setup/init_thehive.py` | init_thehive.py - Initialises TheHive 5.x (API v1). |
| `scripts/setup/preflight_check.py` | Pre-flight environment diagnostic for the SOAR Ransomware Lab. |
| `scripts/setup/preserve_credentials.py` | Preserve SOAR service credentials before a make reset. |
| `scripts/setup/render_configs.py` | Render Docker config files from templates with env var substitution. |
| `scripts/setup/reset_cortex.py` | reset_cortex.py - Resets Cortex index and recreates admin user/org. |
| `scripts/setup/restore_credentials.py` | Restores SOAR service credentials after a make up. |
| `scripts/setup/rewrite_webhook_info.py` | Rewrite host-facing URLs in webhook_info*.json files while preserving |
| `scripts/setup/rotate_secrets.py` | SEC-002: rotate all lab credentials on a running stack. |
| `scripts/setup/setup_analyzers_and_iocs.py` | Installs free analyzers in Cortex and loads the project IOCs into MISP. |
| `scripts/setup/setup_grafana_kpis.py` | Setup Grafana datasource and dashboard for KPI visualization. |
| `scripts/setup/show_access.py` | Show SOAR Lab access points and credentials after `make up`. |
| `scripts/setup/shuffle_workflow/__init__.py` | Shuffle workflow setup package. |
| `scripts/setup/shuffle_workflow/analyzer_matrix.py` | Observable → Analyzer compatibility matrix (H-02). |
| `scripts/setup/shuffle_workflow/clients.py` | Shuffle client helpers for session management and app installation. |
| `scripts/setup/shuffle_workflow/config.py` | Configuration object for the Shuffle workflow setup. |
| `scripts/setup/shuffle_workflow/cortex_setup.py` | Cortex analyzer discovery and installation. |
| `scripts/setup/shuffle_workflow/credentials.py` | Credential provider — validate passwords and resolve API keys. |
| `scripts/setup/shuffle_workflow/env_files.py` | Repository for ``.env`` / ``.env.full`` files. |
| `scripts/setup/shuffle_workflow/es_fixes.py` | Elasticsearch/OpenSearch index fixes for Shuffle. |
| `scripts/setup/shuffle_workflow/script_loader.py` | Adapter that loads embedded Python scripts as text for Shuffle. |
| `scripts/setup/shuffle_workflow/scripts/__init__.py` | Embedded Shuffle workflow node scripts. |
| `scripts/setup/shuffle_workflow/scripts/build_es_json.py` | Shuffle node: build the soar-alerts ES document. |
| `scripts/setup/shuffle_workflow/scripts/build_metrics_json.py` | Shuffle node: build the soar-metrics document (score, verdict, MTTR). |
| `scripts/setup/shuffle_workflow/scripts/calc_decision.py` | Shuffle node: compute the decision score (0-100) and verdict. |
| `scripts/setup/shuffle_workflow/scripts/calc_mttr.py` | Shuffle node: compute total response time (MTTR). |
| `scripts/setup/shuffle_workflow/scripts/calc_task_title.py` | Shuffle node: compute the investigation task title. |
| `scripts/setup/shuffle_workflow/scripts/containment.py` | Shuffle node: simulated containment via Lab API POST /api/v1/contain. |
| `scripts/setup/shuffle_workflow/scripts/cortex_run_guarded.py` | Shuffle node: guarded Cortex analyzer invocation (skip on empty/invalid input). |
| `scripts/setup/shuffle_workflow/scripts/dedup_or_create_case.py` | Shuffle node: create the TheHive case, deduplicated by alert_id. |
| `scripts/setup/shuffle_workflow/scripts/mark_false_positive.py` | Shuffle node: mark the case FalsePositive (benign branch). |
| `scripts/setup/shuffle_workflow/scripts/normalize_inputs.py` | Shuffle node: verify signature, validate contract, normalize alert fields. |
| `scripts/setup/shuffle_workflow/scripts/notify_critical.py` | Shuffle node: build the CRITICAL notification payload. |
| `scripts/setup/shuffle_workflow/scripts/notify_info.py` | Shuffle node: build the INFO notification payload. |
| `scripts/setup/shuffle_workflow/scripts/service_call_guarded.py` | Shuffle node: guarded service call (ok-gate + retry + empty-value prune). |
| `scripts/setup/shuffle_workflow/scripts/thehive_call_guarded.py` | Shuffle node: guarded TheHive call (skip on empty case_id/unresolved body). |
| `scripts/setup/shuffle_workflow/scripts/update_inprogress.py` | Shuffle node: transition the case to InProgress (malicious branch). |
| `scripts/setup/shuffle_workflow/scripts/verify_cortex_hash.py` | Shuffle node: extract taxonomies from the Cortex hash job. |
| `scripts/setup/shuffle_workflow/scripts/verify_cortex_ip.py` | Shuffle node: extract taxonomies from the Cortex IP job. |
| `scripts/setup/shuffle_workflow/scripts/verify_es.py` | Shuffle node: confirm the alert document indexed in Elasticsearch. |
| `scripts/setup/shuffle_workflow/scripts/verify_loki.py` | Shuffle node: process relevant Loki log lines. |
| `scripts/setup/shuffle_workflow/scripts/verify_misp.py` | Shuffle node: process MISP search results. |
| `scripts/setup/shuffle_workflow/scripts/verify_network.py` | Shuffle node: process Network Watcher connections. |
| `scripts/setup/shuffle_workflow/scripts/verify_obs_hash.py` | Shuffle node: confirm the hash observable registered. |
| `scripts/setup/shuffle_workflow/scripts/verify_obs_ip.py` | Shuffle node: confirm the IP observable registered. |
| `scripts/setup/shuffle_workflow/scripts/verify_redis.py` | Shuffle node: confirm the IoC cached in Redis. |
| `scripts/setup/shuffle_workflow/scripts/verify_task.py` | Shuffle node: confirm the investigation task was created. |
| `scripts/setup/shuffle_workflow/scripts/verify_tenzir.py` | Shuffle node: process Tenzir network events. |
| `scripts/setup/shuffle_workflow/shuffle_setup.py` | Shuffle-side setup: environment, workflow registration, hook, indices. |
| `scripts/setup/shuffle_workflow/test_mode.py` | Test seam for the Shuffle workflow setup. |
| `scripts/setup/shuffle_workflow/utils.py` | Generic helpers for building Shuffle workflow payloads. |
| `scripts/setup/shuffle_workflow/workflow_actions.py` | Action Factory — define each individual Shuffle workflow action. |
| `scripts/setup/shuffle_workflow/workflow_definition.py` | Workflow Builder — assemble the complete Shuffle workflow payload. |
| `scripts/setup/sync_cortex_key.py` | Sync the Cortex API key renewed by ``reset_cortex.py`` back to .env.full. |
| `scripts/setup/sync_thehive_key.py` | Sync the TheHive API key renewed by ``init_thehive.py`` back to .env.full. |
| `scripts/setup/update_env_from_webhook.py` | Persist real Shuffle credentials back to .env.full after init. |
| `scripts/setup/validate_compose_security.py` | Fail-closed validation of the effective Docker Compose configuration (DK-P0-004, DK-P0-056). |
| `scripts/setup/validate_workflows.py` | Validate a generated Shuffle workflow definition (H-01). |