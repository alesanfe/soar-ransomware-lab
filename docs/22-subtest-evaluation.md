---
id: DOC-22-SUBTEST-EVALUATION
title: "Evaluación a nivel subtest — suite E2E completa"
description: "Generada del catálogo real + evidencias verificadas de ejecución."
type: explanation
subtype: evaluation
audience: [reviewer, maintainer]
owner: eval-team
status: active
criticality: medium
language: es
created: 2026-11-12
last_reviewed: 2026-12-02
next_review: 2027-12-02
review_cycle_days: 365
related: [DOC-INDEX, DOC-22-SUBTEST-EVALUATION-2, SEC-ASVS-L2-MAPPING, DOC-18-E2E-SUITE-BACKLOG-9OF10, DOC-26-E2E-OPS-RUNBOOK, DOC-EPICS-1, DOC-EPICS-2, DOC-TROUBLESHOOTING]
tags: [explanation, evaluation]
---

# Evaluación a nivel subtest — suite E2E completa

> Generada del catálogo real + evidencias verificadas de ejecución.

## Índice

- [TC-00 — nota: **9.5**](#tc-00--nota-95)
- [TC-01 — nota: **9.5**](#tc-01--nota-95)
- [TC-02 — nota: **9.0**](#tc-02--nota-90)
- [TC-03 — nota: **9.0**](#tc-03--nota-90)
- [TC-04 — nota: **9.5**](#tc-04--nota-95)
- [TC-05 — nota: **9.5**](#tc-05--nota-95)
- [TC-06 — nota: **9.0**](#tc-06--nota-90)
- [TC-07 — nota: **9.0**](#tc-07--nota-90)
- [TC-08 — nota: **9.0**](#tc-08--nota-90)
- [TC-09 — nota: **9.5**](#tc-09--nota-95)
- [TC-10 — nota: **9.0**](#tc-10--nota-90)
- [TC-11 — nota: **9.0**](#tc-11--nota-90)
- [TC-12 — nota: **9.0**](#tc-12--nota-90)
- [TC-13 — nota: **9.0**](#tc-13--nota-90)
- [TC-14 — nota: **9.5**](#tc-14--nota-95)
- [TC-15 — nota: **9.0**](#tc-15--nota-90)
- [TC-16 — nota: **9.0**](#tc-16--nota-90)
- [TC-17 — nota: **9.0**](#tc-17--nota-90)
- [TC-18 — nota: **9.0**](#tc-18--nota-90)
- [TC-19 — nota: **9.0**](#tc-19--nota-90)
- [TC-20 — nota: **9.0**](#tc-20--nota-90)

## TC-00 — nota: **9.5**

- **Positivos**: Happy path alert→workflow→case→metrics; verificado
- **Negativos**: execution_time usa histórico sin aislar; sin warm-up
- **Deuda**: Baseline aislado, warm-up, paralelismo por spans
- **Bugs**: —

| # | Subtest | Estado |
|---|---|---|
| TC-00-01 | `test_workflow_malicious` | implementado |
| TC-00-02 | `test_parallel_workflow_execution` | implementado |
| TC-00-03 | `test_workflow_consistency` | implementado |
| TC-00-04 | `test_execution_time_comparison` | implementado |

**Subtests existentes**: 4

## TC-01 — nota: **9.5**

- **Positivos**: Infra del workflow end-to-end
- **Negativos**: 95s/test mezcla setup y asserts; sin timeout por fase
- **Deuda**: Diagnóstico de fase lenta
- **Bugs**: —

| # | Subtest | Estado |
|---|---|---|
| TC-01-01 | `test_malicious_alert_full_workflow_group_1` | implementado |
| TC-01-02 | `test_malicious_alert_full_workflow_group_2` | implementado |
| TC-01-03 | `test_malicious_alert_full_workflow_group_3` | implementado |
| TC-01-04 | `test_malicious_alert_full_workflow_group_4` | implementado |
| TC-01-05 | `test_observable_validation` | implementado |
| TC-01-06 | `test_ioc_validation` | implementado |
| TC-01-07 | `test_tag_validation` | implementado |
| TC-01-08 | `test_tlp_pap_validation` | implementado |
| TC-01-09 | `test_task_validation` | implementado |
| TC-01-10 | `test_state_machine_validation` | implementado |
| TC-01-11 | `test_opensearch_validation` | implementado |

**Subtests existentes**: 11

## TC-02 — nota: **9.0**

- **Positivos**: Clasificación de alertas
- **Negativos**: Cierre benigno→FP formal, motivo, reclasificación FP→TP
- **Deuda**: E2E-FUN-001
- **Bugs**: —

| # | Subtest | Estado |
|---|---|---|
| TC-02-01 | `test_benign_alert_workflow` | implementado |
| TC-02-02 | `test_no_blocking` | implementado |
| TC-02-03 | `test_no_isolation` | implementado |
| TC-02-04 | `test_no_unnecessary_intelligence` | implementado |
| TC-02-05 | `test_audit_trail` | implementado |
| TC-02-06 | `test_case_closed_false_positive_with_reason` | implementado |
| TC-02-07 | `test_fp_reclassification_to_true_positive` | implementado |
| TC-02-08 | `test_invalid_resolution_status_rejected` | implementado |

**Subtests existentes**: 8

## TC-03 — nota: **9.0**

- **Positivos**: Validación/admisión de payloads
- **Negativos**: JSON depth, NaN, null-byte, claves dup, chunked, ±1B
- **Deuda**: E2E-SIZE-001
- **Bugs**: —

| # | Subtest | Estado |
|---|---|---|
| TC-03-01 | `test_edge_cases_resilience` | implementado |
| TC-03-02 | `test_empty_payload` | implementado |
| TC-03-03 | `test_null_fields` | implementado |
| TC-03-04 | `test_unicode_characters` | implementado |
| TC-03-05 | `test_special_characters` | implementado |
| TC-03-06 | `test_large_payload` | implementado |
| TC-03-07 | `test_empty_arrays` | implementado |
| TC-03-08 | `test_nested_json` | implementado |
| TC-03-09 | `test_invalid_dates` | implementado |
| TC-03-10 | `test_invalid_hash` | implementado |
| TC-03-11 | `test_limit_minus_1b_passes_edge` | implementado |
| TC-03-12 | `test_limit_plus_1b_rejected` | implementado |
| TC-03-13 | `test_json_depth_bounded` | implementado |

**Subtests existentes**: 13

## TC-04 — nota: **9.5**

- **Positivos**: Performance con medición real
- **Negativos**: Baseline versionado y drift automático aún rígidos
- **Deuda**: PERF-001
- **Bugs**: —

| # | Subtest | Estado |
|---|---|---|
| TC-04-01 | `test_single_alert_latency` | implementado |
| TC-04-02 | `test_concurrent_alerts` | implementado |
| TC-04-03 | `test_sequential_batch` | implementado |
| TC-04-04 | `test_memory_usage` | implementado |
| TC-04-05 | `test_cpu_usage` | implementado |
| TC-04-06 | `test_kpi_calculation_performance` | implementado |
| TC-04-07 | `test_queue_depth` | implementado |
| TC-04-08 | `test_workflow_latency` | implementado |
| TC-04-09 | `test_total_response_time` | implementado |
| TC-04-10 | `test_p50_percentile` | implementado |
| TC-04-11 | `test_p95_percentile` | implementado |
| TC-04-12 | `test_p99_percentile` | implementado |
| TC-04-13 | `test_redis_cache_hit` | implementado |
| TC-04-14 | `test_sla_compliance` | implementado |

**Subtests existentes**: 14

## TC-05 — nota: **9.5**

- **Positivos**: Concurrencia/alert-storm
- **Negativos**: Capacidad máx, fairness, drenado post-carga
- **Deuda**: PERF-003
- **Bugs**: —

| # | Subtest | Estado |
|---|---|---|
| TC-05-01 | `test_concurrent_alerts` | implementado |
| TC-05-02 | `test_10_concurrent_alerts` | implementado |
| TC-05-03 | `test_mass_concurrent_alerts` | implementado |
| TC-05-04 | `test_data_consistency` | implementado |
| TC-05-05 | `test_no_duplicates` | implementado |
| TC-05-06 | `test_recovery_after_load` | implementado |

**Subtests existentes**: 6

## TC-06 — nota: **9.0**

- **Positivos**: Severidad+enriquecimiento
- **Negativos**: Matriz transiciones, ausente→derivada, conflicto
- **Deuda**: E2E-FUN-002
- **Bugs**: —

| # | Subtest | Estado |
|---|---|---|
| TC-06-01 | `test_critical_severity` | implementado |
| TC-06-02 | `test_critical_workflow` | implementado |
| TC-06-03 | `test_correct_priority` | implementado |
| TC-06-04 | `test_critical_tasks` | implementado |
| TC-06-05 | `test_critical_sla` | implementado |
| TC-06-06 | `test_auto_escalation` | implementado |
| TC-06-07 | `test_full_severity_range_accepted` | implementado |
| TC-06-08 | `test_out_of_range_bounded_not_stored` | implementado |
| TC-06-09 | `test_severity_type_coercion_bounded` | implementado |

**Subtests existentes**: 9

## TC-07 — nota: **9.0**

- **Positivos**: Errores de validación
- **Negativos**: Texto exacto→contrato {code,field,category,retryable,correlation_id}
- **Deuda**: E2E-CONTRACT-001
- **Bugs**: —

| # | Subtest | Estado |
|---|---|---|
| TC-07-01 | `test_missing_fields` | implementado |
| TC-07-02 | `test_missing_required_field` | implementado |
| TC-07-03 | `test_missing_optional_field` | implementado |
| TC-07-04 | `test_derivable_field` | implementado |
| TC-07-05 | `test_error_message` | implementado |
| TC-07-06 | `test_422_field_pinpointed_contract` | implementado |
| TC-07-07 | `test_401_machine_readable_with_correlation` | implementado |
| TC-07-08 | `test_404_machine_readable_with_correlation` | implementado |
| TC-07-09 | `test_error_responses_are_json` | implementado |

**Subtests existentes**: 9

## TC-08 — nota: **9.0**

- **Positivos**: Mass assignment rechazado
- **Negativos**: Anidado, arrays, notación punto, case-sensitivity
- **Deuda**: E2E-CONTRACT-002
- **Bugs**: —

| # | Subtest | Estado |
|---|---|---|
| TC-08-01 | `test_additional_fields` | implementado |
| TC-08-02 | `test_unknown_field` | implementado |
| TC-08-03 | `test_custom_metadata` | implementado |
| TC-08-04 | `test_field_override_prevention` | implementado |
| TC-08-05 | `test_nested_privilege_objects_not_persisted` | implementado |
| TC-08-06 | `test_dotted_and_proto_keys_rejected_or_inert` | implementado |
| TC-08-07 | `test_array_of_objects_does_not_expand` | implementado |

**Subtests existentes**: 7

## TC-09 — nota: **9.5**

- **Positivos**: Vectores ransomware ampliados
- **Negativos**: Doble extorsión/lateral parcial; cache firmado offline
- **Deuda**: TEST-SEC-001
- **Bugs**: —

| # | Subtest | Estado |
|---|---|---|
| TC-09-01 | `test_realistic_ransomware` | implementado |
| TC-09-02 | `test_ransomware_detection` | implementado |
| TC-09-03 | `test_case_creation` | implementado |
| TC-09-04 | `test_cortex_analysis` | implementado |
| TC-09-05 | `test_misp_ioc` | implementado |
| TC-09-06 | `test_evidence_collection` | implementado |
| TC-09-07 | `test_task_assignment` | implementado |

**Subtests existentes**: 7

## TC-10 — nota: **9.0**

- **Positivos**: Tenzir funcional
- **Negativos**: PCAP realista versionado + oráculo semántico
- **Deuda**: E2E-NET-001
- **Bugs**: —

| # | Subtest | Estado |
|---|---|---|
| TC-10-01 | `test_tenzir_service_availability` | implementado |
| TC-10-02 | `test_tenzir_pipeline_execution` | implementado |
| TC-10-03 | `test_tenzir_pipeline_execution_cli` | implementado |
| TC-10-04 | `test_tenzir_network_events_retrieval` | implementado |
| TC-10-05 | `test_tenzir_integration_completeness` | implementado |
| TC-10-06 | `test_tenzir_error_handling` | implementado |
| TC-10-07 | `test_tenzir_performance_requirements` | implementado |
| TC-10-08 | `test_tenzir_ingestion` | implementado |
| TC-10-09 | `test_tenzir_query` | implementado |
| TC-10-10 | `test_tenzir_correlation` | implementado |
| TC-10-11 | `test_tenzir_latency` | implementado |

**Subtests existentes**: 11

## TC-11 — nota: **9.0**

- **Positivos**: Watcher health/precisión
- **Negativos**: TP/FP/FN formales, IPv6, conexiones breves
- **Deuda**: E2E-NET-002
- **Bugs**: —

| # | Subtest | Estado |
|---|---|---|
| TC-11-01 | `test_network_watcher_service_availability` | implementado |
| TC-11-02 | `test_network_watcher_connections_endpoint` | implementado |
| TC-11-03 | `test_network_watcher_connection_monitoring` | implementado |
| TC-11-04 | `test_network_watcher_real_time_monitoring` | implementado |
| TC-11-05 | `test_network_watcher_error_handling` | implementado |
| TC-11-06 | `test_network_watcher_performance_requirements` | implementado |
| TC-11-07 | `test_network_watcher_integration_completeness` | implementado |
| TC-11-08 | `test_network_connection` | implementado |
| TC-11-09 | `test_network_source` | implementado |
| TC-11-10 | `test_network_destination` | implementado |
| TC-11-11 | `test_network_correlation` | implementado |

**Subtests existentes**: 11

## TC-12 — nota: **9.0**

- **Positivos**: Cache IoC operativa
- **Negativos**: Eviction, stampede, poisoning, hit/miss rate
- **Deuda**: E2E-CACHE-001
- **Bugs**: —

| # | Subtest | Estado |
|---|---|---|
| TC-12-01 | `test_redis_service_availability` | implementado |
| TC-12-02 | `test_redis_direct_connection` | implementado |
| TC-12-03 | `test_redis_ioc_caching_in_workflow` | implementado |
| TC-12-04 | `test_redis_ioc_storage` | implementado |
| TC-12-05 | `test_redis_ioc_retrieval` | implementado |
| TC-12-06 | `test_redis_cache_expiration` | implementado |
| TC-12-07 | `test_redis_pattern_matching` | implementado |
| TC-12-08 | `test_redis_performance_requirements` | implementado |
| TC-12-09 | `test_redis_error_handling` | implementado |
| TC-12-10 | `test_redis_integration_completeness` | implementado |

**Subtests existentes**: 10

## TC-13 — nota: **9.0**

- **Positivos**: Loki ingest/query
- **Negativos**: Retención, rotación, compactación, out-of-order
- **Deuda**: E2E-OBS-001
- **Bugs**: —

| # | Subtest | Estado |
|---|---|---|
| TC-13-01 | `test_loki_service_availability` | implementado |
| TC-13-02 | `test_loki_query_range_endpoint` | implementado |
| TC-13-03 | `test_loki_hostname_filtering` | implementado |
| TC-13-04 | `test_loki_ip_filtering` | implementado |
| TC-13-05 | `test_loki_in_workflow` | implementado |
| TC-13-06 | `test_loki_log_parsing` | implementado |
| TC-13-07 | `test_loki_time_range_queries` | implementado |
| TC-13-08 | `test_loki_error_handling` | implementado |
| TC-13-09 | `test_loki_performance_requirements` | implementado |
| TC-13-10 | `test_loki_integration_completeness` | implementado |
| TC-13-11 | `test_loki_log_aggregation` | implementado |
| TC-13-12 | `test_loki_ingestion` | implementado |
| TC-13-13 | `test_loki_trace_id_search` | implementado |
| TC-13-14 | `test_loki_latency` | implementado |
| TC-13-15 | `test_loki_hidden_errors` | implementado |

**Subtests existentes**: 15

## TC-14 — nota: **9.5**

- **Positivos**: trace_id cross-system real
- **Negativos**: Contrato semántico/salto, baggage, links asíncronos
- **Deuda**: E2E-OBS-002
- **Bugs**: —

| # | Subtest | Estado |
|---|---|---|
| TC-14-01 | `test_all_new_services_availability` | implementado |
| TC-14-02 | `test_complete_workflow_execution` | implementado |
| TC-14-03 | `test_data_flow_between_services` | implementado |
| TC-14-04 | `test_error_handling_and_recovery` | implementado |
| TC-14-05 | `test_tenzir_data_flow` | implementado |
| TC-14-06 | `test_network_watcher_data_flow` | implementado |
| TC-14-07 | `test_redis_cache_flow` | implementado |
| TC-14-08 | `test_loki_log_flow` | implementado |
| TC-14-09 | `test_trace_id_propagation` | implementado |
| TC-14-10 | `test_cross_system_coherence` | implementado |

**Subtests existentes**: 10

## TC-15 — nota: **9.0**

- **Positivos**: Latencia endpoints
- **Negativos**: Muestras p95/p99, cold vs warm
- **Deuda**: PERF-001
- **Bugs**: —

| # | Subtest | Estado |
|---|---|---|
| TC-15-01 | `test_get_latency` | implementado |
| TC-15-02 | `test_post_latency` | implementado |
| TC-15-03 | `test_search_latency` | implementado |
| TC-15-04 | `test_p95_latency` | implementado |
| TC-15-05 | `test_sla_compliance` | implementado |
| TC-15-06 | `test_thehive_api_latency` | implementado |
| TC-15-07 | `test_cortex_api_latency` | implementado |
| TC-15-08 | `test_misp_api_latency` | implementado |

**Subtests existentes**: 8

## TC-16 — nota: **9.0**

- **Positivos**: Errores integración clasificados
- **Negativos**: Ventana fija, error budget, retryable, retry-storm
- **Deuda**: KPI-007
- **Bugs**: —

| # | Subtest | Estado |
|---|---|---|
| TC-16-01 | `test_error_classification` | implementado |
| TC-16-02 | `test_partial_success` | implementado |
| TC-16-03 | `test_degraded_mode` | implementado |
| TC-16-04 | `test_error_recovery` | implementado |
| TC-16-05 | `test_error_rate_by_service` | implementado |
| TC-16-06 | `test_error_rate_by_type` | implementado |

**Subtests existentes**: 6

## TC-17 — nota: **9.0**

- **Positivos**: Watcher recovery
- **Negativos**: Recovery sin duplicados formalizado
- **Deuda**: E2E-NET-002
- **Bugs**: —

| # | Subtest | Estado |
|---|---|---|
| TC-17-01 | `test_network_watcher_health` | implementado |
| TC-17-02 | `test_network_watcher_connections` | implementado |
| TC-17-03 | `test_network_watcher_real_time_updates` | implementado |
| TC-17-04 | `test_restart_recovery` | implementado |
| TC-17-05 | `test_connection_tracking` | implementado |
| TC-17-06 | `test_ip_filtering` | implementado |
| TC-17-07 | `test_port_monitoring` | implementado |
| TC-17-08 | `test_protocol_detection` | implementado |

**Subtests existentes**: 8

## TC-18 — nota: **9.0**

- **Positivos**: Chaos deps-caídas, errores 503 tipados
- **Negativos**: Netem/partición/kill-en-commit (parcial en TC-37)
- **Deuda**: Teardown central
- **Bugs**: —

| # | Subtest | Estado |
|---|---|---|
| TC-18-01 | `test_cortex_unavailable` | implementado |
| TC-18-02 | `test_misp_unavailable` | implementado |
| TC-18-03 | `test_both_unavailable` | implementado |
| TC-18-04 | `test_orborus_unavailable` | implementado |
| TC-18-05 | `test_dependency_timeout` | implementado |

**Subtests existentes**: 5

## TC-19 — nota: **9.0**

- **Positivos**: Familias ofensivas
- **Negativos**: XXE, template inj, zip slip, CRLF, smuggling, CSV, ReDoS
- **Deuda**: E2E-SEC-002
- **Bugs**: —

| # | Subtest | Estado |
|---|---|---|
| TC-19-01 | `test_malformed_json` | implementado |
| TC-19-02 | `test_invalid_data_types` | implementado |
| TC-19-03 | `test_sql_injection_attempt` | implementado |
| TC-19-04 | `test_xss_attempt` | implementado |
| TC-19-05 | `test_replay_attack_prevention` | implementado |
| TC-19-06 | `test_oversized_payload` | implementado |
| TC-19-07 | `test_broken_json` | implementado |
| TC-19-08 | `test_unexpected_xml` | implementado |
| TC-19-09 | `test_excessive_payload` | implementado |
| TC-19-10 | `test_expired_jwt` | implementado |
| TC-19-11 | `test_revoked_api_key` | implementado |
| TC-19-12 | `test_replay_attack` | implementado |
| TC-19-13 | `test_rate_limiting` | implementado |
| TC-19-14 | `test_ssrf_attempt` | implementado |
| TC-19-15 | `test_deserialization_attempt` | implementado |
| TC-19-16 | `test_xxe_entity_expansion_never_resolves` | implementado |
| TC-19-17 | `test_ssti_payloads_stored_verbatim_never_evaluated` | implementado |
| TC-19-18 | `test_crlf_header_injection_never_lands` | implementado |
| TC-19-19 | `test_cl_te_smuggling_bounded` | implementado |
| TC-19-20 | `test_csv_formula_injection_stored_verbatim` | implementado |
| TC-19-21 | `test_path_traversal_fields_stored_verbatim` | implementado |
| TC-19-22 | `test_pathological_input_bounded_latency` | implementado |

**Subtests existentes**: 22

## TC-20 — nota: **9.0**

- **Positivos**: Reachability core
- **Negativos**: Matriz total, IPv6, docker socket, egress
- **Deuda**: E2E-ZT-001
- **Bugs**: —

| # | Subtest | Estado |
|---|---|---|
| TC-20-01 | `test_zero_trust_authentication` | implementado |
| TC-20-02 | `test_network_segmentation` | implementado |
| TC-20-03 | `test_least_privilege` | implementado |
| TC-20-04 | `test_micro_segmentation` | implementado |
| TC-20-05 | `test_api_has_no_raw_docker_socket` | implementado |
| TC-20-06 | `test_docker_proxy_denies_privileged_verbs` | implementado |
| TC-20-07 | `test_no_service_exposes_docker_tcp` | implementado |
| TC-20-08 | `test_full_service_port_matrix` | implementado |
| TC-20-09 | `test_egress_external_ip_blocked` | implementado |
| TC-20-10 | `test_no_ipv6_global_address` | implementado |

**Subtests existentes**: 10