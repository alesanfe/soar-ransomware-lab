---
id: DOC-ADAPTER-INVENTORY
title: "Adapter Inventory — port → adapter → technology (HEX-D2)"
description: "Inventario HEX-D2: mapeo de cada puerto de dominio a su adapter y tecnología en la arquitectura hexagonal."
type: reference
subtype: catalog
audience: [maintainer, reviewer]
owner: soar-team
status: active
criticality: medium
language: en
created: 2026-08-25
last_reviewed: 2026-12-02
next_review: 2027-12-02
review_cycle_days: 365
related: [DOC-INDEX, DOC-COMPONENTS, IMG-INV-001, SEC-INV-001]
tags: [reference, catalog]
---

# Adapter Inventory — port → adapter → technology (HEX-D2)

## Índice

- [Persistence](#persistence)
- [Cache / messaging](#cache--messaging)
- [Auth / secrets](#auth--secrets)
- [HTTP / integration clients](#http--integration-clients)
- [Observability / platform](#observability--platform)
- [Notes](#notes)
- [Domain services (HEX-F1)](#domain-services-hex-f1)

## Persistence

| Port | Adapter | Technology |
|------|---------|-----------|
| `AlertRepository` | `ElasticsearchAlertRepository` | Elasticsearch 7 (HTTPS) |
| `AdmissionStore` | `RedisAdmissionStore` | Redis hashes/keys |
| `UserDirectoryStore` | `UserDirectory` | Redis (`udir:*`) |
| `GrantStore` | `SyncGrantStore` | Redis (`soar:rbac:grants:*`) |
| `FileSystemInterface` | `FilesystemStorage` | POSIX filesystem |
| `StorageProvider` | `FilesystemStorage` | POSIX filesystem (backup/filesystem subset; KV subset removed in D1) |
| `BackupDriver` | `TarBackupDriver` | tar+sha256 files |
| `BackupStorageProvider` | `FilesystemStorage` | POSIX filesystem |

## Cache / messaging

| Port | Adapter | Technology |
|------|---------|-----------|
| `EventQueue` | `RedisStreamsQueue` | Redis Streams |
| `KeyValueCache` | `RedisKeyValueCache` | Redis `SET ... EX` |
| `JobStore` | `RedisJobStore` | Redis hash + order list + TTL |
| `TaxiiObjectStore` | `RedisTaxiiObjectStore` | Redis list + TTL status keys |
| `ProcessSpawner` | `AsyncioProcessSpawner` | asyncio subprocess |
| `NodeTimingProcessor` | `NodeTimingExtractor` | OpenSearch/ES HTTPS |
| `MetricsSearchClient` | ES metrics client | Elasticsearch HTTPS |
| `MetricsDocumentsReader` | ES metrics client | Elasticsearch HTTPS |
| `WebSocketManager` | `ConnectionManager` | In-process WS registry |

## Auth / secrets

| Port | Adapter | Technology |
|------|---------|-----------|
| `TokenProviderInterface` | `JWTTokenProvider` | PyJWT HS256/RS256 |
| `SigningKeyProvider` | `RSAKeyManager` | RSA-2048 PEM, `runtime/secrets` |
| `PasswordVerifier` | `Pbkdf2PasswordVerifier` | PBKDF2-HMAC stdlib |
| `SecretProvider` | `LocalSecretProvider` | env + `_FILE`/`/run/secrets` |

## HTTP / integration clients

| Port | Adapter | Technology |
|------|---------|-----------|
| `HTTPClient` | `AioHTTPClient` | aiohttp |
| `SyncHTTPClient` | `requests`-based clients | requests |
| `AlertTransporter` | integration clients (TheHive/MISP/Shuffle/Cortex) | HTTPS REST |
| `IOCGenerator` | `SimulatedIOCGenerator` | local sim (stdlib) |
| execution-index (factory key) | `ShuffleExecutionIndex` | OpenSearch |

## Observability / platform

| Port | Adapter | Technology |
|------|---------|-----------|
| `HealthCheckInterface` | `HTTPHealthCheckAdapter` | HTTP probes |
| `SystemMetricsInterface` | `SystemMetricsDriver` | psutil |
| `LogReader` | `FileLogReader` | POSIX files |
| `LogParser` | `ExecutionLogParser` | regex/stdlib |
| `TestRunner` | `PytestTestRunner` | pytest subprocess |
| `TestResultParserInterface` | `PytestOutputParser` | junit/stdout parsing |
| `SubprocessRunner` | `SubprocessRunner` (infra) | stdlib subprocess |
| `KPIFormatter` | `CSVKPIFormatter` | CSV stdlib |
| `ConfigProvider` | `InfrastructureConfigProvider` | env + settings |
| `StatisticalCalculatorInterface` | `StatisticalCalculator` | pure Python |

## Notes

- `SyncGrantStore` was rehomed to `infrastructure/grant_store.py` in
  HEX-D1 (previously under `security/`).
- Ports removed in the HEX-D1 audit (no production consumer or
  adapter): `PathProviderInterface`, `CacheInterface`,
  `ChecksumService`, plus the earlier speculative repository ports.
  `PathService` survives as a concrete infrastructure service used by
  the composition root — it is not port-backed.
- `AdmissionStore` is async (streams-era); `GrantStore`/`KeyValueCache`
  are sync — different clients, same Redis backend.
- `StorageProvider` was segregated in D1: the generic key/value subset
  (`write`/`read`/`exists`/`list_keys`/`delete`) had no production
  consumer and was removed from the protocol; the concrete adapters
  keep the methods as extra surface.

## Domain services (HEX-F1)

Business rules extracted from use cases into `domain/services/` — pure
logic, no IO:

| Service | Rules owned |
|---------|-------------|
| `sigma_engine` | Sigma-lite detection matching (selections, modifiers, conditions, keywords) |
| `node_timings` | Node-timing extraction rules (ms->s, corrupt-clock rejection, label accumulation, parallel grouping) |
| `attack_coverage` | MITRE tag extraction + technique/tactic hit counting |
| `stix_export` | IoC extraction + STIX 2.1 bundle assembly (deterministic uuid5 ids) |
| `kpi_analyzer`, `ioc_generator`, `cortex_job_classifier`, `statistical_calculator`, `severity` | pre-existing domain services |

Plus domain modules `admission_status` (admission state machine,
extracted from `alert_admission`), `grants` (`PermissionGrant` entity
with `is_live`/`covers_environment`/`live_grants`) and `test_jobs`
(`JobState`/`VALID_TRANSITIONS`/`TestJob` state machine, extracted from
`test_job_engine`).